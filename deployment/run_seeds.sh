#!/bin/bash
cd ~/fog-dfl-deployment
for S in 42 47 48 49 50 51; do
  sed -i "s/default_rng([0-9]*)/default_rng($S)/" replay_held_out.py
  sed -i "s#held_out_test_nodes[^\"]*\.json#held_out_test_nodes_r$S.json#" replay_held_out.py
  docker exec -w /app fogdfl-runtime python3 replay_held_out.py
  sleep 240
  docker exec -w /app fogdfl-runtime sh -c "cp live_deployment_results.csv results_seed_r$S.csv; rm -f live_deployment_results.csv"
  docker restart fogdfl-runtime; sleep 10
  echo "=== seed $S done ==="
done
echo ALL SEEDS COMPLETE
