# Day 06 — RBAC, Drain, Helm, Kustomize

**Initialize:** From the kit root, `bash days/day06/setup.sh`. **Score:** `bash days/day06/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d06` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

## Exercise 06.1 — Cordon / drain / uncordon (15 min)

**Your mission:** Seeded `maintenance-app` has 3 replicas. Choose a kind worker with a replica, cordon it, drain it (account for DaemonSets), verify app availability, and uncordon afterward.

**Pass when:** Worker schedulable, all 3 replicas available, and at least one replica was evicted and rescheduled by your drain.

**Check yourself:**

```bash
kubectl get nodes && kubectl -n cka-d06 get deploy maintenance-app
```

## Exercise 06.2 — Namespace RBAC (15 min)

**Your mission:** Create SA `auditor`, Role `pod-reader` permitting get/list/watch Pods only, RoleBinding `auditor-binding` in `cka-d06`.

**Pass when:** SA can list Pods but cannot delete Pods.

**Check yourself:**

```bash
kubectl auth can-i list pods --as=system:serviceaccount:cka-d06:auditor -n cka-d06
```

## Exercise 06.3 — Cluster RBAC (15 min)

**Your mission:** Create SA `node-auditor` in `cka-d06`, ClusterRole `cka-d06-node-reader` with get/list/watch nodes only, ClusterRoleBinding `cka-d06-node-reader` to SA.

**Pass when:** SA can list nodes but cannot patch nodes.

**Check yourself:**

```bash
kubectl auth can-i list nodes --as=system:serviceaccount:cka-d06:node-auditor
```

## Exercise 06.4 — Helm chart offline (20 min)

**Your mission:** Install local chart `charts/mini-web` using release name `cka-d06-web` in namespace `cka-d06`; then run `helm upgrade` to set replicaCount=3.

**Pass when:** Deployment `mini-web` has 3 ready replicas and Helm release is deployed.

**Check yourself:**

```bash
helm -n cka-d06 list
```

## Exercise 06.5 — Kustomize & extensions (20 min)

**Your mission:** Apply the provided Kustomize overlay `materials/kustomize/overlays/exam` after changing its image tag and replica count to `nginx:1.27`, 2 replicas. Inspect one CRD in your cluster (e.g. Calico). **VM bonus:** execute a supported kubeadm upgrade on throwaway VMs.

**Pass when:** `overlay-web` has 2 Ready replicas on correct image.

**Check yourself:**

```bash
kubectl -n cka-d06 get deploy overlay-web
```

## End of day

Run:

```bash
bash days/day06/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 06.6 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab06-reader`, Role `lab06-read` and RoleBinding `lab06-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab06-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day06-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab06.txt
```

## Exercise 06.7 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab07-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab07-frontend` and create PodDisruptionBudget `lab07-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day06-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab07.txt
```

## Exercise 06.8 — Recover a failed rollout without losing service (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** A release contains an invalid image. Restore a healthy version and configure a safe update strategy.

1. Diagnose seeded Deployment `lab08-release` and Service `lab08-release`. Its image tag is invalid and its readiness port is wrong.
2. Run 3 replicas of nginx:1.27 with readiness HTTP `/` on port 80.
3. Use RollingUpdate with `maxSurge: 1`, `maxUnavailable: 0`, `revisionHistoryLimit: 3` and `minReadySeconds: 2`.
4. Confirm rollout completion and ready Service endpoints. Test HTTP from `lab08-client` and record the final Deployment state.

**Pass when:** All 3 updated replicas are Ready, both rollout controls are set, and the client reaches the release Service. Save the final inspection report to `answers/day06-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab08.txt
```

## Exercise 06.9 — Promote an application through a Kustomize overlay (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** Create an editable base and a production overlay instead of copying a generated manifest by hand.

1. Create a base under `answers/day06-lab09/base` for Deployment `lab09-app` (nginx:1.26, 1 replica) and its port-80 Service.
2. Create an overlay under `answers/day06-lab09/prod`. Set namespace `cka-d06-workshop`, change the image to nginx:1.27 and replicas to 2, and apply label `environment=prod` to both resources and Pod templates.
3. Generate ConfigMap `lab09-settings` using configMapGenerator with `MODE=production`; disable the name suffix hash for this exercise.
4. Render with kubectl kustomize, apply with kubectl apply -k, and save the rendered YAML as the inspection report. Verify the live Deployment and Service.

**Pass when:** The production overlay files exist, the rendered report includes the required transformations, and the live resources match. Save the final inspection report to `answers/day06-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab09.txt
```

## Exercise 06.10 — Schedule and test a maintenance job (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** Prepare a periodic maintenance task and prove it can run without waiting for the next schedule.

1. Create ConfigMap `lab10-config` with `MESSAGE=maintenance-ok`.
2. Create CronJob `lab10-maintenance`, schedule `*/15 * * * *`, `concurrencyPolicy: Forbid`, `suspend: true`, successful history 2, failed history 1.
3. Its busybox container must read MESSAGE through a ConfigMap key reference, print it and exit; use restartPolicy Never.
4. Create one-off Job `lab10-once` from that CronJob, wait until it is Complete, and save its logs in the evidence file. Leave the CronJob suspended so practice does not accumulate background Jobs.

**Pass when:** The suspended CronJob has the required scheduling settings and the one-off Job completes with `maintenance-ok` in its log. Save the final inspection report to `answers/day06-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab10.txt
```

## Exercise 06.11 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab11-app` and busybox Pod `lab11-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day06-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab11.txt
```

## Exercise 06.12 — Prepare and gracefully stop a web process (20 min)

**Workspace:** `cka-d06-workshop`. Use `kubectl -n cka-d06-workshop` for every namespaced operation in this exercise.

**Your mission:** A web container needs lifecycle hooks, a health gate and time to finish during termination.

1. Create Deployment `lab12-lifecycle`, 2 nginx:1.27 replicas.
2. Set postStart exec to write `hook-ready` into `/usr/share/nginx/html/health.txt`, and preStop exec to sleep 3 seconds.
3. Set terminationGracePeriodSeconds 15 and HTTP readiness `/health.txt` on port 80.
4. Expose Service `lab12-lifecycle`, create busybox client `lab12-client` and verify `/health.txt` returns `hook-ready`.

**Pass when:** Both replicas pass the file-based readiness gate, the lifecycle hooks and grace period match, and the Service serves `hook-ready`. Save the final inspection report to `answers/day06-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d06-workshop get pods,deploy,svc,job,pvc
cat answers/day06-lab12.txt
```
