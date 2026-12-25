# How can two banks settle tokenized assets on-chain without revealing their balances to each other?

Two banks can settle tokenized assets on-chain without showing each other their balances if the buyer locks only the trade amount, proves that the lock is funded without showing the rest, and both sides change hands in one step. Canton, Prividium Connect, encrypted tokens built with Zama, Paladin and Rayls private delivery versus payment (DvP) are designed for this. An ordinary ERC-20 token on a shared chain is not, because it returns any holder's balance to anyone.

I tested this on 23 December 2026. On Canton, on Paladin, on Rayls and with each bank on its own chain, the other bank saw only the 100 it was paid once the exact amount was set aside or locked first. Without that step the balance can leak. On Canton Bank B also saw the 8,337 Bank A had left. On a token with blocked lookups, and again with two separate chains, a trade that Bank A could not pay gave Bank B the same number.

Independent research by Glimor, as of 23 December 2026.

Also available as an [interactive website](https://glimorr.github.io/how-can-two-banks-settle-tokenized-assets-on-chain-without-revealing-their-balances-to-each-other/), a [full article on Medium](https://medium.com/@Glimor/how-can-two-banks-settle-tokenized-assets-on-chain-without-revealing-their-balances-to-each-other-ee39e8b89cd0), a [short version on Binance Square](https://www.binance.com/en/square/post/402480205861147) and two films: [the answer in 1:59](https://www.youtube.com/watch?v=Z2MsPX2z0Yg) and [the failed trade in 1:38](https://www.youtube.com/watch?v=MMYYD3kqi1w).

![Cover. How can two banks settle tokenized assets on-chain without revealing their balances to each other? A card shows Bank B receiving 100 and one bond while Bank A's balance stays hidden.](figures/cover.png)

## Five steps that keep both balances private

The example is the same in every local test below. Bank A holds 8,437 in tokenized cash and buys a bond from Bank B for 100.

| Step | What happens | What the other bank learns |
|---|---|---|
| 1. Agree | The price is agreed off-chain or in an encrypted message | The price, which it agreed |
| 2. Lock | Bank A sets aside the trade amount and nothing more | That a lock exists |
| 3. Prove | A zero-knowledge proof, or a check inside the contract, shows that the lock is funded | Yes or no |
| 4. Swap | Cash and asset move together, or neither does. This is atomic delivery versus payment | That it was paid |
| 5. Audit | The supervisor gets read access, for example with a view key | Nothing |

Steps 2 and 3 are easy to skip. That is where the balance leaked in my tests.

![Five steps: agree the price, lock 100, prove it is funded, swap in one step, let the auditor read it. Locking and proving protect the balance.](figures/figure-1-five-steps.png)

## Nine options compared

Status as of 23 December 2026. Eight of the nine hide the balance. The question that remains is who else can still read it.

| Option | The other bank can read | Who else can read it | How both sides move | Status |
|---|---|---|---|---|
| Open token on a shared chain ([BUIDL](https://etherscan.io/token/0x7712c34205737192402172409a8F7ccef8aA2AEc), [OUSG](https://etherscan.io/token/0x1B19C19393e2d034D8Ff31ff34c81252FcBbee92)) | The full balance | Everyone | One contract swaps both | Live |
| Private chain with blocked lookups ([Prividium](https://docs.prividium.com/getting-started/introduction/prividium-architecture)) | What its role allows | Whoever the administrators allow | A contract on the private chain | Bank network Cari, with more than 30 banks, is [due to launch next year](https://www.ledgerinsights.com/prividium-connect-launches-to-link-private-institutional-blockchains-without-a-bridge/) |
| Each bank on its own chain ([Prividium Connect](https://prividium.com/newsroom/introducing-prividium-connect)) | [The assets and amounts of its own trade](https://prividium.com/newsroom/introducing-prividium-connect) | Each bank decides for its own chain. The settlement chain gets [at most one hash per side](https://github.com/matter-labs/era-contracts/blob/c30c8d74cc4feb4fe0d655dba15fe0df1762dcfa/docs/atomic-interop/03-reference.md#what-is-visible-to-whom) | Both sides are delivered, or each is refunded after a deadline | [Launched on 10 November 2026](https://prividium.com/newsroom/introducing-prividium-connect) for Prividium and Hyperledger Besu. Its maker says it is on mainnet and names no customer |
| Encrypted balances on Ethereum ([ERC-7984](https://www.zama.org/erc-7984), Zama and OpenZeppelin) | An encrypted reference | Addresses given access | A swap contract that must check the payment | Tokens live on Ethereum. [Encrypted DvP shown by Seturion as a proof of concept](https://www.zama.org/post/cmtat-confidential-launches-on-the-zama-protocol) |
| Encrypted balances on Solana ([Confidential Balances](https://solana.com/developers/docs/defi/confidential-settlement)) | An encrypted amount | An optional auditor key reads transfer amounts, not full balances | [Not through Solana's DvP program](https://solana.com/developers/docs/defi/confidential-settlement) while amounts are hidden | Live on mainnet |
| Tokens with a notary (Paladin, used in [Project Agorá](https://www.bis.org/project/agora)) | [Its own holdings](https://www.suerf.org/publications/suerf-policy-notes-and-briefs/privacy-in-wholesale-cross-border-payments-assessing-project-agora/) | The notary, normally the issuer | Locked first, then swapped | Prototype. [28 institutions and central banks moved about CHF 800,000](https://www.bis.org/project/agora) in a real-value test in July 2026 |
| Need-to-know ledger ([Canton](https://docs.canton.network/overview/learn/privacy-model)) | [Its own trade](https://docs.canton.network/overview/understand/use-cases) | Each helper, its own part | One transaction covers both | Live. [Lloyds bought a tokenized gilt with tokenized deposits](https://www.marketsmedia.com/lloyds-bank-makes-first-gilt-purchase-with-tokenised-deposits/) in January 2026 and [DTCC ran production trades](https://www.dtcc.com/press-releases/2026/dtcc-turns-tokenization-into-reality) on 15 July |
| [Rayls private DvP](https://docs.rayls.com/docs/enygma-private-dvp?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) on a Rayls Private Network | Its own trade | [The network operator, read only](https://docs.rayls.com/docs/auditing?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) | [Both locked in a vault, swapped in one Hub transaction](https://docs.rayls.com/docs/delivery-vs-payment-on-rayls-private-networks?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) | Available. Rayls [lists Enygma on its private chains as in production and names Núclea as a production user of Rayls since June 2024](https://www.rayls.com/what-is-rayls?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor), without saying which product it uses |
| [Enygma Public](https://docs.rayls.com/docs/enygma-public-who-sees-what?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) on the Rayls Public Chain | What it receives | The auditor, read only | A private offer that the other side accepts | Testnet pilot |

![Table of nine options. Only the open token shows a bank's full balance. The other eight hide it, with different parties able to read the trade.](figures/figure-2-options-compared.png)

## The techniques behind them

- **Zero-knowledge proofs** show that a payment is funded without giving the amount or the balance. Rayls Enygma and Prividium Connect use them.
- **Confidential balances** keep the number encrypted on the chain itself. Zama's ERC-7984 tokens and Solana Confidential Balances work this way.
- **Need-to-know sharing** sends each party only its own part of a trade. Canton is built on it.
- **A notary** checks each transfer, so the parties do not have to see each other's holdings. Paladin's Noto tokens use one.
- **An exact-amount lock** keeps the rest of the holding out of the trade. It closed the leak in each private design where I found one, so it is the step I would insist on.
- **Atomic DvP** moves cash and asset together, so no bank has to deliver first.
- **View keys and observers** let a supervisor read the trade. The other bank does not need them.

## Which option fits your bank?

- **The asset has to stay on a public chain such as Ethereum.** Look at encrypted balances. Ask to see the check that stops an empty payment.
- **Both banks can join a network that somebody runs.** Compare Prividium, Paladin and a Rayls Private Network. Ask what the operator or notary can read, and who that is.
- **Each bank wants to keep its own chain.** Compare Prividium Connect with a Rayls Private Network, where every member also runs its own private chain.
- **No single operator should see every trade.** Start with Canton, where [the operators that order transactions cannot read them](https://docs.canton.network/overview/learn/privacy-model).

Then ask each vendor three things. What exactly does the other bank receive when we cannot pay? Who issues the cash, and is the issued amount public? Who can read both sides of the trade?

## What I tested and what I found

1. **Open tokens tell a stranger what a bank holds.** At Ethereum block 26,693,034, all 34 funded addresses I asked in two tokenized Treasury funds (BUIDL and OUSG) returned a readable balance. None of 70 addresses in two encrypted stablecoins (cUSDT and cUSDC) did. Do not settle between banks in an open token if the balance matters. [Records](evidence/ethereum/live-tokens.json)
2. **Hiding the lookup is not enough.** On a local chain, an agreed trade that Bank A could not fund returned the standard token error, and that error contained Bank A's exact balance. Locking the trade amount first removed it. [Run 1](evidence/local/run-1.json), [run 2](evidence/local/run-2.json)
3. **On Canton, the exact amount makes the difference.** I ran Canton's open-source edition with three separate nodes. When Bank A paid straight from its holding of 8,437, Bank B's node also received the change of 8,337. When Bank A set aside exactly 100 first, Bank B's node showed the 100 and neither balance. Three new networks gave the same result. [Run 1](evidence/canton/run-1.json), [run 2](evidence/canton/run-2.json), [run 3](evidence/canton/run-3.json)
4. **With each bank on its own chain, the check before the trade can leak.** I ran the open protocol under Prividium Connect on two local chains. Bank B's chain showed the 100 and neither balance. For a trade of 9,000, the check that the guide recommends gave Bank B the exact 8,337. Paying from a separate account with only the trade amount fixed it. [Run 1](evidence/two-chains/run-1.json), [run 2](evidence/two-chains/run-2.json)
5. **On Paladin, the change never reached Bank B.** I ran the framework used in the Project Agorá prototype with a notary, Bank A and Bank B on three nodes. Bank B's node showed the 100 and neither balance, with or without a lock first. The notary could read everything, so ask who runs it. [Run 1](evidence/paladin/run-1.json), [run 2](evidence/paladin/run-2.json)
6. **On a three-bank Rayls demo network, Bank B saw the payment and not the balance.** The cash was a Rayls Enygma token and the bond an ERC-721 token, swapped through Rayls' own DvP contracts. The trade settled, and neither of Bank A's balances appeared on the shared Hub or on Bank B's node. Use cash issued by a third bank: Rayls publishes the amount of every mint, so a bank that issues its own cash token shows what it issued. [Records](evidence/rayls-network)
7. **An unfunded trade cannot be proved.** In Rayls' public Enygma code, a note of 8,337 could not produce a proof of 9,000, and the attempt left nothing on the chain. How the cash comes in matters too: a public deposit of exactly 100 showed the trade size, a deposit of 8,337 showed the holding, and a private mint showed neither. Fund the private balance early and not just before a trade. [Records](evidence/enygma-code)
8. **The supervisor can still check everything.** On the same Rayls network, the operator's own service listed each trade of 100 and showed Bank A holding 8,337. [Records](evidence/rayls-network/operator)
9. **Private swaps settle on the Enygma Public testnet.** Between 27 November and 23 December 2026 there were 86 offers: 43 accepted, 9 cancelled and 34 open or lapsed. Enygma Public is a testnet pilot, so this shows the mechanism and not bank use. [Count](evidence/public-testnet/swap-count.json)
10. **When Bank B could not pay, Bank A was not told.** In my own trades on that testnet, the public records of the offer and the acceptance held neither trade amount, nor what Bank A kept, nor either account's address. When I offered a trade Bank B could not fund, its own page refused it and Bank A's page only said the offer was still open. [Records](evidence/own-testnet-trades)

![At one Ethereum block, all 34 funded addresses in two open Treasury funds gave a readable balance and none of 70 addresses in two encrypted stablecoins did.](figures/figure-3-open-or-encrypted.png)

## What happens when a trade fails

Bank A holds 8,337 after a first trade and cannot fund a second one of 9,000. The table shows what Bank B receives in each version I built. The contracts stand for a type of design and are not a named product.

| Design | Bank B asks for the balance | Bank B tests the unfunded trade |
|---|---|---|
| Open token | 8,437 before the first trade | `ERC20InsufficientBalance(A, 8337, 9000)` |
| Blocked lookup | Refused | `ERC20InsufficientBalance(A, 8337, 9000)` |
| Blocked lookup, plain error | Refused | `TransferNotPossible()` |
| Blocked lookup, cash locked first | Refused | `CashNotLocked()` |
| Encrypted balance, no funding check | Refused | No number, but the bond left and nothing was paid |
| Encrypted balance, cash locked first | Refused | A private "no", and the bond stayed |

The error is standard. [EIP-6093](https://eips.ethereum.org/EIPS/eip-6093) defines it with the sender's current balance inside. The blocked lookup was tested on a node that checks who is asking. On an ordinary node Bank B could still read the balance from storage.

![Six versions of a trade that Bank A cannot fund. The open token and the blocked lookup both show 8,337. Locking the cash first shows no number.](figures/figure-4-failed-trade.png)

A trade can fail for other reasons too. I tested five on two contracts: not funded, wrong price, expired, cancelled and settled twice. Only the unfunded trade showed a balance, and only when the cash was not locked first. [Records](evidence/failures/run-1.json)

## The same trade on Canton and Paladin

| How Bank A pays | Bank B's node shows the payment of 100 | Bank B's node shows Bank A's 8,337 | Unfunded trade of 9,000 |
|---|---|---|---|
| Canton, straight from its holding of 8,437 | Yes | Yes, as change | Refused on Bank A's node, nothing sent to Bank B |
| Canton, from exactly 100 set aside first | Yes | No | Refused on Bank A's node, nothing sent to Bank B |
| Paladin, straight from its holding of 8,437 | Yes | No | Refused on Bank A's node, nothing sent to Bank B |
| Paladin, from exactly 100 locked first, both sides swapped in one transaction | Yes | No | Refused on Bank A's node, nothing sent to Bank B |

The Canton result matches how Canton describes itself: a party to a transaction [may learn about contracts used in it](https://docs.canton.network/overview/learn/privacy-model). Canton's [token standard](https://docs.canton.network/overview/reference/cip-0056) has a step called an allocation that reserves assets for one settlement. I used my own small contract and not that standard. On Paladin I used its own Noto tokens in their basic mode. Bank B's node there does learn that Bank A received a second, unnamed record. It does not learn the amount.

![The same trade of 100 on three networks. Bank B's node showed the 8,337 Bank A had left only on Canton, and only when Bank A paid from its whole holding.](figures/figure-5-three-networks.png)

## The same trade on a three-bank Rayls network

I ran the Rayls demo network on my own computer with three banks. A [Rayls Private Network](https://docs.rayls.com/docs/delivery-vs-payment-on-rayls-private-networks?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) gives each bank its own private chain and joins them through a shared Hub. The cash was an Enygma token, the bond an ERC-721 token. I searched every Hub transaction and everything on Bank B's own node.

| What I searched for | Cash issued by a third bank | Cash issued by Bank A itself |
|---|---|---|
| Bank A's 8,437 before the trade, on the Hub | Not found | Readable, as the amount issued |
| The payment of 100, on the Hub | Not found | Not found |
| Bank A's 8,337 after the trade, on the Hub | Not found | Not found |
| Either balance, on Bank B's node | Not found | Not found |
| The payment of 100, on Bank B's node | Found, it is Bank B's own payment | Found |
| The trade of 9,000 that Bank A could not fund | Refused on Bank A's own node, nothing on the Hub | The same |

Rayls documents that [the amount of every mint and burn](https://docs.rayls.com/docs/auditing?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) can be read on the Hub. That is why the issuer matters. The operator's service could read the trade of 100 and the 8,337, which is what a supervisor needs. [Records](evidence/rayls-network)

![On a three-bank Rayls network none of Bank A's balances were found on the Hub with cash from a third bank. When Bank A issued the cash itself, the 8,437 it issued was readable.](figures/figure-6-rayls-network.png)

## Each bank on its own chain

[Prividium Connect](https://prividium.com/newsroom/introducing-prividium-connect) opened on 10 November 2026. It lets two institutions swap assets from the chains they each run. I did not test the product. I tested the open protocol under it, ZKsync's [Private Atomic Interop](https://github.com/matter-labs/era-contracts/blob/c30c8d74cc4feb4fe0d655dba15fe0df1762dcfa/docs/atomic-interop/README.md), in the local demo that its makers publish: one chain for Bank A, one for Bank B, and a local Ethereum where both settle.

| What happened | What Bank B learned |
|---|---|
| Bank A paid 100 for one bond, both sides in one trade | Its own chain showed the 100. It did not show 8,437 or 8,337. Neither did any transaction on the local Ethereum |
| Bank A agreed to pay 9,000 and had 8,337. Bank B previewed the payment before sending its bond, as [the guide](https://github.com/matter-labs/era-contracts/blob/c30c8d74cc4feb4fe0d655dba15fe0df1762dcfa/docs/atomic-interop/03-reference.md#building-and-sending-a-flow) recommends | `ERC20InsufficientBalance(A, 8337, 9000)`, the exact balance |
| The same, but Bank A paid from a separate account holding exactly 100 | `ERC20InsufficientBalance(A2, 100, 9000)`. The 100 was already agreed, so nothing new |
| Bank B sent its bond first and Bank A never paid | Its bond came back after the deadline |

The preview runs on Bank A's chain. In the demo every chain is open to read. On a real private chain Bank A's operator decides whether Bank B may run it, so this is a setting to check and not a fault. The demo chains also publish their state on the local Ethereum, as public rollups do, and there I did find the 8,437. A private chain is meant to keep that data to itself.

![Bank B checks a payment of 9,000. Paid from the main account, the answer shows Bank A's 8,337. Paid from a trade account, it shows only 100.](figures/figure-8-two-chains.png)

## My own trades on the public testnet

Both accounts are test accounts of mine, so the true amounts are known. Bank A deposited 4 USDr in public before the first trade.

| Step | What the public record shows | What the other bank's page shows |
|---|---|---|
| Bank A offers 1.37 USDr for 23 RLS, [offer](https://testnet-explorer.rayls.com/tx/0x47fe576650ed57c3015dd013e68e9cb05416854d2fe11d6a5d989faf34ae0c42) | That an offer was made and its fee. No trade amount, no account address | Bank B sees the offer and its terms |
| Bank B accepts, [acceptance](https://testnet-explorer.rayls.com/tx/0x6f52f477fa1367f78b536bd21ee8564975046246e3768bf01984c00ca2e9e477) | That an offer was accepted and its fee. No trade amount, no account address | Bank B sees 1.37 arrive, not the 2.63 Bank A kept |
| Bank A tries to offer 9 USDr it does not have | Nothing, it is never sent | Nothing |
| Bank A offers 0.21 USDr for 50,000 RLS, which Bank B does not have, [offer](https://testnet-explorer.rayls.com/tx/0xb3f540cda91ee8c21be14cd364692f0ff6464386d09ddfc10e80fba297351c78) | That an offer was made and its fee. No trade amount | Bank B's page refuses. Bank A's page only says "Open" |
| Bank A takes the offer back, [take-back](https://testnet-explorer.rayls.com/tx/0x2f5864e5323f56f8ffd68ae7e14c3f3acf593fece7bb41e89ceb6b52d4f6ad48) | That an offer ended and its fee. No trade amount | Not recorded |
| Control: the [deposit of 4 USDr](https://testnet-explorer.rayls.com/tx/0xab123ecac96a90155ff3d0d87f053252286d1fe0afaaabd1ea4d2eb965f56424) | The amount and Bank A's address, as Rayls documents | Not recorded |

![Two screens from the Rayls Enygma Public testnet. Bank B's page refuses a trade it cannot pay. Bank A's page shows the same offer as open.](figures/figure-7-own-testnet-trade.png)

## Do live tokens use that error?

I asked 22 live tokens on Ethereum: Treasury and credit funds, dollar and euro stablecoins and one gold token. For each I simulated a transfer of one unit more than a holder owns. In 21 of them the error held no balance. One, RLUSD, returned the standard error with the exact balance inside. RLUSD is an open token, so that number is public anyway and this is not a fault in it. It matters when the same standard code is moved into a private system. [Records](evidence/ethereum/live-errors.json)

## Common questions

**Can regulators still see the trade?** Yes, in each private option. On the Rayls network I tested, the operator's service showed each trade and each balance. Rayls gives the operator [read-only view keys](https://docs.rayls.com/docs/enygma-privacy-and-auditing?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor), encrypted tokens let the issuer [grant access to an auditor](https://www.zama.org/erc-7984), and on Canton a regulator can be [added as an observer](https://docs.canton.network/overview/learn/privacy-model).

**Is an encrypted balance enough on its own?** No. The swap contract also has to check that the payment is real. In my simplest version the bond left without any payment.

**Do both banks have to use the same blockchain?** Not always. Prividium Connect settles between two chains, and in a Rayls Private Network each bank runs its own private chain and meets the others on a shared Hub. On Canton, Paladin and encrypted tokens both sides use one network.

**Who should issue the cash?** Someone other than the two trading banks, or an issuer with many holders. If one bank creates and holds a whole token, the public supply is its balance.

**Is any of this in real use?** Canton is, with the Lloyds and DTCC trades above. Rayls reports production use of its private chains. Paladin was used in a central bank prototype, and Enygma Public is a testnet pilot. Prividium Connect is new and has not named a customer.

## Check it yourself

```
python3 verify.py
python3 live.py
python3 tamper_test.py
```

All three need only Python. The first recounts every test result above from the saved raw records and compares each file with its hash. The second asks Ethereum and the Rayls testnet the main questions again, right now, without a key or an account. The third changes the saved records in 20 ways and shows that the first one notices every time. [REPRODUCE.md](REPRODUCE.md) explains how to run each test again. GitHub also [runs four of the tests on its own computers](https://github.com/Glimorr/how-can-two-banks-settle-tokenized-assets-on-chain-without-revealing-their-balances-to-each-other/actions): the recount, the six local versions, a new Canton network and the two chains. [PROTOCOL.md](PROTOCOL.md) is the plan written before the final runs. [PROTOCOL-ADDENDUM.md](PROTOCOL-ADDENDUM.md) is the second plan, for Canton, the five failures and the operator's view. [PROTOCOL-ADDENDUM-2.md](PROTOCOL-ADDENDUM-2.md) is the third, for Paladin. [PROTOCOL-ADDENDUM-3.md](PROTOCOL-ADDENDUM-3.md) is the fourth, for my last testnet trades. [PROTOCOL-ADDENDUM-4.md](PROTOCOL-ADDENDUM-4.md) is the fifth, for the two chains. The last four have a [public timestamp](timestamps). [CHANGES.md](CHANGES.md) lists what changed after them.

| Folder | What is inside |
|---|---|
| `evidence/ethereum` | 112 balance requests at one Ethereum block and 22 simulated failed transfers at another, two providers |
| `evidence/local` | Two runs of the six versions, 44 results each |
| `evidence/failures` | Two runs of five failures on two contracts |
| `evidence/canton` | Three runs on a new Canton network each, with everything Bank B's node returned |
| `evidence/paladin` | Two runs on a three-node Paladin network, with everything Bank B's node returned and every public transaction |
| `evidence/rayls-network` | Two runs on a three-bank Rayls demo network, every Hub transaction, and the operator's lists |
| `evidence/enygma-code` | Four runs of Rayls' public Enygma code |
| `evidence/public-testnet` | Every private swap offer, acceptance and cancellation at the testnet vault |
| `evidence/own-testnet-trades` | My own trades on that testnet, two runs, with every raw transaction and what both pages showed |
| `evidence/two-chains` | Two runs of the open protocol under Prividium Connect, with every transaction on Bank B's chain and on the local Ethereum |
| `scripts` | The code for each test |

## Limits

- The Ethereum check covers addresses seen in recent transfers, not every holder.
- The search on the Rayls network looks for readable numbers. It does not try to break the encryption.
- In that demo the three banks run separate nodes but sign with the same test key. The test shows what each node received. It does not test how banks keep their keys apart.
- The encryption in the local test is a stand-in for the live Zama service.
- The Canton test uses my own contract on Canton's open-source edition. It shows how the ledger shares data and not how a named product behaves.
- The two-chain test uses the open protocol in its public demo. It is not a test of the Prividium Connect product or of a bank's private chain.
- Prividium's own access rules and Solana Confidential Balances were compared from their documentation and were not run.

## Sources

[Rayls private DvP](https://docs.rayls.com/docs/enygma-private-dvp?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) · [Rayls auditing](https://docs.rayls.com/docs/auditing?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) · [Enygma code](https://github.com/raylsnetwork/enygma) · [What is Rayls](https://www.rayls.com/what-is-rayls?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=glimor) · [Canton privacy model](https://docs.canton.network/overview/learn/privacy-model) · [Canton token standard](https://docs.canton.network/overview/reference/cip-0056) · [Paladin bond tutorial](https://lfdt-paladin.github.io/paladin/head/tutorials/bond-issuance) · [Prividium architecture](https://docs.prividium.com/getting-started/introduction/prividium-architecture) · [Prividium Connect](https://prividium.com/newsroom/introducing-prividium-connect) · [ZKsync Private Atomic Interop](https://github.com/matter-labs/era-contracts/blob/c30c8d74cc4feb4fe0d655dba15fe0df1762dcfa/docs/atomic-interop/README.md) · [Solana confidential settlement](https://solana.com/developers/docs/defi/confidential-settlement) · [ERC-7984](https://www.zama.org/erc-7984) · [EIP-6093](https://eips.ethereum.org/EIPS/eip-6093) · [SUERF note on Project Agorá, 10 September 2026](https://www.suerf.org/publications/suerf-policy-notes-and-briefs/privacy-in-wholesale-cross-border-payments-assessing-project-agora/) · [BIS real-value testing](https://www.bis.org/project/agora) · [DTCC, 15 July 2026](https://www.dtcc.com/press-releases/2026/dtcc-turns-tokenization-into-reality) · [Lloyds and Archax, 7 January 2026](https://www.marketsmedia.com/lloyds-bank-makes-first-gilt-purchase-with-tokenised-deposits/) · [Ledger Insights on Prividium Connect, 10 November 2026](https://www.ledgerinsights.com/prividium-connect-launches-to-link-private-institutional-blockchains-without-a-bridge/)
