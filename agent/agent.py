"""Megicula Sentinel — AI agent trader for HSK Chain (Track 1: AI Agent Trading).

Strategy: mean-reversion against its own EMA of the AMM spot price.
  - spot < EMA * (1 - band)  -> BUY  tokenA (undervalued)
  - spot > EMA * (1 + band)  -> SELL tokenA (overvalued)
Every trade is executed THROUGH AgentVault, so per-trade cap, daily cap and
the stop-loss are enforced on-chain — the agent cannot exceed them even if
its own logic misbehaves.

Conversational interface (stdin, one command per line):
  status                 show price, EMA, position, equity, PnL
  set size <pct>         trade size as % of vault equity (e.g. set size 5)
  set band <bps>         reversion band in basis points (e.g. set band 150)
  pause / resume         halt / resume trading (agent-side switch)
  quit                   stop the agent

Run:
  ~/workspace/zayro/venv/bin/python agent/agent.py [--cycles N]
Reads deployments.json (or deployments.local.json when HSK_RPC_URL is local).
"""
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import chain

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E18 = 10 ** 18

CFG = {
    "poll_seconds": 6,
    "ema_alpha": 0.25,
    "band_bps": 120,        # trade when spot deviates >1.2% from EMA
    "trade_pct": 6,         # each trade ~6% of vault equity
    "max_position_pct": 60, # do not let tokenA exceed 60% of equity
}

state = {"paused": False, "running": True, "ema": None, "start_equity": None, "trades": 0}


def load_deployments():
    local = os.path.join(ROOT, "deployments.local.json")
    if ("127.0.0.1" in chain.RPC_URL or "localhost" in chain.RPC_URL) and os.path.exists(local):
        path = local
    else:
        path = os.path.join(ROOT, "deployments.json")
    with open(path) as f:
        return json.load(f)


def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(os.path.join(ROOT, "agent", "run.log"), "a") as f:
        f.write(line + "\n")


def read_state(dep):
    amm = dep["contracts"]["amm"]
    vault = dep["contracts"]["vault"]
    a_addr, b_addr = dep["contracts"]["mHSK"], dep["contracts"]["mUSD"]
    spot = chain.call_uint(amm, "spotPrice()") / E18
    a_bal = chain.call_uint(a_addr, "balanceOf(address)", ["address"], [vault]) / E18
    b_bal = chain.call_uint(b_addr, "balanceOf(address)", ["address"], [vault]) / E18
    equity = chain.call_uint(vault, "equityB()") / E18
    halted = chain.call_uint(vault, "halted()") == 1
    return spot, a_bal, b_bal, equity, halted


def status_line(dep):
    spot, a_bal, b_bal, equity, halted = read_state(dep)
    pnl = 0.0 if state["start_equity"] is None else (equity / state["start_equity"] - 1) * 100
    return (f"spot {spot:.4f} mUSD/mHSK | EMA {state['ema']:.4f} | vault: {a_bal:.2f} mHSK + "
            f"{b_bal:.2f} mUSD | equity {equity:.2f} mUSD | PnL {pnl:+.2f}% | "
            f"trades {state['trades']} | halted={halted} paused={state['paused']}")


def _reason(e):
    s = str(e)
    for tag in ("daily cap exceeded", "trade exceeds per-trade cap", "stop-loss triggered",
                "halted: stop-loss", "paused", "position limit"):
        if tag in s:
            return tag
    return s[:120]


def command_loop(dep):
    while state["running"]:
        try:
            raw = input()
        except EOFError:
            return
        parts = raw.strip().split()
        if not parts:
            continue
        cmd = parts[0].lower()
        if cmd == "status":
            log("STATUS " + status_line(dep))
        elif cmd == "set" and len(parts) == 3 and parts[1] == "size":
            CFG["trade_pct"] = float(parts[2])
            log(f"CONFIG trade size set to {CFG['trade_pct']}% of equity")
        elif cmd == "set" and len(parts) == 3 and parts[1] == "band":
            CFG["band_bps"] = int(parts[2])
            log(f"CONFIG reversion band set to {CFG['band_bps']} bps")
        elif cmd == "pause":
            state["paused"] = True
            log("CONFIG agent paused by operator")
        elif cmd == "resume":
            state["paused"] = False
            log("CONFIG agent resumed by operator")
        elif cmd == "quit":
            state["running"] = False
            log("agent stopping (operator quit)")
        else:
            log(f"unknown command: {raw!r} (try: status | set size <pct> | set band <bps> | pause | resume | quit)")


def main():
    cycles = None
    if "--cycles" in sys.argv:
        cycles = int(sys.argv[sys.argv.index("--cycles") + 1])
    dep = load_deployments()
    with open(os.path.join(ROOT, ".keys", "burner.json")) as f:
        key = json.load(f)["private_key"]
    vault = dep["contracts"]["vault"]

    log(f"Megicula Sentinel starting | vault {vault} | rpc {chain.RPC_URL}")
    spot, _, _, equity, _ = read_state(dep)
    state["ema"] = spot
    state["start_equity"] = equity
    log("INIT " + status_line(dep))

    threading.Thread(target=command_loop, args=(dep,), daemon=True).start()

    n = 0
    while state["running"] and (cycles is None or n < cycles):
        n += 1
        try:
            spot, a_bal, b_bal, equity, halted = read_state(dep)
        except Exception as e:
            log(f"read error: {e}")
            time.sleep(CFG["poll_seconds"])
            continue
        state["ema"] = CFG["ema_alpha"] * spot + (1 - CFG["ema_alpha"]) * state["ema"]
        ema = state["ema"]
        band = CFG["band_bps"] / 10000
        log(f"tick {n}: spot {spot:.4f} ema {ema:.4f} equity {equity:.2f} mUSD")

        if not state["paused"] and not halted:
            trade_value = equity * CFG["trade_pct"] / 100
            if spot < ema * (1 - band):
                pos_frac = (a_bal * spot) / equity if equity > 0 else 0
                if pos_frac < CFG["max_position_pct"] / 100:
                    amt = int(trade_value * E18)
                    log(f"SIGNAL buy: spot {spot:.4f} is {(ema / spot - 1) * 100:.2f}% below EMA -> buyA {trade_value:.2f} mUSD")
                    try:
                        h = chain.send_and_wait(key, vault, chain.encode_call("buyA(uint256)", ["uint256"], [amt]))
                        state["trades"] += 1
                        log(f"TRADE buy confirmed {h}")
                    except Exception as e:
                        log(f"BLOCKED by AgentVault risk limits: {_reason(e)} — agent stands down, no trade placed")
                else:
                    log("SIGNAL buy skipped: position limit reached")
            elif spot > ema * (1 + band):
                if a_bal > 0:
                    sell_value = min(trade_value, a_bal * spot)
                    amt = int(sell_value / spot * E18)
                    if amt > 0:
                        log(f"SIGNAL sell: spot {spot:.4f} is {(spot / ema - 1) * 100:.2f}% above EMA -> sellA {sell_value / spot:.4f} mHSK")
                        try:
                            h = chain.send_and_wait(key, vault, chain.encode_call("sellA(uint256)", ["uint256"], [amt]))
                            state["trades"] += 1
                            log(f"TRADE sell confirmed {h}")
                        except Exception as e:
                            log(f"BLOCKED by AgentVault risk limits: {_reason(e)} — agent stands down, no trade placed")
                else:
                    log("SIGNAL sell skipped: no mHSK position")
        time.sleep(CFG["poll_seconds"])

    log("FINAL " + status_line(dep))
    sys.stdout.flush()
    os._exit(0)  # avoid stdin daemon-thread shutdown noise after operator quit


if __name__ == "__main__":
    main()
