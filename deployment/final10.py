import json, pandas as pd
from sklearn.metrics import f1_score
runs=[(f"r{s}",f"results_seed_r{s}.csv",f"held_out_test_nodes_r{s}.json") for s in [42,47,48,49,50,51]]
runs+=[(str(s),f"results_seed_{s}.csv",f"held_out_test_nodes_{s}.json") for s in [43,44,45,46]]
rows=[]
for nm,csv,nj in runs:
    tn=set(json.load(open(nj))); d=pd.read_csv(csv); d=d[d.device_id.isin(tn)]
    nd=d.sort_values("timestamp").groupby("device_id").first()
    hon=nd[nd.true_label=="honest"]
    rows.append(dict(seed=nm,nodes=len(nd),
        node_f1=f1_score(nd.true_label,nd.framework_prediction,average="macro")*100,
        win_fw=f1_score(d.true_label,d.framework_prediction,average="macro")*100,
        win_raw=f1_score(d.true_label,d.raw_dfl_prediction,average="macro")*100,
        fq=(hon.decision.isin(["quarantine","revoke"])).mean()*100))
df=pd.DataFrame(rows); print(df.round(2).to_string(index=False))
m,s=df.mean(numeric_only=True),df.std(numeric_only=True)
print(f"\nFINAL 10-SEED: node={m.node_f1:.2f}pm{s.node_f1:.2f} win_fw={m.win_fw:.2f} win_raw={m.win_raw:.2f} fq={m.fq:.2f}")
print(f"gain vs 90.42: +{m.node_f1-90.42:.2f} pp | all 45? {(df.nodes==45).all()}")
df.to_csv("FINAL_10seeds_clean.csv",index=False)
