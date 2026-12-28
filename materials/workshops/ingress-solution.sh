#!/usr/bin/env bash
set -euo pipefail
NS=cka-d03
kubectl -n "$NS" expose deployment api --name=api-svc --port=8080 --target-port=80 --dry-run=client -o yaml | kubectl -n "$NS" apply -f -
kubectl -n "$NS" apply -f - <<'MANIFEST'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-ingress
spec:
  ingressClassName: cka-traefik
  rules:
  - host: cka.local
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: api-svc
            port:
              number: 8080
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: api-gateway
spec:
  gatewayClassName: cka-traefik
  listeners:
  - name: http
    port: 8000
    protocol: HTTP
    hostname: gateway.cka.local
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: api-route
spec:
  parentRefs:
  - name: api-gateway
    sectionName: http
  hostnames: [gateway.cka.local]
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: api-svc
      port: 8080
MANIFEST
kubectl -n "$NS" wait --for=condition=Ready pod/dns-client --timeout=120s
kubectl -n "$NS" wait --for=condition=Programmed gateway/api-gateway --timeout=120s
for HOST in cka.local gateway.cka.local; do
  for attempt in $(seq 1 30); do
    if kubectl -n "$NS" exec dns-client -- wget -T 3 -qO- --header="Host: $HOST" http://cka-traefik.cka-network-system.svc.cluster.local > /tmp/cka-route-test.txt; then break; fi
    sleep 2
  done
  grep -q 'Welcome to nginx' /tmp/cka-route-test.txt
done
kubectl -n "$NS" get ingress,gateway,httproute -o yaml > answers/day03-routing.txt
