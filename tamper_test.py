#!/usr/bin/env python3
"""Tests the checker itself. Each case changes one saved record in a temporary copy, renews the file hashes to hide it, and runs verify.py.
verify.py must report a wrong result every time. Standard library only, no network. Run: python3 tamper_test.py"""
import gzip, json, pathlib, shutil, subprocess, sys, tempfile
R = pathlib.Path(__file__).resolve().parent; W = 10**18
def load(p): return json.loads(gzip.decompress(p.read_bytes()) if p.suffix == '.gz' else p.read_text())
def save(p, d): t = json.dumps(d); p.write_bytes(gzip.compress(t.encode())) if p.suffix == '.gz' else p.write_text(t)
def edit(name, change):
    def run(root): p = root / 'evidence' / name; d = load(p); change(d); save(p, d)
    return run
word = lambda v: format(v, '064x')
def token(d, s): return next(t for t in d['tokens'] if t['symbol'] == s and t['asked'])
def c_zero(d): next(x for x in token(d, 'BUIDL')['rows'] if int(x['answers'][0], 16)).update(answers=['0x' + '0' * 64] * 2)
def c_read(d): token(d, 'cUSDT')['rows'][0]['balanceOf'] = '0x' + word(5)
def c_local(d): r = next(r for r in d['rows'] if r['design'] == '2 blocked lookups' and '8337' in str(r['outcome'])); r['outcome'] = 'BalanceReadDenied()'
def c_fail(d): next(r for r in d['rows'] if r['failure'] == 'expired').update(exactBalanceSeen=True)
def c_canton(d): d['results'][2]['bankBRaw'].append({'update': {}, 'amount': '8337'})
def c_control(d): d['results'][0]['issuerReads']['8437'] = 0
def c_paladin(d): d['results'][0]['bankBRaw']['states'].append({'data': {'amount': '8337', 'owner': d['addresses']['bankA']}})
def c_public(d): d['publicTransactions'][0]['input'] += word(8337)
def c_hub(d): d[0]['input'] += word(8337 * W)
def c_operator(d): next(t for t in d if t['shared_id'] and t['amount'] == 100 * W).update(amount=101 * W)
def c_accept(d): d['events']['accept'].pop()
def c_note(d): d['notesOpenedByBankB'].append('8337000000')
def c_swap(d): d['0x343135a7bbdefa12b3f59f781b0789899d3d3c8031ee8c57be2682fdc1881e07']['tx']['input'] += word(37 * 10**16)
def c_error(d): x = next(r for r in d['rows'] if r['expected'] == 'USDC'); x['raw'][0] = {'error': {'data': '0xe450d38c' + word(0) + word(int(x['balance'])) + word(1)}}
def c_own(d): r = next(r for r in d['rows'] if r['what'].startswith('acceptance')); d['raw'][r['tx']]['tx']['input'] += word(137 * 10**16)
def c_screen(d): d['screens']['bankBShows']['bankALeft'] = True
def c_chain(d): d['records']['bankBChain'][0]['input'] += word(8337 * W)
def c_preview(d): d['trade2']['raw']['error']['data'] = '0x'
def c_refund(d): d['trade4']['bondsAfterDeadline'] = '2'
CASES = [('Ethereum: one readable balance removed', edit('ethereum/live-tokens.json', c_zero)), ('Ethereum: one encrypted token made readable', edit('ethereum/live-tokens.json', c_read)), ('Local chain: the leak removed from one version', edit('local/run-1.json', c_local)),
 ('Failures: a balance added to an expired trade', edit('failures/run-1.json', c_fail)), ('Canton: 8,337 added to the safe case', edit('canton/run-1.json', c_canton)), ('Canton: the control removed', edit('canton/run-2.json', c_control)), ('Paladin: 8,337 added to Bank B', edit('paladin/run-1.json', c_paladin)),
 ('Paladin: 8,337 added to the public chain', edit('paladin/run-2.json', c_public)), ('Rayls: 8,337 added to the Hub', edit('rayls-network/run-1-received-privately-hub.json.gz', c_hub)), ('Rayls: one trade amount changed for the operator', edit('rayls-network/operator/transactions.json', c_operator)),
 ('Testnet: one accepted swap deleted', edit('public-testnet/explorer-events.json.gz', c_accept)), ('Testnet: my swap amount made readable', edit('public-testnet/own-transactions-raw.json.gz', c_swap)), ('Enygma code: a note opened by Bank B', edit('enygma-code/run-1-deposit.json', c_note)), ('Live errors: a balance added to USDC', edit('ethereum/live-errors.json', c_error)),
 ('Own trades: my amount made readable', edit('own-testnet-trades/run-2.json', c_own)), ('Own trades: the balance added to Bank B page', edit('own-testnet-trades/run-2-screens.json', c_screen)),
 ('Two chains: 8,337 added to Bank B chain', edit('two-chains/run-1.json', c_chain)), ('Two chains: the leak removed from the preview', edit('two-chains/run-2.json', c_preview)), ('Two chains: the bond never came back', edit('two-chains/run-1.json', c_refund))]
def verify(root, *a): return subprocess.run([sys.executable, '-B', 'verify.py', *a], cwd=root, capture_output=True, text=True)
missed = 0
with tempfile.TemporaryDirectory() as tmp:
    def fresh(): root = pathlib.Path(tmp) / 'copy'; shutil.rmtree(root, ignore_errors=True); shutil.copytree(R, root, copy_function=shutil.copyfile, ignore=shutil.ignore_patterns('.git', 'node_modules', 'docs', 'figures', 'artifacts', 'cache')); return root
    root = fresh(); verify(root, '--write-hashes'); clean = verify(root); print('unchanged copy:', clean.stdout.strip().splitlines()[-1]); missed += clean.returncode != 0
    for name, change in CASES:
        root = fresh(); change(root); verify(root, '--write-hashes'); r = verify(root); wrong = [l for l in r.stdout.splitlines() if l.startswith('WRONG')]; ok = r.returncode != 0 and wrong; missed += not ok
        print(('caught  ' if ok else 'MISSED  ') + name + (' -> ' + wrong[0][6:90] if wrong else (' -> ' + r.stderr.strip().splitlines()[-1][:80] if r.stderr else '')))
    root = fresh(); p = root / 'evidence/ethereum/live-tokens.json'; p.write_text(p.read_text() + ' '); verify_only = verify(root); ok = 'WRONG files that match' in verify_only.stdout; missed += not ok; print(('caught  ' if ok else 'MISSED  ') + 'One space added to a file, hashes not renewed')
print(f'{len(CASES) + 1} changes tried, {missed} missed'); sys.exit(1 if missed else 0)
