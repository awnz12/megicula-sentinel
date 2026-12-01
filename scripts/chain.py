"""Minimal JSON-RPC + legacy-tx signing helper (eth_account / eth_abi only, no web3).

Proven pattern from this workspace: read state via JSON-RPC, sign offline,
broadcast the raw transaction. Works against any EVM RPC.
"""
import json
import os
import subprocess
import time

from eth_account import Account
from eth_abi import encode as abi_encode
from eth_utils import keccak, to_checksum_address

# Default: HSK Chain testnet (chainId 133). Override with HSK_RPC_URL / HSK_CHAIN_ID
# for a local anvil rehearsal (anvil --chain-id 133 keeps tx format identical).
RPC_URL = os.environ.get("HSK_RPC_URL", "https://testnet.hsk.xyz")
CHAIN_ID = int(os.environ.get("HSK_CHAIN_ID", "133"))


def rpc(method, params, url=RPC_URL):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    out = subprocess.run(
        ["curl", "-s", "-X", "POST", url, "-H", "Content-Type: application/json", "-d", payload],
        capture_output=True, text=True, timeout=30,
    )
    data = json.loads(out.stdout)
    if "error" in data:
        raise RuntimeError(f"RPC {method} error: {data['error']}")
    return data["result"]


def selector_of(signature):
    return "0x" + keccak(text=signature)[:4].hex()


def encode_call(signature, types, values):
    return selector_of(signature) + abi_encode(types, values).hex()


def call(to, data, url=RPC_URL):
    return rpc("eth_call", [{"to": to, "data": data}, "latest"], url)


def call_uint(to, signature, types=(), values=()):
    out = call(to, encode_call(signature, list(types), list(values)))
    return int(out, 16)


def send_tx(key, to, data, value=0, url=RPC_URL, gas=None, chain_id=CHAIN_ID):
    acct = Account.from_key(key)
    nonce = int(rpc("eth_getTransactionCount", [acct.address, "pending"], url), 16)
    gas_price = int(rpc("eth_gasPrice", [], url), 16)
    if gas is None:
        est = rpc("eth_estimateGas", [{"from": acct.address, "to": to, "data": data,
                                       "value": hex(value)}], url)
        gas = int(int(est, 16) * 1.3) + 5000
    tx = {
        "to": to_checksum_address(to), "data": bytes.fromhex(data[2:] if data.startswith("0x") else data),
        "value": value, "gas": gas, "gasPrice": gas_price,
        "nonce": nonce, "chainId": chain_id,
    }
    signed = Account.sign_transaction(tx, key)
    tx_hash = rpc("eth_sendRawTransaction", ["0x" + signed.raw_transaction.hex()], url)
    return tx_hash


def send_and_wait(key, to, data, value=0, url=RPC_URL, chain_id=CHAIN_ID):
    h = send_tx(key, to, data, value, url, chain_id=chain_id)
    wait_receipt(h, url)
    return h


def deploy_contract(key, bytecode, url=RPC_URL, chain_id=CHAIN_ID):
    acct = Account.from_key(key)
    nonce = int(rpc("eth_getTransactionCount", [acct.address, "pending"], url), 16)
    gas_price = int(rpc("eth_gasPrice", [], url), 16)
    est = rpc("eth_estimateGas", [{"from": acct.address, "data": bytecode}], url)
    gas = int(int(est, 16) * 1.3) + 10000
    tx = {"data": bytes.fromhex(bytecode[2:] if bytecode.startswith("0x") else bytecode),
          "value": 0, "gas": gas, "gasPrice": gas_price, "nonce": nonce, "chainId": chain_id}
    signed = Account.sign_transaction(tx, key)
    tx_hash = rpc("eth_sendRawTransaction", ["0x" + signed.raw_transaction.hex()], url)
    receipt = wait_receipt(tx_hash, url)
    return receipt["contractAddress"], tx_hash


def wait_receipt(tx_hash, url=RPC_URL, timeout=120):
    start = time.time()
    while time.time() - start < timeout:
        r = rpc("eth_getTransactionReceipt", [tx_hash], url)
        if r:
            if r.get("status") != "0x1":
                raise RuntimeError(f"tx {tx_hash} reverted")
            return r
        time.sleep(2)
    raise TimeoutError(f"tx {tx_hash} not mined in {timeout}s")


def balance(addr, url=RPC_URL):
    return int(rpc("eth_getBalance", [addr, "latest"], url), 16)
