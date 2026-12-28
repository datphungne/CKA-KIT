#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/lib/common.sh"
reset_day 21
kubectl -n "$NS" apply -f - <<'MANIFEST'
apiVersion: v1
kind: Pod
metadata:
  name: mystery
  labels: {"team": "payments"}
spec:
  nodeSelector: {"kubernetes.io/hostname": cka-14d-worker2}
  containers:
  - name: main
    image: httpd:2.4
---
apiVersion: v1
kind: Pod
metadata:
  name: inv-a
  labels: {"env": "prod"}
spec:
  containers:
  - name: main
    image: nginx:1.27
---
apiVersion: v1
kind: Pod
metadata:
  name: inv-b
  labels: {"env": "dev"}
spec:
  containers:
  - name: main
    image: redis:7
---
apiVersion: v1
kind: Pod
metadata:
  name: inv-c
  labels: {"env": "prod"}
spec:
  containers:
  - name: main
    image: busybox:1.36
    command: ["sh", "-c", "sleep 86400"]
MANIFEST
echo "Chapter 1 ready."
