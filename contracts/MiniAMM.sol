// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IERC20Mini {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

/// @title MiniAMM — constant-product AMM (x*y=k, 0.3% fee) standing in for an HSKSwap-style pool on testnet.
contract MiniAMM {
    IERC20Mini public immutable tokenA; // e.g. mHSK
    IERC20Mini public immutable tokenB; // e.g. mUSD
    uint256 public reserveA;
    uint256 public reserveB;

    event LiquidityAdded(address indexed provider, uint256 amountA, uint256 amountB);
    event Swap(address indexed trader, bool aToB, uint256 amountIn, uint256 amountOut);

    constructor(address _tokenA, address _tokenB) {
        tokenA = IERC20Mini(_tokenA);
        tokenB = IERC20Mini(_tokenB);
    }

    function addLiquidity(uint256 amountA, uint256 amountB) external {
        require(tokenA.transferFrom(msg.sender, address(this), amountA), "tf A");
        require(tokenB.transferFrom(msg.sender, address(this), amountB), "tf B");
        reserveA += amountA;
        reserveB += amountB;
        emit LiquidityAdded(msg.sender, amountA, amountB);
    }

    /// @notice Spot price of tokenA denominated in tokenB, scaled by 1e18.
    function spotPrice() public view returns (uint256) {
        require(reserveA > 0, "empty pool");
        return (reserveB * 1e18) / reserveA;
    }

    function quoteAForB(uint256 amountIn) public view returns (uint256) {
        return _quote(amountIn, reserveA, reserveB);
    }

    function quoteBForA(uint256 amountIn) public view returns (uint256) {
        return _quote(amountIn, reserveB, reserveA);
    }

    function _quote(uint256 amountIn, uint256 reserveIn, uint256 reserveOut) internal pure returns (uint256) {
        uint256 amountInWithFee = amountIn * 997;
        return (amountInWithFee * reserveOut) / (reserveIn * 1000 + amountInWithFee);
    }

    function swapAForB(uint256 amountIn) external returns (uint256 amountOut) {
        amountOut = quoteAForB(amountIn);
        require(amountOut > 0, "zero out");
        require(tokenA.transferFrom(msg.sender, address(this), amountIn), "tf in");
        reserveA += amountIn;
        reserveB -= amountOut;
        require(tokenB.transfer(msg.sender, amountOut), "tf out");
        emit Swap(msg.sender, true, amountIn, amountOut);
    }

    function swapBForA(uint256 amountIn) external returns (uint256 amountOut) {
        amountOut = quoteBForA(amountIn);
        require(amountOut > 0, "zero out");
        require(tokenB.transferFrom(msg.sender, address(this), amountIn), "tf in");
        reserveB += amountIn;
        reserveA -= amountOut;
        require(tokenA.transfer(msg.sender, amountOut), "tf out");
        emit Swap(msg.sender, false, amountIn, amountOut);
    }
}
