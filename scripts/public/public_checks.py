"""R5 and R6. Read-only checks on the Rayls public testnet, Ethereum and Base. Standard library only.
Usage: python3 public_checks.py OUTPUT_FOLDER"""
import sys, json, time, urllib.request, collections, concurrent.futures as cf, pathlib
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
now = lambda: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
def rpc(url, m, p, tries=5):
    err = None
    for k in range(tries):
        try:
            r = urllib.request.Request(url, json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': m, 'params': p}).encode(), {'content-type': 'application/json', 'user-agent': 'Mozilla/5.0'})
            d = json.load(urllib.request.urlopen(r, timeout=30))
            if 'result' in d: return d['result']
            err = d.get('error')
            if m == 'eth_call': return {'error': err}
        except Exception as e: err = str(e)
        time.sleep(1 + k)
    return {'error': err}
save = lambda n, o: (OUT / n).write_text(json.dumps(o, indent=1))
log = lambda *a: print(now(), *a, flush=True)
word = lambda v: format(v, '064x')

# ---------- R5 Rayls public testnet
T = 'https://testnet-rpc.rayls.com/'; VAULT = '0x6980b68ba0e43636deca7335360a8c2915acdd40'
EV = {'offer': '0xcec03135fcc2923901952dc69ffcc8817b634192b421d73b54b07dd987a19f17', 'accept': '0xcc3183593ff0e17b930d6f19f832ddcf865bf7ef55eb16754850c55ac447b2ad', 'cancel': '0x8ead5713a73bdd75350d3a725de9c215bb2ebde2d01d107e2e7c34a58d6a1902'}
def testnet():
    head = int(rpc(T, 'eth_blockNumber', []), 16); hb = rpc(T, 'eth_getBlockByNumber', [hex(head), False])
    log('testnet head', head, hb['hash'])
    def logs(a, b, addr):
        f = {'topics': [list(EV.values())], 'fromBlock': hex(a), 'toBlock': hex(b)}
        if addr: f['address'] = addr
        r = rpc(T, 'eth_getLogs', [f], 3)
        if isinstance(r, list): return r, []
        if b - a < 500: return [], [[a, b, str(r)[:80]]]
        m = (a + b) // 2; x, y = logs(a, m, addr), logs(m + 1, b, addr); return x[0] + y[0], x[1] + y[1]
    step = 10000; rng = [(a, min(a + step - 1, head)) for a in range(0, head + 1, step)]; L, bad, done = [], [], 0
    with cf.ThreadPoolExecutor(8) as ex:
        for r, b in ex.map(lambda r: logs(r[0], r[1], None), rng):   # any contract, so an older or second deployment is not missed
            L += r; bad += b; done += 1
            if done % 400 == 0: log('scanned', done, 'of', len(rng), 'events', len(L), 'failed', len(bad))
    save('testnet-events.json', {'utc': now(), 'head': head, 'failed': bad, 'logs': L})
    inv = {v: k for k, v in EV.items()}; by = collections.defaultdict(lambda: collections.defaultdict(list))
    for l in L: by[l['address']][inv[l['topics'][0]]].append(l['topics'][1])
    summary = {a: {k: len(v) for k, v in d.items()} for a, d in by.items()}
    txs = sorted({l['transactionHash'] for l in L}); raw = {}
    with cf.ThreadPoolExecutor(6) as ex:
        for h, tx, rc in ex.map(lambda h: (h, rpc(T, 'eth_getTransactionByHash', [h]), rpc(T, 'eth_getTransactionReceipt', [h])), txs): raw[h] = {'tx': tx, 'receipt': rc}
    save('testnet-swaps-raw.json', raw)
    # Own swap and deposits of 6 December, amounts known to the author
    e18 = lambda s: int(round(float(s) * 10**6)) * 10**12
    own = {'offer 0.37 for 17': ('0x47280b4140a4d9af0310f9b667e8f80583cbfacf545bec671815b1a49bd15ae9', {'0.37': e18('0.37'), '17': e18('17')}),
           'accept 0.37 for 17': ('0x343135a7bbdefa12b3f59f781b0789899d3d3c8031ee8c57be2682fdc1881e07', {'0.37': e18('0.37'), '17': e18('17')}),
           'offer 0.21 for 11': ('0xfa7b5d067d5c8642869cb0328165832a1997a6d576c274ee2b9c293977df09ea', {'0.21': e18('0.21'), '11': e18('11')}),
           'cancel 0.21 for 11': ('0x2d7978e117262edf3dfb51884c6e60f75a6afab9604b892b06e0f6fab99cf657', {'0.21': e18('0.21'), '11': e18('11')}),
           'control: public deposit A': ('0xdc9d15f39dc10e052d17e9c021906333d24a253a02b2fceade78f417577b7d9a', {'2': e18('2')}),
           'control: public deposit B': ('0xd7b305ee68c597b8243ed7d64a0ea47d928083299271288f714f7afaae1c298f', {})}
    seen = {}
    for name, (h, vals) in own.items():
        tx, rc = rpc(T, 'eth_getTransactionByHash', [h]), rpc(T, 'eth_getTransactionReceipt', [h]); raw[h] = {'tx': tx, 'receipt': rc}
        if not tx or not rc: seen[name] = {'tx': h, 'missing': True}; continue
        text = tx['input'].lower() + ' ' + ' '.join((l['data'] + ' ' + ' '.join(l['topics'])).lower() for l in rc['logs'])
        seen[name] = {'tx': h, 'block': int(rc['blockNumber'], 16), 'status': rc['status'], 'found': {k: (word(v) in text or format(v, 'x') in text) for k, v in vals.items()}, 'bytes': len(tx['input']) // 2}
    save('testnet-swaps-raw.json', raw)
    save('testnet-summary.json', {'utc': now(), 'chainId': int(rpc(T, 'eth_chainId', []), 16), 'head': head, 'headHash': hb['hash'], 'headTime': int(hb['timestamp'], 16), 'from': 0, 'ranges': len(rng), 'failed': bad, 'byContract': summary,
        'firstBlock': min(int(l['blockNumber'], 16) for l in L), 'lastBlock': max(int(l['blockNumber'], 16) for l in L), 'transactions': len(txs), 'senders': len({raw[h]['tx']['from'] for h in txs}),
        'unmatched': {a: len(set(d['offer']) - set(d['accept']) - set(d['cancel'])) for a, d in by.items()}, 'ownSwap': seen})
    log('testnet', summary, 'failed', len(bad), json.dumps(seen))

# ---------- R6 live tokens, read only
ETH = ['https://ethereum-rpc.publicnode.com', 'https://eth.drpc.org']; BASE = ['https://base-rpc.publicnode.com', 'https://mainnet.base.org']
ANY = '0x000000000000000000000000000000000000dEaD'; XFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
REG = '0xeb5015fF021DB115aCe010f23F55C2591059bBA0'; USDT = '0xdAC17F958D2ee523a2206206994597C13D831ec7'; USDC = '0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48'
OPEN = json.loads(sys.argv[2]) if len(sys.argv) > 2 else []
pad = lambda a: a.lower().replace('0x', '').rjust(64, '0')
def s(x):
    if not isinstance(x, str) or len(x) < 130: return None
    try: n = int(x[66:130], 16); return bytes.fromhex(x[130:130 + 2 * n]).decode()
    except Exception: return None
def call(urls, to, data, blk): return [rpc(u, 'eth_call', [{'from': ANY, 'to': to, 'data': data}, blk], 3) for u in urls]
def get(url):
    for k in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'user-agent': 'Mozilla/5.0', 'accept': 'application/json'}), timeout=30))
        except Exception as e: err = e; time.sleep(2)
    return {'error': str(err)}
def logs_split(urls, f, a, b, depth=0):
    for u in urls:
        r = rpc(u, 'eth_getLogs', [{**f, 'fromBlock': hex(a), 'toBlock': hex(b)}], 1)
        if isinstance(r, list): return r
    if b - a < 60 or depth > 7: return []
    m = (a + b) // 2; return logs_split(urls, f, a, m, depth + 1) + logs_split(urls, f, m + 1, b, depth + 1)
EXPL = {'ethereum': 'https://eth.blockscout.com/api/v2', 'base': 'https://base.blockscout.com/api/v2'}
def find_holders(chain, urls, a, topic, h, kind):
    if kind == 'open':
        r = get(f'{EXPL[chain]}/tokens/{a}/holders'); info = get(f'{EXPL[chain]}/tokens/{a}')
        got = [i['address']['hash'] for i in r.get('items', []) if int(i.get('value', '0'))]
        if got: return got[:40], 'explorer holder list', info.get('holders_count') or info.get('holders')
    out = []; e = h
    while len(out) < 40 and e > h - 20000:
        for l in reversed(logs_split(urls + ['https://rpc.mevblocker.io'] if chain == 'ethereum' else urls, {'address': a, 'topics': [topic]}, e - 999, e)):
            for x in l['topics'][1:3]:
                x = '0x' + x[-40:]
                if int(x, 16) and x not in out: out.append(x)
        e -= 1000
    return out[:40], 'recent transfer records', None
def tokens():
    out = []
    for chain, urls, items in (('ethereum', ETH, [t for t in OPEN if t[0] == 'ethereum']), ('base', BASE, [t for t in OPEN if t[0] == 'base'])):
        h = int(rpc(urls[0], 'eth_blockNumber', []), 16) - 20; blk = hex(h); b = rpc(urls[0], 'eth_getBlockByNumber', [blk, False]); log(chain, h, b['hash'])
        conf = []
        if chain == 'ethereum':
            for u in (USDT, USDC):
                r = call(urls, REG, '0x' + 'SEL' + pad(u), blk) if False else call(urls, REG, SELS['getConfidentialTokenAddress'] + pad(u), blk)
                if isinstance(r[0], str) and len(r[0]) >= 130: conf.append(('ethereum', '0x' + r[0][-40:], int(r[0][2:66], 16)))
        for kind, lst in (('open', items), ('encrypted', conf)):
            for t in lst:
                a = t[1]; name = s(call(urls, a, '0x06fdde03', blk)[0]); sym = s(call(urls, a, '0x95d89b41', blk)[0]); topic = XFER if kind == 'open' else SELS['ConfidentialTransfer']
                holders, src, total = find_holders(chain, urls, a, topic, h, kind)
                rows = []
                for x in holders:
                    sel = '0x70a08231' if kind == 'open' else SELS['confidentialBalanceOf']; r = call(urls, a, sel + pad(x), blk); row = {'address': x, 'answers': r, 'agree': r[0] == r[1]}
                    if kind == 'encrypted': row['balanceOf'] = call(urls[:1], a, '0x70a08231' + pad(x), blk)[0]
                    rows.append(row)
                ok = [r for r in rows if isinstance(r['answers'][0], str) and len(r['answers'][0]) == 66 and int(r['answers'][0], 16)]
                out.append({'chain': chain, 'block': h, 'blockHash': b['hash'], 'blockTime': int(b['timestamp'], 16), 'kind': kind, 'token': a, 'name': name, 'symbol': sym, 'holderSource': src, 'holdersCountExplorer': total, 'asked': len(rows), 'nonZeroAnswers': len(ok), 'providersAgree': sum(r['agree'] for r in rows), 'rows': rows, 'registryValid': t[2] if kind == 'encrypted' else None})
                log(chain, kind, sym, a, 'asked', len(rows), 'non-zero', len(ok), 'agree', out[-1]['providersAgree'])
    save('live-tokens.json', {'utc': now(), 'asker': ANY, 'registry': REG, 'tokens': out})
SELS = json.loads((pathlib.Path(__file__).parent / 'selectors.json').read_text())
if __name__ == '__main__':
    for f in {'tokens': (tokens,), 'testnet': (testnet,)}.get(sys.argv[3] if len(sys.argv) > 3 else '', (tokens, testnet)):
        try: f()
        except Exception as e: log(f.__name__, 'FAILED', repr(e))
    log('done')
