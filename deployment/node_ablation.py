import json, glob, pandas as pd
from sklearn.metrics import f1_score

def node_f1(d, col):
    nd = d.sort_values("timestamp").groupby("device_id").first()
    return f1_score(nd.true_label, nd[col], average="macro")*100

# --- 10-seed deployment: node-level raw vs framework ---
runs=[(f"r{s}",f"results_seed_r{s}.csv",f"held_out_test_nodes_r{s}.json") for s in [42,47,48,49,50,51]]
runs+=[(str(s),f"results_seed_{s}.csv",f"held_out_test_nodes_{s}.json") for s in [43,44,45,46]]
raw=[]; fw=[]
for nm,csv,nj in runs:
    tn=set(json.load(open(nj))); d=pd.read_csv(csv); d=d[d.device_id.isin(tn)]
    raw.append(node_f1(d,"raw_dfl_prediction")); fw.append(node_f1(d,"framework_prediction"))
import numpy as np
print("=== DEPLOYMENT (node-level, 10 seeds) ===")
print(f"Raw Fog-DFL detector : {np.mean(raw):.2f} ± {np.std(raw,ddof=1):.2f}")
print(f"Proposed framework   : {np.mean(fw):.2f} ± {np.std(fw,ddof=1):.2f}")
print(f"Trust-fusion gain    : +{np.mean(fw)-np.mean(raw):.2f} pp")

# --- Cooja pilot node-level ---
dc=pd.read_csv("results_cooja_20mote_fixed.csv")
print("\n=== COOJA PILOT (node-level) ===")
print(f"Raw Fog-DFL detector : {node_f1(dc,'raw_dfl_prediction'):.2f}")
print(f"Proposed framework   : {node_f1(dc,'framework_prediction'):.2f}")

# --- Load sweep node-level raw vs framework ---
print("\n=== LOAD SWEEP (node-level) ===")
for lvl in ["low","medium","high"]:
    d=pd.read_csv(f"live_deployment_results_{lvl}.csv")
    print(f"{lvl:6s}: raw={node_f1(d,'raw_dfl_prediction'):.2f}  framework={node_f1(d,'framework_prediction'):.2f}")
