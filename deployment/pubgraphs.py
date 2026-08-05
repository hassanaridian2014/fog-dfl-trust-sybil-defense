import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, os
os.makedirs("paper_figures",exist_ok=True)
plt.rcParams.update({"font.family":"serif","font.serif":["Times New Roman","DejaVu Serif"],
 "font.size":10,"axes.linewidth":0.8,"axes.edgecolor":"#333333"})
BLUE,TEAL,GREY="#2c4c7c","#3a8a7a","#b8c4d0"

# Fig 1: main comparison
fig,ax=plt.subplots(figsize=(5.2,3.4))
m=["Base DFL\n(reproduced)","Centralized\nCNN","Fog-FL","Proposed\n(offline)","Proposed\n(deployment)"]
v=[90.42,93.47,93.59,94.21,94.87]; e=[0,0,0,0,2.80]
b=ax.bar(m,v,yerr=e,capsize=3,color=[GREY,GREY,GREY,BLUE,BLUE],edgecolor="#333",linewidth=0.6,width=0.62,error_kw={"elinewidth":0.8})
ax.axhline(90.42,ls="--",c="#888",lw=0.8)
ax.set_ylim(86,99); ax.set_ylabel("Macro-F1 (%)")
for r,x in zip(b,v): ax.text(r.get_x()+r.get_width()/2,x+e[list(b).index(r)]+0.3,f"{x:.2f}",ha="center",fontsize=8.5)
ax.spines[["top","right"]].set_visible(False); ax.tick_params(labelsize=8.5)
fig.tight_layout(); fig.savefig("paper_figures/Fig1_comparison.png",dpi=300,bbox_inches="tight"); plt.close()

# Fig 2: scalability
fig,ax=plt.subplots(figsize=(5.2,3.4))
n=[100,250,300,500,750,1000]
ax.plot(n,[90.25,91.80,93.67,88.24,88.34,88.47],"o--",label="Base DFL (reproduced)",color=GREY,ms=5,mec="#333")
ax.plot(n,[91.76,91.87,93.59,88.29,88.28,88.69],"s--",label="Fog-FL",color=TEAL,ms=5)
ax.plot(n,[93.86,93.74,94.21,90.85,90.76,90.93],"^-",label="Proposed (DFL+Trust)",color=BLUE,ms=6,lw=1.8)
ax.set_xlabel("Number of nodes"); ax.set_ylabel("Macro-F1 (%)")
ax.legend(frameon=False,fontsize=8); ax.grid(alpha=0.2,lw=0.5)
ax.spines[["top","right"]].set_visible(False); ax.tick_params(labelsize=8.5)
fig.tight_layout(); fig.savefig("paper_figures/Fig2_scalability.png",dpi=300,bbox_inches="tight"); plt.close()

# Fig 3: ablation (raw vs full = your contribution)
fig,ax=plt.subplots(figsize=(5.2,3.4))
x=np.arange(3); w=0.38
ax.bar(x-w/2,[93.28,92.18,54.74],w,label="Base DFL detector only",color=GREY,edgecolor="#333",linewidth=0.6)
ax.bar(x+w/2,[94.21,96.03,92.70],w,label="Proposed (+ Trust Fusion)",color=BLUE,edgecolor="#333",linewidth=0.6)
ax.set_xticks(x); ax.set_xticklabels(["Offline","Deployment\n(10 seeds)","Cooja\npacket-level"],fontsize=8.5)
ax.set_ylabel("Macro-F1 (%)"); ax.set_ylim(0,104)
ax.legend(frameon=False,fontsize=8,loc="lower left")
ax.spines[["top","right"]].set_visible(False); ax.tick_params(labelsize=8.5)
fig.tight_layout(); fig.savefig("paper_figures/Fig3_ablation.png",dpi=300,bbox_inches="tight"); plt.close()

# Fig 4: Non-IID + Sybil ratio (two panel)
fig,(a1,a2)=plt.subplots(1,2,figsize=(7.4,3.2))
mm=["Base DFL\n(reproduced)","Fog-FL","Proposed"]
a1.bar(mm,[89.51,89.70,94.21],color=[GREY,TEAL,BLUE],edgecolor="#333",linewidth=0.6,width=0.6)
a1.set_ylim(85,97); a1.set_ylabel("Macro-F1 (%)"); a1.set_title("(a) Non-IID (Dirichlet $\\alpha$=0.3)",fontsize=9)
for i,vv in enumerate([89.51,89.70,94.21]): a1.text(i,vv+0.3,f"{vv:.1f}",ha="center",fontsize=8)
a1.spines[["top","right"]].set_visible(False); a1.tick_params(labelsize=8)
r=[10,30,50,70,90]
a2.plot(r,[75.63,83.50,88.47,88.17,85.83],"o--",label="Base DFL (reproduced)",color=GREY,ms=5,mec="#333")
a2.plot(r,[75.71,83.26,88.47,88.46,85.96],"^-",label="Proposed",color=BLUE,ms=6,lw=1.8)
a2.set_xlabel("Sybil nodes (%)"); a2.set_ylabel("Macro-F1 (%)"); a2.set_title("(b) Sybil-ratio robustness",fontsize=9)
a2.legend(frameon=False,fontsize=8); a2.grid(alpha=0.2,lw=0.5); a2.set_xticks(r)
a2.spines[["top","right"]].set_visible(False); a2.tick_params(labelsize=8)
fig.tight_layout(); fig.savefig("paper_figures/Fig4_noniid_ratio.png",dpi=300,bbox_inches="tight"); plt.close()
print("SAVED:",sorted(os.listdir("paper_figures")))
