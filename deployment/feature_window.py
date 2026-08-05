from __future__ import annotations
from collections import defaultdict, deque
import math
from typing import Dict, List, Optional

FEATURES = [
    "sent_total", "received_total", "protocol_diversity", "message_burstiness",
    "mqtt_ratio", "discovery_ratio", "protocol_entropy", "unique_peers",
    "dominant_protocol_ratio", "avg_latency", "latency_spike_ratio",
    "avg_msg_size", "avg_energy", "energy_variance", "avg_enr_similarity",
    "peer_overlap_ratio",
]

def _entropy(values: List[str]) -> float:
    if not values:
        return 0.0
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    total = float(len(values))
    return -sum((count / total) * math.log(count / total + 1e-12) for count in counts.values())

class WindowFeatureExtractor:
    """Converts raw Cooja/MQTT packet events into the same 16 runtime features."""

    def __init__(self, window_events: int = 7):
        if window_events < 2:
            raise ValueError("window_events must be >= 2")
        self.window_events = int(window_events)
        self.buffers: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=self.window_events)
        )

    def add(self, event: dict) -> Optional[dict]:
        if all(name in event for name in FEATURES):
            return {**event, **{name: float(event[name]) for name in FEATURES}}
        device_id = str(event.get("device_id", ""))
        if not device_id:
            raise ValueError("Raw event missing device_id")
        self.buffers[device_id].append(dict(event))
        if len(self.buffers[device_id]) < self.window_events:
            return None
        events = list(self.buffers[device_id])
        protocols = [str(e.get("protocol", "other")).lower() for e in events]
        directions = [str(e.get("direction", "sent")).lower() for e in events]
        peers = [str(e.get("peer_id", "unknown")) for e in events]
        latencies = [float(e.get("latency_ms", 0.0)) / 1000.0 for e in events]
        sizes = [float(e.get("payload_size", 0.0)) for e in events]
        energies = [float(e.get("energy", e.get("energy_mj", 0.0))) for e in events]
        enr = [float(e.get("enr_similarity", 0.0)) for e in events]
        overlap = [float(e.get("peer_overlap_ratio", 0.0)) for e in events]

        counts = {p: protocols.count(p) for p in set(protocols)}
        dominant = max(counts.values()) / len(protocols)
        mean_latency = sum(latencies) / len(latencies)
        latency_threshold = max(mean_latency * 1.5, mean_latency + 1e-9)

        result = {
            "device_id": device_id,
            "fog_id": event.get("fog_id"),
            "true_label": event.get("true_label", event.get("attack", "")),
            "attack": event.get("attack", ""),
            "timestamp": event.get("timestamp"),
            "sent_total": float(sum(direction == "sent" for direction in directions)),
            "received_total": float(sum(direction == "received" for direction in directions)),
            "protocol_diversity": float(len(set(protocols))),
            "message_burstiness": float(
                min(1.0, max(0.0, float(event.get("message_burstiness", 0.0))))
            ),
            "mqtt_ratio": float(sum(protocol == "mqtt" for protocol in protocols) / len(protocols)),
            "discovery_ratio": float(sum(protocol == "discovery" for protocol in protocols) / len(protocols)),
            "protocol_entropy": float(_entropy(protocols)),
            "unique_peers": float(len(set(peers))),
            "dominant_protocol_ratio": float(dominant),
            "avg_latency": float(mean_latency),
            "latency_spike_ratio": float(
                sum(value > latency_threshold for value in latencies) / len(latencies)
            ),
            "avg_msg_size": float(sum(sizes) / len(sizes)),
            "avg_energy": float(sum(energies) / len(energies)),
            "energy_variance": float(
                sum((value - sum(energies) / len(energies)) ** 2 for value in energies)
                / len(energies)
            ),
            "avg_enr_similarity": float(sum(enr) / len(enr)),
            "peer_overlap_ratio": float(sum(overlap) / len(overlap)),
        }
        return result
