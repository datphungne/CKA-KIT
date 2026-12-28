# Day 08 — Cluster Troubleshooting — Safe & Isolated

**Initialize:** From the kit root, `bash days/day08/setup.sh`. **Score:** `bash days/day08/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d08` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

## Exercise 08.1 — Service port failure (12 min)

**Your mission:** `upstream-svc` targets port 8081 but `upstream` nginx listens on 80. Find the cause via endpoints and Pod specs; repair.

**Pass when:** Internal HTTP request works on Service port 80.

**Check yourself:**

```bash
kubectl -n cka-d08 get svc upstream-svc -o yaml
```

## Exercise 08.2 — CoreDNS path (12 min)

**Your mission:** From `net-client`, resolve `dns-backend-svc.cka-d08.svc.cluster.local`, then inspect CoreDNS service, Deployment and logs. Save the observed DNS result to `answers/day08-dns.txt`.

**Pass when:** DNS resolves and CoreDNS Pods healthy.

**Check yourself:**

```bash
kubectl -n cka-d08 exec net-client -- nslookup dns-backend-svc
```

## Exercise 08.3 — Pod scheduling (12 min)

**Your mission:** Cordon one worker, add required affinity to a new Pod `pinned-app` for that worker and observe Pending. Then safely restore scheduling so the Pod can run; uncordon worker.

**Pass when:** pinned-app Ready, worker uncordoned.

**Check yourself:**

```bash
kubectl -n cka-d08 get pod pinned-app -o wide
```

## Exercise 08.4 — kubelet outage [ISOLATED ONLY] (25 min)

**Your mission:** On dedicated kind node `cka-14d-worker2`, stop kubelet via `admin/host-fault.sh kubelet stop --confirm`. Diagnose NotReady and restore via `admin/host-fault.sh kubelet restore --confirm`. This changes the **node container**, not your real host.

**Pass when:** All nodes Ready after restore.

**Check yourself:**

```bash
kubectl get nodes
```

## Exercise 08.5 — API server outage [ISOLATED ONLY] (30 min)

**Your mission:** Run `admin/host-fault.sh apiserver break --confirm` to insert an invalid API-server flag into its static Pod manifest on the dedicated kind control-plane node. Diagnose by `docker exec`/crictl, then `admin/host-fault.sh apiserver restore --confirm`.

**Pass when:** API server reachable; all nodes recover.

**Check yourself:**

```bash
kubectl get --raw /readyz
```

## End of day

Run:

```bash
bash days/day08/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 08.6 — Recover a failed rollout without losing service (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** A release contains an invalid image. Restore a healthy version and configure a safe update strategy.

1. Diagnose seeded Deployment `lab06-release` and Service `lab06-release`. Its image tag is invalid and its readiness port is wrong.
2. Run 3 replicas of nginx:1.27 with readiness HTTP `/` on port 80.
3. Use RollingUpdate with `maxSurge: 1`, `maxUnavailable: 0`, `revisionHistoryLimit: 3` and `minReadySeconds: 2`.
4. Confirm rollout completion and ready Service endpoints. Test HTTP from `lab06-client` and record the final Deployment state.

**Pass when:** All 3 updated replicas are Ready, both rollout controls are set, and the client reaches the release Service. Save the final inspection report to `answers/day08-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab06.txt
```

## Exercise 08.7 — Repair missing keys and stale application configuration (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** An application cannot start because its environment and volume refer to configuration keys that do not exist.

1. Inspect seeded Deployment `lab07-config-app` and ConfigMap `lab07-settings`; preserve their names.
2. Provide ConfigMap keys `MODE=production` and `index.html=config-repaired`, and Secret `lab07-token` key `TOKEN=recovered-token`.
3. Run 2 nginx:1.27 replicas. Inject MODE and TOKEN with key references; mount index.html into nginx using a subPath mount. Restart the Deployment after repairing the configuration so the subPath mount is recreated.
4. Expose Service `lab07-config-app` and create client `lab07-client`; verify the repaired page and runtime MODE.

**Pass when:** Both replicas recover from configuration errors, use key references, and serve `config-repaired` through the Service. Save the final inspection report to `answers/day08-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab07.txt
```

## Exercise 08.8 — Recover a workload with a missing claim (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** An archive writer is Pending because its requested storage claim has never been created.

1. Diagnose seeded Pod `lab08-archive` and preserve its claim reference `lab08-missing`.
2. Create the missing PVC with ReadWriteOnce and 100Mi from the default StorageClass.
3. Provide ConfigMap `lab08-backup` with `record.txt=recovered-record`. Recreate the Pod with init container `restore` copying that file from `/backup` to `/data` on the claim.
4. Keep a busybox main container running with the claim at `/data`; verify the restored file is readable and save the Pod and claim state.

**Pass when:** The previously missing claim is Bound, the archive Pod is Ready, and its PVC holds `recovered-record`. Save the final inspection report to `answers/day08-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab08.txt
```

## Exercise 08.9 — Recover an application blocked by its init container (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** The application image is correct, but its prerequisite check fails before the main container can start.

1. Inspect Pod `lab09-blocked` and the previous output of its init container `validate`.
2. Create ConfigMap `lab09-input` with key `STATUS=ready`; mount it in the init container at `/input`.
3. The busybox init container must validate STATUS and write `validated` to an emptyDir named `work`. Container `app` must read that file and stay running.
4. Recreate the Pod if its immutable fields need changes. Verify both successful initialization and the running app, and save an inspection report.

**Pass when:** The repaired init container terminates successfully, the main container is Ready and its shared status file reads `validated`. Save the final inspection report to `answers/day08-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab09.txt
```

## Exercise 08.10 — Recover traffic from an incorrect readiness gate (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** The containers run but never enter Service endpoints because the health URL and port are wrong.

1. Inspect Deployment `lab10-unready` and Service `lab10-unready`.
2. Create ConfigMap `lab10-page` containing `health.txt=ready-now`, mount it at `/usr/share/nginx/html/health.txt` using subPath.
3. Repair the nginx readiness probe to HTTP `/health.txt` port 80, periodSeconds 2. Keep 2 replicas on nginx:1.27.
4. Create client `lab10-client`, verify the Service serves `/health.txt`, and record the Deployment readiness and Service state.

**Pass when:** Both replicas are Ready, the corrected probe checks the mounted file, and the Service returns `ready-now`. Save the final inspection report to `answers/day08-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab10.txt
```

## Exercise 08.11 — Allow DNS and one application egress destination (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.

1. Create Deployments and port-80 Services `lab11-api` and `lab11-decoy`, one nginx replica each.
2. Create busybox Pod `lab11-client` labelled `role=lab11-restricted`.
3. Create egress-only NetworkPolicy `lab11-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app=lab11-api` Pods in this namespace.
4. Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.

**Pass when:** The selected client reaches the API through DNS while HTTP to the healthy decoy is denied. Save the final inspection report to `answers/day08-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab11.txt
```

## Exercise 08.12 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab12-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab12-frontend` and create PodDisruptionBudget `lab12-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day08-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab12.txt
```

## Exercise 08.13 — Repair and configure a CoreDNS component with Kustomize (20 min)

**Workspace:** `cka-d08-workshop`. Use `kubectl -n cka-d08-workshop` for every namespaced operation in this exercise.

**Your mission:** An isolated CoreDNS Deployment has an invalid Corefile. Fix this component without breaking the shared kube-system DNS.

1. Inspect the logs of seeded Deployment `lab-dns` to identify its invalid plugin.
2. Create a Kustomize directory under `answers/dns-component` containing the ConfigMap, Deployment and Service. Repair Corefile to serve zone `exam.internal` on port 1053 using hosts: `10.20.30.40 api.exam.internal`.
3. Keep image registry.k8s.io/coredns/coredns:v1.12.0, mount the Corefile at /etc/coredns, and expose Service lab-dns UDP and TCP port 53 to 1053.
4. Apply the component with kubectl apply -k, restart the Deployment, and use busybox Pod dns-test to query api.exam.internal through the Service IP. Save logs and the successful answer.

**Pass when:** CoreDNS runs, the custom DNS answer is correct, and editable Kustomize files exist. Save the final inspection report to `answers/day08-lab13.txt`.

**Check yourself:**

```bash
kubectl -n cka-d08-workshop get pods,deploy,svc,job,pvc
cat answers/day08-lab13.txt
```
