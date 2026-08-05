import json, pandas as pd, numpy as np
from sklearn.metrics import f1_score, accuracy_score
rows=[]
for s,csv,nj in [(42,"results_heldout_replay_seed42.csv","held_out_test_nodes_seed42.json")]+[
    (s,f"results_seed_{s}.csv",f"held_out_test_nodes_{s}.json") for s in [43,44,45,46,47,48,49,50,51]]:
    tn=set(json.load(open(nj))); d=pd.read_csv(csv); d=d[d.device_id.isin(tn)]
    nd=d.sort_values("timestamp").groupby("device_id").first()
    y,p=nd["true_label"],nd["framework_prediction"]
    yr,pr=d["true_label"],d["raw_dfl_prediction"]
    hon=nd[nd.true_label=="honest"]
    rows.append(dict(seed=s,nodes=len(nd),
        node_f1=f1_score(y,p,average="macro")*100,
        node_acc=accuracy_score(y,p)*100,
        win_f1_framework=f1_score(d["true_label"],d["framework_prediction"],average="macro")*100,
        win_f1_raw=f1_score(yr,pr,average="macro")*100,
        false_quar=(hon.decision.isin(["quarantine","revoke"])).mean()*100,
        txs=int((d.tx_hash.astype(str).str.len()>2).sum())))
df=pd.DataFrame(rows); pd.set_option("display.width",200)
print(df.round(2).to_string(index=False))
print("\nMEAN ± STD (5 seeds)")
for c in ["node_f1","node_acc","win_f1_framework","win_f1_raw","false_quar"]:
    print(f"  {c}: {df[c].mean():.2f} ± {df[c].std():.2f}")
print("  base paper DFL: 90.42  -> gain:", round(df.node_f1.mean()-90.42,2), "pp")
df.to_csv("FINAL_live_deployment_5seeds.csv",index=False)
