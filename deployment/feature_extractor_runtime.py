from collections import defaultdict
import math
import numpy as np

FEATURES = [
    "sent_total", "received_total", "protocol_diversity",
    "message_burstiness", "mqtt_ratio", "discovery_ratio",
    "protocol_entropy", "unique_peers", "dominant_protocol_ratio",
    "avg_latency", "latency_spike_ratio", "avg_msg_size",
    "avg_energy", "energy_variance", "avg_enr_similarity",
    "peer_overlap_ratio",
]

def entropy(values):
    counts = defaultdict(int)
    for v in values:
        counts[str(v)] += 1
    total = max(sum(counts.values()), 1)
    return -sum((c / total) * math.log((c / total) + 1e-12) for c in counts.values())

def extract_window_features(events):
    if not events:
        return {f: 0.0 for f in FEATURES}
    protocols = [e.get("protocol", "mqtt") for e in events]
    peers = [e.get("peer_id", e.get("receiver_id", "")) for e in events if e.get("peer_id") or e.get("receiver_id")]
    sizes = [float(e.get("payload_size", e.get("msg_size", 0))) for e in events]
    latencies = [float(e.get("latency_ms", e.get("latency", 0))) for e in events]
    energies = [float(e.get("energy", e.get("avg_energy", 0))) for e in events]
    timestamps = sorted([float(e.get("timestamp", 0)) for e in events])
    gaps = np.diff(timestamps) if len(timestamps) > 1 else np.array([0.0])
    proto_counts = defaultdict(int)
    for p in protocols:
        proto_counts[str(p)] += 1
    n = max(len(protocols), 1)
    dominant = max(proto_counts.values()) / n
    mqtt_ratio = proto_counts.get("mqtt", 0) / n
    discovery_ratio = proto_counts.get("discovery", 0) / n
    lat_arr = np.asarray(latencies, dtype=float) if latencies else np.asarray([0.0])
    energy_arr = np.asarray(energies, dtype=float) if energies else np.asarray([0.0])
    return {
        "sent_total": float(sum(1 for e in events if e.get("direction", "sent") == "sent")),
        "received_total": float(sum(1 for e in events if e.get("direction", "sent") == "received")),
        "protocol_diversity": float(len(set(protocols))),
        "message_burstiness": float(np.std(gaps) / (np.mean(gaps) + 1e-9)) if len(gaps) else 0.0,
        "mqtt_ratio": float(mqtt_ratio),
        "discovery_ratio": float(discovery_ratio),
        "protocol_entropy": float(entropy(protocols)),
        "unique_peers": float(len(set(peers))),
        "dominant_protocol_ratio": float(dominant),
        "avg_latency": float(np.mean(lat_arr)),
        "latency_spike_ratio": float(np.mean(lat_arr > (np.mean(lat_arr) + 2 * np.std(lat_arr)))) if len(lat_arr) > 2 else 0.0,
        "avg_msg_size": float(np.mean(sizes)) if sizes else 0.0,
        "avg_energy": float(np.mean(energy_arr)),
        "energy_variance": float(np.var(energy_arr)),
        "avg_enr_similarity": float(np.mean([float(e.get("enr_similarity", 0.0)) for e in events])),
        "peer_overlap_ratio": float(np.mean([float(e.get("peer_overlap", 0.0)) for e in events])),
    }
