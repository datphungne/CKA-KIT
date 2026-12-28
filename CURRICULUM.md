# CKA curriculum coverage

Reviewed against the [Linux Foundation domains and competencies](https://training.linuxfoundation.org/certified-kubernetes-administrator-cka-program-changes/)
and [CNCF domain weights](https://github.com/cncf/curriculum/blob/main/cka/README.md)
on 2026-11-17. This maps every published competency to concrete practice.
It is a curriculum map, not a promise to reproduce every possible exam question.

**Complete both tracks:** the web console's kind exercises and the separate
[VM administration labs](admin/vm/README.md). Seven VM workshops are visible in
Day 05 (13–19) but deliberately graded MANUAL. A kind-only run does not complete the
installation, HA and lifecycle objectives. Other MANUAL original exercises keep
their explicit review requirements. All lessons have progressive hints and a
reference answer; automatic checks inspect live behavior where feasible.

| Domain / published competency | Exercises | Acceptance evidence |
| --- | --- | --- |
| **Cluster Architecture, Installation & Configuration — 25%** | | |
| Manage RBAC | 06.2, 06.3, 15.4, 05.19 | Allowed and denied impersonation checks; namespace and cluster roles; CSR user |
| Prepare underlying infrastructure | 05.13 / VM 01 | Swap, sysctls, unique hosts, containerd CRI, cgroups and held packages |
| Create/manage clusters with kubeadm | 05.14 / VM 02 | init, CNI install, worker join; Ready nodes and application HTTP/DNS |
| Manage cluster lifecycle | 05.16, 05.18 / VM 04, 06; 06.1; 15.1–15.2 | Sequential minor upgrade, drain/uncordon, certificate lifecycle, snapshot and full restore |
| Implement/configure HA control plane | 05.15 / VM 03 | Three control planes and etcd members, load-balanced API, writes during a control-plane outage |
| Install cluster components using Helm/Kustomize | 20.13, 08.13; 06.4–06.5 | Helm installs a running operator; editable Kustomize deploys a functioning DNS component |
| Understand CNI/CSI/CRI extension interfaces | 20.5, 05.17 / VM 05 | Runtime socket/sandboxes, CNI files/routes, CSI driver registration and CSI-backed PVC |
| CRDs and installing/configuring operators | 20.1–20.2, 20.13–20.14 | Schema validation, Helm operator installation, owned child workloads, CR updates and self-healing |
| **Workloads & Scheduling — 15%** | | |
| Deployments, rolling updates and rollbacks | 02.1, 09.1, 20.3 | Healthy rollout, revision and image checks; Helm rollback |
| ConfigMaps/Secrets configure applications | 02.2, 01.6, 19.2, 19.7 | Runtime values, mounted config and recovery from missing keys |
| Configure workload autoscaling | 16.5 | HPA target/metrics, resource requests and metrics-server |
| Robust self-healing deployments | 02.5, 17.1–17.2, 17.5, 19.10–19.11 | Probes, controllers, init/sidecars, StatefulSet and readiness recovery |
| Pod admission and scheduling | 02.3–02.5, 16.1–16.4, 17.4 | Affinity, taints, quotas/defaults, priority, disruption budgets and Pod Security Admission |
| **Services & Networking — 20%** | | |
| Pod connectivity | 03.1–03.3, 18.1–18.3, 05.17 / VM 05 | Pod/Service traffic, DNS, cross-node placement and CNI inspection |
| Define/enforce NetworkPolicies | 03.4, 18.1–18.3, 05.19 / VM 07 | Positive and negative traffic tests, DNS egress and namespace selectors |
| ClusterIP/NodePort/LoadBalancer and endpoints | 03.1–03.2, 03.13, 18.5 | Ready EndpointSlices, node port, assigned MetalLB IP with real HTTP, manual EndpointSlice |
| Gateway API ingress traffic | 03.5, 03.14 | Programmed Gateway, current Accepted/ResolvedRefs and HTTP with correct Host; broken-backend repair |
| Ingress controllers and resources | 03.5 | Installed Traefik IngressClass, host/path rules and HTTP through the controller |
| Understand/use CoreDNS | 03.3, 08.2, 08.13 | Cluster DNS query plus diagnosis/configuration/redeployment of isolated CoreDNS |
| **Storage — 10%** | | |
| StorageClasses and dynamic provisioning | 04.3, 04.13 | Custom StorageClass, delayed binding, provisioned PV class and topology |
| Volume types, access modes, reclaim policies | 04.1–04.2, 04.4–04.5, 01.7, 01.11, 05.17 | Local PV, PVC, emptyDir, projected volumes, Retain recovery, CSI and mode inspection |
| Manage PVs/PVCs | 04.1–04.13, 19.3, 19.8 | Bind, mount, persist after recreation and repair missing claims |
| **Troubleshooting — 30%** | | |
| Clusters/nodes | 08.4, 11.1, 11.4, 05.18 / VM 06 | kubelet/containerd outage, journalctl/crictl, kubeconfig and node health recovery |
| Cluster components | 08.5, 11.5, 15.2, 08.13 | API server/scheduler faults, full etcd restore and bad CoreDNS plugin |
| Resource monitoring | 19.5, 16.5, 11.1 | Live node/Pod metrics, HPA inputs and OOM diagnosis |
| Container output streams | 17.2, 19.1, 01.10 | Named-container and previous-container logs, sidecar collection |
| Services/networking | 07.4–07.5, 08.1–08.2, 03.14, 19.12 | Selectors, ports, readiness, DNS, EndpointSlices and Gateway backend references |

The three original mocks (Days 10/12/14) keep their two-hour, 100-point scoring
for exercises 1–5. Workshops 6–12 are extra practice. Use the separate VM
capstone to assess infrastructure/HA/lifecycle work; mock scores in this kit
are self-assessment and cannot establish an official CKA result.

Network controllers installed on first Day 03 setup remain as reusable cluster
prerequisites. Day cleanup removes lesson resources, while deleting the kind
cluster removes controllers and CRDs too. LoadBalancer addresses are reachable
from kind networking; Docker Desktop does not automatically route those addresses
from the Windows/macOS host. The automatic traffic test runs from a Pod.
