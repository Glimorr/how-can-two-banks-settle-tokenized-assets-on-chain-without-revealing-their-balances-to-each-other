# Test protocol, third addendum: my own trades on a public network

Question: How can two banks settle tokenized assets on-chain without revealing their balances to each other?

Written on 23 December 2026. One private swap was already made at 14:59 UTC today, 1.37 USDr for 23 RLS, between two test accounts of my own on the Rayls Enygma Public testnet. Its records were read before this text was written. The plan below covers a second and longer run, with new accounts, and was written before that run started.

The two accounts stand for Bank A and Bank B. Both belong to me, so I know the true amounts. An outside reader may use the public chain. Bank B may use only its own account.

| ID | Setting | What is recorded | Control | What I expect, and why |
|---|---|---|---|---|
| R12 | Bank A deposits 4 USDr and offers 1.37 USDr for 23 RLS. Bank B accepts | Call data and every event record of the offer and the acceptance, searched for 1.37, 23, 4 and the 2.63 that Bank A keeps. Everything Bank B's page shows after the trade | The deposit of 4 USDr must be readable, so the search is known to work | None of the four amounts is readable in the offer or the acceptance. Bank B's page shows 1.37 and not 2.63 |
| R13 | Bank A tries to offer 9 USDr, more than it holds | What Bank A's own page says, and whether the offer can be sent | The same form accepted 1.37 before | The page refuses. No transaction is made, so Bank B and the public learn nothing |
| R14 | Bank A offers 0.21 USDr for 50,000 RLS, more than Bank B holds. Bank B opens the offer. Bank A then takes it back | What Bank B's own page says, what Bank A sees meanwhile, and the records of the offer and the take-back | The first offer was accepted by the same account | Bank B's page refuses. Bank A only sees that the offer is still open, without a reason. The take-back shows that an offer ended and no amount |

What would change the answer:
- An amount from the offer, the acceptance or the take-back can be read on the public chain.
- Bank B's page shows what Bank A has left.
- Bank A is told that Bank B could not pay, or how much Bank B holds.

A result that does not match the expectation is published as it is. A possible fault in a live product goes to its team first. The network is a testnet, so this shows how the design behaves and not how it performs in production.
