"""Re-reads the block ranges that the testnet endpoint refused with 'too many requests' in the first pass, one at a time.
Usage: python3 retry_ranges.py FOLDER_WITH_testnet-events.json"""
import sys, json, time, pathlib
sys.argv, folder = [sys.argv[0], sys.argv[1]], pathlib.Path(sys.argv[1])
import public_checks as p
d = json.loads((folder / 'testnet-events.json').read_text()); left, found, read = [], [], []
def go(a, b):
    r = p.rpc(p.T, 'eth_getLogs', [{'topics': [list(p.EV.values())], 'fromBlock': hex(a), 'toBlock': hex(b)}], 6)
    if isinstance(r, list): found.extend(r); read.append([a, b]); return
    left.append([a, b, str(r)[:80]])
for a, b, _ in d['failed']: go(a, b); time.sleep(0.4)
(folder / 'testnet-retry.json').write_text(json.dumps({'utc': p.now(), 'asked': len(d['failed']), 'read': read, 'events': found, 'stillUnread': left}, indent=1))
print(len(read), 'read', len(found), 'events', len(left), 'still unread')
