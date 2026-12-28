#!/usr/bin/env bash
# Reusable prerequisites for the required Day 03 traffic labs.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/lib/common.sh"
require_lab_cluster
require_cmd helm
require_cmd docker
ADDON_REVISION='traefik-42.4.0-gateway-1.6.1-metallb-0.16.2'
installed="$(kubectl get namespace cka-network-system -o 'go-template={{index .metadata.annotations "cka-kit/network-addons"}}' 2>/dev/null || true)"
if [[ "$installed" == "$ADDON_REVISION" ]] \
  && kubectl get crd gateways.gateway.networking.k8s.io httproutes.gateway.networking.k8s.io >/dev/null 2>&1 \
  && kubectl get ingressclass cka-traefik >/dev/null 2>&1 \
  && kubectl get gatewayclass cka-traefik >/dev/null 2>&1 \
  && kubectl -n metallb-system get ipaddresspool cka-kind >/dev/null 2>&1 \
  && kubectl -n metallb-system get l2advertisement cka-kind >/dev/null 2>&1 \
  && kubectl -n cka-network-system rollout status deployment/cka-traefik --timeout=30s \
  && kubectl -n metallb-system rollout status deployment/controller --timeout=30s \
  && kubectl -n metallb-system rollout status daemonset/speaker --timeout=30s; then
  echo 'Pinned network addons already ready; no download needed.'
  exit 0
fi

kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.6.1/standard-install.yaml
kubectl wait --for=condition=Established crd/gateways.gateway.networking.k8s.io --timeout=120s
helm repo add traefik https://traefik.github.io/charts --force-update >/dev/null
helm repo update traefik >/dev/null
helm upgrade --install cka-traefik traefik/traefik --version 42.4.0 \
  --namespace cka-network-system --create-namespace \
  --set providers.kubernetesGateway.enabled=true \
  --set providers.kubernetesCRD.enabled=false \
  --set gateway.enabled=false --set gatewayClass.enabled=false \
  --set ingressClass.name=cka-traefik --set ingressClass.isDefaultClass=false \
  --set service.spec.type=ClusterIP \
  --wait --timeout 300s
kubectl apply -f - <<'YAML'
apiVersion: gateway.networking.k8s.io/v1
kind: GatewayClass
metadata:
  name: cka-traefik
spec:
  controllerName: traefik.io/gateway-controller
YAML

kubectl apply -f https://raw.githubusercontent.com/metallb/metallb/v0.16.2/config/manifests/metallb-native.yaml
kubectl -n metallb-system rollout status deployment/controller --timeout=240s
kubectl -n metallb-system rollout status daemonset/speaker --timeout=240s
# kind marks nodes as excluded from external load balancers; this is a disposable lab.
kubectl label nodes --all node.kubernetes.io/exclude-from-external-load-balancers- >/dev/null
# Reserve a small free range at the high end of kind's IPv4 subnet, not a host LAN.
POOL="$(docker network inspect kind | python3 "$ROOT/cluster/network_pool.py")"
kubectl apply -f - <<YAML
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: cka-kind
  namespace: metallb-system
spec:
  addresses: ["$POOL"]
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata:
  name: cka-kind
  namespace: metallb-system
spec:
  ipAddressPools: [cka-kind]
YAML
echo 'Ingress, Gateway API and LoadBalancer controllers are ready.'
kubectl annotate namespace cka-network-system "cka-kit/network-addons=$ADDON_REVISION" --overwrite >/dev/null
