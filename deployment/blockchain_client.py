from __future__ import annotations
import json
import os
import time
from pathlib import Path
from typing import Optional

from web3 import Web3

ROOT = Path(__file__).resolve().parent

class BlockchainClient:
    def __init__(self):
        self.enabled = os.getenv("ENABLE_WEB3", "0") == "1"
        self.w3 = None
        self.contract = None
        self.account = None
        if not self.enabled:
            return
        provider = os.getenv("WEB3_PROVIDER", "http://127.0.0.1:8545")
        self.w3 = Web3(Web3.HTTPProvider(provider, request_kwargs={"timeout": 30}))
        if not self.w3.is_connected():
            raise ConnectionError(f"Cannot connect to Web3 provider {provider}")
        address_path = ROOT / os.getenv("CONTRACT_ADDRESS_FILE", "contract_address.txt")
        abi_path = ROOT / os.getenv("CONTRACT_ABI_FILE", "TrustContractABI.json")
        if not address_path.exists() or not abi_path.exists():
            raise FileNotFoundError(
                "Contract files missing. Run `bash start_deployment.sh` or the Hardhat deploy service."
            )
        address = Web3.to_checksum_address(address_path.read_text(encoding="utf-8").strip())
        abi = json.loads(abi_path.read_text(encoding="utf-8"))
        self.contract = self.w3.eth.contract(address=address, abi=abi)
        account_index = int(os.getenv("WEB3_ACCOUNT_INDEX", "0"))
        self.account = self.w3.eth.accounts[account_index]

    @staticmethod
    def b32(text: str) -> bytes:
        return Web3.keccak(text=str(text))

    def _receipt(self, transaction_hash, started: float) -> dict:
        receipt = self.w3.eth.wait_for_transaction_receipt(transaction_hash, timeout=120)
        return {
            "tx_hash": receipt.transactionHash.hex(),
            "gas_used": int(receipt.gasUsed),
            "block_number": int(receipt.blockNumber),
            "blockchain_latency_ms": (time.perf_counter() - started) * 1000.0,
            "tx_status": int(receipt.status),
        }

    def ensure_device_binding(self, device_id: str) -> Optional[dict]:
        if not self.enabled:
            return None
        device_hash = self.b32(device_id)
        current = self.contract.functions.deviceFog(device_hash).call()
        if int(current, 16) != 0:
            return None
        started = time.perf_counter()
        tx = self.contract.functions.bindDevice(device_hash, self.account).transact(
            {"from": self.account}
        )
        return self._receipt(tx, started)

    def update_trust(
        self, device_id: str, fog_id: str, trust_score: float,
        trust_state_code: int, merkle_root: str, model_hash: str
    ) -> Optional[dict]:
        if not self.enabled:
            return None
        self.ensure_device_binding(device_id)
        started = time.perf_counter()
        tx = self.contract.functions.updateTrust(
            self.b32(device_id),
            self.b32(fog_id),
            int(round(max(0.0, min(1.0, trust_score)) * 10000)),
            int(trust_state_code),
            bytes.fromhex(merkle_root.removeprefix("0x")),
            bytes.fromhex(model_hash.removeprefix("0x")[:64].ljust(64, "0")),
        ).transact({"from": self.account})
        return self._receipt(tx, started)

    def anchor_batch(self, merkle_root: str, model_hash: str, count: int) -> Optional[dict]:
        if not self.enabled:
            return None
        started = time.perf_counter()
        tx = self.contract.functions.anchorBatch(
            bytes.fromhex(merkle_root.removeprefix("0x")),
            bytes.fromhex(model_hash.removeprefix("0x")[:64].ljust(64, "0")),
            int(count),
        ).transact({"from": self.account})
        return self._receipt(tx, started)
