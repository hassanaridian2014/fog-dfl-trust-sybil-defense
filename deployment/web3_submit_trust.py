import os, json, time
from web3 import Web3

DECISION_CODE = {"trusted": 1, "suspicious": 2, "low_risk_sybil": 3, "high_risk_sybil": 4, "malicious": 5}
SEVERITY_CODE = {"trusted": 1, "suspicious": 2, "low_risk_sybil": 3, "high_risk_sybil": 4, "malicious": 5}

def b32(w3, text):
    if isinstance(text, bytes) and len(text) == 32:
        return text
    s = str(text)
    if s.startswith("0x") and len(s) == 66:
        return bytes.fromhex(s[2:])
    return w3.keccak(text=s)

def submit_trust(record, provider=None, contract_address=None, abi_path=None):
    provider = provider or os.getenv("WEB3_PROVIDER", "http://127.0.0.1:8545")
    contract_address = contract_address or os.getenv("CONTRACT_ADDRESS")
    abi_path = abi_path or os.getenv("ABI_PATH", "TrustContractABI.json")
    if not contract_address:
        return {"submitted": False, "reason": "CONTRACT_ADDRESS not set"}
    w3 = Web3(Web3.HTTPProvider(provider))
    with open(abi_path, "r", encoding="utf-8") as f:
        abi = json.load(f)
    contract = w3.eth.contract(address=w3.to_checksum_address(contract_address), abi=abi)
    acct = w3.eth.accounts[0]
    t0 = time.perf_counter()
    tx_hash = contract.functions.updateTrust(
        b32(w3, record["device_hash"]),
        b32(w3, record.get("fog_id", "fog_0")),
        int(float(record.get("trust_score", 0.0)) * 10000),
        int(record.get("severity_code", SEVERITY_CODE.get(record.get("trust_state", "suspicious"), 2))),
        b32(w3, record.get("merkle_root", "")),
        b32(w3, record.get("model_hash", "")),
        int(record.get("decision_code", DECISION_CODE.get(record.get("trust_state", "suspicious"), 2))),
    ).transact({"from": acct})
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return {
        "submitted": True,
        "tx_hash": receipt.transactionHash.hex(),
        "gas_used": int(receipt.gasUsed),
        "latency_ms": (time.perf_counter() - t0) * 1000.0,
    }
