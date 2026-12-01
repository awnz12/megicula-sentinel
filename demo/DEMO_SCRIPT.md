# Demo video script — Megicula Sentinel (target ≤ 3 minutes)

All footage is from real runs of the code in this repo (`demo/session.log`
is the unedited agent log of Run 2).

**0:00–0:15 — Title + problem**
"AI trading agents hold the keys and police themselves. One bug, one bad
prompt — funds gone. Megicula Sentinel puts the risk limits on-chain."

**0:15–0:40 — Architecture (show README diagram section)**
Three contracts on HSK Chain: MiniAMM (the market), AgentVault (custody +
risk cage), mock assets. The Python agent can only trade through the
vault. Vault enforces: 200 mUSD per-trade cap, 1,000 mUSD daily cap,
−10% stop-loss halt.

**0:40–1:20 — Live trading (terminal, session log lines)**
Agent starts: vault 500 mHSK + 2,000 mUSD, equity 3,000 mUSD.
Market flow pushes price down → agent buys the dip (tx hash on screen).
Price rebounds → agent sells. Operator asks `status` — position and PnL
in plain language.

**1:20–2:10 — The cage bites (the point of the project)**
Operator raises trade size to 8% of equity. Agent tries to buy 235 mUSD —
**the vault reverts: "trade exceeds per-trade cap."** Again. And again.
The chain overruled both the AI and its human. (Run 1 footage/log: the
daily cap firing the same way after 6 good trades, +1.4% peak equity.)

**2:10–2:45 — Conversational control + close**
`status` shows the agent stood down safely — funds intact, no rule broken.
"The agent proposes. The vault disposes. Megicula Sentinel — an AI trader
that can't talk its way past its own risk limits. Built on HSK Chain."
