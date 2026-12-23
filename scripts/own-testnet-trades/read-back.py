"""Read-only check of my own Enygma Public testnet trades. Standard library only.
Usage: python3 read-back.py TRADES.json OUTPUT.json
For each transaction it reads the call data and every event record, and looks for the amounts that only the two accounts should know."""
import sys, json, time, urllib.request
T = 'https://testnet-rpc.rayls.com/'; res = json.load(open(sys.argv[1]))
def rpc(m, p):
    for k in range(6):
        try:
            r = urllib.request.Request(T, json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': m, 'params': p}).encode(), {'content-type': 'application/json', 'user-agent': 'Mozilla/5.0'})
            d = json.load(urllib.request.urlopen(r, timeout=30))
            if d.get('result') is not None: return d['result']
        except Exception as e: err = e
        time.sleep(1 + k)
    raise SystemExit(f'no answer for {m} {p}')
unit = lambda s: int(round(float(s) * 10**6)) * 10**12
def seen(text, v): return format(unit(v), '064x') in text or format(unit(v), 'x') in text
out = {'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'chainId': int(rpc('eth_chainId', []), 16), 'accounts': res['accounts'], 'rows': [], 'raw': {}}
for t in res['transactions']:
    tx, rc = rpc('eth_getTransactionByHash', [t['hash']]), rpc('eth_getTransactionReceipt', [t['hash']]); b = rpc('eth_getBlockByNumber', [tx['blockNumber'], False])
    text = tx['input'].lower() + ' ' + ' '.join((l['data'] + ' ' + ' '.join(l['topics'])).lower() for l in rc['logs'])
    out['raw'][t['hash']] = {'tx': tx, 'receipt': rc}
    who = {n: a['address'][2:].lower() in text or tx['from'].lower() == a['address'].lower() for n, a in res['accounts'].items()}
    out['rows'].append({'what': t['what'], 'bank': t['bank'], 'tx': t['hash'], 'block': int(rc['blockNumber'], 16), 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(int(b['timestamp'], 16))), 'status': rc['status'], 'events': len(rc['logs']), 'callDataBytes': len(tx['input']) // 2 - 1, 'sender': tx['from'], 'amountReadable': {k: seen(text, v) for k, v in t['amounts'].items()}, 'accountNamed': who, 'mustBeReadable': t.get('control', False)})
bad = [r for r in out['rows'] if r['status'] != '0x1' or (any if not r['mustBeReadable'] else (lambda x: not all(x)))(r['amountReadable'].values())]
out['asExpected'] = not bad; json.dump(out, open(sys.argv[2], 'w'), indent=1)
for r in out['rows']: print(r['utc'], r['block'], r['status'], r['what'], '|', r['amountReadable'], '| account named', r['accountNamed'], '|', r['events'], 'events', r['callDataBytes'], 'bytes')
print('as expected' if not bad else 'NOT AS EXPECTED: ' + ', '.join(r['what'] for r in bad))
