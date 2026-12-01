// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

interface IERC20V {
    function transfer(address to, uint256 amount) external returns (bool);
    function approve(address spender, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

interface IMiniAMM {
    function spotPrice() external view returns (uint256);
    function swapAForB(uint256 amountIn) external returns (uint256);
    function swapBForA(uint256 amountIn) external returns (uint256);
}

/// @title AgentVault — custody + ON-CHAIN risk limits for the trading agent.
/// @notice The agent can only trade through this vault. The vault enforces:
///         - a per-trade cap (denominated in tokenB value),
///         - a daily traded-value cap (resets every 24h),
///         - a stop-loss: if vault equity falls `stopLossBps` below its start
///           value, the vault halts and the agent can no longer trade.
///         The owner (human) can pause/resume and withdraw at any time.
contract AgentVault {
    IERC20V public immutable tokenA;
    IERC20V public immutable tokenB;
    IMiniAMM public immutable amm;

    address public immutable owner;
    address public agent;

    uint256 public maxTradeB;      // max value of one trade, in tokenB (18 dec)
    uint256 public dailyCapB;      // max traded value per day, in tokenB
    uint256 public stopLossBps;    // e.g. 1000 = halt at -10% equity

    uint256 public startEquityB;   // equity snapshot when risk clock starts
    uint256 public tradedTodayB;
    uint256 public currentDay;
    bool public halted;
    bool public paused;

    event TradeExecuted(bool buyA, uint256 amountIn, uint256 amountOut, uint256 equityB);
    event Halted(uint256 equityB, uint256 startEquityB);
    event AgentSet(address agent);
    event RiskParamsSet(uint256 maxTradeB, uint256 dailyCapB, uint256 stopLossBps);

    constructor(address _tokenA, address _tokenB, address _amm, address _agent,
                uint256 _maxTradeB, uint256 _dailyCapB, uint256 _stopLossBps) {
        tokenA = IERC20V(_tokenA);
        tokenB = IERC20V(_tokenB);
        amm = IMiniAMM(_amm);
        owner = msg.sender;
        agent = _agent;
        maxTradeB = _maxTradeB;
        dailyCapB = _dailyCapB;
        stopLossBps = _stopLossBps;
    }

    modifier onlyOwner() { require(msg.sender == owner, "not owner"); _; }
    modifier onlyAgent() { require(msg.sender == agent, "not agent"); _; }

    function setAgent(address _agent) external onlyOwner { agent = _agent; emit AgentSet(_agent); }

    function setRiskParams(uint256 _maxTradeB, uint256 _dailyCapB, uint256 _stopLossBps) external onlyOwner {
        maxTradeB = _maxTradeB; dailyCapB = _dailyCapB; stopLossBps = _stopLossBps;
        emit RiskParamsSet(_maxTradeB, _dailyCapB, _stopLossBps);
    }

    function setPaused(bool _paused) external onlyOwner { paused = _paused; }

    /// @notice Snapshot current equity as the stop-loss reference point.
    function startRiskClock() external onlyOwner {
        startEquityB = equityB();
        halted = false;
        tradedTodayB = 0;
        currentDay = block.timestamp / 1 days;
    }

    /// @notice Vault equity in tokenB terms: tokenB balance + tokenA valued at AMM spot.
    function equityB() public view returns (uint256) {
        uint256 aBal = tokenA.balanceOf(address(this));
        uint256 aValue = (aBal * amm.spotPrice()) / 1e18;
        return tokenB.balanceOf(address(this)) + aValue;
    }

    function _checkRisk(uint256 tradeValueB) internal {
        require(!paused, "paused");
        require(!halted, "halted: stop-loss");
        require(tradeValueB <= maxTradeB, "trade exceeds per-trade cap");
        uint256 today = block.timestamp / 1 days;
        if (today != currentDay) { currentDay = today; tradedTodayB = 0; }
        require(tradedTodayB + tradeValueB <= dailyCapB, "daily cap exceeded");
        if (startEquityB > 0) {
            uint256 eq = equityB();
            if (eq * 10000 < startEquityB * (10000 - stopLossBps)) {
                halted = true;
                emit Halted(eq, startEquityB);
                revert("stop-loss triggered");
            }
        }
        tradedTodayB += tradeValueB;
    }

    /// @notice Buy tokenA with `amountB` of tokenB (agent only, risk-checked).
    function buyA(uint256 amountB) external onlyAgent returns (uint256 out) {
        _checkRisk(amountB);
        require(tokenB.approve(address(amm), amountB), "approve");
        out = amm.swapBForA(amountB);
        emit TradeExecuted(true, amountB, out, equityB());
    }

    /// @notice Sell `amountA` of tokenA for tokenB (agent only, risk-checked).
    function sellA(uint256 amountA) external onlyAgent returns (uint256 out) {
        uint256 valueB = (amountA * amm.spotPrice()) / 1e18;
        _checkRisk(valueB);
        require(tokenA.approve(address(amm), amountA), "approve");
        out = amm.swapAForB(amountA);
        emit TradeExecuted(false, amountA, out, equityB());
    }

    function withdraw(address token, address to, uint256 amount) external onlyOwner {
        require(IERC20V(token).transfer(to, amount), "withdraw");
    }
}
