#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/lib/common.sh"
reset_day 28
ensure_node_etcdctl
kubectl -n "$NS" apply -f - <<'MANIFEST'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: movable
spec:
  replicas: 2
  selector:
    matchLabels:
      app: movable
  template:
    metadata:
      labels:
        app: movable
    spec:
      containers:
      - name: nginx
        image: nginx:1.27
MANIFEST
wait_rollout movable
kubectl cordon cka-14d-worker2
echo "Chapter 8 ready."
