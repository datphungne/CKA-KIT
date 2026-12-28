#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/lib/common.sh"
reset_day 26
kubectl -n "$NS" apply -f - <<'MANIFEST'
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: waiting-claim
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: standard
  resources:
    requests: {storage: 50Mi}
---
apiVersion: v1
kind: PersistentVolume
metadata:
  name: ch6-released
spec:
  capacity: {storage: 100Mi}
  accessModes: [ReadWriteOnce]
  persistentVolumeReclaimPolicy: Retain
  storageClassName: reuse
  hostPath: {path: /opt/cka-ch6/ch6-released}
  claimRef:
    namespace: cka-d26
    name: old-claim
    uid: 00000000-0000-0000-0000-000000000000
---
apiVersion: v1
kind: PersistentVolume
metadata:
  name: ch6-fix-pv
spec:
  capacity: {storage: 100Mi}
  accessModes: [ReadWriteOnce]
  persistentVolumeReclaimPolicy: Retain
  storageClassName: manual-fix
  hostPath: {path: /opt/cka-ch6/ch6-fix-pv}
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: broken-claim
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: manual-fix
  resources:
    requests: {storage: 500Mi}
MANIFEST
echo "Chapter 6 ready."
