# Run the tests again

**Saved records, no network.** `python3 verify.py`

**The checker itself.** `python3 tamper_test.py` changes one record at a time in a temporary copy and confirms that `verify.py` reports it.

**Live networks, right now.** `python3 live.py` asks the same 112 Ethereum addresses at the newest block and reads my own testnet swap again. Balances move, so the count above zero can change. Open tokens should still answer with a number and encrypted tokens should not.

**1. Six versions of one trade, local chain.** Node 22.
```
cd scripts/local
npm ci --ignore-scripts
OUT=my-run.json OUT_FAILURES=my-failures.json npx hardhat test
```
This also runs the five ways a trade can fail. Compare the `rows` in your files with `evidence/local/run-1.json` and `evidence/failures/run-1.json`. The outcomes should be identical. Block hashes and times will differ. The encrypted part uses Zama's local mock and not the live service.

**2. Live tokens on Ethereum, read only.** Python 3, no key needed.
```
python3 scripts/public/public_checks.py my-folder '[["ethereum","0x7712c34205737192402172409a8F7ccef8aA2AEc"],["ethereum","0x1B19C19393e2d034D8Ff31ff34c81252FcBbee92"]]' tokens
```
Holders and balances change, so the counts will differ. What should hold is that open tokens return numbers and encrypted tokens return references.

**3. Private swaps on the Enygma Public testnet, read only.**
```
python3 scripts/public/public_checks.py my-folder '[]' testnet
python3 scripts/public/explorer_count.py my-count my-folder/testnet-events.json
```
Use the explorer count. The public endpoint drops event records older than about 250,000 blocks and returns an empty list for them.

**4. Three-bank Rayls demo network.** Set up a local network with three members by following the [Rayls installation guide](https://docs.rayls.com/docs/installing-a-private-network?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor). The image digests I used are in `evidence/rayls-network/container-images.txt`. Copy `scripts/rayls-network/bank-view.cjs` into the contracts container and run it with a new tag:
```
RUN_TAG=TEST1 npx hardhat run --no-compile scripts/bank-view.cjs
```
The script refuses any host that is not part of the local network. It uses the demo's own test account, the same one on all three nodes.

**5. Rayls' public Enygma code.** Check out [raylsnetwork/enygma](https://github.com/raylsnetwork/enygma) at commit `a2f3930`. Copy `scripts/enygma-code/counterparty_view_test.go` into `enygma_dvp/test/`, apply the one-line change in `evidence/enygma-code/changes-to-rayls-tests.diff`, then:
```
make dvp-stack
cd enygma_dvp/test
W4_FUNDING=deposit W4_OUT=my-result.json go test -count=1 -run '^TestW4CounterpartyView$' -v .
```
Use a fresh stack for each run. `W4_FUNDING=mint` tests cash that arrives as a private mint.

**6. Errors from 22 live tokens, read only.** About ten minutes, no key needed.
```
python3 scripts/public/live_errors.py my-errors
```

**7. Canton, three separate nodes.** Linux, Java 21, Python 3, about 3 GB of space. One command downloads Canton's open-source edition 3.7.7, builds the small contract, starts a cash issuer, Bank A and Bank B, and runs the trade both ways:
```
scripts/canton/run.sh my-canton-result.json
```
Compare the lines it prints with `evidence/canton/run-1.json`. Bank B should read 8,337 once in the first case and never in the second. The contract is `scripts/canton/daml/Settlement.daml`. It is my own and not Canton's token standard.

**8. Paladin, three separate nodes.** Linux, Docker, kubectl, Node 22. The first command downloads kind and helm into the folder you name and starts Paladin's standard local network. It downloads several gigabytes.
```
bash scripts/paladin/setup.sh "$PWD/paladin-work"
cd scripts/paladin
npm ci
node run.js my-paladin-result.json
```
Compare the lines it prints with `evidence/paladin/run-1.json`. To remove the network: `kind delete cluster --name glimor-paladin`.

**9. What the operator can read.** On the Rayls network from test 4, open the operator's own service and list its transactions and balances. The three files in `evidence/rayls-network/operator` are those lists, copied after the service had caught up with the Hub.

**10. My own testnet trades.** `evidence/own-testnet-trades/run-2.json` holds the raw transactions. To make your own, open two accounts in the [Rayls testnet wallet](https://enygma-testnet.rayls.com/), get test coins, shield some, and offer a DvP from one to the other. Write the hashes and amounts into a file shaped like `scripts/own-testnet-trades/example.json`, then:
```
python3 scripts/own-testnet-trades/read-back.py scripts/own-testnet-trades/example.json my-check.json
```
The example holds my own first swap, so it can be read back as it is.

**11. Each bank on its own chain.** Needs Docker, git and about 1.6 GB for the images.
```
scripts/connect/run.sh my-two-chains-result.json
```
It downloads ZKsync's open demo at a fixed commit, starts two new chains and a local Ethereum, runs the four cases, prints what Bank B learned and removes everything. Compare with `evidence/two-chains/run-1.json`.

**12. The plans and their timestamps.** `ots verify timestamps/PROTOCOL-ADDENDUM.md.ots -f PROTOCOL-ADDENDUM.md`, and the same for the addenda 2, 3 and 4, with the [OpenTimestamps client](https://opentimestamps.org/). All four are confirmed in Bitcoin blocks 981,310 to 981,335, mined between 13:40 and 18:28 UTC on 23 December 2026. The calendars received the hashes earlier, at the times in CHANGES.md.
