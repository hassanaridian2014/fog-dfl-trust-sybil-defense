# How this deployment links to the main notebook

This is not a separate toy deployment. The deployment cell is inside the full experiment notebook and uses the same functions and settings used by the paper tables:

- `prepare_node_level_data()` for leakage-safe node-level split
- `train_proposed_centralized_cnn()` for optional warm-start consistency
- `train_fog_dfl()` for fog-local decentralized model states
- RandomForest behavioral trust fusion with validation-only fusion selection
- same 16-feature list, scaler, label encoder, trust configuration, and model class order

The notebook exports `deployment_manifest.json` and `deployment_export_metrics.json` so you can show which data split/model/settings produced the deployment artifacts.
