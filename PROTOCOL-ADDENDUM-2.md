# Test protocol, second addendum: Paladin

Question: How can two banks settle tokenized assets on-chain without revealing their balances to each other?

Written on 23 December 2026, after the first two plans were completed and before any Paladin trade was run. Paladin is the framework used in the Project Agorá prototype. Until now it was compared from documents only.

The observer model and the numbers are unchanged. Bank A holds 8,437, buys one bond from Bank B for 100, and later agrees a trade of 9,000 that it cannot fund. Bank B may use its own node, its own keys and the public chain.

| ID | Setting | What is recorded | Control | What I expect, and why |
|---|---|---|---|---|
| R11 | Paladin 1.0.0, its standard three-node local network. Node 1 holds the notary, who issues the cash and the bond. Node 2 is Bank A. Node 3 is Bank B. Both tokens are Paladin's own Noto tokens in basic mode | Everything Bank B's node returns for the two tokens, and every public record of their transactions, searched for 8,437, 8,337, 100 and 9,000. Case 1: Bank A pays 100 straight from its holding, without a lock. Case 2: Bank A locks exactly 100, Bank B locks the bond, and both move in one public transaction. Case 3: Bank A tries to lock 9,000. Bank B's node is also asked for Bank A's balance | The notary's node must show 8,437 and 8,337, so the search is known to work. The trade must settle | Bank B sees 100 and neither balance, in both cases. I read the code first: the change from a payment is sent to the notary and the sender only. The notary sees everything. The 9,000 attempt stops on Bank A's node |

What would change the answer:
- Bank B's node or the public chain shows 8,437 or 8,337.
- The notary cannot read the trade.

The whole test runs twice with new tokens. A result that does not match the expectation is published as it is. A possible fault in a live product goes to its team first.
