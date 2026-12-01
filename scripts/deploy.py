"""Deploy the Megicula Sentinel stack to HSK Chain testnet (chainId 133).

Usage:
  HSK_RPC_URL=https://testnet.hsk.xyz \
  ~/workspace/zayro/venv/bin/python scripts/deploy.py

Requires the burner wallet (project .keys/burner.json) to hold >= 0.02 tHSK.
Get test HSK from the official faucet: https://faucet.hskchain.net/faucet
("Send Me 1 HSK", one claim per address per 24h).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eth_abi import encode as abi_encode

import chain

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E18 = 10 ** 18


def artifact_bytecode(name):
    with open(os.path.join(ROOT, "out", f"{name}.sol", f"{name}.json")) as f:
        return json.load(f)["bytecode"]["object"]


def ctor(bytecode, types, values):
    return bytecode + abi_encode(types, values).hex()


def main():
    with open(os.path.join(ROOT, ".keys", "burner.json")) as f:
        key_data = json.load(f)
    key = key_data["private_key"]
    deployer = key_data["address"]

    bal = chain.balance(deployer)
    print(f"deployer {deployer}  balance {bal / E18:.4f} HSK  rpc {chain.RPC_URL}")
    if bal < 2 * 10 ** 16:
        print("ERROR: need >= 0.02 tHSK. Claim 1 HSK from https://faucet.hskchain.net/faucet")
        sys.exit(1)

    txs = {}

    print("deploying MockERC20 mHSK...")
    a_addr, txs["mHSK"] = chain.deploy_contract(
        key, ctor(artifact_bytecode("MockERC20"), ["string", "string"], ["Mock HSK", "mHSK"]))
    print("  mHSK:", a_addr)

    print("deploying MockERC20 mUSD...")
    b_addr, txs["mUSD"] = chain.deploy_contract(
        key, ctor(artifact_bytecode("MockERC20"), ["string", "string"], ["Mock USD", "mUSD"]))
    print("  mUSD:", b_addr)

    print("deploying MiniAMM...")
    amm_addr, txs["amm"] = chain.deploy_contract(
        key, ctor(artifact_bytecode("MiniAMM"), ["address", "address"], [a_addr, b_addr]))
    print("  AMM:", amm_addr)

    print("deploying AgentVault...")
    vault_addr, txs["vault"] = chain.deploy_contract(
        key, ctor(artifact_bytecode("AgentVault"),
                  ["address", "address", "address", "address", "uint256", "uint256", "uint256"],
                  [a_addr, b_addr, amm_addr, deployer, 200 * E18, 1000 * E18, 1000]))
    print("  Vault:", vault_addr)

    def send(to, sig, types, values, label):
        h = chain.send_and_wait(key, to, chain.encode_call(sig, types, values))
        print(f"  {label}: {h}")
        return h

    print("minting...")
    send(a_addr, "mint(address,uint256)", ["address", "uint256"], [deployer, 100_000 * E18], "mint mHSK")
    send(b_addr, "mint(address,uint256)", ["address", "uint256"], [deployer, 200_000 * E18], "mint mUSD")

    print("seeding pool 10,000 mHSK / 20,000 mUSD (spot 2.00)...")
    send(a_addr, "approve(address,uint256)", ["address", "uint256"], [amm_addr, 10_000 * E18], "approve A")
    send(b_addr, "approve(address,uint256)", ["address", "uint256"], [amm_addr, 20_000 * E18], "approve B")
    send(amm_addr, "addLiquidity(uint256,uint256)", ["uint256", "uint256"],
         [10_000 * E18, 20_000 * E18], "addLiquidity")

    print("funding vault 500 mHSK + 2,000 mUSD...")
    send(a_addr, "transfer(address,uint256)", ["address", "uint256"], [vault_addr, 500 * E18], "fund A")
    send(b_addr, "transfer(address,uint256)", ["address", "uint256"], [vault_addr, 2_000 * E18], "fund B")

    print("starting risk clock...")
    send(vault_addr, "startRiskClock()", [], [], "startRiskClock")

    spot = chain.call_uint(amm_addr, "spotPrice()")
    equity = chain.call_uint(vault_addr, "equityB()")
    print(f"spot = {spot / E18:.4f} mUSD/mHSK   vault equity = {equity / E18:.2f} mUSD")

    deployments = {
        "project": "Megicula Sentinel",
        "network": "HSK Chain Testnet",
        "chainId": chain.CHAIN_ID,
        "rpc": chain.RPC_URL,
        "explorer": "https://testnet-explorer.hskchain.net",
        "deployer": deployer,
        "agent": deployer,
        "contracts": {"mHSK": a_addr, "mUSD": b_addr, "amm": amm_addr, "vault": vault_addr},
        "deployTxs": txs,
        "riskParams": {"maxTradeB": "200 mUSD", "dailyCapB": "1000 mUSD", "stopLossBps": 1000},
    }
    out_name = "deployments.local.json" if "127.0.0.1" in chain.RPC_URL or "localhost" in chain.RPC_URL else "deployments.json"
    with open(os.path.join(ROOT, out_name), "w") as f:
        json.dump(deployments, f, indent=2)
    print("wrote", out_name)


if __name__ == "__main__":
    main()
