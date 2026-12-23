// R9. Five ways for an agreed trade to fail. What does Bank B receive? Run: npx hardhat test
const fs = require('fs'); const { ethers } = require('hardhat'); const assert = require('node:assert/strict');
const OUT = process.env.OUT_FAILURES || 'failures-result.json', rows = [];
const holds = (t, v) => new RegExp('(^|\\D)' + v + '(\\D|$)').test(t);
async function run(name, contract) {
  const [op, A, B] = await ethers.getSigners(); const cash = await ethers.deployContract('BlockedCash'), bond = await ethers.deployContract('Bond'), swap = await ethers.deployContract(contract, [cash.target, bond.target]);
  const I = [swap.interface, cash.interface, bond.interface], why = (e) => { const d = e?.info?.error?.data?.data ?? e?.info?.error?.data ?? e?.data?.data ?? e?.data; if (typeof d === 'string') for (const i of I) { try { const p = i.parseError(d); if (p) return p.name + '(' + p.args.map(String).join(', ') + ')'; } catch {} } return (e.shortMessage || e.message).split('\n')[0]; };
  await cash.mint(A.address, 8437); for (let i = 1; i <= 12; i++) await bond.mint(B.address, i); await cash.connect(A).approve(swap.target, ethers.MaxUint256); await bond.connect(B).setApprovalForAll(swap.target, true);
  const pull = contract === 'PullAtSettlement', bal = async () => (await cash.connect(A).balanceOf(A.address)).toString(), now = async () => (await ethers.provider.getBlock('latest')).timestamp;
  const agree = async (who, k, id, price, dl) => (await (pull ? swap.connect(who).agree(k, A.address, B.address, id, price, dl) : swap.connect(who).lock(k, A.address, B.address, id, price, dl))).wait();
  const ask = async (label, k, truth) => { const seen = await swap.connect(B).settle.staticCall(k).then(() => 'would settle').catch(why); let st; try { st = (await (await swap.connect(B).settle(k, { gasLimit: 500000 })).wait()).status; } catch (e) { st = e.receipt?.status ?? 'refused before mining'; } assert.notEqual(st, 1); rows.push({ design: name, failure: label, bankBReceives: seen, bankABalance: truth, exactBalanceSeen: holds(seen, truth) }); console.log(name, '|', label, '|', seen, '|', truth); };
  let k = 0, id = 0; const far = (await now()) + 1e6;
  const valid = async (after) => { k++; id++; for (const s of [A, B]) await agree(s, k, id, 100, far); await (await swap.connect(B).settle(k)).wait(); assert.equal(await bond.ownerOf(id), A.address); rows.push({ design: name, failure: 'control: valid trade ' + after, bankBReceives: 'settled, paid 100', bankABalance: await bal(), exactBalanceSeen: false }); return k; };
  await valid('first');
  k++; id++; const b9 = id; await agree(B, k, id, 9000, far); let own = null; if (pull) await agree(A, k, id, 9000, far); else own = await agree(A, k, id, 9000, far).then(() => 'locked').catch(why); await ask('not funded', k, await bal());
  if (own) rows.push({ design: name, failure: 'not funded, seen by Bank A only', bankBReceives: 'nothing', bankAReceives: own, bankABalance: await bal(), exactBalanceSeen: false }); assert.equal((await bond.ownerOf(b9)) === (pull ? B.address : swap.target), true); await valid('after not funded');
  k++; id++; await agree(B, k, id, 100, far); const wrong = await agree(A, k, id, 90, far).then(() => 'accepted').catch(why); assert.equal(wrong, 'TermsDiffer()'); await ask('wrong price', k, await bal()); await valid('after wrong price');
  k++; id++; const dl = (await now()) + 60; for (const s of [A, B]) await agree(s, k, id, 100, dl); const pre = await bal(); await ethers.provider.send('evm_increaseTime', [120]); await ethers.provider.send('evm_mine', []); await ask('expired', k, await bal());
  if (!pull) { await (await swap.connect(A).takeBack(k)).wait(); assert.equal(BigInt(await bal()), BigInt(pre) + 100n); } await valid('after expired');
  k++; id++; for (const s of [A, B]) await agree(s, k, id, 100, far); await (await swap.connect(A).cancel(k)).wait(); await ask('cancelled', k, await bal()); await valid('after cancelled');
  const kk = await valid('to be sent twice'); await ask('settled twice', kk, await bal()); await valid('after settled twice');
}
it('five ways to fail', async () => { await run('Cash pulled at settlement', 'PullAtSettlement'); await run('Cash locked first', 'LockThenSwap'); const b0 = await ethers.provider.getBlock(0); fs.writeFileSync(OUT, JSON.stringify({ utc: new Date().toISOString(), genesis: b0.hash, genesisTime: b0.timestamp, lastBlock: await ethers.provider.getBlockNumber(), rows }, null, 1)); }).timeout(120000);
