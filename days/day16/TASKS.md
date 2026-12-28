# Day 16 — Scheduling, Quotas & Autoscaling [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day16/setup.sh`. **Score:** `bash days/day16/verify.sh`.

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d16` unless the task explicitly says otherwise. Setup installs metrics-server if the cluster does not have it yet.

## Exercise 16.1 — ResourceQuota and LimitRange (15 min)

**Your mission:** Create ResourceQuota `ns-quota` with `pods=20`, `requests.cpu=2`, `requests.memory=2Gi`, `limits.cpu=4`, `limits.memory=4Gi`. Create LimitRange `ns-limits` giving containers a default request of `100m` CPU / `64Mi` memory and a default limit of `200m` / `128Mi`. Then create Pod `defaulted` (`nginx:1.27`) **without** a resources block.

**Pass when:** Quota and LimitRange match; Pod `defaulted` is Running with the defaults applied.

**Check yourself:**

```bash
kubectl -n cka-d16 describe quota ns-quota; kubectl -n cka-d16 get pod defaulted -o jsonpath='{.spec.containers[0].resources}'
```

## Exercise 16.2 — PriorityClass (10 min)

**Your mission:** Create PriorityClass `critical-batch` with value `1000000` and preemption policy `PreemptLowerPriority`. Run Pod `urgent` (`nginx:1.27`) with that class.

**Pass when:** Pod `urgent` is Running with priority 1000000.

**Check yourself:**

```bash
kubectl -n cka-d16 get pod urgent -o jsonpath='{.spec.priority}'
```

## Exercise 16.3 — PodDisruptionBudget (10 min)

**Your mission:** Deployment `web` runs 3 replicas. Protect it with PodDisruptionBudget `web-pdb` so that at least 2 Pods stay available during voluntary disruptions (drains).

**Pass when:** `web-pdb` selects the `web` Pods with `minAvailable: 2` and allows 1 disruption.

**Check yourself:**

```bash
kubectl -n cka-d16 get pdb web-pdb
```

## Exercise 16.4 — Spread replicas across nodes (12 min)

**Your mission:** Create Deployment `spread-web` (`nginx:1.27`, 2 replicas) whose Pods must never share a node, using **required** pod anti-affinity on `kubernetes.io/hostname`.

**Pass when:** Both replicas Ready on different nodes; required anti-affinity configured.

**Check yourself:**

```bash
kubectl -n cka-d16 get pods -l app=spread-web -o wide
```

## Exercise 16.5 — HorizontalPodAutoscaler (12 min)

**Your mission:** Autoscale Deployment `hpa-app` between 1 and 5 replicas targeting 50% average CPU utilization. Confirm metrics are flowing with `kubectl top`.

**Pass when:** HPA `hpa-app` targets the Deployment with min 1, max 5, CPU 50%, and reports a current CPU value.

**Check yourself:**

```bash
kubectl -n cka-d16 get hpa hpa-app; kubectl -n cka-d16 top pods
```

## End of day

Run:

```bash
bash days/day16/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 16.6 — Constrain storage and configuration object growth (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** A team can accidentally create too many claims and configuration objects. Set scoped object budgets without restricting other workshop Pods.

1. Create ResourceQuota `lab06-budget` with hard limits `count/configmaps=30`, `count/secrets=30`, `persistentvolumeclaims=20`.
2. Create ConfigMap `lab06-settings` with `MODE=bounded`, Secret `lab06-key` with `KEY=budget-key`, and PVC `lab06-data` (100Mi, ReadWriteOnce).
3. Create busybox Pod `lab06-consumer`, inject MODE from the ConfigMap, mount the Secret read-only at `/key` and mount the PVC at `/data`.
4. Write the runtime MODE to `/data/mode.txt`. Verify it reads `bounded`, the claim binds, and the quota status reports its object usage.

**Pass when:** The quota exists with the specified object budgets, its consumer is Ready, and the mounted claim contains the configured mode. Save the final inspection report to `answers/day16-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab06.txt
```

## Exercise 16.7 — Separate startup, readiness and liveness (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** A web service needs three independent health gates and predictable resource use.

1. Create Deployment `lab07-health`, 2 nginx:1.27 replicas.
2. Set startupProbe, readinessProbe and livenessProbe to HTTP `/` on port 80. Set startup failureThreshold 30 and periodSeconds 2.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Use a named container port `http` at 80.
4. Expose Service `lab07-health` using targetPort `http`; create client `lab07-client` and verify HTTP through the named-port Service.

**Pass when:** Both replicas are Ready, all three probes and resources are configured, and the named-port Service returns HTTP successfully. Save the final inspection report to `answers/day16-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab07.txt
```

## Exercise 16.8 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab08-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab08-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab08-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day16-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab08.txt
```

## Exercise 16.9 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab09-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab09-frontend` and create PodDisruptionBudget `lab09-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day16-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab09.txt
```

## Exercise 16.10 — Run a reproducible batch calculation (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** An operations report must be computed from configuration and finish successfully.

1. Create ConfigMap `lab10-input` with `COUNT=7` and mount it at `/input` in Job `lab10-report`.
2. Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.
3. Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.
4. Wait for completion, inspect the Job and copy its log into `answers/day16-lab10.txt`.

**Pass when:** The Job is Complete, uses the mounted configuration, and its real log contains `total=28`. Save the final inspection report to `answers/day16-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab10.txt
```

## Exercise 16.11 — Release a configured application (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab11-settings` with `MODE=production` and `REGION=local`, and Secret `lab11-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab11-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab11-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day16-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab11.txt
```

## Exercise 16.12 — Prepare and gracefully stop a web process (20 min)

**Workspace:** `cka-d16-workshop`. Use `kubectl -n cka-d16-workshop` for every namespaced operation in this exercise.

**Your mission:** A web container needs lifecycle hooks, a health gate and time to finish during termination.

1. Create Deployment `lab12-lifecycle`, 2 nginx:1.27 replicas.
2. Set postStart exec to write `hook-ready` into `/usr/share/nginx/html/health.txt`, and preStop exec to sleep 3 seconds.
3. Set terminationGracePeriodSeconds 15 and HTTP readiness `/health.txt` on port 80.
4. Expose Service `lab12-lifecycle`, create busybox client `lab12-client` and verify `/health.txt` returns `hook-ready`.

**Pass when:** Both replicas pass the file-based readiness gate, the lifecycle hooks and grace period match, and the Service serves `hook-ready`. Save the final inspection report to `answers/day16-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d16-workshop get pods,deploy,svc,job,pvc
cat answers/day16-lab12.txt
```
