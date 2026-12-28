#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
source "$ROOT/lib/common.sh"
reset_day 27
kubectl create namespace cka-d27-secure
kubectl label namespace cka-d27-secure app.kubernetes.io/part-of=cka-14day-practice --overwrite
for sa in viewer deployer auditor reader; do kubectl -n "$NS" create serviceaccount "$sa"; done
echo "Chapter 7 ready."
