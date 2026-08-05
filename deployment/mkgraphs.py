import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd, os
from sklearn.metrics import f1_score
os.makedirs("paper_figures",exist_ok=True)
G,LG,GR="#1f6f43","#2e8b57","#9fb3c8"
L=[]
for lvl in ["low","medium","high"]:
    d=pd.read_csv(f"live_deployment_results_{lvl}.csv")
    nd=d.sort_values("timestamp").groupby("device_id").first()
    L.append(dict(lvl=lvl,node=f1_score(nd.true_label,nd.framework_prediction,average='macro')*100,
        win=f1_score(d.true_label,d.framework_prediction,average='macro')*100,
        e2e=pd.to_numeric(d.end_to_end_latency_ms,errors='coerce').mean(),cov=nd.index.nunique()))
L=pd.DataFrame(L)
plt.figure(figsize=(7,4.2)); n=["Base DFL","Central CNN","Repro DFL","Fog-FL","Proposed"]; v=[90.42,93.47,93.67,93.59,94.21]
b=plt.bar(n,v,color=[GR]*4+[G]); plt.axhline(90.42,ls='--',c='gray'); plt.ylim(85,96); plt.ylabel("Macro-F1 (%)")
[plt.text(r.get_x()+r.get_width()/2,x+.2,f"{x:.2f}",ha='center',fontsize=8) for r,x in zip(b,v)]
plt.title("Kaggle offline 300-node"); plt.tight_layout(); plt.savefig("paper_figures/g1_kaggle.png",dpi=200); plt.close()
plt.figure(figsize=(6.6,4)); x=[100,250,300]
plt.plot(x,[90.25,91.80,93.67],'o--',label="Repro DFL",color=GR); plt.plot(x,[91.76,91.87,93.59],'s--',label="Fog-FL",color=LG)
plt.plot(x,[93.86,93.74,94.21],'^-',label="Proposed",color=G,lw=2); plt.xticks(x); plt.legend(fontsize=8); plt.grid(alpha=.3)
plt.xlabel("Nodes"); plt.ylabel("Macro-F1 (%)"); plt.title("Node-size (offline)"); plt.tight_layout(); plt.savefig("paper_figures/g2_nodesize.png",dpi=200); plt.close()
plt.figure(figsize=(6.6,4)); x=[500,750,1000]
plt.plot(x,[88.24,88.34,88.47],'o--',label="Repro DFL",color=GR); plt.plot(x,[88.29,88.28,88.69],'s--',label="Fog-FL",color=LG)
plt.plot(x,[90.85,90.76,90.93],'^-',label="Proposed",color=G,lw=2); plt.xticks(x); plt.legend(fontsize=8); plt.grid(alpha=.3)
plt.xlabel("Nodes"); plt.ylabel("Macro-F1 (%)"); plt.title("Scalability"); plt.tight_layout(); plt.savefig("paper_figures/g3_scale.png",dpi=200); plt.close()
plt.figure(figsize=(7.6,4.3))
n=["Base\nDFL","Kaggle\nProposed","Deploy\n10-seed","Cooja\npilot","Low","Med","High"]
v=[90.42,94.21,94.87,92.21,L.node[0],L.node[1],L.node[2]]; e=[0,0,2.80,0,0,0,0]
b=plt.bar(n,v,yerr=e,capsize=4,color=[GR,G,G,LG,"#7fbf9b","#7fbf9b","#7fbf9b"]); plt.axhline(90.42,ls='--',c='gray')
plt.ylim(85,102); plt.ylabel("Node Macro-F1 (%)"); [plt.text(r.get_x()+r.get_width()/2,x+.3,f"{x:.1f}",ha='center',fontsize=7) for r,x in zip(b,v)]
plt.title("Master comparison"); plt.xticks(fontsize=7.5); plt.tight_layout(); plt.savefig("paper_figures/g4_master.png",dpi=200); plt.close()
sn=["r42","r47","r48","r49","r50","r51","43","44","45","46"]
nf=[93.33,93.27,97.78,93.33,97.78,95.56,93.33,100.00,93.25,91.07]
wf=[95.71,97.96,99.05,95.51,97.98,97.53,93.89,97.11,93.50,92.03]
wr=[93.64,93.40,96.56,89.90,95.92,94.47,87.54,94.72,86.33,89.31]
plt.figure(figsize=(7.4,4)); x=range(10)
plt.plot(x,nf,'o-',label="Framework node",color=G); plt.plot(x,wf,'s--',label="Framework win",color=LG); plt.plot(x,wr,'^:',label="Raw DFL win",color=GR)
plt.axhline(90.42,ls='--',c='red',label="Base 90.42"); plt.xticks(x,sn); plt.legend(fontsize=8,ncol=2); plt.grid(alpha=.3)
plt.ylabel("Macro-F1 (%)"); plt.title("10-seed deployment (94.87 +/- 2.80)"); plt.tight_layout(); plt.savefig("paper_figures/g5_10seed.png",dpi=200); plt.close()
plt.figure(figsize=(6.8,4.2)); x=np.arange(3); w=0.35
plt.bar(x-w/2,L.node,w,label="Node F1",color=G); plt.bar(x+w/2,L.win,w,label="Window F1",color=LG)
plt.xticks(x,["Low","Med","High"]); plt.ylim(85,102); plt.ylabel("Macro-F1 (%)"); plt.legend(fontsize=8,loc='lower left')
plt.title("Load sweep"); plt.tight_layout(); plt.savefig("paper_figures/g6_loadsweep.png",dpi=200); plt.close()
pd.DataFrame({"Method":["Base DFL","Central CNN","Repro DFL","Fog-FL","Kaggle Proposed","Deploy 10-seed","Cooja pilot"],
 "MacroF1":["90.42","93.47","93.67","93.59","94.21","94.87+/-2.80","92.21"]}).to_csv("paper_figures/Table1_comparison.csv",index=False)
L.round(2).to_csv("paper_figures/Table2_loadsweep.csv",index=False)
pd.DataFrame({"seed":sn+["MEAN"],"node_f1":nf+["94.87+/-2.80"],"win_fw":wf+["96.03+/-2.20"],"win_raw":wr+["92.18+/-3.55"]}).to_csv("paper_figures/Table3_10seed.csv",index=False)
print("SAVED:",sorted(os.listdir("paper_figures")))
