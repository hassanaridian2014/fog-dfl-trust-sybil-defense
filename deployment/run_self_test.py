from __future__ import annotations
import json
from pathlib import Path

from runtime_common import ProposedFrameworkPredictor
from trust_engine import MultiEvidenceTrustEngine

ROOT = Path(__file__).resolve().parent
sample = json.loads((ROOT / "sample_feature_record.json").read_text(encoding="utf-8"))
predictor = ProposedFrameworkPredictor()
prediction = predictor.predict(sample)
trust = MultiEvidenceTrustEngine().evaluate(prediction, sample)
assert abs(trust.belief + trust.disbelief + trust.uncertainty - 1.0) < 1e-9
assert prediction["raw_dfl_prediction"] in prediction["classes"]
assert prediction["rf_prediction"] in prediction["classes"]
assert prediction["framework_prediction"] in prediction["classes"]
print(json.dumps({
    "prediction": prediction,
    "trust": {
        "belief": trust.belief,
        "disbelief": trust.disbelief,
        "uncertainty": trust.uncertainty,
        "trust_state": trust.trust_state,
        "decision": trust.decision,
    },
}, indent=2))
print("FRESH-PROCESS MODEL + TRUST SELF-TEST: PASS")
