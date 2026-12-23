package tests

// What can Bank B find about Bank A's balance in the public Enygma DvP code?
// Uses Rayls' own test helpers for the swap. Only the view of Bank B is new.
// W4_FUNDING=deposit: Bank A's other cash enters through a public deposit.
// W4_FUNDING=mint:    Bank A's other cash is a private mint from the issuer.

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/big"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/ethereum/go-ethereum/accounts/abi/bind"
	"github.com/ethereum/go-ethereum/common"
	"github.com/ethereum/go-ethereum/crypto"
	"github.com/raylsnetwork/enygma_dvp/src/core"
)

type w4Tx struct {
	Block uint64   `json:"block"`
	Hash  string   `json:"hash"`
	To    string   `json:"to"`
	Input string   `json:"input"`
	Logs  []string `json:"logs"`
}

func TestW4CounterpartyView(t *testing.T) {
	if !chainAvailable() || !serverAvailable("localhost:8081") {
		t.Fatal("start the stack first: make dvp-stack")
	}
	funding, out := os.Getenv("W4_FUNDING"), os.Getenv("W4_OUT")
	if (funding != "deposit" && funding != "mint") || out == "" {
		t.Fatal("set W4_FUNDING=deposit or mint, and W4_OUT")
	}
	unit := big.NewInt(1_000_000) // 6 decimals
	amt := func(n int64) *big.Int { return new(big.Int).Mul(big.NewInt(n), unit) }
	if dvpErc20Amount != amt(100).Int64() {
		t.Fatal("set dvpErc20Amount to 100000000 first, see README")
	}
	tc := newDvpTestContext(t)
	defer tc.client.Close()
	start, err := tc.client.BlockNumber(tc.ctx)
	if err != nil {
		t.Fatal(err)
	}
	bondID := int64(9001)
	if funding == "mint" {
		bondID = 9002
	}
	d := dvpSetupDeposits(t, tc, bondID) // Bank A locks a note of exactly 100, Bank B locks the bond
	rest := amt(8337)
	var restSalt, restCommit *big.Int

	if funding == "deposit" {
		ss, capsule, err := core.Encapsulate(d.aliceView.EncapsKey)
		if err != nil {
			t.Fatal(err)
		}
		sb, _ := core.DerivePaymentSalt(ss)
		restSalt = core.SaltBToField(sb)
		key, _ := core.DerivePaymentKey(ss)
		enc, err := core.EncryptPayload(key, big.NewInt(0), rest)
		if err != nil {
			t.Fatal(err)
		}
		restCommit, _ = core.Erc20CommitmentV2(d.aliceSpend.PublicKey, restSalt, rest, big.NewInt(0))
		tx, err := tc.erc20Token.Transact(tc.auth, "mint", tc.auth.From, amt(1_000_000))
		waitOK(t, tc.client, "mint", tx, err)
		tx, err = tc.erc20Token.Transact(tc.auth, "approve", tc.erc20VaultAddr, rest)
		waitOK(t, tc.client, "approve", tx, err)
		tx, err = tc.erc20Vault.Transact(tc.auth, "depositV2", []*big.Int{rest, d.aliceSpend.PublicKey, restSalt, big.NewInt(0)}, capsule, enc)
		waitOK(t, tc.client, "deposit of 8337", tx, err)
	} else {
		r := loadOnchainReceipts(t)
		dvpAddr := common.HexToAddress(r["EnygmaDvp"].ContractAddress)
		restSalt, err = core.RandomInField()
		if err != nil {
			t.Fatal(err)
		}
		m, err := tc.gnarkClient.Erc20PrivateMintProof(d.aliceSpend.PublicKey, restSalt, rest, big.NewInt(0), new(big.Int).SetBytes(dvpAddr.Bytes()))
		if err != nil {
			t.Fatal(err)
		}
		restCommit = m.Commitment()
		vault := registerMintOnlyVault(t, tc.client, tc.auth, tc.dvp, dvpAddr)
		tx, err := tc.dvp.Transact(tc.auth, "privateMint", vault, m.Commitment(), proofStringsToPrivateMint(t, m.Proof, m.ContractStatement()))
		waitOK(t, tc.client, "private mint of 8337", tx, err)
	}

	// Trade 1, both legs
	deadline := new(big.Int).Add(currentBlockTimestamp(t, tc.client), big.NewInt(3600))
	p := dvpGenerateProofs(t, tc, d, deadline)
	tx, err := tc.dvp.Transact(tc.auth, "submitPartialSettlement", p.aliceReceipt, big.NewInt(0), big.NewInt(0), deadline)
	waitOK(t, tc.client, "Bank A leg", tx, err)
	tx, err = tc.dvp.Transact(tc.auth, "submitPartialSettlement", p.bobReceipt, big.NewInt(1), big.NewInt(1), deadline)
	waitOK(t, tc.client, "Bank B leg", tx, err)
	settle, err := bind.WaitMined(tc.ctx, tc.client, tx)
	if err != nil {
		t.Fatal(err)
	}

	// Trade 2: Bank A holds 8337 and tries to prove 9000
	before, _ := tc.client.BlockNumber(tc.ctx)
	refusal := "a proof was made"
	if funding == "deposit" {
		mt := loadVaultMerkleTree(t, tc.client, tc.erc20VaultAddr, tc.merkleDepth)
		mp, err := mt.GenerateProof(restCommit)
		if err != nil {
			t.Fatal(err)
		}
		try := func(v *big.Int) error {
			_, err := tc.gnarkClient.DvPInitiatorProof(core.KeyPair{PrivateKey: d.aliceSpend.PrivateKey, PublicKey: d.aliceSpend.PublicKey}, restSalt, v, big.NewInt(0),
				d.bobSpend.PublicKey, d.bobView.EncapsKey, big.NewInt(1), big.NewInt(9100), big.NewInt(0), mp, tc.merkleDepth, vaultInt(tc.erc20VaultAddr), vaultInt(tc.erc721VaultAddr),
				core.DvPLegTerms{Deadline: deadline.Uint64()})
			return err
		}
		if err := try(rest); err != nil {
			t.Fatalf("control: the same note must prove its real value: %v", err)
		}
		if err := try(amt(9000)); err != nil {
			refusal = "no proof: " + strings.SplitN(err.Error(), "\n", 2)[0]
			if len(refusal) > 200 {
				refusal = refusal[:200]
			}
		} else {
			t.Error("9000 was proved from a note of 8337")
		}
	} else {
		refusal = "not run in this mode, see the deposit run"
	}
	after, _ := tc.client.BlockNumber(tc.ctx)

	// Bank B's search over every record on the shared chain
	watch := map[string]*big.Int{"trade 100": amt(100), "rest of A's cash 8337": rest, "A's cash before 8437": amt(8437), "unfunded 9000": amt(9000)}
	found := map[string][]string{}
	for k := range watch {
		found[k] = []string{}
	}
	var corpus []w4Tx
	noteSig := crypto.Keccak256Hash([]byte("EncryptedNote(uint256,uint256,bytes,bytes)"))
	opened, tried := []string{}, 0
	vaultABI := loadOnchainABI(t, "core/contracts/vaults/Erc20CoinVault.sol/Erc20CoinVault.json")
	for n := start + 1; n <= after; n++ {
		b, err := tc.client.BlockByNumber(tc.ctx, new(big.Int).SetUint64(n))
		if err != nil {
			t.Fatal(err)
		}
		for _, x := range b.Transactions() {
			r, err := tc.client.TransactionReceipt(tc.ctx, x.Hash())
			if err != nil {
				t.Fatal(err)
			}
			e := w4Tx{Block: n, Hash: x.Hash().Hex(), Input: hex.EncodeToString(x.Data())}
			if x.To() != nil {
				e.To = x.To().Hex()
			}
			for _, l := range r.Logs {
				s := l.Address.Hex() + ":"
				for _, tp := range l.Topics {
					s += hex.EncodeToString(tp[:]) + ","
				}
				e.Logs = append(e.Logs, s+hex.EncodeToString(l.Data))
				if len(l.Topics) > 0 && l.Topics[0] == noteSig {
					vals, err := vaultABI.Events["EncryptedNote"].Inputs.NonIndexed().Unpack(l.Data)
					if err == nil && len(vals) >= 2 {
						c1, ok1 := vals[len(vals)-2].([]byte)
						c2, ok2 := vals[len(vals)-1].([]byte)
						if ok1 && ok2 {
							tried++
							if ss, err := core.Decapsulate(d.bobView.DecapsKey, c1); err == nil {
								if k, err := core.DerivePaymentKey(ss); err == nil {
									if _, a, err := core.DecryptPayload(k, c2); err == nil {
										opened = append(opened, a.String())
									}
								}
							}
						}
					}
				}
			}
			text := e.Input + strings.Join(e.Logs, " ")
			for k, v := range watch {
				if strings.Contains(text, fmt.Sprintf("%064x", v)) {
					found[k] = append(found[k], fmt.Sprintf("block %d %s", n, e.Hash))
				}
			}
			corpus = append(corpus, e)
		}
	}
	// Control: Bank A opens its own notes with its own key
	ctlTried, ctlOpen := 0, []string{}
	_ = ctlTried
	for _, e := range corpus {
		for _, l := range e.Logs {
			if strings.Contains(l, hex.EncodeToString(noteSig[:])) {
				raw := l[strings.LastIndex(l, ",")+1:]
				data, _ := hex.DecodeString(raw)
				vals, err := vaultABI.Events["EncryptedNote"].Inputs.NonIndexed().Unpack(data)
				if err != nil {
					continue
				}
				if ss, err := core.Decapsulate(d.aliceView.DecapsKey, vals[len(vals)-2].([]byte)); err == nil {
					if k, err := core.DerivePaymentKey(ss); err == nil {
						if _, a, err := core.DecryptPayload(k, vals[len(vals)-1].([]byte)); err == nil {
							ctlOpen = append(ctlOpen, a.String())
						}
					}
				}
			}
		}
	}
	res := map[string]interface{}{"utc": time.Now().UTC().Format(time.RFC3339), "code": "raylsnetwork/enygma a2f3930b574609e384463b1510ef6755fcc4de03", "funding": funding, "blocks": []uint64{start + 1, after},
		"settledStatus": settle.Status, "settledTx": settle.TxHash.Hex(), "bankBSearch": found, "transactionsSearched": len(corpus), "notesTriedWithBankBKey": tried, "notesOpenedByBankB": opened, "notesOpenedByBankA": ctlOpen,
		"termsBankBDecrypts": d.erc20Amount.String(), "unfundedTrade": refusal, "blocksAddedByRefusal": after - before, "corpus": corpus}
	j, _ := json.MarshalIndent(res, "", " ")
	if err := os.WriteFile(out, j, 0o644); err != nil {
		t.Fatal(err)
	}
	t.Logf("found %v | B opened %v of %d | A opened %v | %s | extra blocks %d", found, opened, tried, ctlOpen, refusal, after-before)
}
