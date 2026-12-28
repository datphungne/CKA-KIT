# Day 10 — Timed Mock Exam A — 100 Points

**Initialize:** From the kit root, `bash days/day10/setup.sh`. **Score:** `bash days/day10/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d10` unless the task explicitly says otherwise.

> **Mock rule:** Complete all five sections within **120 minutes**. Each section carries the points shown in its title. Automated verification is partial and is **not** the official CKA scoring system.

## Exercise 10.1 — Cluster admin [25 pts] (25 min)

**Your mission:** Without harming your cluster, record etcd static Pod location, kubelet version, and a **validated etcd snapshot** on a disposable control plane. Save notes `answers/day10-admin.txt`.

**Pass when:** Snapshot exists; report accurately documents node/control-plane state.

**Check yourself:**

```bash
Manual inspect: admin/VM-TRACK.md
```

## Exercise 10.2 — Networking [20 pts] (25 min)

**Your mission:** Fix `backend-svc` selector. Create Service `bad-image-svc` for `bad-image` Deployment after repairing its image. Configure NetworkPolicy `trusted-only` selecting `app=backend`, permitting only Pods `role=trusted` on TCP/80.

**Pass when:** Endpoints Ready and traffic allowed/denied as specified.

**Check yourself:**

```bash
kubectl -n cka-d10 get svc,netpol
```

## Exercise 10.3 — Workloads [15 pts] (20 min)

**Your mission:** Create `mock-web` Deployment, 3 replicas, `nginx:1.27`, readiness HTTP `/:80`, ConfigMap `mock-config` setting `MODE=test`, exposed as env var `MODE`.

**Pass when:** 3/3 Ready, probe and env correctly configured.

**Check yourself:**

```bash
kubectl -n cka-d10 get deploy mock-web -o yaml
```

## Exercise 10.4 — RBAC / maintenance [25 pts] (25 min)

**Your mission:** Create SA `mock-viewer`, Role `mock-reader` get/list/watch Pods, binding `mock-reader-binding`; safely cordon/drain/uncordon a worker and record in `answers/day10-maintenance.txt`.

**Pass when:** RBAC limited to read Pods; all nodes schedulable.

**Check yourself:**

```bash
kubectl auth can-i list pods --as=system:serviceaccount:cka-d10:mock-viewer -n cka-d10
```

## Exercise 10.5 — Storage [15 pts] (25 min)

**Your mission:** Create PVC `mock-data` 1Gi via dynamic provisioner; Pod `mock-writer` using `busybox:1.36` mounts claim at `/data`. Write `mock-10` to `/data/proof.txt`.

**Pass when:** PVC Bound, Pod Ready, data readable.

**Check yourself:**

```bash
kubectl -n cka-d10 exec mock-writer -- cat /data/proof.txt
```

## End of day

Run:

```bash
bash days/day10/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 10.6 — Recover a failed rollout without losing service (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** A release contains an invalid image. Restore a healthy version and configure a safe update strategy.

1. Diagnose seeded Deployment `lab06-release` and Service `lab06-release`. Its image tag is invalid and its readiness port is wrong.
2. Run 3 replicas of nginx:1.27 with readiness HTTP `/` on port 80.
3. Use RollingUpdate with `maxSurge: 1`, `maxUnavailable: 0`, `revisionHistoryLimit: 3` and `minReadySeconds: 2`.
4. Confirm rollout completion and ready Service endpoints. Test HTTP from `lab06-client` and record the final Deployment state.

**Pass when:** All 3 updated replicas are Ready, both rollout controls are set, and the client reaches the release Service. Save the final inspection report to `answers/day10-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab06.txt
```

## Exercise 10.7 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab07-backend`, 2 nginx:1.27 replicas, and Service `lab07-backend` on port 80.
2. Create busybox Pods `lab07-trusted` and `lab07-outsider`. Label only the trusted one `access=lab07-approved`.
3. Create NetworkPolicy `lab07-backend-ingress` selecting only `app=lab07-backend`. Permit ingress TCP/80 from Pods with `access=lab07-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day10-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab07.txt
```

## Exercise 10.8 — Persist and serve a generated page (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** An initialization step must place data on persistent storage before a web process serves it.

1. Create PVC `lab08-data`, ReadWriteOnce, 100Mi, using the default StorageClass.
2. Create Pod `lab08-writer` with init container `seed` (busybox:1.36) writing `persistent-order-42` into `/data/index.html` on this claim.
3. Run nginx:1.27 container `web` mounting the claim at `/usr/share/nginx/html`. Set Pod label app to its name.
4. Expose Service `lab08-writer`, create client `lab08-client`, fetch the persisted page through the Service and record the response.

**Pass when:** The PVC is Bound, the initialized web Pod is Ready, and its Service serves the page from the claim. Save the final inspection report to `answers/day10-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab08.txt
```

## Exercise 10.9 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab09-reader`, Role `lab09-read` and RoleBinding `lab09-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab09-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day10-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab09.txt
```

## Exercise 10.10 — Release a configured application (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab10-settings` with `MODE=production` and `REGION=local`, and Secret `lab10-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab10-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab10-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day10-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab10.txt
```

## Exercise 10.11 — Schedule and test a maintenance job (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** Prepare a periodic maintenance task and prove it can run without waiting for the next schedule.

1. Create ConfigMap `lab11-config` with `MESSAGE=maintenance-ok`.
2. Create CronJob `lab11-maintenance`, schedule `*/15 * * * *`, `concurrencyPolicy: Forbid`, `suspend: true`, successful history 2, failed history 1.
3. Its busybox container must read MESSAGE through a ConfigMap key reference, print it and exit; use restartPolicy Never.
4. Create one-off Job `lab11-once` from that CronJob, wait until it is Complete, and save its logs in the evidence file. Leave the CronJob suspended so practice does not accumulate background Jobs.

**Pass when:** The suspended CronJob has the required scheduling settings and the one-off Job completes with `maintenance-ok` in its log. Save the final inspection report to `answers/day10-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab11.txt
```

## Exercise 10.12 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d10-workshop`. Use `kubectl -n cka-d10-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab12-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab12-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab12-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day10-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d10-workshop get pods,deploy,svc,job,pvc
cat answers/day10-lab12.txt
```
