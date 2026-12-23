"""R7. One trade on Canton, settled in two ways. What does Bank B's own node show?
Three Canton nodes, one each for the cash issuer, Bank A and Bank B. Standard library only.
Usage: python3 run.py OUTPUT_FILE"""
import json, re, sys, time, urllib.request, urllib.error
P = {'issuer': 5613, 'bankA': 5623, 'bankB': 5633}; T = '#two-bank-settlement:Settlement:'; n = 0; log = []
def http(node, path, body=None):
    r = urllib.request.Request(f'http://127.0.0.1:{P[node]}{path}', json.dumps(body).encode() if body is not None else None, {'content-type': 'application/json'})
    try: return json.load(urllib.request.urlopen(r, timeout=60))
    except urllib.error.HTTPError as e: return {'httpError': e.code, 'body': e.read().decode()[:1500]}
version = http('bankB', '/v2/version'); party = {}
for k, hint in (('issuer', 'CashIssuer'), ('bankA', 'BankA'), ('bankB', 'BankB')):
    r = http(k, '/v2/parties', {'partyIdHint': hint, 'identityProviderId': ''}); assert 'partyDetails' in r, r; party[k] = r['partyDetails']['party']
time.sleep(3)
def fmt(node, shape): return {'eventFormat': {'filtersByParty': {party[node]: {'cumulative': [{'identifierFilter': {'WildcardFilter': {'value': {'includeCreatedEventBlob': False}}}}]}}, 'verbose': True}, 'transactionShape': shape}
def do(node, label, cmd):
    global n; n += 1
    r = http(node, '/v2/commands/submit-and-wait-for-transaction', {'commands': {'commands': [cmd], 'commandId': f'c{n}-{time.time_ns()}', 'userId': 'w4', 'actAs': [party[node]], 'readAs': []}, 'transactionFormat': fmt(node, 'TRANSACTION_SHAPE_LEDGER_EFFECTS')})
    ok = 'transaction' in r; log.append({'step': label, 'sentBy': node, 'result': 'done' if ok else 'refused', 'updateId': r['transaction']['updateId'] if ok else None, 'error': None if ok else r}); print(label, '|', node, '|', log[-1]['result']); return r
create = lambda t, a: {'CreateCommand': {'templateId': T + t, 'createArguments': a}}
ex = lambda t, cid, ch, a: {'ExerciseCommand': {'templateId': T + t, 'contractId': cid, 'choice': ch, 'choiceArgument': a}}
def end(node): return http(node, '/v2/state/ledger-end')['offset']
def acs(node):
    r = http(node, '/v2/state/active-contracts', {'eventFormat': fmt(node, 'x')['eventFormat'], 'activeAtOffset': end(node)}); out = []
    for x in r:
        c = (x.get('contractEntry') or {}).get('JsActiveContract')
        if c: out.append(c['createdEvent'])
    return out
def find(node, t, **kw):
    for _ in range(60):
        h = [c for c in acs(node) if c['templateId'].endswith(':' + t) and all(str(c['createArgument'].get(k)) == str(v) for k, v in kw.items())]
        if h: return h[-1]['contractId']
        time.sleep(0.5)
    raise SystemExit(f'not found on {node}: {t} {kw}')
def seen(node, after):   # everything the node reports for its own party after an offset
    r = http(node, '/v2/updates?limit=1000&stream_idle_timeout_ms=1500', {'beginExclusive': after, 'endInclusive': end(node), 'updateFormat': {'includeTransactions': fmt(node, 'TRANSACTION_SHAPE_LEDGER_EFFECTS')}}); assert isinstance(r, list), r; return r
def scan(o): t = json.dumps(o); return {v: len(re.findall(r'(?<![0-9a-zA-Z])' + v + r'(?![0-9a-zA-Z])', t)) for v in ('8437', '8337', '100', '9000')}
A, B, I = party['bankA'], party['bankB'], party['issuer']; results = []
def fund(ref, bonds):
    do('issuer', f'{ref}: issue 8437 to Bank A', create('CashIssue', {'issuer': I, 'owner': A, 'amount': '8437'})); do('bankA', f'{ref}: accept', ex('CashIssue', find('bankA', 'CashIssue'), 'AcceptCash', {}))
    for b in bonds: do('issuer', f'{ref}: issue bond {b} to Bank B', create('BondIssue', {'issuer': I, 'owner': B, 'bondId': b})); do('bankB', f'{ref}: accept bond {b}', ex('BondIssue', find('bankB', 'BondIssue', bondId=b), 'AcceptBond', {}))
def agree(ref, bond, price):
    do('bankA', f'{ref}: offer {price} for {bond}', create('Offer', {'buyer': A, 'seller': B, 'price': str(price), 'bondId': bond, 'ref': ref})); do('bankB', f'{ref}: accept offer', ex('Offer', find('bankB', 'Offer', ref=ref), 'Accept', {}))
    do('bankB', f'{ref}: lock bond', ex('Bond', find('bankB', 'Bond', bondId=bond, owner=B), 'LockBond', {'buyer': A, 'ref': ref})); return find('bankA', 'Trade', ref=ref), find('bankA', 'LockedBond', ref=ref)
def report(kind, start, stage):
    time.sleep(1.5); b, i = seen('bankB', start['bankB']), seen('issuer', start['issuer']); own = [c['createArgument'] for c in acs('bankA') if c['templateId'].endswith(':Cash')]
    row = {'case': kind, 'stage': stage, 'bankAHolds': sorted(int(c['amount']) for c in own), 'bankBReads': scan(b), 'issuerReads': scan(i), 'bankBUpdates': len(b), 'bankBRaw': b}; results.append(row); print(kind, '|', stage, '| A holds', row['bankAHolds'], '| B reads', row['bankBReads'], '| issuer reads', row['issuerReads']); return row
for kind in ('paid from the whole holding', 'exact amount set aside first'):
    ref = 'T1' if kind.startswith('paid') else 'T2'; start = {k: end(k) for k in P}; fund(ref, [ref + '-BOND1', ref + '-BOND2']); trade, lb = agree(ref + '-funded', ref + '-BOND1', 100)
    if ref == 'T1': r = do('bankA', f'{ref}: settle from the holding of 8437', ex('Trade', trade, 'SettleFromHolding', {'cash': find('bankA', 'Cash', amount=8437), 'bond': lb}))
    else:
        do('bankA', f'{ref}: set aside 100', ex('Cash', find('bankA', 'Cash', amount=8437), 'Split', {'part': '100'})); do('bankA', f'{ref}: lock 100', ex('Cash', find('bankA', 'Cash', amount=100, owner=A), 'Lock', {'seller': B, 'ref': ref + '-funded'}))
        r = do('bankA', f'{ref}: settle from the locked 100', ex('Trade', trade, 'SettleFromLocked', {'cash': find('bankA', 'LockedCash', ref=ref + '-funded'), 'bond': lb}))
    assert 'transaction' in r, r; find('bankA', 'Bond', bondId=ref + '-BOND1', owner=A); find('bankB', 'Cash', amount=100, owner=B); report(kind, start, 'after trade 1 of 100 settled')
    mid = {k: end(k) for k in P}; trade, lb = agree(ref + '-unfunded', ref + '-BOND2', 9000); before = end('bankB')
    cash = find('bankA', 'Cash', amount=8337)
    r = do('bankA', f'{ref}: try to pay 9000', ex('Trade', trade, 'SettleFromHolding', {'cash': cash, 'bond': lb}) if ref == 'T1' else ex('Cash', cash, 'Split', {'part': '9000'})); assert 'transaction' not in r
    time.sleep(1.5); row = report(kind, mid, 'trade 2 of 9000, not funded'); row['bankBUpdatesAfterTheAttempt'] = len(seen('bankB', before)); print('   updates Bank B received after the refused attempt:', row['bankBUpdatesAfterTheAttempt'])
    do('bankA', f'{ref}: move the rest away before the next case', ex('Cash', cash, 'Lock', {'seller': I, 'ref': 'closed'}))
    do('bankB', f'{ref}: close out the 100', ex('Cash', find('bankB', 'Cash', amount=100, owner=B), 'Lock', {'seller': I, 'ref': 'closed'}))
json.dump({'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'canton': version.get('version'), 'parties': party, 'steps': log, 'results': results}, open(sys.argv[1], 'w'), indent=1); print('saved')
