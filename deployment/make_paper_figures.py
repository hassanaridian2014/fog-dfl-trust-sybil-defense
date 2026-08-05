import json, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.metrics import f1_score, accuracy_score
import os; os.makedirs("paper_assets", exist_ok=True)

# ---- collect 5-seed replay results ----
rows=[]
for s,csv,nj in [(42,"results_heldout_replay_seed42.csv","held_out_test_nodes_seed42.json")]+[
    (s,f"results_seed_{s}.csv",f"held_out_test_nodes_{s}.json") for s in [43,44,45,46]]:
    tn=set(json.load(open(nj))); d=pd.read_csv(csv); d=d[d.device_id.isin(tn)]
    nd=d.sort_values("timestamp").groupby("device_id").first()
    rows.append(dict(seed=s,
        node_f1=f1_score(nd.true_label,nd.framework_prediction,average="macro")*100,
        node_acc=accuracy_score(nd.true_label,nd.framework_prediction)*100,
        win_fw=f1_score(d.true_label,d.framework_prediction,average="macro")*100,
        win_raw=f1_score(d.true_label,d.raw_dfl_prediction,average="macro")*100))
df=pd.DataFrame(rows); m,sd=df.mean(),df.std()

# ---- Cooja pilot ----
dc=pd.read_csv("results_cooja_20mote_fixed.csv")
nc=dc.sort_values("timestamp").groupby("device_id").first()
cooja_node=f1_score(nc.true_label,nc.framework_prediction,average="macro")*100
cooja_fw=f1_score(dc.true_label,dc.framework_prediction,average="macro")*100
cooja_raw=f1_score(dc.true_label,dc.raw_dfl_prediction,average="macro")*100

BASE={"DL":93.48,"FL (best client)":89.43,"DFL (mean)":90.42,"DFL (best client)":91.52}

# ---- Fig 1: comparison bar ----
fig,ax=plt.subplots(figsize=(7,4.2))
names=list(BASE)+["Proposed (replay,\n5 seeds)","Proposed (Cooja\npacket-level)"]
vals=list(BASE.values())+[m.node_f1,cooja_node]
err=[0]*4+[sd.node_f1,0]
cols=["#9fb3c8"]*4+["#1f6f43","#2e8b57"]
b=ax.bar(names,vals,yerr=err,capsize=4,color=cols)
ax.set_ylabel("Macro-F1 (%)"); ax.set_ylim(80,101)
ax.axhline(90.42,ls="--",c="gray",lw=1); ax.text(0.02,90.7,"Base-paper DFL (90.42)",fontsize=8,color="gray")
for r,v in zip(b,vals): ax.text(r.get_x()+r.get_width()/2,v+0.4,f"{v:.2f}",ha="center",fontsize=8)
ax.set_title("Detection performance vs. base paper (Erfan et al., 2026)")
plt.xticks(fontsize=8); plt.tight_layout(); plt.savefig("paper_assets/Fig_comparison_bar.png",dpi=300)

# ---- Fig 2: per-seed line ----
fig,ax=plt.subplots(figsize=(6.5,4))
ax.plot(df.seed,df.node_f1,"o-",label="Framework (node-level)")
ax.plot(df.seed,df.win_fw,"s--",label="Framework (window-level)")
ax.plot(df.seed,df.win_raw,"^:",label="Raw Fog-DFL (window-level)")
ax.axhline(90.42,ls="--",c="red",lw=1,label="Base-paper DFL (90.42)")
ax.set_xlabel("Random seed"); ax.set_ylabel("Macro-F1 (%)"); ax.set_xticks(df.seed)
ax.legend(fontsize=8); ax.grid(alpha=.3)
ax.set_title("Live deployment performance across 5 held-out splits")
plt.tight_layout(); plt.savefig("paper_assets/Fig_per_seed_line.png",dpi=300)

# ---- Fig 3: ablation ----
fig,ax=plt.subplots(figsize=(6,4))
x=np.arange(2); w=0.35
ax.bar(x-w/2,[m.win_raw,cooja_raw],w,label="Raw Fog-DFL",color="#9fb3c8")
ax.bar(x+w/2,[m.win_fw,cooja_fw],w,label="+ Trust fusion (proposed)",color="#1f6f43")
ax.set_xticks(x); ax.set_xticklabels(["MQTT replay (5 seeds)","Cooja packet-level"])
ax.set_ylabel("Window-level Macro-F1 (%)"); ax.legend(); ax.grid(axis="y",alpha=.3)
for i,(a,b_) in enumerate([(m.win_raw,m.win_fw),(cooja_raw,cooja_fw)]):
    ax.text(i-w/2,a+0.8,f"{a:.1f}",ha="center",fontsize=9); ax.text(i+w/2,b_+0.8,f"{b_:.1f}",ha="center",fontsize=9)
ax.set_title("Ablation: contribution of multi-evidence trust fusion")
plt.tight_layout(); plt.savefig("paper_assets/Fig_ablation_bar.png",dpi=300)

# ---- Tables (LaTeX + CSV) ----
t1=df.round(2); t1.loc["mean±std"]=["-"]+[f"{m[c]:.2f}±{sd[c]:.2f}" for c in ["node_f1","node_acc","win_fw","win_raw"]]
t1.to_csv("paper_assets/Table_per_seed.csv")
open("paper_assets/Table_per_seed.tex","w").write(t1.to_latex())
t2=pd.DataFrame({"Method":names,"Macro-F1 (%)":[f"{v:.2f}" for v in vals]})
t2.to_csv("paper_assets/Table_comparison.csv",index=False)
open("paper_assets/Table_comparison.tex","w").write(t2.to_latex(index=False))
print(df.round(2).to_string(index=False))
print(f"\nreplay mean: {m.node_f1:.2f}±{sd.node_f1:.2f} | cooja node: {cooja_node:.2f}")
print("saved ->", sorted(os.listdir("paper_assets")))
