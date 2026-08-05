import json, time, glob, sys
import numpy as np, pandas as pd
import paho.mqtt.client as mqtt

FEATS = ["sent_total","received_total","protocol_diversity","message_burstiness",
"mqtt_ratio","discovery_ratio","protocol_entropy","unique_peers","dominant_protocol_ratio",
"avg_latency","latency_spike_ratio","avg_msg_size","avg_energy","energy_variance",
"avg_enr_similarity","peer_overlap_ratio"]

csvs = sorted(glob.glob("sybil_iiot_dataset_full*.csv")); assert csvs, "dataset csv not found"
df = pd.read_csv(csvs[0])
df = df[df["label"].isin(["honest","low_risk_sybil","high_risk_sybil"])].reset_index(drop=True)
classes = sorted(df["label"].unique())                      # alphabetical == LabelEncoder order
df["ml_label_id"] = df["label"].map({c:i for i,c in enumerate(classes)})

# exact safe_node_split(seed=42, 0.70/0.15)
nl = df.groupby("node_id")["ml_label_id"].first().reset_index()
nodes, labels = nl["node_id"].values, nl["ml_label_id"].values
rng = np.random.default_rng(48); test_nodes=[]
for cls in np.unique(labels):
    cn = nodes[labels==cls].copy(); rng.shuffle(cn); n=len(cn)
    if n<3: continue
    n_test=max(1,int(round(n*0.15))); n_val=max(1,int(round(n*0.15)))
    if n_test+n_val>=n: n_test=1
    test_nodes.extend(cn[:n_test].tolist())
test = df[df.node_id.isin(set(test_nodes))]
print("test nodes:",len(test_nodes),"windows:",len(test))
print(test.groupby("label")["node_id"].nunique().to_dict())
json.dump(sorted(test_nodes), open("held_out_test_nodes_r48.json","w"))

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="held-out-replay")
c.username_pw_set("device","device_password"); c.tls_set(ca_certs="certs/ca.crt")
c.connect("mqtt",8883,60); c.loop_start()
for _,r in test.iterrows():
    rec = {"timestamp":time.time(),"device_id":r["node_id"],"true_label":r["label"],
           "attack":r.get("attack_strategy",""), **{f:float(r[f]) for f in FEATS}}
    c.publish("iot/behavior", json.dumps(rec), qos=1); time.sleep(0.02)
c.loop_stop(); c.disconnect(); print("replay published DONE")
