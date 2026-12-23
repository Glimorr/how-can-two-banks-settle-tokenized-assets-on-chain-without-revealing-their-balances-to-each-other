// SPDX-License-Identifier: MIT
pragma solidity ^0.8.27;
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {Bond} from "./Designs.sol";

// Two ways to settle the same trade, with a deadline and a cancel function. Written for this test, not a named product.
abstract contract SwapBase {
    enum S { None, Agreed, Settled, Cancelled }
    struct Trade { address buyer; address seller; uint256 id; uint256 price; uint256 deadline; bool a; bool b; S state; }
    mapping(uint256 => Trade) internal trades;
    ERC20 public immutable cash;
    Bond public immutable bond;
    error TermsDiffer(); error Expired(); error Cancelled(); error AlreadySettled(); error NotReady(); error CashNotLocked(); error NotAParty();
    constructor(ERC20 c, Bond b) { cash = c; bond = b; }
    modifier party(uint256 k) { if (msg.sender != trades[k].buyer && msg.sender != trades[k].seller) revert NotAParty(); _; }
    function _open(uint256 k, address buyer, address seller, uint256 id, uint256 price, uint256 deadline) internal returns (Trade storage t) {
        t = trades[k];
        if (t.state == S.None) { t.buyer = buyer; t.seller = seller; t.id = id; t.price = price; t.deadline = deadline; t.state = S.Agreed; }
        if (t.buyer != buyer || t.seller != seller || t.id != id || t.price != price || t.deadline != deadline) revert TermsDiffer();
        if (msg.sender != buyer && msg.sender != seller) revert NotAParty();
    }
    function _live(uint256 k) internal view returns (Trade storage t) {
        t = trades[k];
        if (t.state == S.Settled) revert AlreadySettled();
        if (t.state == S.Cancelled) revert Cancelled();
        if (block.timestamp > t.deadline) revert Expired();
    }
}
/// Cash and bond are pulled when the trade settles.
contract PullAtSettlement is SwapBase {
    constructor(ERC20 c, Bond b) SwapBase(c, b) {}
    function agree(uint256 k, address buyer, address seller, uint256 id, uint256 price, uint256 deadline) external {
        Trade storage t = _open(k, buyer, seller, id, price, deadline); if (msg.sender == buyer) t.a = true; else t.b = true;
    }
    function cancel(uint256 k) external party(k) { _live(k).state = S.Cancelled; }
    function settle(uint256 k) external party(k) {
        Trade storage t = _live(k); if (!t.a || !t.b) revert NotReady();
        t.state = S.Settled; cash.transferFrom(t.buyer, t.seller, t.price); bond.transferFrom(t.seller, t.buyer, t.id);
    }
}
/// Each bank locks exactly its side first. A cancelled or expired trade returns what was locked.
contract LockThenSwap is SwapBase {
    constructor(ERC20 c, Bond b) SwapBase(c, b) {}
    function lock(uint256 k, address buyer, address seller, uint256 id, uint256 price, uint256 deadline) external {
        Trade storage t = _open(k, buyer, seller, id, price, deadline); _live(k);
        if (msg.sender == buyer && !t.a) { t.a = true; cash.transferFrom(buyer, address(this), price); }
        else if (msg.sender == seller && !t.b) { t.b = true; bond.transferFrom(seller, address(this), id); }
    }
    function _return(Trade storage t) private {
        t.state = S.Cancelled; if (t.a) { t.a = false; cash.transfer(t.buyer, t.price); } if (t.b) { t.b = false; bond.transferFrom(address(this), t.seller, t.id); }
    }
    function cancel(uint256 k) external party(k) { _return(_live(k)); }
    function takeBack(uint256 k) external party(k) { Trade storage t = trades[k]; if (t.state != S.Agreed || block.timestamp <= t.deadline) revert NotReady(); _return(t); }
    function settle(uint256 k) external party(k) {
        Trade storage t = _live(k); if (!t.a) revert CashNotLocked(); if (!t.b) revert NotReady();
        t.state = S.Settled; cash.transfer(t.seller, t.price); bond.transferFrom(address(this), t.buyer, t.id);
    }
}
