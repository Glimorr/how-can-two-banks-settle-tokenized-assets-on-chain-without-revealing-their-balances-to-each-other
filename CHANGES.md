# What changed after the plan was written

The plan in [PROTOCOL.md](PROTOCOL.md) was written at 12:09 UTC on 23 December 2026, before the final runs. These are the differences.

1. **Testnet count (R5).** The plan was to count from the public network endpoint. A control caught a fault in that method: my own swap of 6 December was missing. For records older than about 250,000 blocks the endpoint returns an empty list and no error, so its count of 40 offers covered only recent days. The full count of 86 comes from the block explorer. It includes my four known transactions and matches the endpoint exactly in the recent window (78 of 78 records).
2. **Rayls network runs (R4).** Five earlier attempts stopped because of mistakes in my own script: a transaction sent while services were still starting, an address read too early, a token name used twice, and an event filter on the wrong address (once on a run I stopped by hand). None of them reached the search step, so none produced a result that was dropped. The two complete runs are published here.
3. **Live tokens (R6).** JPMD was on the list. I found no recent holder records for it on Ethereum or Base, so it is not part of the result.
4. **Swap amounts on the testnet (R5).** The search was for four amounts I know from my own two offers. Other people's swaps were counted, not searched, because their amounts are not known to me.

The second plan, [PROTOCOL-ADDENDUM.md](PROTOCOL-ADDENDUM.md), was written after the runs above and before the ones it lists. Its hash went to two public timestamp calendars at 13:09 UTC on 23 December 2026. These are the differences.

5. **What the timestamp covers.** The timestamp covers the second plan only. The first plan has no outside proof of its time.
6. **Canton (R7).** The first version of my contract did not compile and was corrected before any trade ran. Every network that ran a trade is published. The first two used my working scripts. The third used the published `run.sh`, which downloads and builds everything again, and gave the same result.
7. **Live errors (R8).** This check had already started when the second plan was finished. My first version sent the test transfer to an unknown address, and one token refused that address before it looked at the balance. A second version searched busy tokens in ranges that were too large and I stopped it. The published version sends to another holder and uses small ranges. I expected newer tokens to use the error with the balance inside. Only one of 22 did.
8. **Operator view (R10).** The operator's service was not running during the trades. I started it afterwards on the same network and let it read the Hub from the start. Its database password in the demo files did not match, so I set it in my own local copy.

The third plan, [PROTOCOL-ADDENDUM-2.md](PROTOCOL-ADDENDUM-2.md), covers Paladin. Its hash went to the same calendars at 14:05 UTC on 23 December 2026, before the first Paladin test started at 14:10 UTC. Nothing changed after it. Both runs are published.

The fourth plan, [PROTOCOL-ADDENDUM-3.md](PROTOCOL-ADDENDUM-3.md), covers my own trades on the Rayls Enygma Public testnet. Its hash went to the same calendars at 15:14 UTC on 23 December 2026. The run it describes started at 16:30 UTC.

9. **Run 1 came before the plan.** The first of the two runs, at 14:59 UTC, had already been made and read when this plan was written, and the plan says so. It stopped before its last step, because the page had swapped the two coins in the form and my script does not send an offer it cannot confirm. The swap itself had settled.
10. **Run 2 followed the plan.** Every result matched what I expected. These trades were made after the count of 86 offers closed at 12:37 UTC, so they are not part of it.

The fifth plan, [PROTOCOL-ADDENDUM-4.md](PROTOCOL-ADDENDUM-4.md), covers two banks on two separate chains. Its hash went to the same calendars at 17:09 UTC on 23 December 2026, before the first run at 17:11 UTC.

11. **Why it came last.** Prividium Connect was missing from my comparison until I checked it once more that afternoon. The comparison now has nine options and not seven. Solana Confidential Balances was added at the same time, from its documentation.
12. **Both runs followed the plan.** They used new chains, gave the same results and matched what I expected. Nothing changed after the plan.

13. **One line changed after publishing.** Canton refused to start on GitHub's computers, because it asks for a fixed protocol version there. The start line in `scripts/canton/run.sh` now avoids that. No test and no result changed.
14. **Added on 25 December 2026.** Links to the films, the article and the short version. The four timestamp files are now the finished ones, confirmed in Bitcoin. The line on Rayls in production has a new source, because the old link had an invalid certificate. The website line on atomic DvP now leaves out Solana, whose DvP program does not cover hidden amounts. No test and no result changed.
