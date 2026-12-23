#!/usr/bin/env python3
"""Asks the live networks the main questions again, right now. Read only, no key, no account, standard library only.
Run: python3 live.py
1. Ethereum: the same 112 addresses as in evidence/ethereum/live-tokens.json, at the newest block.
2. Rayls Enygma Public testnet: my own private swap of 6 December 2026 and my own public deposit."""
import json, pathlib, sys, time, urllib.request
R = pathlib.Path(__file__).resolve().parent; ASKER = '0x000000000000000000000000000000000000dEaD'; bad = 0
ETH = ['https://ethereum-rpc.publicnode.com', 'https://eth.drpc.org']; RAYLS = ['https://testnet-rpc.rayls.com/']; EXPLORER = 'https://testnet-explorer.rayls.com/api/v2/transactions/'
def fetch(url, body=None):
    q = urllib.request.Request(url, json.dumps(body).encode() if body else None, {'content-type': 'application/json', 'accept': 'application/json', 'user-agent': 'Mozilla/5.0'})
    return json.load(urllib.request.urlopen(q, timeout=30))
def rpc(urls, method, params):   # tries each provider three times and keeps a revert as an answer
    for k in range(3):
        for u in urls:
            try: r = fetch(u, {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})
            except Exception: continue
            if r.get('result') is not None: return r['result']
            if (r.get('error') or {}).get('code') == 3 or 'revert' in str(r.get('error')): return None
        time.sleep(1 + k)
    raise SystemExit(f'no provider answered {method}. Try again later.')
def line(text, ok):
    global bad; bad += not ok; print(('as published  ' if ok else 'DIFFERENT     ') + text)
block = rpc(ETH, 'eth_getBlockByNumber', ['latest', False]); tag = hex(int(block['number'], 16) - 3)
print(f'Ethereum block {int(tag, 16)}, {time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(int(block["timestamp"], 16)))}')
ask = lambda token, selector, who: rpc(ETH, 'eth_call', [{'from': ASKER, 'to': token, 'data': selector + who[2:].lower().rjust(64, '0')}, tag])
for t in json.loads((R / 'evidence/ethereum/live-tokens.json').read_text())['tokens']:
    if not t['asked']: continue
    a = [ask(t['token'], '0x70a08231', x['address']) for x in t['rows']]; numbers = sum(isinstance(x, str) and len(x) == 66 for x in a); above = sum(isinstance(x, str) and len(x) == 66 and int(x, 16) > 0 for x in a)
    if t['kind'] == 'open': line(f'{t["symbol"]}: {numbers} of {len(a)} addresses answer a stranger with a number, {above} above zero', numbers == len(a))
    else:
        refs = [ask(t['token'], '0x344ff101', x['address']) for x in t['rows']]; line(f'{t["symbol"]}: {numbers} of {len(a)} addresses answer with a number, {sum(isinstance(x, str) and len(x) == 66 for x in refs)} return an encrypted reference', numbers == 0)
def record(h):
    x = rpc(RAYLS, 'eth_getTransactionByHash', [h])['input']; return (x + ' '.join((l['data'] or '') + ' '.join(v or '' for v in l['topics']) for l in fetch(EXPLORER + h + '/logs')['items'])).lower()
def shows(text, amount): v = round(amount * 10**6) * 10**12; return format(v, '064x') in text or format(v, 'x') in text
print('Rayls Enygma Public testnet')
swap = record('0x343135a7bbdefa12b3f59f781b0789899d3d3c8031ee8c57be2682fdc1881e07'); line(f'my swap of 0.37 USDr for 17 RLS: amounts readable {[shows(swap, 0.37), shows(swap, 17)]}, record of {len(swap)} characters', not shows(swap, 0.37) and not shows(swap, 17))
deposit = record('0xdc9d15f39dc10e052d17e9c021906333d24a253a02b2fceade78f417577b7d9a'); line(f'control, my public deposit of 2 USDr: amount readable {shows(deposit, 2)}', shows(deposit, 2))
sys.exit(1 if bad else 0)
