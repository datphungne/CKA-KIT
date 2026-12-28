#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/lib/common.sh"
reset_day 24
ensure_metrics_server
kubectl create namespace cka-d24-quota
kubectl label namespace cka-d24-quota app.kubernetes.io/part-of=cka-14day-practice --overwrite
kubectl -n "$NS" apply -f - <<'MANIFEST'
apiVersion: v1
kind: Pod
metadata:
  name: hog
spec:
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - x=$(head -c 30000000 /dev/zero | tr "\0" a); echo loaded; sleep 86400
    resources:
      limits:
        memory: 16Mi
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: big
spec:
  replicas: 2
  selector:
    matchLabels:
      app: big
  template:
    metadata:
      labels:
        app: big
    spec:
      containers:
      - name: main
        image: nginx:1.27
        resources:
          requests:
            cpu: '100'
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: guarded
spec:
  replicas: 3
  selector:
    matchLabels:
      app: guarded
  template:
    metadata:
      labels:
        app: guarded
    spec:
      containers:
      - name: main
        image: nginx:1.27
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: scaled
spec:
  replicas: 2
  selector:
    matchLabels:
      app: scaled
  template:
    metadata:
      labels:
        app: scaled
    spec:
      containers:
      - name: main
        image: nginx:1.27
        resources:
          requests:
            cpu: 50m
MANIFEST
echo "Chapter 4 ready."
