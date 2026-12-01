"""Simulated external order flow for the demo market.

A real HSKSwap pool has other traders; on a fresh testnet pool there are
none, so this script plays the role of the market: it pushes the price
along a slow random walk around a drifting fair value by swapping directly
on MiniAMM from the deployer wallet. The agent under test trades only
through AgentVault; this flow is what its strategy reacts to.

Run: ~/workspace/zayro/venv/bin/python scripts/market_maker.py [--cycles N]
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E18 = 10 ** 18


def main():
    cycles = 40
    if "--cycles" in sys.argv:
        cycles = int(sys.argv[sys.argv.index("--cycles") + 1])
    local = os.path.join(ROOT, "deployments.local.json")
    path = local if ("127.0.0.1" in chain.RPC_URL or "localhost" in chain.RPC_URL) and os.path.exists(local) \
        else os.path.join(ROOT, "deployments.json")
    with open(path) as f:
        dep = json.load(f)
    with open(os.path.join(ROOT, ".keys", "burner.json")) as f:
        kd = json.load(f)
    key, me = kd["private_key"], kd["address"]
    amm = dep["contracts"]["amm"]
    a_addr, b_addr = dep["contracts"]["mHSK"], dep["contracts"]["mUSD"]

    # standing approvals for direct AMM swaps
    for tok in (a_addr, b_addr):
        chain.send_and_wait(key, tok, chain.encode_call(
            "approve(address,uint256)", ["address", "uint256"], [amm, 10 ** 30]))

    fair = chain.call_uint(amm, "spotPrice()") / E18
    print(f"[mm] fair value starts at {fair:.4f}", flush=True)
    for i in range(cycles):
        fair *= random.uniform(0.97, 1.03)  # fair value random walk
        spot = chain.call_uint(amm, "spotPrice()") / E18
        gap = fair / spot - 1
        size_b = random.uniform(150, 450)  # mUSD notional of the external flow
        try:
            if gap > 0.004:      # market buys mHSK -> price up toward fair
                h = chain.send_and_wait(key, amm, chain.encode_call(
                    "swapBForA(uint256)", ["uint256"], [int(size_b * E18)]))
                print(f"[mm] flow BUY {size_b:.0f} mUSD (fair {fair:.3f} > spot {spot:.3f}) {h[:14]}...", flush=True)
            elif gap < -0.004:   # market sells mHSK -> price down toward fair
                amt_a = size_b / spot
                h = chain.send_and_wait(key, amm, chain.encode_call(
                    "swapAForB(uint256)", ["uint256"], [int(amt_a * E18)]))
                print(f"[mm] flow SELL {amt_a:.1f} mHSK (fair {fair:.3f} < spot {spot:.3f}) {h[:14]}...", flush=True)
            else:
                print(f"[mm] no flow (spot {spot:.3f} ~= fair {fair:.3f})", flush=True)
        except Exception as e:
            print(f"[mm] flow error: {e}", flush=True)
        time.sleep(random.uniform(4, 8))
    print("[mm] done", flush=True)


if __name__ == "__main__":
    main()
