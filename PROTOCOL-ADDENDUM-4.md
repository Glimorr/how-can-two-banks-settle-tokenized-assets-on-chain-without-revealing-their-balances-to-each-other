# Test protocol, fourth addendum: each bank on its own chain

Question: How can two banks settle tokenized assets on-chain without revealing their balances to each other?

Written on 23 December 2026, before any run of the tests below. While checking the comparison again I found that Matter Labs opened Prividium Connect on 10 November 2026. It lets two institutions swap from separate chains. My comparison did not have it. The protocol under it, Private Atomic Interop, is open source with a local demo of two chains, so it can be tested.

Setting: that demo at commit c30c8d74 of matter-labs/era-contracts. Chain 506 stands for Bank A and chain 507 for Bank B. Both settle on a local Ethereum node. The tokens are plain OpenZeppelin ERC-20 tokens. In the demo anyone can read every chain. A real private chain decides who can read it.

| ID | Setting | What is recorded | Control | What I expect, and why |
|---|---|---|---|---|
| R15 | Bank A holds 8,437 and pays 100 for one bond. Both sides settle or neither does | Every transaction and event on Bank B's chain and on the local Ethereum, searched for 8,437, 8,337 and 100 | The same search on Bank A's own chain must find 8,437 | Bank B's chain shows the 100 and neither balance. Ethereum's transactions show none of them. The guide says so |
| R16 | A second trade of 9,000 is agreed. Bank A has 8,337. The guide tells each side to preview the other's payment, from the other's address on the other's chain, before sending its own. Bank B does that | The answer Bank B gets | The same preview for 100 must work | The standard error with 8,337 inside, because the preview tries the transfer. Only possible where Bank A's chain lets Bank B run the preview |
| R17 | The same two trades, with exactly 100 moved to a separate trade account first | The answer Bank B gets for 9,000 | The trade of 100 settles from that account | An error with 100 inside and not 8,337 |
| R18 | Bank B sends its bond first and Bank A never pays | Bank B's bonds before, during and after the deadline | The bond must have left Bank B's account first | The bond comes back after the deadline |

What would change the answer:
- Bank A's 8,437 or 8,337 can be read on Bank B's chain after the trade.
- The preview shows Bank B nothing about the balance in R16, or still shows 8,337 in R17.

The demo chains publish their state on the local Ethereum, as public rollups do. I look at that too and report it. It is a property of the demo and not of a private chain.

Two runs on new chains each time. A result that does not match the expectation is published as it is. This tests the open protocol in its local demo. It is not a test of the Prividium Connect product.
