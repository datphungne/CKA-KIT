# Day 05 — kubeadm, Control Plane & etcd [ADMIN TRACK]

**Initialize:** From the kit root, `bash days/day05/setup.sh`. **Score:** `bash days/day05/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d05` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

**Node access:** the lab terminal has no Docker access. Open a shell on a node the way you would `ssh` in the exam: `kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36`, then `chroot /host`. Delete the `node-debugger-*` Pods when you are done.

## Exercise 05.1 — Inspect kubeadm init setup (15 min)

**Your mission:** On the disposable kind control-plane container, locate `/etc/kubernetes/manifests/` and `/etc/kubernetes/admin.conf`. Save results of `kubeadm version` and `kubectl get nodes` into `answers/day05-cluster.txt`.

**Pass when:** You identify 1 control plane and 2 workers.

**Check yourself:**

```bash
kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36 -- chroot /host kubeadm version
```

## Exercise 05.2 — Create a join command (12 min)

**Your mission:** Inside the kind control-plane container, use `kubeadm token create --print-join-command`. Record a **redacted** form in `answers/day05-join.txt`. Do not publish a live token.

**Pass when:** Valid join-command structure, token redacted.

**Check yourself:**

```bash
kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36 -- chroot /host kubeadm token list
```

## Exercise 05.3 — Static control-plane Pods (12 min)

**Your mission:** Inspect API server, scheduler, controller-manager, and etcd static Pod manifest paths. Save a summary of at least 2 flags for each into `answers/day05-static-pods.txt`.

**Pass when:** All four components, two actual flags each.

**Check yourself:**

```bash
kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36 -- chroot /host ls /etc/kubernetes/manifests
```

## Exercise 05.4 — etcd snapshot (20 min)

**Your mission:** On an isolated disposable cluster, run `etcdctl snapshot save` inside the etcd container using Kubernetes-managed TLS credentials and save backup to an accessible path. Verify snapshot status (or inspect with `etcdutl`). Never run restore against your shared lab cluster.

**Pass when:** Snapshot verified and saved outside the live data directory.

**Check yourself:**

```bash
kubectl -n kube-system get pod -l component=etcd
```

## Exercise 05.5 — kubeadm join / restore [VM ONLY] (40 min)

**Your mission:** Using a **separate pair of throwaway Linux VMs**, initialize a control plane using kubeadm, install a CNI and join worker; practice restoring a snapshot on a disposable clone. This cannot be honestly simulated by creating an extra Pod in kind.

**Pass when:** VM cluster Ready and restored resources verified.

**Check yourself:**

```bash
Manual host check; use admin/VM-TRACK.md
```

## End of day

Run:

```bash
bash days/day05/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 05.6 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab06-reader`, Role `lab06-read` and RoleBinding `lab06-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab06-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day05-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab06.txt
```

## Exercise 05.7 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab07-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab07-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab07-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day05-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab07.txt
```

## Exercise 05.8 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab08-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab08-frontend` and create PodDisruptionBudget `lab08-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day05-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab08.txt
```

## Exercise 05.9 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab09-headless` with port 80, selecting `app=lab09-archive`.
2. Create StatefulSet `lab09-archive`, 2 nginx:1.27 replicas, serviceName `lab09-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab09-client`, request `lab09-archive-0.lab09-headless` and `lab09-archive-1.lab09-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day05-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab09.txt
```

## Exercise 05.10 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab10-config` with `APP_ENV=stage` and Secret `lab10-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab10-agent`, labelled `app=lab10-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day05-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab10.txt
```

## Exercise 05.11 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab11-app` and busybox Pod `lab11-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day05-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab11.txt
```

## Exercise 05.12 — Constrain storage and configuration object growth (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A team can accidentally create too many claims and configuration objects. Set scoped object budgets without restricting other workshop Pods.

1. Create ResourceQuota `lab12-budget` with hard limits `count/configmaps=30`, `count/secrets=30`, `persistentvolumeclaims=20`.
2. Create ConfigMap `lab12-settings` with `MODE=bounded`, Secret `lab12-key` with `KEY=budget-key`, and PVC `lab12-data` (100Mi, ReadWriteOnce).
3. Create busybox Pod `lab12-consumer`, inject MODE from the ConfigMap, mount the Secret read-only at `/key` and mount the PVC at `/data`.
4. Write the runtime MODE to `/data/mode.txt`. Verify it reads `bounded`, the claim binds, and the quota status reports its object usage.

**Pass when:** The quota exists with the specified object budgets, its consumer is Ready, and the mounted claim contains the configured mode. Save the final inspection report to `answers/day05-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab12.txt
```

## Exercise 05.13 — Prepare Linux, containerd and Kubernetes packages [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** On cp1, cp2, cp3 and worker, configure the host prerequisites,
containerd and versioned Kubernetes packages. On lb, install HAProxy in lesson 02.
Use the network plan in `admin/vm/README.md` and confirm the actual VM addresses first.

1. Check hostname, UUID, IP, time synchronization, RAM and CPU. Give each VM its role's hostname.
2. Disable swap persistently, enable IPv4 forwarding and bridge netfilter.
3. Install containerd, select the systemd cgroup driver and verify the CRI socket.
4. Install matching kubeadm/kubelet/kubectl 1.36.0 packages from the versioned repository and hold them.

**Pass when:** `bash verify.sh infrastructure` passes on every Kubernetes VM;
containerd is active, swap is off after reboot and the CRI reports RuntimeReady.
Before CNI installation NetworkReady may be false. Explain why kubelet can restart
before `kubeadm init` supplies its configuration.

**Full runbook and reference answer:** `admin/vm/01-infrastructure.md`. Read `admin/vm/README.md` first.

## Exercise 05.14 — Bootstrap kubeadm and join a worker [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Build a working two-node cluster behind a stable API endpoint.
Complete infrastructure preparation first. Run role-specific commands over SSH.

1. On lb, configure HAProxy TCP/6443 to the three future control-plane addresses; initially cp2/cp3 are unavailable.
2. On cp1, run kubeadm init with controlPlaneEndpoint 192.168.56.10:6443, Pod CIDR 10.244.0.0/16 and containerd CRI socket.
3. Install Calico through its operator, configure the matching Pod CIDR and VXLAN, and join worker using a fresh token.
4. Create two web replicas on worker, expose ClusterIP and verify HTTP and DNS from a client Pod.

**Pass when:** `bash verify.sh cluster` passes on cp1 with at least two Ready
nodes, Calico reports Available, both web replicas are Ready, HTTP works and
`kubernetes.default.svc.cluster.local` resolves. The kubeconfig uses the load
balancer address, not cp1's individual address.

**Full runbook and reference answer:** `admin/vm/02-bootstrap.md`. Read `admin/vm/README.md` first.

## Exercise 05.15 — Build and test a highly available control plane [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Extend the existing cluster to three control-plane VMs and a
three-member stacked etcd cluster behind the HAProxy endpoint.

1. Prepare cp2/cp3 using lesson 01; verify unique identities and connectivity to cp1/lb.
2. Upload certificates on cp1, generate a fresh token and join each new control plane using its own advertise address.
3. Verify all three control planes, all three etcd members and API health through HAProxy. Inspect the difference between stacked and external etcd topologies.
4. Stop the Kubernetes services on cp3; from cp1 prove API writes and application HTTP continue through the load balancer. Restore cp3 and verify all nodes recover.

**Pass when:** `bash verify.sh ha` passes on cp1 before and after the outage;
API create/read/delete operations and HTTP succeed during the outage. Explain
why two etcd members cannot tolerate losing one, and why the single HAProxy VM
remains a failure point (production needs a redundant LB/VIP).

**Full runbook and reference answer:** `admin/vm/03-ha.md`. Read `admin/vm/README.md` first.

## Exercise 05.16 — Upgrade a kubeadm cluster one minor version [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Upgrade the VM cluster from 1.36.0 to 1.37.0 while observing
version skew, draining one node at a time and maintaining application availability.
Read the version-specific official kubeadm upgrade page first.

1. Back up etcd on cp1 and save current node versions. Check kubeadm upgrade plan.
2. Change package repositories to v1.37 on each node as you reach it. Upgrade kubeadm first.
3. On cp1 run kubeadm upgrade apply; on cp2/cp3 and worker run kubeadm upgrade node. Never run apply on the worker.
4. Drain the node, upgrade kubelet/kubectl, reload systemd, restart kubelet, uncordon and wait for Ready before moving to the next node. Lesson 03 spreads the web replicas and adds a disruption budget. Standalone teaching Pods need `--force` and must be recreated afterward; controller-managed applications reschedule automatically.

**Pass when:** `bash verify.sh upgraded` passes on cp1, all four nodes are
Ready at v1.37.0, the API through HAProxy is healthy and application HTTP works.
Retain pre-upgrade snapshot validation and node-version reports. Explain why
skipping minor versions or upgrading kubelet ahead of the API server is invalid.

**Full runbook and reference answer:** `admin/vm/04-upgrade.md`. Read `admin/vm/README.md` first.

## Exercise 05.17 — Diagnose CRI, CNI and CSI interfaces [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Trace the runtime, network and storage interfaces from node
configuration to working workloads. Use the VM cluster and compare with kind.

1. Inspect containerd CRI info, kubelet runtime endpoint and cgroup drivers. Map a Kubernetes Pod to its sandbox/container with crictl.
2. Inspect /etc/cni/net.d and /opt/cni/bin, Calico DaemonSet, Pod CIDRs, routes and cross-node traffic. Identify where NetworkPolicy is enforced.
3. Install the pinned upstream CSI hostpath driver on this disposable lab. Inspect CSIDriver/CSINode objects, controller and node plugins, then create a StorageClass using hostpath.csi.k8s.io.
4. Create and consume a claim; inspect its PV spec.csi, volumeHandle and node affinity. Explain why CSI hostpath is a single-node teaching driver and why local-path is not a CSI driver.

**Pass when:** `bash verify.sh interfaces` passes on cp1, crictl info shows
RuntimeReady, cross-node traffic and policy tests succeed, and a real CSI-backed
PVC is Bound and readable. Record the CRI endpoint, CNI config and CSI driver name.

**Full runbook and reference answer:** `admin/vm/05-interfaces.md`. Read `admin/vm/README.md` first.

## Exercise 05.18 — Recover node services and control-plane certificates [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Diagnose actual Linux node failures and certificate lifecycle
on the disposable VMs. Keep a working SSH session on cp1 throughout.

1. On worker, stop containerd. From cp1 inspect Ready conditions/events; on worker inspect journalctl, systemctl and crictl. Restart containerd and verify recovery.
2. Repeat for kubelet. Explain why stopping kubelet alone does not immediately stop already running containers.
3. On cp3, inspect kubeadm certificate expiry, back up PKI and renew apiserver certificate. Restart its static Pod and verify TLS/API health through HAProxy.
4. Inspect kubelet configuration, static manifests and logs. Compare node-service failure with an invalid static-Pod argument from the kind recovery drills.

**Pass when:** `bash verify.sh recovery` passes on cp1 after each fault is
repaired; all nodes recover, expiry output is recorded and the renewed API server
is healthy. Do not stop containerd on all control planes at once.

**Full runbook and reference answer:** `admin/vm/06-recovery.md`. Read `admin/vm/README.md` first.

## Exercise 05.19 — Complete a VM cluster operations capstone [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Complete a 90-minute practical review using the HA cluster
without opening the reference answer. Collect live evidence for every requirement.

1. Confirm three control planes, healthy etcd quorum, all nodes on 1.37.0 and the load-balanced API endpoint.
2. Create a least-privilege ServiceAccount in namespace vm-check that can list Pods but cannot read Secrets. Prove both permissions using impersonation.
3. Deploy two web replicas with probes and requests/limits, expose their Service, and restrict ingress to the test client using NetworkPolicy. Prove allowed and denied traffic using the Service IP.
4. Recreate a consumer of the CSI claim and verify its data persists. Drain/uncordon the worker and inspect rescheduling and any local-storage constraints.
5. Back up etcd, validate the snapshot, repair one node-service fault, then rerun the full acceptance checklist.

**Pass when:** `bash verify.sh capstone` passes on cp1; RBAC allowed/denied,
NetworkPolicy allowed/denied, CSI data after Pod recreation, and the validated
snapshot are all demonstrated. Review these functional results manually; the
verifier checks cluster health and CSI state but does not award an official score.

**Full runbook and reference answer:** `admin/vm/07-capstone.md`. Read `admin/vm/README.md` first.
