# Rayls' public Enygma code, commit a2f3930

Four runs on 23 December 2026, each on a fresh local chain. Bank A buys a bond for 100 and keeps 8,337.

| Run | How Bank A's other cash arrived | Can Bank B read 8,337 on the chain? | Proof of 9,000 from the note of 8,337 |
|---|---|---|---|
| `run-1-deposit`, `run-2-deposit` | A public deposit | Yes. The [protocol notes](https://github.com/raylsnetwork/enygma/blob/main/enygma_dvp/dvp_protocol.md) say that a deposit publishes its amount | Could not be made. No record was added to the chain |
| `run-1-mint`, `run-2-mint` | A private mint | No | Not tried in this mode |

The 100 for the trade itself came in as a public deposit of exactly that size in all four runs, so the trade size was readable each time. That gives a matched comparison:

| How cash comes in | What the public record shows |
|---|---|
| A deposit of exactly the trade amount | The trade size, 100 |
| A deposit of the larger holding | The holding, 8,337 |
| A private mint of the same holding | Neither |

Bank B's key opened none of Bank A's notes in any run. Bank A's own key opened them, which shows that the search method works.
What it means: bring the cash in before the trade, in a round sum, or as a private mint.

Before these runs, Rayls' own test suite for this code gave 83 passes and no failures on the same setup.
