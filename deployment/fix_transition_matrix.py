import sys, json, os
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

csv_path = sys.argv[1] if len(sys.argv) > 1 else "results_seed_r42.csv"
nodes_json = sys.argv[2] if len(sys.argv) > 2 else None
d = pd.read_csv(csv_path)
if nodes_json and os.path.exists(nodes_json):
    d = d[d.device_id.isin(set(json.load(open(nodes_json))))]
d = d.sort_values(["device_id","timestamp"])
n_windows = len(d); n_devices = d.device_id.nunique()
expected = n_windows - n_devices
STATES = ["trusted","suspicious","low_risk_sybil","high_risk_sybil","malicious"]
idx = {s:i for i,s in enumerate(STATES)}
M = np.zeros((5,5), dtype=int); counted = 0; skipped = 0
for dev,g in d.groupby("device_id", sort=False):
    seq = g["trust_state"].astype(str).tolist()
    for a,b in zip(seq[:-1], seq[1:]):
        if a in idx and b in idx: M[idx[a],idx[b]] += 1; counted += 1
        else: skipped += 1
print("="*60)
print("file                 :", csv_path)
print("windows evaluated    :", n_windows)
print("devices              :", n_devices)
print("expected transitions :", expected, "(= windows - devices)")
print("counted transitions  :", counted)
print("skipped (unknown)    :", skipped)
print("MATCH                :", counted == expected)
print("="*60)
print(pd.DataFrame(M, index=STATES, columns=STATES).to_string())
print("\nself-transitions :", int(np.trace(M)))
print("state changes    :", int(M.sum()-np.trace(M)))
pd.DataFrame(M, index=STATES, columns=STATES).to_csv("trust_transition_matrix_verified.csv")
fig,ax = plt.subplots(figsize=(6.0,4.8))
im = ax.imshow(M, cmap="viridis"); vmax = M.max() or 1
short = ["trusted","suspicious","low-risk","high-risk","malicious"]
ax.set_xticks(range(5)); ax.set_yticks(range(5))
ax.set_xticklabels(short, rotation=30, ha="right", fontsize=8); ax.set_yticklabels(short, fontsize=8)
for i in range(5):
    for j in range(5):
        ax.text(j,i,str(M[i,j]),ha="center",va="center",fontsize=8.5,
                color="white" if M[i,j] < 0.55*vmax else "black", fontweight="bold")
ax.set_xlabel("To state"); ax.set_ylabel("From state")
ax.set_title(f"Trust-state transitions (consecutive windows per device)\n{counted} transitions from {n_windows} windows across {n_devices} devices", fontsize=9)
cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04); cb.set_label("Transition count", fontsize=8)
fig.tight_layout(); fig.savefig("trust_transition_matrix_verified.png", dpi=300, bbox_inches="tight")
print("\nSaved: trust_transition_matrix_verified.csv / .png")
