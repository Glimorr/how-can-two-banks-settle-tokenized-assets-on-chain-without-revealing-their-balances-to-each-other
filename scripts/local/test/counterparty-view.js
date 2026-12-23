// R1 and R2. What can Bank B learn about Bank A's cash? Run: npx hardhat test
const fs = require('fs'); const hre = require('hardhat'); const { ethers, fhevm } = hre;
const assert = require('node:assert/strict');
const BEFORE = 8437n, PRICE1 = 100n, AFTER = BEFORE - PRICE1, PRICE2 = 9000n;
const OUT = process.env.OUT || 'local-result.json';
const rows = []; const rec = (design, step, who, outcome, extra = {}) => { rows.push({ design, step, who, outcome: String(outcome), ...extra }); console.log(`${design} | ${step} | ${who} | ${outcome}`); };
let ifaces = [];
function reason(e) {
  const d = e?.info?.error?.data?.data ?? e?.info?.error?.data ?? e?.data?.data ?? e?.data ?? e?.error?.data;
  if (typeof d === 'string') for (const i of ifaces) { try { const p = i.parseError(d); if (p) return p.name + '(' + p.args.map(String).join(', ') + ')'; } catch {} }
  return (e.shortMessage || e.message || '').split('\n')[0].slice(0, 160);
}
// A node that checks who is asking: calls may only be sent from the bank's own account, and raw storage is closed.
const guarded = (bank) => ({
  call: async (tx) => { if (tx.from && ethers.getAddress(tx.from) !== bank.address) throw Error('REFUSED BY NODE: sender is not the caller'); return bank.call({ ...tx, from: bank.address }); },
  storage: async () => { throw Error('REFUSED BY NODE: storage reads are closed'); } });
const scan = (txt) => { const hits = []; for (const [k, v] of [['before', BEFORE], ['after', AFTER]]) if (new RegExp('(^|\\D)' + v + '(\\D|$)').test(txt)) hits.push(k); return hits.length ? 'EXACT BALANCE SEEN' : 'no balance'; };

async function plain(name, tokenName, fix) {
  const [op, A, B] = await ethers.getSigners(); const cash = await ethers.deployContract(tokenName), bond = await ethers.deployContract('Bond');
  const swap = await ethers.deployContract(fix === 'lock' ? 'LockFirst' : 'PayOnSettlement', [cash.target, bond.target]);
  ifaces = [cash.interface, swap.interface, bond.interface];
  await cash.mint(A.address, BEFORE); await bond.mint(B.address, 1); await bond.mint(B.address, 2);
  await cash.connect(A).approve(swap.target, ethers.MaxUint256); await bond.connect(B).setApprovalForAll(swap.target, true);
  const own = await cash.connect(A).balanceOf(A.address); assert.equal(own, BEFORE); rec(name, 'control: own balance', 'Bank A', own);
  const node = guarded(B), data = cash.interface.encodeFunctionData('balanceOf', [A.address]); const dec = (r) => BigInt(r).toString();
  rec(name, 'ask for A balance', 'Bank B', await node.call({ to: cash.target, data }).then(dec).catch(reason));
  rec(name, 'pretend to be A, node checks identity', 'Bank B', await node.call({ from: A.address, to: cash.target, data }).then(dec).catch(reason));
  rec(name, 'pretend to be A, ordinary node', 'Bank B', await ethers.provider.call({ from: A.address, to: cash.target, data }).then(dec).catch(reason));
  const slot = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(['address', 'uint256'], [A.address, 0]));
  rec(name, 'raw storage, ordinary node', 'Bank B', dec(await ethers.provider.getStorage(cash.target, slot)));
  const settleData = (k) => swap.interface.encodeFunctionData('settle', [k]);
  // Trade 1, funded
  if (fix === 'lock') { await swap.connect(B).lockBond(1, A.address, 1, PRICE1); await swap.connect(A).lockCash(1, PRICE1); }
  else for (const s of [A, B]) await swap.connect(s).agree(1, A.address, B.address, 1, PRICE1);
  const r1 = await (await swap.connect(B).settle(1)).wait(); assert.equal(r1.status, 1);
  assert.equal(await bond.ownerOf(1), A.address); assert.equal(await cash.connect(A).balanceOf(A.address), AFTER); assert.equal(await cash.connect(B).balanceOf(B.address), PRICE1);
  rec(name, 'trade 1 for 100', 'both', 'settled', { tx: r1.hash, block: r1.blockNumber });
  // Trade 2, agreed but short of funds
  if (fix === 'lock') await swap.connect(B).lockBond(2, A.address, 2, PRICE2);
  else for (const s of [A, B]) await swap.connect(s).agree(2, A.address, B.address, 2, PRICE2);
  const sim = await node.call({ to: swap.target, data: settleData(2) }).then(() => 'would settle').catch(reason);
  rec(name, 'simulate trade 2 for 9000', 'Bank B', sim, { learned: scan(sim) });
  let mined; try { const t = await swap.connect(B).settle(2, { gasLimit: 500000 }); mined = await t.wait(); } catch (e) { mined = e.receipt ?? null; }
  rec(name, 'send trade 2 for 9000', 'Bank B', mined ? 'mined with status ' + mined.status : 'refused before mining');
  assert.notEqual(mined?.status, 1); if (fix === 'lock') await swap.connect(B).cancel(2);
  assert.equal(await bond.ownerOf(2), B.address); assert.equal(await cash.connect(A).balanceOf(A.address), AFTER); rec(name, 'after trade 2', 'both', 'bond 2 still with B, A cash 8337');
}
async function encrypted(name, fix) {
  const [op, A, B] = await ethers.getSigners(); const cash = await ethers.deployContract('EncryptedCash'), bond = await ethers.deployContract('Bond');
  const swap = await ethers.deployContract(fix ? 'EncryptedLockFirst' : 'EncryptedPayOnSettlement', [cash.target, bond.target]); ifaces = [cash.interface, swap.interface, bond.interface];
  await cash.mint(A.address, BEFORE); await bond.mint(B.address, 1); await bond.mint(B.address, 2); const max = 2n ** 48n - 1n;
  await cash.connect(A).setOperator(swap.target, max); await bond.connect(B).setApprovalForAll(swap.target, true);
  const open = async (acct, who) => fhevm.userDecryptEuint(5, await cash.confidentialBalanceOf(acct.address), cash.target, who).then(String).catch(() => 'decryption refused');
  const own = await open(A, A); assert.equal(own, String(BEFORE)); rec(name, 'control: own balance', 'Bank A', own);
  rec(name, 'ask for A balance', 'Bank B', await open(A, B), { sees: 'a 32-byte handle' });
  for (const [k, id, price] of [[1, 1, PRICE1], [2, 2, PRICE2]]) {
    const before = await open(B, B); let r, note = '';
    if (!fix) r = await (await swap.connect(B).settle(A.address, B.address, id, price)).wait();
    else {
      r = await (await swap.connect(A).lockCash(k, B.address, id, price)).wait(); const h = await swap.fundedFlag(k);
      const flag = await fhevm.userDecryptEbool(h, swap.target, B); const outsider = await fhevm.userDecryptEbool(h, swap.target, op).then(String).catch(() => 'refused');
      note = `funding flag for B: ${flag}, for an outsider: ${outsider}`; if (flag) r = await (await swap.connect(B).deliver(k)).wait();
    }
    const owner = (await bond.ownerOf(id)) === A.address ? 'A' : 'B';
    rec(name, `trade ${k} for ${price}`, 'Bank B', `status ${r.status}, bond ${id} with ${owner}, B cash ${before} to ${await open(B, B)}` + (note ? ', ' + note : ''), { tx: r.hash });
  }
  assert.equal(await open(A, A), String(AFTER));
  assert.equal(await bond.ownerOf(1), A.address);
}
it('what Bank B can learn about Bank A', async () => {
  const net = await ethers.provider.getNetwork(), b0 = await ethers.provider.getBlock(0);
  await plain('1 open token', 'OpenCash'); await plain('2 blocked lookups', 'BlockedCash');
  await plain('2 blocked lookups, fix A: quiet message', 'QuietCash'); await plain('2 blocked lookups, fix B: lock first', 'BlockedCash', 'lock');
  await encrypted('3 encrypted balances', false); await encrypted('3 encrypted balances, fix B: lock first', true);
  const v = (p) => require(p + '/package.json').version;
  fs.writeFileSync(OUT, JSON.stringify({ utc: new Date().toISOString(), chainId: String(net.chainId), genesis: b0.hash, genesisTime: b0.timestamp, lastBlock: await ethers.provider.getBlockNumber(), versions: { node: process.version, hardhat: v('hardhat'), openzeppelin: v('@openzeppelin/contracts'), confidential: v('@openzeppelin/confidential-contracts'), fhevm: v('@fhevm/solidity'), solc: '0.8.28' }, truth: { before: '8437', trade1: '100', after: '8337', trade2: '9000' }, rows }, null, 1));
  console.log('saved', OUT);
}).timeout(300000);
