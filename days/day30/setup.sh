#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/lib/common.sh"
reset_day 30
ensure_metrics_server
kubectl -n "$NS" apply -f - <<'MANIFEST'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: crasher
spec:
  replicas: 1
  selector:
    matchLabels:
      app: crasher
  template:
    metadata:
      labels:
        app: crasher
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: busybox:1.36
        command:
        - sh
        - -c
        - 'if [ -z "$MODE" ]; then echo "fatal: environment variable MODE is not set";
          exit 1; fi; sleep 3600'
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: typo
spec:
  replicas: 1
  selector:
    matchLabels:
      app: typo
  template:
    metadata:
      labels:
        app: typo
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.27-doesnotexist
---
apiVersion: v1
kind: Pod
metadata:
  name: flaky
  labels:
    run: flaky
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - 'echo "fatal: cannot start, code K8S-7391"; sleep 5; exit 1'
---
apiVersion: v1
kind: Pod
metadata:
  name: hungry
  labels:
    run: hungry
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: hungry
    image: nginx:1.27
    resources:
      requests:
        cpu: '100'
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
spec:
  replicas: 1
  selector:
    matchLabels:
      app: shop
  template:
    metadata:
      labels:
        app: shop
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.27
---
apiVersion: v1
kind: Service
metadata:
  name: shop
spec:
  selector:
    app: shp
  ports:
  - port: 80
    targetPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
spec:
  replicas: 1
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.27
        readinessProbe:
          httpGet:
            path: /
            port: 8080
          periodSeconds: 3
---
apiVersion: v1
kind: Pod
metadata:
  name: needs-config
  labels:
    run: needs-config
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  volumes:
  - name: conf
    configMap:
      name: app-conf
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - sleep 3600
    volumeMounts:
    - name: conf
      mountPath: /conf
---
apiVersion: v1
kind: Pod
metadata:
  name: duo
  labels:
    run: duo
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: web
    image: nginx:1.27
  - name: helper
    image: busybox:1.36
    command:
    - sh
    - -c
    - cat /var/log/missing.log
---
apiVersion: v1
kind: Pod
metadata:
  name: client
  labels:
    run: client
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - sleep 3600
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: echo
spec:
  replicas: 1
  selector:
    matchLabels:
      app: echo
  template:
    metadata:
      labels:
        app: echo
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.27
---
apiVersion: v1
kind: Service
metadata:
  name: echo
spec:
  selector:
    app: echo
  ports:
  - port: 80
    targetPort: 80
---
apiVersion: v1
kind: Pod
metadata:
  name: lost
  labels:
    run: lost
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  dnsPolicy: Default
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - sleep 3600
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vault
spec:
  replicas: 1
  selector:
    matchLabels:
      app: vault
  template:
    metadata:
      labels:
        app: vault
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.27
---
apiVersion: v1
kind: Service
metadata:
  name: vault
spec:
  selector:
    app: vault
  ports:
  - port: 80
    targetPort: 80
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: lockdown
spec:
  podSelector:
    matchLabels:
      app: vault
  policyTypes:
  - Ingress
---
apiVersion: v1
kind: Pod
metadata:
  name: pinned
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker2
  containers:
  - name: main
    image: nginx:1.27
---
apiVersion: v1
kind: Pod
metadata:
  name: batch-a
  labels:
    group: batch
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - sleep 3600
---
apiVersion: v1
kind: Pod
metadata:
  name: batch-b
  labels:
    group: batch
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - while :; do :; done
    resources:
      limits:
        cpu: 200m
---
apiVersion: v1
kind: Pod
metadata:
  name: batch-c
  labels:
    group: batch
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command:
    - sh
    - -c
    - sleep 3600
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: checkout
spec:
  replicas: 1
  selector:
    matchLabels:
      app: checkout
  template:
    metadata:
      labels:
        app: checkout
    spec:
      nodeSelector:
        kubernetes.io/hostname: cka-14d-worker
      terminationGracePeriodSeconds: 1
      containers:
      - name: nginx
        image: nginx:1.27-oops
---
apiVersion: v1
kind: Service
metadata:
  name: checkout
spec:
  selector:
    app: checkout
  ports:
  - port: 80
    targetPort: 8080
MANIFEST
for name in shop echo vault; do wait_rollout "$name"; done
kubectl -n "$NS" wait --for=condition=Ready pod/client pod/batch-a pod/batch-b pod/batch-c --timeout=180s
node_exec cka-14d-worker sh -c 'printf "apiVersion: v1\nkind: Pod\nmetadata:\n  name: ch10-web\n  namespace: cka-d30\nspec:\n  containers:\n  - name: web\n    image: nginx:1.27-broken\n" > /etc/kubernetes/manifests/ch10-web.yaml'
kubectl cordon cka-14d-worker2
echo "Chapter 10 ready."
