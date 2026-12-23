// What can Bank B learn about Bank A's balance when each bank keeps its own chain?
// Runs inside Matter Labs' public atomic interop demo (matter-labs/era-contracts, docs/atomic-interop). Local chains and public test keys only.
import { randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import solc from "solc";
import { concat, decodeErrorResult, encodeAbiParameters, encodeFunctionData, erc20Abi, formatEther, parseAbi, parseEther, toHex } from "viem";
import type { Address, Hex } from "viem";
import * as c from "./common";

const { chainA, chainB, l1, alice: bankA, bob: bankB, executor: tradeAccount } = c;
const TOKEN = `// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
contract BankToken is ERC20 { constructor(string memory n, string memory s, uint256 supply) ERC20(n, s) { _mint(msg.sender, supply); } }`;
const ERRORS = parseAbi(["error ERC20InsufficientBalance(address sender, uint256 balance, uint256 needed)"]);
const WATCH: Record<string, bigint> = { "8437": parseEther("8437"), "8337": parseEther("8337"), "100": parseEther("100"), "9000": parseEther("9000") };
const out: any = { started: new Date().toISOString(), chains: { bankA: chainA.id, bankB: chainB.id, ethereum: l1.id } };
const say = (t: string) => console.log(t);

async function rpc(chain: c.Chain, method: string, params: unknown[]): Promise<any> {
  const r = await fetch(chain.rpcUrls.default.http[0], { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
  return r.json();
}
function compile() {
  const sources: Record<string, { content: string }> = { "BankToken.sol": { content: TOKEN } };
  const input = { language: "Solidity", sources, settings: { outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } } } };
  const find = (p: string) => ({ contents: readFileSync(path.join(process.cwd(), "node_modules", p), "utf8") });
  const o = JSON.parse(solc.compile(JSON.stringify(input), { import: find } as any));
  const bad = (o.errors ?? []).filter((e: any) => e.severity === "error"); if (bad.length) throw new Error(bad[0].formattedMessage);
  return { abi: o.contracts["BankToken.sol"].BankToken.abi, bytecode: `0x${o.contracts["BankToken.sol"].BankToken.evm.bytecode.object}` as Hex };
}
const built = compile();
async function deploy(chain: c.Chain, owner: c.Account, name: string, symbol: string, supply: string): Promise<Address> {
  const hash = await c.walletClient(chain, owner).deployContract({ abi: built.abi, bytecode: built.bytecode, args: [name, symbol, parseEther(supply)] });
  return (await c.publicClient(chain).waitForTransactionReceipt({ hash })).contractAddress!;
}
const write = async (chain: c.Chain, who: c.Account, address: Address, abi: any, functionName: string, args: unknown[]) => {
  const hash = await c.walletClient(chain, who).writeContract({ address, abi, functionName, args } as any);
  await c.publicClient(chain).waitForTransactionReceipt({ hash }); return hash;
};
const assetOf = (chain: c.Chain, token: Address) => c.publicClient(chain).readContract({ address: c.L2_NATIVE_TOKEN_VAULT, abi: c.abis.tokenVault, functionName: "assetId", args: [token] });
async function register(chain: c.Chain, who: c.Account, token: Address): Promise<Hex> {
  if (BigInt(await assetOf(chain, token)) === 0n) await write(chain, who, c.L2_NATIVE_TOKEN_VAULT, c.abis.tokenVault, "registerToken", [token]);
  return assetOf(chain, token);
}
const approve = (chain: c.Chain, who: c.Account, token: Address, n: string) => write(chain, who, token, erc20Abi, "approve", [c.L2_NATIVE_TOKEN_VAULT, parseEther(n)]);
const balance = async (chain: c.Chain, token: Address, who: Address) => formatEther(await c.publicClient(chain).readContract({ address: token, abi: erc20Abi, functionName: "balanceOf", args: [who] }));
const leg = (asset: Hex, token: Address, amount: string, to: Address, dest: c.Chain) => ({
  destination: c.erc7930Chain(BigInt(dest.id)),
  calls: [{ to: c.erc7930Address(c.L2_ASSET_ROUTER), data: concat(["0x01", encodeAbiParameters([{ type: "bytes32" }, { type: "bytes" }], [asset, encodeAbiParameters([{ type: "uint256" }, { type: "address" }, { type: "address" }], [parseEther(amount), to, token])])]), callAttributes: [c.attr.indirectCall()] }],
  attributes: [c.attr.salt(toHex(randomBytes(32))), c.attr.unbundler(BigInt(dest.id), to)],
});
type Leg = ReturnType<typeof leg>;

/** The check the guide asks each side to make: preview the other bank's payment, from its address, on its chain. */
async function preview(chain: c.Chain, sender: Address, l: Leg) {
  const data = encodeFunctionData({ abi: c.abis.interopCenter, functionName: "previewBundleHash", args: [l.destination, l.calls, l.attributes] as any });
  const r = await rpc(chain, "eth_call", [{ from: sender, to: c.INTEROP_CENTER, data }, "latest"]);
  const raw: string = r.error?.data ?? r.result ?? ""; const text = JSON.stringify(r);
  let standard: string | null = null;
  const at = raw.indexOf("e450d38c");
  if (at >= 0) { const e = decodeErrorResult({ abi: ERRORS, data: `0x${raw.slice(at, at + 8 + 192)}` as Hex }); standard = `${e.errorName}(${e.args[0]}, ${formatEther(e.args[1])}, ${formatEther(e.args[2])})`; }
  return { answer: r, standardError: standard, amountsInside: Object.keys(WATCH).filter((k) => text.includes(WATCH[k].toString(16).padStart(64, "0"))) };
}
/** Everything a reader of a chain gets: call data and event records of every transaction. */
async function corpus(chain: c.Chain, from: bigint) {
  const to = await c.publicClient(chain).getBlockNumber(); const items: any[] = [];
  for (let n = from; n <= to; n++) {
    const b = (await rpc(chain, "eth_getBlockByNumber", [toHex(n), true])).result;
    for (const t of b?.transactions ?? []) { const r = (await rpc(chain, "eth_getTransactionReceipt", [t.hash])).result; items.push({ hash: t.hash, block: Number(n), type: t.type, from: t.from, to: t.to, input: t.input, logs: (r?.logs ?? []).map((l: any) => ({ address: l.address, topics: l.topics, data: l.data })), blobs: t.blobVersionedHashes?.length ?? 0 }); }
  }
  return { from: Number(from), to: Number(to), items };
}
const search = (items: any[]) => Object.fromEntries(Object.entries(WATCH).map(([k, v]) => { const h = v.toString(16).padStart(64, "0"); return [k, items.filter((i) => (i.input + JSON.stringify(i.logs)).toLowerCase().includes(h)).length]; }));

async function send(chain: c.Chain, who: c.Account, l: Leg, flow: { flowId: Hex; preimage: c.FlowPreimage }, hash: Hex) {
  const hint = await c.insertionHint(chain, c.commitValue(flow.flowId, hash));
  return c.sendBundle(chain, who, [l.destination, l.calls, [...l.attributes, c.attr.atomicBundle(flow.preimage, hint)]], await c.interopFee(chain));
}
const flowOf = (a: Hex, b: Hex, deadline: bigint) => c.buildFlow([{ bundleHash: a, sourceChainId: BigInt(chainA.id) }, { bundleHash: b, sourceChainId: BigInt(chainB.id) }], deadline);
const bridged = (chain: c.Chain, asset: Hex) => c.publicClient(chain).readContract({ address: c.L2_NATIVE_TOKEN_VAULT, abi: c.abis.tokenVault, functionName: "tokenAddress", args: [asset] });

async function settle(payer: c.Account, cash: Address, cashAsset: Hex, bond: Address, bondAsset: Hex) {
  await approve(chainA, payer, cash, "100"); await approve(chainB, bankB, bond, "1");
  const pay = leg(cashAsset, cash, "100", bankB.address, chainB), deliver = leg(bondAsset, bond, "1", bankA.address, chainA);
  const check = await preview(chainA, payer.address, pay);
  const h1 = await c.previewBundleHash(chainA, payer.address, [pay.destination, pay.calls, pay.attributes]), h2 = await c.previewBundleHash(chainB, bankB.address, [deliver.destination, deliver.calls, deliver.attributes]);
  const flow = flowOf(h1, h2, (await c.ethereumTime()) + 3600n);
  const s1 = await send(chainA, payer, pay, flow, h1), s2 = await send(chainB, bankB, deliver, flow, h2);
  const p1 = await c.legCommittedProof(chainA, c.commitValue(flow.flowId, h1), s1.block), p2 = await c.legCommittedProof(chainB, c.commitValue(flow.flowId, h2), s2.block);
  for (const p of [p1, p2]) for (const ch of [chainA, chainB]) await c.waitForInteropRoot(ch, p.settlementBlock);
  const proofs: any = { [h1]: p1.proof, [h2]: p2.proof }; const finality = { flow, proofs: flow.preimage.legBundleHashes.map((h) => proofs[h]) };
  const onB = await c.executeAtomicBundle(chainB, bankB, s1.bundle, finality), onA = await c.executeAtomicBundle(chainA, bankB, s2.bundle, finality);
  return { bankBPreviewAmounts: check.amountsInside, bankBPreviewStandardError: check.standardError, deliveredOnBankBChain: onB, deliveredOnBankAChain: onA };
}

async function main() {
  const start = { A: (await c.publicClient(chainA).getBlockNumber()) + 1n, B: (await c.publicClient(chainB).getBlockNumber()) + 1n, L1: (await c.publicClient(l1).getBlockNumber()) + 1n };
  const cash = await deploy(chainA, bankA, "Test cash", "CASH", "8437"), bond = await deploy(chainB, bankB, "Test bond", "BOND", "5");
  const cashAsset = await register(chainA, bankA, cash), bondAsset = await register(chainB, bankB, bond);
  say(`Bank A holds ${await balance(chainA, cash, bankA.address)} on its own chain`);

  say("\n1. Bank A pays 100 for one bond");
  const trade1 = await settle(bankA, cash, cashAsset, bond, bondAsset);
  const cashAtB = await bridged(chainB, cashAsset), bondAtA = await bridged(chainA, bondAsset);
  const after = { bankACash: await balance(chainA, cash, bankA.address), bankBCash: await balance(chainB, cashAtB, bankB.address), bankABond: await balance(chainA, bondAtA, bankA.address) };
  say(`   Bank A holds ${after.bankACash}, Bank B received ${after.bankBCash}, Bank A received ${after.bankABond} bond`);
  const chainBRecords = await corpus(chainB, start.B), l1Records = await corpus(l1, start.L1), chainARecords = await corpus(chainA, start.A);
  out.trade1 = { ...trade1, after, search: { bankBChain: search(chainBRecords.items), ethereum: search(l1Records.items), controlBankAChain: search(chainARecords.items) }, transactions: { bankBChain: chainBRecords.items.length, ethereum: l1Records.items.length, ethereumWithBlobs: l1Records.items.filter((i) => i.blobs).length } };
  say(`   Records on Bank B's chain with 8437, 8337, 100: ${[..."8437 8337 100".split(" ")].map((k) => out.trade1.search.bankBChain[k]).join(", ")}`);
  say(`   Records on Ethereum with 8437, 8337, 100: ${"8437 8337 100".split(" ").map((k) => out.trade1.search.ethereum[k]).join(", ")}`);
  say(`   Control, Bank A's own chain with 8437: ${out.trade1.search.controlBankAChain["8437"]}`);

  say("\n2. A trade of 9000 that Bank A cannot pay. Bank B checks the payment first, as the guide says");
  await approve(chainA, bankA, cash, "9000");
  const big = leg(cashAsset, cash, "9000", bankB.address, chainB), check = await preview(chainA, bankA.address, big);
  const before2 = await c.publicClient(chainB).getBlockNumber(); let sent = "sent";
  try { await c.sendBundle(chainA, bankA, [big.destination, big.calls, big.attributes], await c.interopFee(chainA)); } catch { sent = "refused on Bank A's chain"; }
  const newAtB = await corpus(chainB, before2 + 1n);
  out.trade2 = { bankBGets: check.standardError, amountsInside: check.amountsInside, raw: check.answer, realPayment: sent, newRecordsAtBankBNaming9000or8337: search(newAtB.items) };
  say(`   Bank B gets: ${check.standardError ?? JSON.stringify(check.answer).slice(0, 160)}`); say(`   Real payment: ${sent}`);

  say("\n3. The same, with exactly 100 moved to a separate trade account first");
  await write(chainA, bankA, cash, erc20Abi, "transfer", [tradeAccount.address, parseEther("100")]);
  const trade3 = await settle(tradeAccount, cash, cashAsset, bond, bondAsset);
  await write(chainA, bankA, cash, erc20Abi, "transfer", [tradeAccount.address, parseEther("100")]); await approve(chainA, tradeAccount, cash, "9000");
  const big3 = await preview(chainA, tradeAccount.address, leg(cashAsset, cash, "9000", bankB.address, chainB));
  out.trade3 = { ...trade3, unfunded: { bankBGets: big3.standardError, amountsInside: big3.amountsInside, raw: big3.answer }, bankAHoldsElsewhere: await balance(chainA, cash, bankA.address) };
  say(`   The trade settled. For 9000, Bank B gets: ${big3.standardError ?? JSON.stringify(big3.answer).slice(0, 160)}`);

  say("\n4. Bank B sends its bond first and Bank A never pays");
  await approve(chainB, bankB, bond, "1"); const holds = await balance(chainB, bond, bankB.address);
  const deliver = leg(bondAsset, bond, "1", bankA.address, chainA), pay = leg(cashAsset, cash, "100", bankB.address, chainB);
  const h2 = await c.previewBundleHash(chainB, bankB.address, [deliver.destination, deliver.calls, deliver.attributes]), h1 = toHex(randomBytes(32));
  const deadline = (await c.ethereumTime()) + 30n, flow = flowOf(h1, h2, deadline); void pay;
  const s = await send(chainB, bankB, deliver, flow, h2); const during = await balance(chainB, bond, bankB.address);
  while ((await c.ethereumTime()) <= deadline) await c.sleep(1000);
  const missing = await c.legMissingProof(chainA, c.commitValue(flow.flowId, h1), deadline); await c.waitForInteropRoot(chainB, missing.settlementBlock);
  await c.authorizeRefund(chainB, bankB, flow, BigInt(flow.preimage.legBundleHashes.indexOf(h1)), missing.proof); await c.claimRefund(chainB, bankB, flow.flowId, s.bundle);
  const back = await balance(chainB, bond, bankB.address); const l1All = await corpus(l1, start.L1);
  out.trade4 = { bondsBefore: holds, bondsWhileWaiting: during, bondsAfterDeadline: back }; out.finalSearch = { ethereum: search(l1All.items), bankBChain: search((await corpus(chainB, start.B)).items) };
  say(`   Bank B held ${holds} bonds, ${during} while waiting, ${back} after the deadline`);

  const blobs: string[] = [];
  for (const i of l1All.items.filter((x) => x.blobs)) { const r = await rpc(l1, "anvil_getBlobsByTransactionHash", [i.hash]); if (r.result) blobs.push(...r.result); else { out.blobNote = JSON.stringify(r).slice(0, 200); break; } }
  const strip = (b: string) => b.replace(/^0x/, "").replace(/(..)(.{62})/g, "$2"); const all = blobs.map(strip);
  out.stateOnEthereum = { blobs: blobs.length, blobsWith: Object.fromEntries(Object.entries(WATCH).map(([k, v]) => [k, all.filter((b) => b.includes(v.toString(16))).length])) };
  say(`\nThese demo chains also publish their state on Ethereum, in ${blobs.length} blobs. Blobs with 8437, 8337, 100: ${"8437 8337 100".split(" ").map((k) => out.stateOnEthereum.blobsWith[k]).join(", ")}`);
  out.finished = new Date().toISOString(); out.records = { bankBChain: (await corpus(chainB, start.B)).items, ethereum: l1All.items.filter((i) => !i.blobs || i.input.length < 200000) };
  writeFileSync(process.env.OUT ?? "/out/connect.json", JSON.stringify(out, (_, v) => (typeof v === "bigint" ? v.toString() : v), 1)); say("\nsaved");
}
main().catch((e) => { console.error(e); process.exit(1); });
void existsSync;
