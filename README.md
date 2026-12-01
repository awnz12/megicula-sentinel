# Megicula Sentinel — Risk-Caged AI Trading Agent for HSK Chain

**HSK Chain Horizon Hackathon · Seoul — Track 1: AI Agent Trading**

An autonomous trading agent on **HSK Chain** whose risk limits live **on-chain**,
not in the agent's own code. The agent watches an AMM pool, trades a
mean-reversion strategy, and answers operator commands in plain language —
but every single trade must pass through **AgentVault**, a smart contract
that enforces a per-trade cap, a daily traded-value cap, and an equity
stop-loss. If the agent (or its operator) tries to break the rules, the
chain itself says no.

> The agent proposes. The vault disposes.

## Why this design

Most hackathon trading agents hold the keys and police themselves — one bug
or one bad prompt and the funds are gone. Megicula Sentinel separates the
two roles the way real trading desks do:

- **Agent (off-chain, Python)** — market watcher + strategist. Polls the
  pool spot price, maintains an EMA, and trades mean-reversion: buy when
  spot is below EMA by more than the band, sell when above. Exposes a
  conversational interface (`status`, `set size`, `set band`, `pause`,
  `resume`) so a human can inspect positions/PnL and retune risk live.
- **AgentVault (on-chain, Solidity)** — custody + hard risk cage. Only the
  designated agent address may trade, and only within:
  - `maxTradeB` — maximum value of a single trade (200 mUSD in the demo),
  - `dailyCapB` — maximum traded value per day (1,000 mUSD),
  - `stopLossBps` — if vault equity falls 10% below its reference snapshot,
    the vault halts permanently until the owner restarts the risk clock.
  The human owner can pause, re-parameterise, change the agent, or withdraw
  at any time. The agent can do none of those things.
- **MiniAMM (on-chain)** — a constant-product pool (x·y=k, 0.3% fee)
  standing in for an HSKSwap-style market on testnet, with mock assets
  mHSK / mUSD so the whole loop runs end-to-end with real transactions.

## Proof it works (recorded sessions, `demo/session.log`)

Two full live sessions were run against this exact code (local rehearsal
chain, chainId 133; the identical scripts deploy to HSK testnet — see
below):

- **Run 1:** 6 trades executed, equity 3,000 → 3,042 mUSD (+1.4% peak) —
  then the vault **rejected the 7th trade: "daily cap exceeded"**. The
  agent logged the block and stood down.
- **Run 2** (`demo/session.log`): 4 trades executed; the operator then
  raised trade size to 8% of equity mid-session — every following order
  (~235–242 mUSD) was **rejected on-chain: "trade exceeds per-trade cap"**.
  The vault overruled both the agent *and* its human operator.

That is the product: an AI trader that cannot talk its way past its own
risk limits, because the limits are not in its code.

## Quick start

Requirements: Python 3.12 with `eth_account` + `eth_abi` (no web3 needed),
Foundry for compiling, a wallet funded with test HSK.

```bash
# 1. Compile
forge build

# 2. Fund the deployer/agent wallet (testnet, chainId 133)
#    Official faucet: https://faucet.hskchain.net/faucet  ("Send Me 1 HSK")

# 3. Deploy tokens + AMM + vault, seed the pool, fund the vault, start the risk clock
python scripts/deploy.py            # writes deployments.json

# 4. (demo only) simulate external order flow so the market moves
python scripts/market_maker.py --cycles 20

# 5. Run the agent (conversational interface on stdin)
python agent/agent.py
#    > status
#    > set size 5
#    > set band 150
#    > pause
```

RPC and chain are set in `scripts/chain.py` (default
`https://testnet.hsk.xyz`, chainId 133; `HSK_RPC_URL` / `HSK_CHAIN_ID`
override for a local `anvil --chain-id 133` rehearsal).

## Layout

```
contracts/   MockERC20.sol · MiniAMM.sol · AgentVault.sol
agent/       agent.py — strategy + conversational interface (run.log inside)
scripts/     chain.py (JSON-RPC + offline signing) · deploy.py · market_maker.py
demo/        DEMO_SCRIPT.md · session.log (real recorded run) · demo video
```

## Testnet deployment status

- Deployment script is one command and was rehearsed end-to-end locally
  (deploy → seed → fund → trade → caps enforced).
- **LIVE on HSK Chain testnet (chainId 133)** — deployed 2 Dec 2026 from
  `0x58506d95D926A05A30775AB3F66EaAa106fb9bf7`; full details in
  `deployments.json`:
  - MockERC20 mHSK: [`0x9A55f4e496e9a05Ad09ceD2574A6671E647c90a6`](https://testnet-explorer.hskchain.net/address/0x9A55f4e496e9a05Ad09ceD2574A6671E647c90a6)
  - MockERC20 mUSD: [`0x4174B130e716451cF0Ba32581120123f7026C4C4`](https://testnet-explorer.hskchain.net/address/0x4174B130e716451cF0Ba32581120123f7026C4C4)
  - MiniAMM: [`0xC2f777E84fE20BD695f666751C42D352443090b1`](https://testnet-explorer.hskchain.net/address/0xC2f777E84fE20BD695f666751C42D352443090b1)
  - AgentVault: [`0xA9eB48D34d6a0Dd9D808A38E24EFe0f0FcF7C956`](https://testnet-explorer.hskchain.net/address/0xA9eB48D34d6a0Dd9D808A38E24EFe0f0FcF7C956)
  - Pool seeded 10,000 mHSK / 20,000 mUSD (spot 2.00); vault funded
    500 mHSK + 2,000 mUSD (equity 3,000 mUSD); risk clock started
    (startEquityB = 3,000 mUSD) — all verified on-chain.
- Per the hackathon rules, a **mainnet** deployment is only required for
  demo-selected / winning teams to claim a prize — that step (and its real
  gas cost) is a separate, deliberate decision after judging, not part of
  this submission.

## Honest limitations

- Strategy is deliberately simple (single-pool EMA mean-reversion); the
  contribution is the on-chain risk cage + agent/vault separation, not
  alpha. PnL in rehearsals ranged −1.4%…+1.4% — no profitability is claimed.
- Mock assets and a self-built AMM stand in for HSKSwap because a fresh
  testnet pool has no external liquidity; the agent talks to the pool
  through the same swap interface shape a real DEX uses.
- Agent and deployer share one key in this MVP; production would give the
  agent its own key with the vault as its only counterparty.

## License

MIT
