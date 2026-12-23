"""R5, full history. Counts private swap offers, acceptances and cancellations at the Enygma Public testnet vault from the block explorer.
The public endpoint returns an empty list, not an error, for event records older than about 250,000 blocks, so it cannot give a full count.
Controls: four of the author's own transactions of 6 December 2026 must appear, and the explorer must agree with the endpoint inside the window the endpoint still keeps.
Usage: python3 explorer_count.py OUTPUT_FOLDER ENDPOINT_EVENTS_JSON"""
import sys, json, time, urllib.request, pathlib, collections
OUT, OLD = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
sys.argv = [sys.argv[0], sys.argv[1]]
import public_checks as p
X = 'https://testnet-explorer.rayls.com/api'
def get(u):
    for k in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'user-agent': 'Mozilla/5.0', 'accept': 'application/json'}), timeout=60))
        except Exception as e: err = e; time.sleep(2 + 2 * k)
    return {'error': str(err)}
OWN = {'offer 0.37 USDr for 17 RLS': ('0x47280b4140a4d9af0310f9b667e8f80583cbfacf545bec671815b1a49bd15ae9', ['0.37', '17']),
       'accept 0.37 USDr for 17 RLS': ('0x343135a7bbdefa12b3f59f781b0789899d3d3c8031ee8c57be2682fdc1881e07', ['0.37', '17']),
       'offer 0.21 USDr for 11 RLS': ('0xfa7b5d067d5c8642869cb0328165832a1997a6d576c274ee2b9c293977df09ea', ['0.21', '11']),
       'cancel 0.21 USDr for 11 RLS': ('0x2d7978e117262edf3dfb51884c6e60f75a6afab9604b892b06e0f6fab99cf657', ['0.21', '11']),
       'control, public deposit by A': ('0xdc9d15f39dc10e052d17e9c021906333d24a253a02b2fceade78f417577b7d9a', []),
       'control, public deposit by B': ('0xd7b305ee68c597b8243ed7d64a0ea47d928083299271288f714f7afaae1c298f', [])}
head = int(p.rpc(p.T, 'eth_blockNumber', []), 16); rows, raw = {}, {}
for name, topic in p.EV.items():
    got, start = {}, 0
    while True:
        r = get(f'{X}?module=logs&action=getLogs&fromBlock={start}&toBlock={head}&address={p.VAULT}&topic0={topic}')
        res = r.get('result') or []
        new = [l for l in res if (l['transactionHash'], l['logIndex']) not in got]
        for l in new: got[(l['transactionHash'], l['logIndex'])] = l
        p.log(name, 'from', start, 'returned', len(res), 'new', len(new), str(r.get('message') or r.get('error'))[:80])
        if len(res) < 1000 or not new: break
        start = max(int(l['blockNumber'], 16) for l in res)
    rows[name] = list(got.values())
p.save('explorer-events.json', {'utc': p.now(), 'head': head, 'vault': p.VAULT, 'events': rows})
ids = {k: [l['topics'][1] for l in v] for k, v in rows.items()}; h = {l['transactionHash'] for v in rows.values() for l in v}
old = [l for l in json.loads(OLD.read_text())['logs'] if l['address'] == p.VAULT]; lo, hi = min(int(l['blockNumber'], 16) for l in old), json.loads(OLD.read_text())['head']
inside = {l['transactionHash'] for v in rows.values() for l in v if lo <= int(l['blockNumber'], 16) <= hi}
own = {}
for k, (t, vals) in OWN.items():
    tx, rc = p.rpc(p.T, 'eth_getTransactionByHash', [t]), get(f'https://testnet-explorer.rayls.com/api/v2/transactions/{t}/logs'); raw[t] = {'tx': tx, 'explorerLogs': rc}
    text = ((tx or {}).get('input') or '').lower() + ' '.join((l['data'] or '') + ' '.join(x or '' for x in l['topics']) for l in rc.get('items', [])).lower()
    f = {}
    for v in vals:
        wei = int(round(float(v) * 10**6)) * 10**12; f[v] = p.word(wei) in text or format(wei, 'x') in text
    own[k] = {'tx': t, 'inExplorerCount': t in h, 'calldataBytes': len((tx or {}).get('input', '')) // 2 - 1, 'eventRecords': len(rc.get('items', [])), 'amountReadable': f}
# control: the search does find an amount when the amount is public
for k in ('control, public deposit by A', 'control, public deposit by B'):
    t = OWN[k][0]; best = set()
    for l in raw[t]['explorerLogs'].get('items', []):
        d = l['data'][2:]; best |= {int(d[i:i + 64], 16) / 1e18 for i in range(0, len(d) - 63, 64) if 10**16 < int(d[i:i + 64], 16) < 10**23}
    own[k]['amountsReadInEvents'] = sorted(best)
p.save('own-transactions-raw.json', raw)
summary = {'utc': p.now(), 'head': head, 'vault': p.VAULT, 'offers': len(ids['offer']), 'accepted': len(ids['accept']), 'cancelled': len(ids['cancel']),
    'offersWithAcceptance': len(set(ids['offer']) & set(ids['accept'])), 'offersWithCancellation': len(set(ids['offer']) & set(ids['cancel'])),
    'offersStillOpenOrExpired': len(set(ids['offer']) - set(ids['accept']) - set(ids['cancel'])), 'both': len(set(ids['accept']) & set(ids['cancel'])),
    'firstBlock': min(int(l['blockNumber'], 16) for v in rows.values() for l in v), 'lastBlock': max(int(l['blockNumber'], 16) for v in rows.values() for l in v),
    'windowCheck': {'from': lo, 'to': hi, 'endpoint': len({l['transactionHash'] for l in old}), 'explorer': len(inside), 'same': inside == {l['transactionHash'] for l in old}}, 'own': own}
p.save('explorer-summary.json', summary); print(json.dumps(summary, indent=1))
