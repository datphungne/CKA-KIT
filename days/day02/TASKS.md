# Day 02 — Workloads & Scheduling

**Initialize:** From the kit root, `bash days/day02/setup.sh`. **Score:** `bash days/day02/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d02` unless the task explicitly says otherwise.

## Exercise 02.1 — Rollout / rollback (12 min)

**Your mission:** The `store` Deployment already has 4 replicas on `nginx:1.26`. Roll it to `nginx:1.27`, confirm success, then roll back. Preserve 4 replicas.

**Pass when:** Final image `nginx:1.26`, 4 ready replicas; rollout history shows revisions.

**Check yourself:**

```bash
kubectl -n cka-d02 rollout history deploy/store
```

## Exercise 02.2 — ConfigMaps & Secrets (12 min)

**Your mission:** Create ConfigMap `app-config` with `MODE=production` and Secret `app-secret` with `TOKEN=cka123`. Create `config-test` Pod running `busybox:1.36` with sleep; expose both as environment variables `MODE` and `TOKEN`.

**Pass when:** Both environment variables visible in the container.

**Check yourself:**

```bash
kubectl -n cka-d02 exec config-test -- printenv MODE TOKEN
```

## Exercise 02.3 — Node affinity (12 min)

**Your mission:** Label one worker node `disk=ssd` (record its name). Create Pod `ssd-pod`, `nginx:1.27`, with **required** nodeAffinity selecting `disk=ssd`.

**Pass when:** Pod Ready on the labeled worker; required affinity exists.

**Check yourself:**

```bash
kubectl -n cka-d02 get pod ssd-pod -o wide
```

## Exercise 02.4 — Taint and toleration (12 min)

**Your mission:** On that same worker, add taint `dedicated=exam:NoSchedule`. Create `tolerant-pod` using `nginx:1.27`, required affinity to `disk=ssd`, toleration for that taint. **Remove the taint after verifying**.

**Pass when:** Pod runs on the intended worker; toleration recorded.

**Check yourself:**

```bash
kubectl -n cka-d02 describe pod tolerant-pod
```

## Exercise 02.5 — Probes & resource limits (15 min)

**Your mission:** Create Deployment `healthy-web`, 2 replicas on `nginx:1.27`, readiness and liveness HTTP probes for `/` on port 80, CPU request `100m`, memory limit `128Mi`.

**Pass when:** Both replicas Ready, correct probes and resources.

**Check yourself:**

```bash
kubectl -n cka-d02 get deploy healthy-web -o yaml
```

## End of day

Run:

```bash
bash days/day02/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 02.6 — Recover a failed rollout without losing service (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** A release contains an invalid image. Restore a healthy version and configure a safe update strategy.

1. Diagnose seeded Deployment `lab06-release` and Service `lab06-release`. Its image tag is invalid and its readiness port is wrong.
2. Run 3 replicas of nginx:1.27 with readiness HTTP `/` on port 80.
3. Use RollingUpdate with `maxSurge: 1`, `maxUnavailable: 0`, `revisionHistoryLimit: 3` and `minReadySeconds: 2`.
4. Confirm rollout completion and ready Service endpoints. Test HTTP from `lab06-client` and record the final Deployment state.

**Pass when:** All 3 updated replicas are Ready, both rollout controls are set, and the client reaches the release Service. Save the final inspection report to `answers/day02-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab06.txt
```

## Exercise 02.7 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab07-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab07-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab07-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day02-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab07.txt
```

## Exercise 02.8 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab08-blue` and `lab08-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab08-blue-content` serves `release=blue`; `lab08-green-content` serves `release=green`.
3. Create Service `lab08-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab08-client`, retrieve the page through `lab08-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day02-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab08.txt
```

## Exercise 02.9 — Separate startup, readiness and liveness (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** A web service needs three independent health gates and predictable resource use.

1. Create Deployment `lab09-health`, 2 nginx:1.27 replicas.
2. Set startupProbe, readinessProbe and livenessProbe to HTTP `/` on port 80. Set startup failureThreshold 30 and periodSeconds 2.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Use a named container port `http` at 80.
4. Expose Service `lab09-health` using targetPort `http`; create client `lab09-client` and verify HTTP through the named-port Service.

**Pass when:** Both replicas are Ready, all three probes and resources are configured, and the named-port Service returns HTTP successfully. Save the final inspection report to `answers/day02-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab09.txt
```

## Exercise 02.10 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab10-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab10-frontend` and create PodDisruptionBudget `lab10-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day02-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab10.txt
```

## Exercise 02.11 — Prepare and gracefully stop a web process (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** A web container needs lifecycle hooks, a health gate and time to finish during termination.

1. Create Deployment `lab11-lifecycle`, 2 nginx:1.27 replicas.
2. Set postStart exec to write `hook-ready` into `/usr/share/nginx/html/health.txt`, and preStop exec to sleep 3 seconds.
3. Set terminationGracePeriodSeconds 15 and HTTP readiness `/health.txt` on port 80.
4. Expose Service `lab11-lifecycle`, create busybox client `lab11-client` and verify `/health.txt` returns `hook-ready`.

**Pass when:** Both replicas pass the file-based readiness gate, the lifecycle hooks and grace period match, and the Service serves `hook-ready`. Save the final inspection report to `answers/day02-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab11.txt
```

## Exercise 02.12 — Release a configured application (20 min)

**Workspace:** `cka-d02-workshop`. Use `kubectl -n cka-d02-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab12-settings` with `MODE=production` and `REGION=local`, and Secret `lab12-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab12-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab12-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day02-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d02-workshop get pods,deploy,svc,job,pvc
cat answers/day02-lab12.txt
```
