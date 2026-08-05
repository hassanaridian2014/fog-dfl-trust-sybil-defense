import pandas as pd, numpy as np, glob
FEATS=["sent_total","received_total","protocol_diversity","message_burstiness","mqtt_ratio",
"discovery_ratio","protocol_entropy","unique_peers","dominant_protocol_ratio","avg_latency",
"latency_spike_ratio","avg_msg_size","avg_energy","energy_variance","avg_enr_similarity","peer_overlap_ratio"]
tr = pd.read_csv(glob.glob("sybil_iiot_dataset_full*.csv")[0])
co = pd.read_csv("results_cooja_20mote.csv") if False else pd.read_csv(sorted(glob.glob("cooja_*results*/results_cooja_20_20.csv"))[-1])
print("=== TRAIN (dataset) mean per class ===")
print(tr.groupby("label")[FEATS].mean().T.round(3).to_string())
print("\n=== COOJA (live) mean per class ===")
cf=[f for f in FEATS if f in co.columns]
if cf: print(co.groupby("true_label")[cf].mean().T.round(3).to_string())
else: print("feature columns not in results CSV -> use cooja_raw_events / feature dump instead")
