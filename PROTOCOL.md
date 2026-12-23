# Test protocol

Question: How can two banks settle tokenized assets on-chain without revealing their balances to each other?

Written on 23 December 2026, before the final runs. Feasibility runs were made earlier the same day and are listed at the end. They are not used as evidence.

## Observer model

Bank A buys a bond from Bank B. The test records what Bank B can prove about Bank A's cash balance.

Bank B is allowed to use:
- every public record on the shared ledger (transactions, calldata, logs, storage reads and simulated calls)
- its own node and its own keys
- the terms of the trade, because it agreed them

Bank B is not allowed to use Bank A's keys, Bank A's own private node, or the operator's keys. Bank A's true balance is read separately and is only used to score the result.

## Ground truth

| Item | Value |
|---|---|
| Bank A's cash before | 8,437 |
| Trade 1, funded | 100 for bond 1 |
| Bank A's cash after trade 1 | 8,337 |
| Trade 2, agreed but not funded | 9,000 for bond 2 |

## Checks

| ID | Setting | What is recorded | Control |
|---|---|---|---|
| R1 | Local chain, open token, blocked balance lookups, encrypted balances (mock encryption) | Balance read, simulated trade 2, mined trade 2 | Bank A reads its own balance. Trade 1 settles |
| R2 | Same designs with two fixes: a failure message without numbers, and locking the trade amount first | Same reads after the fix | Trade 1 still settles |
| R3 | Rayls Enygma DvP public code, commit a2f3930 | Bank B searches all chain data and everything its keys open. One large deposit against a private mint | A search for a value known to be public must succeed |
| R4 | Rayls three-bank demo network | Search of all Hub records and all of Bank B's node for Bank A's balance, the trade amount and minted amounts. Cash issued by Bank A itself against cash issued by a third bank and sent privately | The same search must find a value that is known to be public |
| R5 | Rayls public testnet | All private swap offers, acceptances and cancellations up to a named block. Search for the known amounts of the author's own swap of 6 December | The amount of the author's own public deposit must be found |
| R6 | Ethereum mainnet, read only | For live tokens: can any address read a holder's balance at a named block? | At least one token of each kind |

R1 and R2 run on two separate fresh chains. The results are yes or no, so no rates or averages are reported.

## What would change the answer

- Bank B finds Bank A's balance, or a narrower range than the trade itself gives, in R3 or R4.
- The blocked-lookup leak does not appear with a standard token error.
- A fix stops trade 1.
- A positive control fails. Then the search proves nothing and the check is repeated or dropped.

## Handling of problems

A possible fault in Rayls or in another live product is reported to its team first and is left out of public work until it is cleared. The local tokens in R1 and R2 are written for this test and stand for a design, not for a named product.

## Feasibility runs, 23 December 2026

R1 and R2 on one chain each, start-up of the R3 code with its own test suite, and a partial R5 count from block 27,000,000. These showed that the tests can run and suggested the failed-trade question.
