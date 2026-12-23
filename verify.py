#!/usr/bin/env python3
"""Checks every number in the README against the saved raw records. Standard library only, no network.
Run: python3 verify.py            Update the file list after an intended change: python3 verify.py --write-hashes"""
import gzip, hashlib, json, pathlib, sys
R = pathlib.Path(__file__).resolve().parent; E = R / 'evidence'; bad = []; n = 0
def load(p):
    p = E / p; t = gzip.decompress(p.read_bytes()).decode() if p.suffix == '.gz' else p.read_text()
    return [json.loads(l) for l in t.splitlines() if l.strip()] if '.jsonl' in p.name else json.loads(t)
def check(name, got, want):
    global n; n += 1; ok = got == want; print(('ok    ' if ok else 'WRONG ') + name + ': ' + str(got)[:150] + ('' if ok else f'   expected {want}'))
    if not ok: bad.append(name)
files = sorted(str(p.relative_to(R)).replace('\\', '/') for p in R.rglob('*') if p.is_file() and not any(x in p.parts for x in ('.git', 'node_modules', 'artifacts', 'cache', 'fhevmTemp', '__pycache__', 'docs')) and p.name not in ('SHA256SUMS', 'local-result.json', 'failures-result.json'))
sums = {f: hashlib.sha256((R / f).read_bytes()).hexdigest() for f in files}
if '--write-hashes' in sys.argv: (R / 'SHA256SUMS').write_text(''.join(f'{h}  {f}\n' for f, h in sums.items())); print('wrote', len(sums), 'hashes'); sys.exit()
print('1. Files'); saved = dict(reversed(l.split('  ', 1)) for l in (R / 'SHA256SUMS').read_text().splitlines()); check('files that match SHA256SUMS', sum(sums.get(f) == h for f, h in saved.items()), len(saved)); check('files not listed', [f for f in sums if f not in saved], [])

print('\n2. Live tokens on Ethereum'); T = {t['symbol']: t for t in load('ethereum/live-tokens.json')['tokens'] if t['asked']}
for sym, asked, readable in (('BUIDL', 34, 31), ('OUSG', 8, 3)):
    r = T[sym]['rows']; check(sym + ' asked, above zero', (len(r), sum(int(x['answers'][0], 16) > 0 for x in r)), (asked, readable))
for sym, asked in (('cUSDT', 30), ('cUSDC', 40)):
    r = T[sym]['rows']; check(sym + ' asked, ordinary balance call answered', (len(r), sum(isinstance(x['balanceOf'], str) for x in r)), (asked, 0))
    check(sym + ' answers that are encrypted references', sum(x['answers'][0].endswith('0500') and int(x['answers'][0][2:44], 16) > 2**128 for x in r), asked)
check('answers equal on both providers', sum(x['answers'][0] == x['answers'][1] for t in T.values() for x in t['rows']), 112); check('block', {t['block'] for t in T.values()}, {26693034})

print('\n3. One trade in six versions, local chain'); runs = [load(f'local/run-{i}.json')['rows'] for i in (1, 2)]; strip = lambda rows: [(r['design'], r['step'], r['who'], r['outcome']) for r in rows]
check('observations in each run', [len(r) for r in runs], [44, 44]); check('same outcome in both runs', strip(runs[0]) == strip(runs[1]), True); check('separate chains', len({load(f'local/run-{i}.json')['genesis'] for i in (1, 2)}), 2)
o = {(d, s): x for d, s, _, x in strip(runs[0])}; S, Q = 'simulate trade 2 for 9000', 'ask for A balance'
check('open token, balance lookup', o['1 open token', Q], '8437'); check('open token, failed trade shows 8337', ', 8337, 9000)' in o['1 open token', S], True)
check('blocked lookup', o['2 blocked lookups', Q], 'BalanceReadDenied()'); check('blocked lookup, failed trade still shows 8337', ', 8337, 9000)' in o['2 blocked lookups', S], True)
check('plain error', o['2 blocked lookups, fix A: quiet message', S], 'TransferNotPossible()'); check('locked first', o['2 blocked lookups, fix B: lock first', S], 'CashNotLocked()')
check('encrypted, no funding check: bond moved, payment unchanged', o['3 encrypted balances', 'trade 2 for 9000'], 'status 1, bond 2 with A, B cash 100 to 100'); check('encrypted, locked first: bond stays', 'bond 2 with B' in o['3 encrypted balances, fix B: lock first', 'trade 2 for 9000'], True)

print('\n4. Rayls three-bank demo network, search of every saved record'); W = 10**18; hx = lambda v: format(v * W, 'x').rjust(64, '0')
def hits(corpus, v): return sum(hx(v) in t['input'] or any(hx(v) in l['data'] or any(hx(v) in x for x in l['topics']) for l in t['logs']) for t in corpus)
for run, hubs in ((1, (40, 44)), (2, (38, 43))):
    for k, hub_n in zip(('self-issued', 'received-privately'), hubs):
        hub, own = load(f'rayls-network/run-{run}-{k}-hub.json.gz'), load(f'rayls-network/run-{run}-{k}-bank-b.json.gz'); who = 'cash issued by Bank A' if k == 'self-issued' else 'cash from a third bank'
        check(f'run {run}, {who}: Hub transactions', len(hub), hub_n)
        check(f'run {run}, {who}: Hub records with 8437, 8337, 100, 9000', [hits(hub, v) for v in (8437, 8337, 100, 9000)], [2 if k == 'self-issued' else 0, 0, 0, 0])
        check(f'run {run}, {who}: Bank B node with 8437, 8337, 100, 9000', [hits(own, v) for v in (8437, 8337, 100, 9000)], [0, 0, 3, 0])
        if k != 'self-issued': check(f'run {run}, control: issued 1,000,000 is found on the Hub', hits(hub, 1000000), 2)
    ob = load(f'rayls-network/run-{run}-observations.jsonl.gz'); st = [x for x in ob if x['kind'] == 'trade-1-settled']; check(f'run {run}, balances after the trade (A, B)', [(int(x['post']['A']) // W, int(x['post']['B']) // W) for x in st], [(8337, 100)] * 2)
    un = [x for x in ob if x['kind'] == 'trade-2-unfunded']; check(f'run {run}, unfunded trade refused on Bank A node', sum('ERC20InsufficientBalance' in x['seenByAOnItsOwnNode'] for x in un), 2)

print('\n5. Private swaps on the Enygma Public testnet'); ev = load('public-testnet/explorer-events.json.gz')['events']; ids = {k: {l['topics'][1] for l in v} for k, v in ev.items()}
check('offers, accepted, cancelled', [len(ids[k]) for k in ('offer', 'accept', 'cancel')], [86, 43, 9]); check('neither', len(ids['offer'] - ids['accept'] - ids['cancel']), 34); check('accepted and cancelled are all known offers', ids['accept'] | ids['cancel'] <= ids['offer'], True)
own = load('public-testnet/own-transactions-raw.json.gz'); tx = {l['transactionHash'] for v in ev.values() for l in v}
vault = load('public-testnet/swap-count.json')['vault']; ep = {l['transactionHash'] for l in load('public-testnet/endpoint-events.json.gz')['logs'] if l['address'] == vault}; check('recent events that the network endpoint also reports', (len(ep), ep <= tx), (78, True))
def seen(h, amount):
    v = int(round(amount * 10**6)) * 10**12; d = own[h]; text = d['tx']['input'].lower() + ' '.join((l['data'] or '') + ' '.join(x or '' for x in l['topics']) for l in d['explorerLogs']['items']).lower(); return format(v, 'x').rjust(64, '0') in text or format(v, 'x') in text
for h, a in (('0x47280b4140a4d9af0310f9b667e8f80583cbfacf545bec671815b1a49bd15ae9', (0.37, 17)), ('0x343135a7bbdefa12b3f59f781b0789899d3d3c8031ee8c57be2682fdc1881e07', (0.37, 17)), ('0xfa7b5d067d5c8642869cb0328165832a1997a6d576c274ee2b9c293977df09ea', (0.21, 11)), ('0x2d7978e117262edf3dfb51884c6e60f75a6afab9604b892b06e0f6fab99cf657', (0.21, 11))):
    check(f'own swap record {h[:10]} counted, amounts readable', (h in tx, [seen(h, x) for x in a]), (True, [False, False]))
check('control: own public deposit of 2 USDr is readable', seen('0xdc9d15f39dc10e052d17e9c021906333d24a253a02b2fceade78f417577b7d9a', 2), True)

c = sorted((E / 'enygma-code').glob('run-*.json'))
if c: print('\n6. Rayls public Enygma code')
for p in c:
    d = json.loads(p.read_text()); f = {k: len(v) for k, v in d['bankBSearch'].items()}; name = 'public deposit' if d['funding'] == 'deposit' else 'private mint'; t = ' '.join(x['input'] + ' '.join(x['logs'] or []) for x in d['corpus'])
    check(f'{p.stem}, swap settled, notes Bank B could open', (d['settledStatus'], len(d['notesOpenedByBankB'])), (1, 0)); check(f'{p.stem}, records with 8437, 9000', [t.count(format(v * 10**6, '064x')) for v in (8437, 9000)], [0, 0])
    check(f'{p.stem}, public deposit of exactly 100 shows the trade size', format(100 * 10**6, '064x') in t, True)
    check(f'{p.stem}, 8337 in a readable record ({name})', format(8337 * 10**6, '064x') in t, d['funding'] == 'deposit')
    if d['funding'] == 'deposit': check(f'{p.stem}, proof of 9000 from a note of 8337', (d['unfundedTrade'].startswith('no proof'), d['blocksAddedByRefusal']), (True, 0))
print('\n7. Canton, three separate nodes'); C = [load(f'canton/run-{i}.json') for i in (1, 2, 3)]; ORDER = ('8437', '8337', '100', '9000')
def words(x, v):   # counts whole numbers in everything Bank B's node returned, again and from the raw records
    import re; return len(re.findall(r'(?<![0-9a-zA-Z])' + v + r'(?![0-9a-zA-Z])', json.dumps(x['bankBRaw'])))
def change(x):   # cash contracts of Bank A that reached Bank B's node
    return [e['CreatedEvent']['createArgument']['amount'] for u in x['bankBRaw'] for e in u['update'].get('Transaction', {'value': {'events': []}})['value']['events'] if 'CreatedEvent' in e and e['CreatedEvent']['templateId'].endswith(':Cash') and e['CreatedEvent']['createArgument']['owner'].startswith('BankA')]
check('separate networks', len({c['parties']['bankB'] for c in C}), 3)
for i, c in enumerate(C, 1):
    a, b, x, y = c['results']
    check(f'run {i}, paid from the whole holding: Bank B node with 8437, 8337', [words(a, v) for v in ORDER[:2]], [0, 1]); check(f'run {i}, what it was: cash of Bank A', change(a), ['8337'])
    check(f'run {i}, exact amount set aside first: Bank B node with 8437, 8337', [words(x, v) for v in ORDER[:2]], [0, 0]); check(f'run {i}, both trades of 100 settled, Bank A holds', [a['bankAHolds'], x['bankAHolds']], [[8337], [8337]])
    check(f'run {i}, unfunded trade: refused on Bank A node, updates sent to Bank B', ([s['result'] for s in c['steps'] if 'try to pay 9000' in s['step']], [z['bankBUpdatesAfterTheAttempt'] for z in (b, y)]), (['refused'] * 2, [0, 0]))
    check(f'run {i}, control: the issuer node shows 8437', all(z['issuerReads']['8437'] > 0 for z in (a, x)), True)

print('\n8. Five ways a trade can fail, local chain'); F = [load(f'failures/run-{i}.json') for i in (1, 2)]; fr = F[0]['rows']
check('same result in both runs, on separate chains', (F[0]['rows'] == F[1]['rows'], F[0]['genesis'] != F[1]['genesis']), (True, True)); check('failures that show the exact balance', [(x['design'], x['failure']) for x in fr if x['exactBalanceSeen']], [('Cash pulled at settlement', 'not funded')])
names = ('not funded', 'wrong price', 'expired', 'cancelled', 'settled twice'); check('failures tested per contract', [sum(x['design'] == d and x['failure'] in names for x in fr) for d in ('Cash pulled at settlement', 'Cash locked first')], [5, 5]); check('valid trades around them that settled', sum(x['bankBReceives'] == 'settled, paid 100' for x in fr), sum(x['failure'].startswith('control') for x in fr))

print('\n9. What the network operator can read, Rayls three-bank network'); tk = {t['resource_id']: t['symbol'] for t in load('rayls-network/operator/tokens.json')}; tr = load('rayls-network/operator/transactions.json'); bl = load('rayls-network/operator/balances.json'); cash = ('W4R6S', 'W4R6P', 'W4R7S', 'W4R7P')
pay = {tk[t['resource_id']]: t for t in tr if t['shared_id'] and t['from_chain_id'] == 12345 and t['to_chain_id'] == 12346 and t['amount'] == 100 * W}; check('trades of 100 from Bank A to Bank B', sorted(pay), sorted(cash))
check('bond in the same trade, from Bank B to Bank A', sum(any(t['shared_id'] == p['shared_id'] and t['from_chain_id'] == 12346 and t['erc_id'] == 101 for t in tr) for p in pay.values()), 4)
check('balance of Bank A after each trade', [next(b['amount'] // W for b in bl if tk.get(b['resource_id']) == c and b['chain_id'] == '12345') for c in cash], [8337] * 4); check('records with 9000', sum(t['amount'] == 9000 * W for t in tr), 0)

print('\n10. Paladin, three separate nodes'); PL = [load(f'paladin/run-{i}.json') for i in (1, 2)]; check('separate trades', len({p['tag'] for p in PL}), 2)
def holds(o, v):   # the same search as the test, written again: whole decimal, whole short hex, or a 32-byte word inside longer hex
    import re; k = 0; h = format(v, 'x')
    for s in re.findall(r'"([^"]*)"|(?<![\w"])(\d+)(?![\w"])', json.dumps(o)):
        s = s[0] or s[1]
        if re.fullmatch(r'0x[0-9a-fA-F]*', s): x = s[2:].lower(); k += h.rjust(64, '0') in x if len(x) > 64 else x.lstrip('0') == h
        else: k += bool(re.search(rf'(?<![0-9a-zA-Z]){v}(?![0-9a-zA-Z])', s))
    return k
for i, p in enumerate(PL, 1):
    a, x, b, y = p['results']
    for r, label in ((a, 'paid from the whole holding'), (b, 'exact amount locked first')):
        check(f'run {i}, {label}: Bank A, Bank B, bond of Bank A', (r['bankAHolds'], r['bankBHolds'], r['bondsOfBankA']), ('8337', '100', '1')); check(f'run {i}, {label}: Bank B node with 8437, 8337', [holds(r['bankBRaw'], v) for v in (8437, 8337)], [0, 0])
        check(f'run {i}, {label}: Bank B node shows the 100', holds(r['bankBRaw'], 100) > 0, True); check(f'run {i}, {label}, control: the notary node shows 8437 and 8337', [holds(r['notaryStates'], v) > 0 for v in (8437, 8337)], [True, True])
    check(f'run {i}, public chain: transactions, and those with 8437, 8337, 9000', (len(p['publicTransactions']), [holds(p['publicTransactions'], v) for v in (8437, 8337, 9000)]), (19, [0, 0, 0]))
    check(f'run {i}, unfunded lock of 9000: refused on Bank A node, new records at Bank B', ([s['result'] for s in p['steps'] if 'lock 9000' in s['step']], [z['newRecordsAtBankB'] for z in (x, y)]), (['refused'] * 2, [0, 0]))

print('\n11. Errors from live tokens'); L = load('ethereum/live-errors.json'); ok = [x for x in L['rows'] if 'result' in x]; std = lambda z: (lambda d: d if isinstance(d, str) else (d or {}).get('data'))(((z or {}).get('error') or {}).get('data')) if isinstance(z, dict) else None
inside = [x['expected'] for x in ok if any(isinstance(std(z), str) and format(int(x['balance']), '064x') in std(z) for z in x['raw'])]; check('symbol read from each token matches', all(x['expected'] == x['symbol'] for x in ok), True); check('same answer from both providers', sum(x['providersAgree'] for x in ok), 22); check('tokens tested', len(ok), 22); check('error holds the exact balance', inside, ['RLUSD'])

print('\n12. My own trades on the Enygma Public testnet'); OW = [load(f'own-testnet-trades/run-{i}.json') for i in (1, 2)]; e18 = lambda v: int(round(float(v) * 10**6)) * 10**12
def shown(o, h, v): x = o['raw'][h]; t = x['tx']['input'].lower() + ' ' + ' '.join((l['data'] + ' ' + ' '.join(l['topics'])).lower() for l in x['receipt']['logs']); return format(e18(v), '064x') in t or format(e18(v), 'x') in t
def rows(o, w): return [r for r in o['rows'] if w(r['what'])]
for i, o in enumerate(OW, 1):
    check(f'run {i}: transactions that succeeded', all(o['raw'][r['tx']]['receipt']['status'] == '0x1' for r in o['rows']), True)
    for r in rows(o, lambda w: not w.startswith('deposit')): check(f'run {i}, {r["what"]}: amounts readable', [k for k in r['amountReadable'] if shown(o, r['tx'], k.split()[0].replace(',', ''))], [])
    check(f'run {i}, control: my public deposit of 4 USDr is readable', [shown(o, r['tx'], 4) for r in rows(o, lambda w: w == 'deposit of 4 USDr')], [True])
SC = load('own-testnet-trades/run-2-screens.json'); check('run 2, Bank B page after the trade: shows the 1.37 it was paid, shows the 2.63 Bank A has left', (SC['screens']['bankBShows']['payment'], SC['screens']['bankBShows']['bankALeft']), (True, False))
check('run 2, Bank A offers 9 USDr it does not have: button active', SC['refusals']['bankA']['offerButtonActive'], False); check('run 2, Bank B is offered a trade it cannot pay: button active', SC['refusals']['bankB']['acceptButtonActive'], False)

print('\n13. Each bank on its own chain, the open protocol under Prividium Connect'); TC = [load(f'two-chains/run-{i}.json') for i in (1, 2)]; e18w = lambda n: format(n * 10**18, '064x')
def found(items, n): return sum(e18w(n) in (t['input'] + json.dumps(t['logs'])).lower() for t in items)
def told(x): raw = x['raw']['error']['data'].lower(); i = raw.find('e450d38c') + 8; return [int(raw[i + 64 * k:i + 64 * k + 64], 16) // 10**18 for k in (1, 2)] if i > 7 else []
check('two runs on new chains', len({x['records']['bankBChain'][0]['hash'] for x in TC} | {x['trade1']['deliveredOnBankBChain'] for x in TC}), 4)
for i, x in enumerate(TC, 1):
    B, L = x['records']['bankBChain'], x['records']['ethereum']; paid = next(t for t in B if t['hash'] == x['trade1']['deliveredOnBankBChain'])
    check(f'run {i}, the trade settled: Bank A cash, Bank B cash, Bank A bond', [x['trade1']['after'][k] for k in ('bankACash', 'bankBCash', 'bankABond')], ['8337', '100', '1'])
    check(f'run {i}, Bank B chain with 8437, 8337, 9000', [found(B, n) for n in (8437, 8337, 9000)], [0, 0, 0]); check(f'run {i}, control: the payment of 100 is in the delivery on Bank B chain', found([paid], 100), 1)
    check(f'run {i}, Ethereum transactions with 8437, 8337, 100', [found(L, n) for n in (8437, 8337, 100)], [0, 0, 0])
    check(f'run {i}, preview of 9000 from the main account: balance and amount told to Bank B', told(x['trade2']), [8337, 9000]); check(f'run {i}, the same from an account with exactly 100', told(x['trade3']['unfunded']), [100, 9000])
    check(f'run {i}, control: the preview of the funded 100 shows no amount', x['trade1']['bankBPreviewAmounts'], []); check(f'run {i}, Bank B bonds before, while waiting, after the deadline', list(x['trade4'].values()), ['3', '2', '3'])

print(f'\n{n - len(bad)} of {n} checks passed'); sys.exit(1 if bad else 0)
