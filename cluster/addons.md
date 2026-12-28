# Lab addons

Day 03 setup automatically runs guarded `cluster/network-addons.sh` on the
dedicated kind cluster. Ingress and Gateway API are required curriculum work.

| Component | Pinned version | Purpose |
| --- | --- | --- |
| Traefik Helm chart | 42.4.0 | Ingress and Gateway API controller, namespace cka-network-system |
| Gateway API CRDs | v1.6.1 | GatewayClass, Gateway, HTTPRoute and related standard APIs |
| MetalLB native | v0.16.2 | Real external-IP assignment and L2 advertisement |
| metrics-server | v0.9.1 | Installed by Days 16/19 for HPA and resource monitoring |

The controller Service `cka-traefik.cka-network-system.svc.cluster.local:80`
forwards to Traefik's web entrypoint on port 8000. IngressClass and GatewayClass
are both named `cka-traefik`. Day 03 asks learners to create their own Gateway,
Ingress and routes. Its graders check successful HTTP and current Gateway/route
conditions, not object existence alone.

`cluster/network_pool.py` selects an eight-address range at the high end of the
Docker **kind** IPv4 subnet, excluding currently attached containers and the
gateway. Reserve this range for the lab: do not attach arbitrary containers at
those static IPs. Setup fails rather than choosing addresses from your physical
LAN. MetalLB advertises these addresses within kind's network. Docker Desktop
does not automatically route them from Windows/macOS; test from a Pod as the
exercise specifies. No listener or route is installed on the host.

Day cleanup removes per-day resources; controllers, their CRDs and the address
pool persist as shared prerequisites until the practice cluster is deleted.
First setup needs Internet and extra image pulls. If controller installation
fails, setup fails visibly; repair the cause and Start Lab again.

Day 20's `charts/training-operator` is an educational operator, not a production
operator framework. Helm installs its CRD, service account, namespaced RBAC and
reconciliation loop. WebApp custom resources drive Deployment replicas, HTTP
content and owned Services/ConfigMaps; deleting a child Deployment triggers
recreation. Ending Day 20 removes its CRD and namespace, including the operator.

References: [Traefik Helm chart](https://github.com/traefik/traefik-helm-chart),
[Gateway API](https://gateway-api.sigs.k8s.io/),
[MetalLB](https://metallb.io/installation/),
[metrics-server](https://github.com/kubernetes-sigs/metrics-server).
