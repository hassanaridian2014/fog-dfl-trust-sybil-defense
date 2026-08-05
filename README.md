# Fog-DFL-Trust Sybil Defense for Industrial IoT

This repository contains the implementation, dataset, deployment environment,
and evaluation artifacts for the Fog-DFL-Trust framework.

The framework combines fog-assisted decentralized federated learning,
Random Forest supporting evidence, Subjective Logic trust assessment,
Merkle-root evidence anchoring, MQTT communication, and smart-contract-based
policy enforcement for Sybil defense in Industrial IoT environments.

## Repository Structure

- `notebooks/` - Kaggle training and evaluation notebook
- `deployment/` - Docker, MQTT, fog runtime, trust engine, blockchain, and Cooja code
- `data/` - Industrial IoT Sybil feature dataset
- `results/` - Evaluation results and reproducibility artifacts
- `docs/` - Supporting documentation and publication assets

## Main Evaluation Configuration

- Original dataset size: 300 nodes
- Evaluation seeds: 42, 43, 44, 45, and 46
- Held-out nodes per seed: 45
- Total evaluation scope: 225 node-seed evaluations

## Detector Classes

- Honest
- Low-risk Sybil
- High-risk Sybil

## Operational Trust States

- Trusted - Allow
- Suspicious - Monitor
- Low-risk Sybil - Restrict
- High-risk Sybil - Quarantine
- Malicious - Revoke

## Five-Seed Operational Results

Among 75 honest node-seed evaluations:

- False restriction: 20/75 (26.67%)
- False quarantine: 0/75 (0.00%)
- False revocation: 0/75 (0.00%)

## Security Notice

Passwords, private keys, TLS certificates, wallet secrets, runtime logs,
virtual environments, generated service data, and temporary files are
excluded from this repository.

Local credentials must be configured separately before running the deployment.
