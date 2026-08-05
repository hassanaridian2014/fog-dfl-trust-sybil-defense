import json, pandas as pd
from sklearn.metrics import f1_score, recall_score, accuracy_score
tn = set(json.load(open("held_out_test_nodes.json")))
d = pd.read_csv("live_deployment_results.csv")
d = d[d.device_id.isin(tn)]
print("rows evaluated:", len(d), "| devices:", d.device_id.nunique())
for name,col in [("RAW DFL","raw_dfl_prediction"),("FRAMEWORK","framework_prediction")]:
    y,p = d["true_label"], d[col]
    print(f"{name} window-level: acc={accuracy_score(y,p)*100:.2f} macroF1={f1_score(y,p,average='macro')*100:.2f}")
    print("  per-class recall:", {c:round(recall_score(y==c,p==c)*100,1) for c in sorted(y.unique())})
nd = d.sort_values("timestamp").groupby("device_id").first()
y,p = nd["true_label"], nd["framework_prediction"]
print(f"NODE-level framework: acc={accuracy_score(y,p)*100:.2f} macroF1={f1_score(y,p,average='macro')*100:.2f} nodes={len(nd)}")
hon = nd[nd.true_label=="honest"]
print("false-quarantine rate (honest):", round((hon.decision.isin(['quarantine','revoke'])).mean()*100,2),"%")
print("blockchain txs:", (d.tx_hash.astype(str).str.len()>2).sum(),
      "| merkle verified:", int(pd.to_numeric(d.merkle_proof_verified, errors='coerce').fillna(0).sum()))
