"""R8. Do live tokens put the sender's balance inside the error for a failed transfer? Read only, nothing is sent.
For each token: find a funded holder in recent transfer records, then simulate a transfer of balance + 1 to another holder at one named block, on two providers.
Another holder is used because regulated tokens refuse an unknown recipient before they look at the balance.
Usage: python3 live_errors.py OUTPUT_FOLDER"""
import sys, json, pathlib, concurrent.futures as cf
OUT = sys.argv[1]; sys.argv = [sys.argv[0], OUT]
import public_checks as p
TOK = {'BUIDL': '0x7712c34205737192402172409a8F7ccef8aA2AEc', 'OUSG': '0x1B19C19393e2d034D8Ff31ff34c81252FcBbee92', 'USDY': '0x96F6eF951840721AdBF46Ac996b59E0235CB985C', 'USTB': '0x43415eB6ff9DB7E26A15b704e7A3eDCe97d31C4e', 'USYC': '0x136471a34f6ef19fE571EFFC1CA711fdb8E49f2b',
 'JTRSY': '0x8c213ee79581Ff4984583C6a801e5263418C4b86', 'JAAA': '0x5a0F93D040De44e78F251b03c43be9CF317Dcf64', 'ACRED': '0x17418038ecF73BA4026c4f428547BF099706F27B', 'BENJI': '0x3DDc84940Ab509C11B20B76B466933f40b750dc9', 'WTGXX': '0x1fecf3d9d4fee7f2c02917a66028a48c6706c179',
 'USDC': '0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48', 'USDT': '0xdAC17F958D2ee523a2206206994597C13D831ec7', 'PYUSD': '0x6c3ea9036406852006290770BEdFcAbA0e23A0e8', 'RLUSD': '0x8292Bb45bf1Ee4d140127049757C2E0fF06317eD', 'USDG': '0xe343167631d89B6Ffc58B88d6b7fB0228795491D', 'EURC': '0x1aBaEA1f7C830bD89Acc67eC4af516284b1bC33c',
 'EURCV': '0x5F7827FDeb7c20b443265Fc2F40845B715385Ff2', 'USDtb': '0xC139190F447e929f090Edeb554D95AbB8b18aC1C', 'USDe': '0x4c9EDD5852cd905f086C759E8383e09bff1E68B3', 'USDS': '0xdC035D45d973E3EC169d2276DDab16f1e407384F', 'FDUSD': '0xc5f0f7b66764F6ec8C8Dff7BA683102295E16409', 'PAXG': '0x45804880De22913dAFE09f4980848ECE6EcbAf78'}
def data_of(r):
    if isinstance(r, str): return 'returned', r
    e = r.get('error') or {}; d = e.get('data') if isinstance(e, dict) else None
    if isinstance(d, dict): d = d.get('data')
    return 'reverted', d or (e.get('message') if isinstance(e, dict) else str(e))
def read(kind, d, holder, bal):
    if kind == 'returned': return 'no error raised', None
    if isinstance(d, str) and d.startswith('0xe450d38c') and len(d) >= 202: b = int(d[74:138], 16); return 'ERC20InsufficientBalance with the balance inside', b
    if isinstance(d, str) and d.startswith('0x08c379a0'):
        n = int(d[74:138], 16); return 'text: ' + bytes.fromhex(d[138:138 + 2 * n]).decode('utf8', 'replace'), None
    has = isinstance(d, str) and format(bal, '064x') in d
    return ('other error with the balance inside' if has else 'other error, no balance') + ' ' + str(d)[:60], bal if has else None
def quick(chain, urls, a, topic, h, kind):   # newest transfers first, stops at 12 addresses, looks back up to 200,000 blocks
    out, e, step = [], h, 400
    while len(out) < 12 and e > h - 200000:
        r = None
        for u in urls + ['https://rpc.mevblocker.io']:
            r = p.rpc(u, 'eth_getLogs', [{'address': a, 'topics': [topic], 'fromBlock': hex(max(0, e - step + 1)), 'toBlock': hex(e)}], 1)
            if isinstance(r, list): break
        if not isinstance(r, list):
            if step > 1: step = max(1, step // 4); continue   # busy tokens need very small ranges
            r = []
        for l in reversed(r):
            for x in l['topics'][1:3]:
                x = '0x' + x[-40:]
                if int(x, 16) and x not in out: out.append(x)
        e -= step
        if not r: step = min(step * 2, 9000)
    return out[:40], 'recent transfers', None
h = int(p.rpc(p.ETH[0], 'eth_blockNumber', []), 16) - 20; blk = hex(h); b = p.rpc(p.ETH[0], 'eth_getBlockByNumber', [blk, False])
def one(item):
    name, a = item
    sym = p.s(p.call(p.ETH, a, '0x95d89b41', blk)[0]); holders, src, _ = quick('ethereum', p.ETH, a, p.XFER, h, 'transfers'); row = {'expected': name, 'symbol': sym, 'token': a, 'holdersFound': len(holders)}
    for x in holders:
        r = p.call(p.ETH[:1], a, '0x70a08231' + p.pad(x), blk)[0]
        if isinstance(r, str) and len(r) == 66 and int(r, 16):
            bal = int(r, 16); to = next((y for y in holders if y != x), p.ANY); q = {'from': x, 'to': a, 'data': '0xa9059cbb' + p.pad(to) + p.word(bal + 1)}; ans = [p.rpc(u, 'eth_call', [q, blk], 3) for u in p.ETH]
            v = [read(*data_of(z), x, bal) for z in ans]; row.update(holder=x, recipient=to, balance=str(bal), raw=ans, result=v[0][0], balanceInError=v[0][1] is not None, exact=v[0][1] == bal, providersAgree=data_of(ans[0])[1] == data_of(ans[1])[1], results=[z[0] for z in v]); break
    p.log(name, sym, row.get('result', 'no funded holder found'), row.get('balanceInError'), row.get('exact'), row.get('results', [''])[-1][:60]); return row
with cf.ThreadPoolExecutor(5) as ex: out = list(ex.map(one, TOK.items()))
p.save('live-errors.json', {'utc': p.now(), 'block': h, 'blockHash': b['hash'], 'blockTime': int(b['timestamp'], 16), 'rows': out}); p.log('done')
