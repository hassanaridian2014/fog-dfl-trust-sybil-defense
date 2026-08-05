from __future__ import annotations
import hashlib
import json
from typing import Iterable, List, Tuple

def canonical_bytes(record: dict) -> bytes:
    return json.dumps(record, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")

def leaf_hash(record: dict) -> bytes:
    return hashlib.sha256(canonical_bytes(record)).digest()

def build_tree(records: Iterable[dict]) -> List[List[bytes]]:
    leaves = [leaf_hash(record) for record in records]
    if not leaves:
        raise ValueError("Cannot build a Merkle tree with zero records")
    levels = [leaves]
    while len(levels[-1]) > 1:
        current = list(levels[-1])
        if len(current) % 2:
            current.append(current[-1])
        levels.append([
            hashlib.sha256(current[i] + current[i + 1]).digest()
            for i in range(0, len(current), 2)
        ])
    return levels

def root_hex(records: Iterable[dict]) -> str:
    return "0x" + build_tree(records)[-1][0].hex()

def proof(records: List[dict], index: int) -> List[Tuple[str, bool]]:
    levels = build_tree(records)
    if index < 0 or index >= len(levels[0]):
        raise IndexError(index)
    result = []
    idx = index
    for level in levels[:-1]:
        padded = list(level)
        if len(padded) % 2:
            padded.append(padded[-1])
        sibling = idx - 1 if idx % 2 else idx + 1
        result.append(("0x" + padded[sibling].hex(), sibling < idx))
        idx //= 2
    return result

def verify(record: dict, path: List[Tuple[str, bool]], root: str) -> bool:
    value = leaf_hash(record)
    for sibling_hex, sibling_left in path:
        sibling = bytes.fromhex(sibling_hex.removeprefix("0x"))
        value = hashlib.sha256(sibling + value if sibling_left else value + sibling).digest()
    return "0x" + value.hex() == root
