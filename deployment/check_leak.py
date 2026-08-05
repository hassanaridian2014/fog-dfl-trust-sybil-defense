import pandas as pd
from sklearn.metrics import confusion_matrix
for lvl in ["low","medium","high"]:
    d = pd.read_csv(f"live_deployment_results_{lvl}.csv")
    nd = d.sort_values("timestamp").groupby("device_id").first()
    print(f"\n===== {lvl.upper()} =====")
    print("devices evaluated:", len(nd))
    print("per-class device count:", nd.true_label.value_counts().to_dict())
    print("confusion (rows=true honest/low/high):")
    labels=["honest","low_risk_sybil","high_risk_sybil"]
    present=[l for l in labels if l in nd.true_label.unique()]
    print(confusion_matrix(nd.true_label, nd.framework_prediction, labels=present))
    print("classes actually present:", present)
