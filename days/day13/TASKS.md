# Day 13 — Final Speed Drills

**Initialize:** From the kit root, `bash days/day13/setup.sh`. **Score:** `bash days/day13/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d13` unless the task explicitly says otherwise.

## Exercise 13.1 — kubectl sprint (10 min)

**Your mission:** Create `alpha`, `beta` Pods with nginx:1.27. Create Deployments `rapid-a` (2 replicas) and `rapid-b` (3 replicas), nginx:1.27.

**Pass when:** All ready; correct replica counts.

**Check yourself:**

```bash
kubectl -n cka-d13 get pods,deploy
```

## Exercise 13.2 — Networking sprint (12 min)

**Your mission:** Repair `gateway-svc` selector to `app=gateway`. Create NetworkPolicy `gateway-allow` allowing traffic to gateway Pods on 80 from Pods `role=tester` only (create/label client as needed).

**Pass when:** Service endpoints Ready; policy selects correct backend.

**Check yourself:**

```bash
kubectl -n cka-d13 get svc,netpol
```

## Exercise 13.3 — Storage sprint (12 min)

**Your mission:** Create 500Mi PVC `speed-data` using a working StorageClass. Mount to `speed-writer` Pod at `/data`.

**Pass when:** Claim Bound, Pod Ready.

**Check yourself:**

```bash
kubectl -n cka-d13 get pvc speed-data
```

## Exercise 13.4 — RBAC sprint (12 min)

**Your mission:** Create SA `speed-auditor`, Role `speed-reader` read-only ConfigMap access, and binding `speed-binding`.

**Pass when:** SA allowed list ConfigMaps and denied delete.

**Check yourself:**

```bash
kubectl auth can-i list configmaps --as=system:serviceaccount:cka-d13:speed-auditor -n cka-d13
```

## Exercise 13.5 — Emergency repair (12 min)

**Your mission:** Fix seeded `broken-rollout` Deployment bad image, then verify nginx is Ready.

**Pass when:** Rollout succeeds.

**Check yourself:**

```bash
kubectl -n cka-d13 rollout status deploy/broken-rollout
```

## End of day

Run:

```bash
bash days/day13/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 13.6 — Release a configured application (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab06-settings` with `MODE=production` and `REGION=local`, and Secret `lab06-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab06-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab06-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day13-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab06.txt
```

## Exercise 13.7 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab07-web` and Service `lab07-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab07-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab07-client`, verify `http://lab07-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day13-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab07.txt
```

## Exercise 13.8 — Run a reproducible batch calculation (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** An operations report must be computed from configuration and finish successfully.

1. Create ConfigMap `lab08-input` with `COUNT=7` and mount it at `/input` in Job `lab08-report`.
2. Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.
3. Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.
4. Wait for completion, inspect the Job and copy its log into `answers/day13-lab08.txt`.

**Pass when:** The Job is Complete, uses the mounted configuration, and its real log contains `total=28`. Save the final inspection report to `answers/day13-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab08.txt
```

## Exercise 13.9 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab09-config` with `APP_ENV=stage` and Secret `lab09-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab09-agent`, labelled `app=lab09-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day13-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab09.txt
```

## Exercise 13.10 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab10-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab10-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab10-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day13-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab10.txt
```

## Exercise 13.11 — Prepare and gracefully stop a web process (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** A web container needs lifecycle hooks, a health gate and time to finish during termination.

1. Create Deployment `lab11-lifecycle`, 2 nginx:1.27 replicas.
2. Set postStart exec to write `hook-ready` into `/usr/share/nginx/html/health.txt`, and preStop exec to sleep 3 seconds.
3. Set terminationGracePeriodSeconds 15 and HTTP readiness `/health.txt` on port 80.
4. Expose Service `lab11-lifecycle`, create busybox client `lab11-client` and verify `/health.txt` returns `hook-ready`.

**Pass when:** Both replicas pass the file-based readiness gate, the lifecycle hooks and grace period match, and the Service serves `hook-ready`. Save the final inspection report to `answers/day13-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab11.txt
```

## Exercise 13.12 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d13-workshop`. Use `kubectl -n cka-d13-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab12-reader`, Role `lab12-read` and RoleBinding `lab12-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab12-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day13-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d13-workshop get pods,deploy,svc,job,pvc
cat answers/day13-lab12.txt
```
