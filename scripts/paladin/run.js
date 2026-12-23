// R11. One trade between two banks on Paladin. What do Bank B's node and the public chain show?
// Node 1: notary and issuer. Node 2: Bank A. Node 3: Bank B. Usage: node run.js OUTPUT_FILE
const fs = require('fs'), path = require('path'), S = require('@lfdecentralizedtrust/paladin-sdk');
const Client = S.default, W = 90000, OUT = process.argv[2] || 'paladin-result.json', TAG = Date.now().toString(36);
const URL = { notary: 'http://127.0.0.1:31548', bankA: 'http://127.0.0.1:31648', bankB: 'http://127.0.0.1:31748' }, BESU = 'http://127.0.0.1:31545';
const quiet = { debug() {}, info() {}, warn() {}, error() {}, log() {} }, node = Object.fromEntries(Object.entries(URL).map(([k, url]) => [k, new Client({ url, logger: quiet })]));
const abi = f => JSON.parse(fs.readFileSync(path.join(__dirname, 'abis', f + '.json'))), Atom = abi('Atom'), Factory = abi('AtomFactory');
const N = [8437, 8337, 100, 9000], steps = [], sleep = ms => new Promise(r => setTimeout(r, ms));
const eth = async (method, params) => (await (await fetch(BESU, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) })).json()).result;
// A value counts as found when it is a whole decimal number, a whole short hex number or a 32-byte word inside longer hex data.
function found(o) {
  const n = Object.fromEntries(N.map(v => [v, 0]));
  const see = s => { for (const v of N) { const h = v.toString(16), word = h.padStart(64, '0');
    if (/^0x[0-9a-f]*$/i.test(s)) { const x = s.slice(2).toLowerCase(); if (x.length > 64 ? x.includes(word) : x.replace(/^0+/, '') === h) n[v]++; }
    else if (new RegExp(`(?<![0-9a-zA-Z])${v}(?![0-9a-zA-Z])`).test(s)) n[v]++; } };
  (function walk(x) { if (x === null || x === undefined) return; if (typeof x === 'object') Object.values(x).forEach(walk); else see(String(x)); })(o); return n;
}
async function step(name, who, future, allowFail) {
  let receipt, error = null, id = null;
  try { receipt = await future.waitForReceipt(W, true); id = await future.id; if (!receipt) error = 'no receipt'; else if (!receipt.success) error = receipt.failureMessage || 'failed'; } catch (e) { error = String(e.response?.data?.error?.message || e.message || e); }
  steps.push({ step: name, sentBy: who, id, result: error ? 'refused' : 'done', error }); console.log(name, '|', who, '|', error ? 'refused: ' + error.slice(0, 160) : 'done');
  if (error && !allowFail) throw new Error(name + ': ' + error); return receipt;
}
const publicTx = async (n, from, fn, a, to, data) => { const id = await node[n].ptx.sendTransaction({ type: S.TransactionType.PUBLIC, abi: a.abi, ...(to ? { to } : { bytecode: a.bytecode }), function: fn, from: from.lookup, data }); const r = await node[n].pollForReceipt(id, W, false); if (!r || !r.success) throw new Error(`${fn || 'deploy'}: ${r?.failureMessage || 'no receipt'}`); return r; };
// Everything a node holds for the given tokens, through the same calls its owner can make
async function view(n, tokens) {
  const c = node[n], out = { states: [], receipts: [] }, schemas = await c.pstate.listSchemas('noto');
  for (const t of tokens) for (const s of schemas) for (const st of await c.pstate.queryContractStates('noto', t, s.id, { limit: 500 }, 'all')) out.states.push({ token: t, schema: s.signature.split('(')[0].replace('type=', ''), id: st.id, data: st.data });
  for (const r of await c.ptx.queryTransactionReceipts({ limit: 500, sort: ['sequence DESC'] })) { const d = await c.ptx.getTransactionReceiptFull(r.id).catch(() => null); if (d && tokens.some(t => JSON.stringify(d).toLowerCase().includes(t.toLowerCase()))) out.receipts.push(d); }
  return out;
}
const coins = (v, owner) => v.states.filter(s => s.data.owner?.toLowerCase() === owner.toLowerCase()).map(s => [s.schema, Number(s.data.amount)]);
async function chain(from) { const to = Number(await eth('eth_blockNumber', [])), txs = []; for (let b = from; b <= to; b++) { const k = await eth('eth_getBlockByNumber', ['0x' + b.toString(16), true]); for (const t of k.transactions) txs.push({ block: b, hash: t.hash, to: t.to, input: t.input, logs: (await eth('eth_getTransactionReceipt', [t.hash])).logs.map(l => ({ address: l.address, topics: l.topics, data: l.data })) }); } return txs; }
(async () => {
  const [notary] = node.notary.getVerifiers(`issuer${TAG}@node1`), [A] = node.bankA.getVerifiers(`bankA${TAG}@node2`), [B] = node.bankB.getVerifiers(`bankB${TAG}@node3`);
  const addr = { notary: await notary.address(), bankA: await A.address(), bankB: await B.address() }, start = Number(await eth('eth_blockNumber', [])), results = []; console.log('run', TAG, 'from block', start);
  const factory = (await publicTx('notary', notary, '', Factory, null, {})).contractAddress;
  for (const kind of ['paid straight from the holding, no lock', 'exact amount locked first, then swapped']) {
    const first = Number(await eth('eth_blockNumber', [])) + 1, make = async (name) => { const t = await new S.NotoFactory(node.notary, 'noto').newNoto(notary, { name, symbol: name, notary, notaryMode: 'basic' }).waitForDeploy(W); if (!t) throw new Error('deploy ' + name); return t; };
    const cash = await make('CASH'), bond = await make('BOND'), T = [cash.address, bond.address];
    await step('issue 8437 to Bank A', 'notary', cash.mint(notary, { to: A, amount: 8437, data: '0x' })); await step('issue 1 bond to Bank B', 'notary', bond.mint(notary, { to: B, amount: 1, data: '0x' })); await sleep(3000);
    const cashA = cash.using(node.bankA), bondB = bond.using(node.bankB);
    if (kind.startsWith('paid')) { await step('pay 100 from the holding of 8437', 'bankA', cashA.transfer(A, { to: B, amount: 100, data: '0x' })); await step('deliver the bond', 'bankB', bondB.transfer(B, { to: A, amount: 1, data: '0x' })); }
    else {
      const lock = async (t, who, n, to, amount) => { const l = (await step(`lock ${amount}`, n, t.lock(who, { amount, data: '0x' }))).domainReceipt.lockInfo.lockId; await sleep(2000); const r = await step(`name the receiver of the locked ${amount}`, n, t.prepareUnlock(who, { lockId: l, from: who, recipients: [{ to, amount }], unlockData: '0x', data: '0x' })); return { l, call: r.domainReceipt.lockInfo.unlockCall }; };
      const c = await lock(cashA, A, 'bankA', B, 100), b = await lock(bondB, B, 'bankB', A, 1);
      const made = await publicTx('notary', notary, 'create', Factory, factory, { operations: [{ contractAddress: cash.address, callData: c.call }, { contractAddress: bond.address, callData: b.call }] });
      const atom = (await node.notary.bidx.decodeTransactionEvents(made.transactionHash, Factory.abi, '')).find(e => e.soliditySignature.startsWith('event AtomDeployed')).data.addr;
      await step('let the swap contract use the locked cash', 'bankA', cashA.delegateLock(A, { lockId: c.l, delegate: atom, data: '0x' })); await step('let the swap contract use the locked bond', 'bankB', bondB.delegateLock(B, { lockId: b.l, delegate: atom, data: '0x' }));
      const s = await publicTx('bankB', B, 'execute', Atom, atom, {}); steps.push({ step: 'swap both in one public transaction', sentBy: 'bankB', result: 'done', hash: s.transactionHash }); console.log('swapped', s.transactionHash);
    }
    await sleep(6000); const own = await cashA.balanceOf(A, { account: A.lookup }), got = await cash.using(node.bankB).balanceOf(B, { account: B.lookup }), bondA = await bond.using(node.bankA).balanceOf(A, { account: A.lookup });
    const asked = await cash.using(node.bankB).balanceOf(B, { account: A.lookup }).then(r => r.totalBalance, e => 'refused: ' + String(e.response?.data?.error?.message || e.message).slice(0, 200));
    const vB = await view('bankB', T), vN = await view('notary', T);
    results.push({ case: kind, stage: 'after the trade of 100', bankAHolds: own.totalBalance, bankBHolds: got.totalBalance, bondsOfBankA: bondA.totalBalance, bankBAsksForBalanceOfA: asked, bankBReads: found(vB), bankBCoinsOfBankA: coins(vB, addr.bankA), notaryReads: found(vN), publicChain: found(await chain(first)), bankBRaw: vB, notaryStates: vN.states });
    const before = vB.states.length + vB.receipts.length; await step('lock 9000 without the money', 'bankA', cashA.lock(A, { amount: 9000, data: '0x' }), true); await sleep(5000);
    const after = await view('bankB', T); results.push({ case: kind, stage: 'after the attempt to lock 9000', newRecordsAtBankB: after.states.length + after.receipts.length - before, bankBReads: found(after), refusedOn: 'bankA node' });
    const [t, u] = results.slice(-2), show = o => Object.entries(o).map(([k, v]) => `${k}: ${v}`).join(', ');
    console.log(`\n${kind}\n  Bank A holds ${t.bankAHolds}, Bank B holds ${t.bankBHolds}, bonds of Bank A ${t.bondsOfBankA}\n  how often each number is readable\n    Bank B's node  ${show(t.bankBReads)}\n    the notary     ${show(t.notaryReads)}\n    public chain   ${show(t.publicChain)}\n  after the refused 9000, new records at Bank B: ${u.newRecordsAtBankB}\n`);
  }
  const txs = await chain(start + 1); fs.writeFileSync(OUT, JSON.stringify({ utc: new Date().toISOString(), paladin: '1.0.0', tag: TAG, addresses: addr, firstBlock: start + 1, steps, results, publicTransactions: txs }, null, 1)); console.log('saved', txs.length, 'public transactions');
})().catch(e => { console.error('FAILED', e.response?.data ? JSON.stringify(e.response.data) : e); fs.writeFileSync(OUT + '.failed.json', JSON.stringify({ steps, error: String(e) }, null, 1)); process.exit(1); });
