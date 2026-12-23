# Test protocol, addendum

Question: How can two banks settle tokenized assets on-chain without revealing their balances to each other?

Written on 23 December 2026, after the first protocol was completed and before the runs below. It closes parts of the original plan that the first protocol had left out. The live error check (R8) was started a few minutes before this file was finished. Everything else here had not been run.

The observer model and the numbers are unchanged. Bank A holds 8,437, buys bond 1 from Bank B for 100, and later agrees a trade of 9,000 that it cannot fund. Bank B may use its own node, its own keys and the terms it agreed. Bank A's true balance is used only to score the result.

| ID | Setting | What is recorded | Control | What I expect, and why |
|---|---|---|---|---|
| R7 | Canton open-source edition 3.7.7, one synchronizer, three participant nodes: a cash issuer, Bank A, Bank B. Own small Daml model, not the Canton token standard | Everything Bank B's node returns for Bank B, searched for 8,437 and 8,337. First, Bank A pays 100 straight from its holding of 8,437. Second, Bank A first sets aside exactly 100 and pays from that. Third, Bank A tries 9,000 | The issuer's node must show 8,437, so the search is known to work. Both trades must settle | In the first case Bank B sees the change, because Canton documents that a party to a transaction may learn about contracts used in it. In the second case it sees only 100. In the third case the attempt stops on Bank A's node |
| R8 | 22 live tokens on Ethereum: Treasury and credit funds, bank and company stablecoins | A simulated transfer of one unit more than the holder owns, at one block, on two providers. Does the error hold the exact balance? | The holder's balance is read separately | Newer contracts use the standard error with the balance inside. Older ones return a text |
| R9 | Local chain, two swap contracts, blocked balance lookups | Five ways to fail: not funded, wrong price, expired, cancelled, settled twice. What does Bank B receive each time? | A valid trade settles after every failure | Only "not funded" shows a balance, and only when the cash is not locked first |
| R10 | The Rayls three-bank network from R4 | What the network operator's own service shows for the same trades: amounts, parties, and Bank A's balance | The trades are matched by their shared ID | The operator reads the trade of 100. Rayls documents this |

What would change the answer:
- Bank B sees Bank A's holding on Canton even after the exact amount is set aside.
- Another failure than "not funded" shows a balance.
- The operator on the Rayls network cannot read the trade, which would break step 5.

A result that does not match the expectation is published as it is. A possible fault in a live product goes to its team first.
