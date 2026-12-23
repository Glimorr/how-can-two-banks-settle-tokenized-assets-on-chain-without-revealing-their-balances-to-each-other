// SPDX-License-Identifier: MIT
pragma solidity ^0.8.27;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {ERC7984} from "@openzeppelin/confidential-contracts/token/ERC7984/ERC7984.sol";
import {FHE, euint64, ebool} from "@fhevm/solidity/lib/FHE.sol";
import {ZamaEthereumConfig} from "@fhevm/solidity/config/ZamaConfig.sol";

// Test tokens written for this experiment. They stand for a design, not for a named product.

/// Design 1. Standard token. Anyone can read a balance.
contract OpenCash is ERC20 {
    constructor() ERC20("Cash", "CASH") {}
    function mint(address to, uint256 value) external { _mint(to, value); }
}

/// Design 2. Balance lookups are refused unless the holder asks. Transfer errors are the OpenZeppelin defaults.
contract BlockedCash is ERC20 {
    error BalanceReadDenied();
    constructor() ERC20("Cash", "CASH") {}
    function mint(address to, uint256 value) external { _mint(to, value); }
    function balanceOf(address account) public view virtual override returns (uint256) {
        if (msg.sender != account) revert BalanceReadDenied();
        return super.balanceOf(account);
    }
}

/// Design 2 with fix A. The failure message carries no number.
contract QuietCash is BlockedCash {
    error TransferNotPossible();
    function _update(address from, address to, uint256 value) internal override {
        if (from != address(0) && ERC20.balanceOf(from) < value) revert TransferNotPossible();
        super._update(from, to, value);
    }
}

/// Design 3. Encrypted balances (OpenZeppelin ERC-7984).
contract EncryptedCash is ZamaEthereumConfig, ERC7984 {
    constructor() ERC7984("Cash", "CASH", "") {}
    function mint(address to, uint64 value) external {
        euint64 v = FHE.asEuint64(value);
        FHE.allowThis(v);
        _mint(to, v);
    }
}

contract Bond is ERC721 {
    constructor() ERC721("Bond", "BOND") {}
    function mint(address to, uint256 id) external { _mint(to, id); }
}

/// The buyer's cash is pulled only when the trade settles.
contract PayOnSettlement {
    struct Trade { address buyer; address seller; uint256 id; uint256 price; bool buyerAgreed; bool sellerAgreed; bool done; }
    mapping(uint256 => Trade) internal trades;
    ERC20 public immutable cash;
    Bond public immutable bond;
    constructor(ERC20 c, Bond b) { cash = c; bond = b; }

    function agree(uint256 k, address buyer, address seller, uint256 id, uint256 price) external {
        Trade storage t = trades[k];
        if (t.buyer == address(0)) { t.buyer = buyer; t.seller = seller; t.id = id; t.price = price; }
        require(t.buyer == buyer && t.seller == seller && t.id == id && t.price == price, "terms differ");
        if (msg.sender == buyer) t.buyerAgreed = true;
        else if (msg.sender == seller) t.sellerAgreed = true;
        else revert("not a party");
    }
    function settle(uint256 k) external {
        Trade storage t = trades[k];
        require(t.buyerAgreed && t.sellerAgreed && !t.done, "not ready");
        require(msg.sender == t.buyer || msg.sender == t.seller, "not a party");
        t.done = true;
        cash.transferFrom(t.buyer, t.seller, t.price);
        bond.transferFrom(t.seller, t.buyer, t.id);
    }
}

/// Fix B. Each bank locks its own side first. Settlement only touches what is locked.
contract LockFirst {
    struct Trade { address buyer; address seller; uint256 id; uint256 price; bool cashLocked; bool bondLocked; bool done; }
    mapping(uint256 => Trade) internal trades;
    ERC20 public immutable cash;
    Bond public immutable bond;
    error CashNotLocked();
    constructor(ERC20 c, Bond b) { cash = c; bond = b; }

    function lockBond(uint256 k, address buyer, uint256 id, uint256 price) external {
        require(trades[k].seller == address(0), "exists");
        trades[k] = Trade(buyer, msg.sender, id, price, false, true, false);
        bond.transferFrom(msg.sender, address(this), id);
    }
    function lockCash(uint256 k, uint256 price) external {
        Trade storage t = trades[k];
        require(msg.sender == t.buyer && price == t.price && !t.cashLocked, "not allowed");
        t.cashLocked = true;
        cash.transferFrom(msg.sender, address(this), price);
    }
    function settle(uint256 k) external {
        Trade storage t = trades[k];
        require(msg.sender == t.buyer || msg.sender == t.seller, "not a party");
        if (!t.cashLocked) revert CashNotLocked();
        require(t.bondLocked && !t.done, "not ready");
        t.done = true;
        cash.transfer(t.seller, t.price);
        bond.transferFrom(address(this), t.buyer, t.id);
    }
    /// The seller takes the bond back when the cash never arrives.
    function cancel(uint256 k) external {
        Trade storage t = trades[k];
        require(msg.sender == t.seller && !t.cashLocked && !t.done, "not allowed");
        t.done = true;
        bond.transferFrom(address(this), t.seller, t.id);
    }
}

/// Encrypted cash, settled without a funding check.
contract EncryptedPayOnSettlement is ZamaEthereumConfig {
    EncryptedCash public immutable cash;
    Bond public immutable bond;
    constructor(EncryptedCash c, Bond b) { cash = c; bond = b; }
    function settle(address buyer, address seller, uint256 id, uint64 price) external {
        euint64 p = FHE.asEuint64(price);
        FHE.allowTransient(p, address(cash));
        cash.confidentialTransferFrom(buyer, seller, p);
        bond.transferFrom(seller, buyer, id);
    }
}

/// Encrypted cash with fix B. The seller alone can read a yes or no funding flag, then delivers.
contract EncryptedLockFirst is ZamaEthereumConfig {
    struct Trade { address buyer; address seller; uint256 id; uint64 price; euint64 locked; ebool funded; bool done; }
    mapping(uint256 => Trade) internal trades;
    EncryptedCash public immutable cash;
    Bond public immutable bond;
    constructor(EncryptedCash c, Bond b) { cash = c; bond = b; }

    function lockCash(uint256 k, address seller, uint256 id, uint64 price) external {
        require(trades[k].buyer == address(0), "exists");
        euint64 p = FHE.asEuint64(price);
        FHE.allowTransient(p, address(cash));
        euint64 locked = cash.confidentialTransferFrom(msg.sender, address(this), p);
        ebool funded = FHE.eq(locked, p);
        FHE.allowThis(locked);
        FHE.allowThis(funded);
        FHE.allow(funded, seller);
        trades[k] = Trade(msg.sender, seller, id, price, locked, funded, false);
    }
    function fundedFlag(uint256 k) external view returns (ebool) { return trades[k].funded; }
    function deliver(uint256 k) external {
        Trade storage t = trades[k];
        require(msg.sender == t.seller && !t.done, "not allowed");
        t.done = true;
        FHE.allowTransient(t.locked, address(cash));
        cash.confidentialTransfer(t.seller, t.locked);
        bond.transferFrom(t.seller, t.buyer, t.id);
    }
}
