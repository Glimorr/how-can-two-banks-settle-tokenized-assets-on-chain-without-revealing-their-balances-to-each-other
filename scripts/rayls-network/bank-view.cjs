/*
 * What can Bank B find about Bank A's balance on a local Rayls Private Network demo?
 * Local demo network only, made-up tokens, the demo's own test signer. No public network is contacted.
 */
const hre = require('hardhat');
const { ethers } = hre;
const fs = require('fs');
const assert = require('node:assert/strict');
const path = '/tmp/w4-bank-view.jsonl';
const allowed = {
  H: ['private-hub', 1337n],
  A: ['privacy-node-a', 12345n],
  B: ['privacy-node-b', 12346n],
  C: ['privacy-node-c', 12347n]
};
const nodes = {};
const tag = process.env.RUN_TAG || 'RUN1';
if (!/^[A-Z0-9]{3,12}$/.test(tag)) throw Error('Invalid run tag');
const stringify = x => JSON.stringify(x, (_, v) => typeof v === 'bigint' ? v.toString() : v);
function emit(kind, data) {
  const line = stringify({utc:new Date().toISOString(),kind,...data});
  fs.appendFileSync(path,line+'\n',{mode:0o600}); console.log(line);
}
async function poll(label,fn,ms=90000) {
  const deadline=Date.now()+ms;
  let error;
  while(Date.now()<deadline) {
    try { const r=await fn(); if(r) return r; }
    catch(e){ error=e.shortMessage||e.message; }
    await new Promise(r=>setTimeout(r,1500));
  }
  throw Error('Timed out: '+label+(error?' '+error:''));
}
async function send(n,label,fn) {
  nodes[n].signer.reset();
  const tx=await fn(); const hash=tx.hash;
  emit('submitted',{node:n,label,hash});
  let receipt;
  try { receipt=await tx.wait(1,60000); }
  catch(e) {
    const raw=await nodes[n].provider.send('eth_getTransactionReceipt',[hash]);
    emit('receipt',{node:n,label,hash,raw}); throw e;
  }
  const raw=await nodes[n].provider.send('eth_getTransactionReceipt',[hash]);
  emit('receipt',{node:n,label,hash,raw});
  assert.equal(receipt.status,1,label);
  return receipt;
}
async function connect(n){
  const [hostname,chainId]=allowed[n];
  const prefix=n==='H'?'PNH':'PRIVACY_NODE_'+n;
  const url=process.env[prefix+'_RPC_URL'];
  const parsed=new URL(url);
  assert.equal(parsed.protocol,'http:');
  // Allow only known local compose service aliases.
  const hosts=n==='H'?['private-hub','private-network-hub']:['privacy-node-'+n.toLowerCase(),'pn-'+n.toLowerCase(),'pl-'+n.toLowerCase()];
  assert(hosts.includes(parsed.hostname),'Refusing non-local host '+parsed.hostname);
  const provider=new ethers.JsonRpcProvider(url);
  const network=await provider.getNetwork();
  assert.equal(network.chainId,chainId,'Unexpected local chain');
  const signer=new ethers.NonceManager(new ethers.Wallet(process.env.PRIVATE_KEY_SYSTEM,provider));
  const reg=await ethers.getContractAt('DeploymentProxyRegistryV1',process.env[prefix+'_DEPLOYMENT_PROXY_REGISTRY'],signer);
  const registry=await ethers.getContractAt(n==='H'?'TokenRegistryV1':'PNTokenRegistryV1',await reg.getContract('TokenRegistry'),signer);
  const endpoint=n==='H'?null:await ethers.getContractAt('EndpointV1',await reg.getContract('Endpoint'),signer);
  nodes[n]={provider,signer,reg,registry,endpoint,chainId};
  emit('network',{node:n,chainId,host:parsed.hostname,registry:await registry.getAddress()});
}
const units=n=>ethers.parseUnits(String(n),18);
async function token(n,res) {
  const a=await nodes[n].endpoint.getAddressByResourceId(res);
  if(a===ethers.ZeroAddress) return null;
  assert.notEqual(await nodes[n].provider.getCode(a),'0x');
  return await ethers.getContractAt('ProductionEnygmaToken',a,nodes[n].signer);
}
let owner;
async function balances(res) {
  const result={};
  for (const n of ['A','B','C']) {
    const t=await token(n,res);
    result[n]=t?String(await t.balanceOf(owner)):null;
  }
  return result;
}
const sum=b=>Object.values(b).reduce((a,v)=>a+(v===null?0n:BigInt(v)),0n);

async function eventReceipt(n,provider,ev,label) {
 const raw=await provider.send('eth_getTransactionReceipt',[ev.transactionHash]);
 assert.equal(raw.status,'0x1');
 emit('proof-event',{node:n,label,hash:ev.transactionHash,args:[...ev.args],raw});
}

async function nft(n,res){
 const addr=await nodes[n].endpoint.getAddressByResourceId(res);
 if(addr===ethers.ZeroAddress)return null;
 assert.notEqual(await nodes[n].provider.getCode(addr),'0x');
 return ethers.getContractAt('ProductionErc721Dvp',addr,nodes[n].signer);
}
async function nftOwner(t,id){
 if(!t)return null;
 try{return await t.ownerOf(id);}catch{return null;}
}
async function nftState(res,id){
 const a=await nft('A',res),b=await nft('B',res);
 return {A:{owner:await nftOwner(a,id),locked:a?await a.lockedForDvp(id):null},
         B:{owner:await nftOwner(b,id),locked:b?await b.lockedForDvp(id):null}};
}
async function oneEvent(contract,filter,start,label){
 const ev=await poll(label,async()=>{
  const es=await contract.queryFilter(filter,start,'latest');
  if(es.length>1)throw Error('Ambiguous events');
  return es.length===1?es[0]:null;
 },120000);
 await eventReceipt('H',nodes.H.provider,ev,label);
 return ev;
}

const TRUE_BEFORE=units(8437), PRICE=units(100), TRUE_AFTER=units(8337), BIG=units(9000), ISSUED=units(1000000);
const WATCH={ 'A balance before (8437)':TRUE_BEFORE, 'A balance after (8337)':TRUE_AFTER, 'trade amount (100)':PRICE, 'unfunded trade (9000)':BIG, 'issuer mint (1000000)':ISSUED, 'issuer remainder (991563)':ISSUED-TRUE_BEFORE };
const hex32=v=>v.toString(16).padStart(64,'0'), hexMin=v=>{const h=v.toString(16);return h.length%2?'0'+h:h;};
async function corpus(n,from,to){
  const out=[];
  for(let b=from;b<=to;b++){
    const blk=await nodes[n].provider.send('eth_getBlockByNumber',['0x'+b.toString(16),true]);
    for(const t of blk.transactions){ const r=await nodes[n].provider.send('eth_getTransactionReceipt',[t.hash]);
      out.push({block:b,hash:t.hash,to:t.to,input:t.input,logs:r.logs.map(l=>({address:l.address,topics:l.topics,data:l.data}))}); }
  } return out;
}
function search(c){
  const res={};
  for(const [k,v] of Object.entries(WATCH)){ const a=hexMin(v); const hits=[];
    for(const t of c){ const places=[]; if(t.input.includes(a))places.push('calldata'); t.logs.forEach((l,i)=>{ if(l.data.includes(a)||l.topics.some(x=>x.includes(a)))places.push('log '+i); });
      if(places.length)hits.push({block:t.block,hash:t.hash,to:t.to,selector:t.input.slice(0,10),places}); }
    res[k]=hits; } return res;
}
async function readable(res){ // every no-argument view on the shared Hub contracts of this token
  const ef=await ethers.getContractAt('EnygmaFactory',await nodes.H.reg.getContract('EnygmaFactory'),nodes.H.signer); const out=[];
  const tokenEntry=(await nodes.H.registry.getAllTokens()).find(t=>t.resourceId===res);
  const list=[['Hub token',tokenEntry.tokenAddress]];
  for(const f of ['getEnygmaAddress','getDvpIntegrationAddress']) { try{ list.push([f,await ef[f](res)]); }catch{} }
  for(const [label,addr] of list){ if(!addr||addr===ethers.ZeroAddress)continue;
    for(const art of ['EnygmaV1','Enygma','EnygmaDvpIntegration','IERC20Metadata']){ let c; try{ c=await ethers.getContractAt(art,addr,nodes.H.signer); }catch{ continue; }
      for(const fr of c.interface.fragments){ if(fr.type!=='function'||fr.inputs.length||!['view','pure'].includes(fr.stateMutability))continue;
        try{ const v=await c[fr.name](); const s=stringify(Array.isArray(v)?[...v]:v); const hit=Object.entries(WATCH).filter(([,x])=>s.includes(String(x))).map(([k])=>k); out.push({label,addr,art,fn:fr.name,value:s.slice(0,200),hit}); }catch{} } } }
  return out;
}
async function cash(node,symbol,amount){
  const N=nodes[node],H=nodes.H; assert(!(await H.registry.getAllTokens()).some(t=>t.symbol===symbol),'tag already used');
  N.signer.reset(); const f=await ethers.getContractFactory('ProductionEnygmaToken',N.signer); const t=await f.deploy('Test cash '+symbol,symbol,await N.endpoint.getAddress(),{gasLimit:10000000}); await t.waitForDeployment(); const a=await t.getAddress();
  await send(node,symbol+' register',()=>N.registry.registerToken(a,{gasLimit:5000000})); await send(node,symbol+' authorize',()=>N.registry.updatePrivacyNodeStatus(a,2)); await send(node,symbol+' submit',()=>N.registry.submitToHub(a));
  const e=await poll(symbol+' hub registration',async()=>(await H.registry.getAllTokens()).find(x=>x.symbol===symbol&&x.resourceId!==ethers.ZeroHash));
  await send('H',symbol+' approve',()=>H.registry.updateStatus(e.resourceId,1,{gasLimit:5000000}));
  await poll(symbol+' active',async()=>await N.registry.getHubStatus(a)===2n&&await N.endpoint.getAddressByResourceId(e.resourceId)===a);
  await send(node,symbol+' mint',()=>t.mint(owner,amount)); return e.resourceId;
}
async function bond(symbol){
  const B=nodes.B,H=nodes.H; B.signer.reset(); const f=await ethers.getContractFactory('ProductionErc721Dvp',B.signer); const s=await f.deploy('https://example.invalid/','Test bond '+symbol,symbol,await B.endpoint.getAddress(),{gasLimit:10000000}); await s.waitForDeployment(); const a=await s.getAddress();
  await send('B',symbol+' register',()=>B.registry.registerToken(a,{gasLimit:5000000})); await send('B',symbol+' authorize',()=>B.registry.updatePrivacyNodeStatus(a,2)); await send('B',symbol+' submit',()=>B.registry.submitToHub(a));
  const e=await poll(symbol+' hub registration',async()=>(await H.registry.getAllTokens()).find(t=>t.symbol===symbol&&t.resourceId!==ethers.ZeroHash));
  await send('H',symbol+' approve',()=>H.registry.updateStatus(e.resourceId,1,{gasLimit:5000000}));
  await poll(symbol+' active',async()=>await B.registry.getHubStatus(a)===2n&&await B.endpoint.getAddressByResourceId(e.resourceId)===a);
  const hub=await poll(symbol+' hub address',async()=>{const x=(await H.registry.getAllTokens()).find(t=>t.resourceId===e.resourceId).tokenAddress;return x!==ethers.ZeroAddress?x:null;}); emit('bond-registered',{resource:e.resourceId,hub}); return {s,N:e.resourceId,hub};
}
async function trade(X,bd,id,label){
  const H=nodes.H,A=nodes.A,B=nodes.B,cA=await token('A',X); let cB=await token('B',X); const {s,N,hub}=bd;
  const ef=await ethers.getContractAt('EnygmaFactory',await H.reg.getContract('EnygmaFactory'),H.signer);
  const integ=await ethers.getContractAt('EnygmaDvpIntegration',await ef.getDvpIntegrationAddress(X),H.signer), tele=await ethers.getContractAt('DvpTeleport',await H.reg.getContract('DvpTeleport'),H.signer);
  const pre=await balances(X); let st=await H.provider.getBlockNumber();
  await send('A',label+' lock 100',()=>cA.depositToDvp(PRICE,{gasLimit:10000000})); await oneEvent(integ,integ.filters.DepositToDvpSuccesful(),st,label+' cash locked');
  await send('B',label+' mint bond',()=>s.mint(owner,id,[],{gasLimit:5000000})); st=await H.provider.getBlockNumber();
  await send('B',label+' lock bond',()=>s.depositIntoDvp(id,{gasLimit:5000000})); await oneEvent(tele,tele.filters.Commitments(),st,label+' bond locked');
  const shared=ethers.id('w4-'+tag+'-'+label); st=await H.provider.getBlockNumber();
  await send('B',label+' seller agrees',()=>s.swapWithDvpForEnygma(id,PRICE,X,A.chainId,shared,0,{gasLimit:5000000})); await oneEvent(tele,tele.filters.SwapInitiated(shared),st,label+' swap opened');
  st=await H.provider.getBlockNumber(); await send('A',label+' buyer agrees',()=>cA.swapWithDvpForERC721(id,N,PRICE,B.chainId,shared,0,{gasLimit:5000000})); const done=await oneEvent(tele,tele.filters.SwapCompleted(shared),st,label+' swap completed');
  const nA=await poll('bond at A',async()=>{const n=await nft('A',N);return n&&(await nftOwner(n,id))===owner?n:null;},120000); await send('A',label+' bond out',()=>nA.withdrawFromDvp(id,{gasLimit:5000000}));
  cB=await poll('cash token at B',()=>token('B',X)); await send('B',label+' cash out',()=>cB.callWithdrawFromDvp(PRICE,{gasLimit:10000000}));
  const post=await poll('cash at B',async()=>{const b=await balances(X);return b.B!==null&&BigInt(b.B)===BigInt(pre.B??0)+PRICE?b:null;},120000);
  assert.equal(BigInt(post.A),TRUE_AFTER); assert.equal(sum(post),sum(pre)); emit('trade-1-settled',{label,shared,hubTx:done.transactionHash,hubBlock:done.blockNumber,pre,post});
}
async function unfunded(X,label){ // Bank A tries to lock 9000 while holding 8337
  const t=await token('A',X), h0=await nodes.H.provider.getBlockNumber(), pre=await balances(X); let why;
  try{ await t.depositToDvp.staticCall(BIG); why='accepted'; }catch(e){ why=(e.revert?e.revert.name+'('+[...e.revert.args].map(String).join(', ')+')':(e.data||e.shortMessage||e.message)).slice(0,200); }
  await new Promise(r=>setTimeout(r,8000)); const c=await corpus('H',h0+1,await nodes.H.provider.getBlockNumber()), post=await balances(X); assert.deepEqual(post,pre);
  emit('trade-2-unfunded',{label,seenByAOnItsOwnNode:why,hubTransactionsAfter:c.length,hubMentions:search(c)});
}
async function one(kind){
  const start={H:await nodes.H.provider.getBlockNumber()+1,B:await nodes.B.provider.getBlockNumber()+1}; const sym=tag+(kind==='self-issued'?'S':'P'); let X;
  if(kind==='self-issued') X=await cash('A',sym,TRUE_BEFORE);
  else { X=await cash('C',sym,ISSUED); const t=await token('C',X); await send('C',sym+' private transfer to A',()=>t.crossTransfer([owner],[TRUE_BEFORE],[nodes.A.chainId],[[]],{gasLimit:10000000})); await poll('cash at A',async()=>BigInt((await balances(X)).A??0)===TRUE_BEFORE,150000); }
  emit('funded',{kind,resource:X,balances:await balances(X)}); const bd=await bond(sym+'N'); await trade(X,bd,101n,kind); await unfunded(X,kind);
  const end={H:await nodes.H.provider.getBlockNumber(),B:await nodes.B.provider.getBlockNumber()}; const hub=await corpus('H',start.H,end.H), own=await corpus('B',start.B,end.B);
  fs.writeFileSync(`/tmp/w4-${tag}-${kind}-hub.json`,JSON.stringify(hub)); fs.writeFileSync(`/tmp/w4-${tag}-${kind}-bankB.json`,JSON.stringify(own));
  emit('bank-b-search',{kind,range:{start,end},hubTransactions:hub.length,bankBTransactions:own.length,hub:search(hub),bankB:search(own)}); emit('hub-readable-values',{kind,values:await readable(X)});
}
async function main(){
  assert(!fs.existsSync(path)); for(const n of ['H','A','B','C'])await connect(n); owner=await nodes.A.signer.getAddress();
  await one('self-issued'); await one('received-privately'); emit('complete',{});
}
main().catch(e=>{emit('failure',{message:e.shortMessage||e.message,data:e.data??null,stack:(e.stack||'').split('\n').slice(0,4)});process.exitCode=1;});
