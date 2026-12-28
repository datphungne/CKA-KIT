# Day 07 — Broken Workloads — Fix All Five

**Initialize:** From the kit root, `bash days/day07/setup.sh`. **Score:** `bash days/day07/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d07` unless the task explicitly says otherwise.

## Exercise 07.1 — CrashLoopBackOff (12 min)

**Your mission:** `broken-app` exits immediately (`exit 1`). Change container command so it remains healthy and Running. Pod fields are immutable: recreate only this Pod with a corrected spec.

**Pass when:** Pod Ready, no continuous restarts.

**Check yourself:**

```bash
kubectl -n cka-d07 get pod broken-app
```

## Exercise 07.2 — ImagePullBackOff (9 min)

**Your mission:** Fix `broken-image` Deployment using an existing `nginx:1.27` image, without changing the Deployment name.

**Pass when:** Deployment Ready 1/1.

**Check yourself:**

```bash
kubectl -n cka-d07 rollout status deploy/broken-image
```

## Exercise 07.3 — Pending due to CPU (12 min)

**Your mission:** `pending-app` requests an impossible 1000 CPU cores. Reduce the Pod resource request to `100m` by replacing the Pod; keep name `pending-app`.

**Pass when:** Pod schedules, CPU request <= 100m.

**Check yourself:**

```bash
kubectl -n cka-d07 describe pod pending-app
```

## Exercise 07.4 — Wrong Service selector (10 min)

**Your mission:** `backend-svc` points at a missing label. Fix it to select actual `backend` Pods. Prove it has usable endpoints.

**Pass when:** EndpointSlice contains Ready backends.

**Check yourself:**

```bash
kubectl -n cka-d07 get endpointslice -l kubernetes.io/service-name=backend-svc
```

## Exercise 07.5 — Wrong readiness port (10 min)

**Your mission:** `broken-probe` Deployment probes port 9999 while nginx listens on 80. Correct only its probe settings.

**Pass when:** Deployment Ready 2/2.

**Check yourself:**

```bash
kubectl -n cka-d07 rollout status deploy/broken-probe
```

## End of day

Run:

```bash
bash days/day07/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 07.6 — Repair missing keys and stale application configuration (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** An application cannot start because its environment and volume refer to configuration keys that do not exist.

1. Inspect seeded Deployment `lab06-config-app` and ConfigMap `lab06-settings`; preserve their names.
2. Provide ConfigMap keys `MODE=production` and `index.html=config-repaired`, and Secret `lab06-token` key `TOKEN=recovered-token`.
3. Run 2 nginx:1.27 replicas. Inject MODE and TOKEN with key references; mount index.html into nginx using a subPath mount. Restart the Deployment after repairing the configuration so the subPath mount is recreated.
4. Expose Service `lab06-config-app` and create client `lab06-client`; verify the repaired page and runtime MODE.

**Pass when:** Both replicas recover from configuration errors, use key references, and serve `config-repaired` through the Service. Save the final inspection report to `answers/day07-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab06.txt
```

## Exercise 07.7 — Recover an application blocked by its init container (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** The application image is correct, but its prerequisite check fails before the main container can start.

1. Inspect Pod `lab07-blocked` and the previous output of its init container `validate`.
2. Create ConfigMap `lab07-input` with key `STATUS=ready`; mount it in the init container at `/input`.
3. The busybox init container must validate STATUS and write `validated` to an emptyDir named `work`. Container `app` must read that file and stay running.
4. Recreate the Pod if its immutable fields need changes. Verify both successful initialization and the running app, and save an inspection report.

**Pass when:** The repaired init container terminates successfully, the main container is Ready and its shared status file reads `validated`. Save the final inspection report to `answers/day07-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab07.txt
```

## Exercise 07.8 — Recover traffic from an incorrect readiness gate (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** The containers run but never enter Service endpoints because the health URL and port are wrong.

1. Inspect Deployment `lab08-unready` and Service `lab08-unready`.
2. Create ConfigMap `lab08-page` containing `health.txt=ready-now`, mount it at `/usr/share/nginx/html/health.txt` using subPath.
3. Repair the nginx readiness probe to HTTP `/health.txt` port 80, periodSeconds 2. Keep 2 replicas on nginx:1.27.
4. Create client `lab08-client`, verify the Service serves `/health.txt`, and record the Deployment readiness and Service state.

**Pass when:** Both replicas are Ready, the corrected probe checks the mounted file, and the Service returns `ready-now`. Save the final inspection report to `answers/day07-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab08.txt
```

## Exercise 07.9 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab09-web` and Service `lab09-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab09-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab09-client`, verify `http://lab09-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day07-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab09.txt
```

## Exercise 07.10 — Diagnose and repair a crashing process (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** A worker repeatedly exits because its startup command and configuration disagree.

1. Inspect seeded Pod `lab10-worker`; use describe and container logs to identify its startup failure.
2. Create ConfigMap `lab10-worker-config` with `QUEUE=orders` and inject QUEUE through a key reference.
3. Recreate the busybox Pod with command `sh -c`, validate QUEUE equals orders, write `queue=orders` to `/tmp/worker.status`, and sleep 86400.
4. Wait for Ready, read the status file inside the worker, and save the inspected Pod state.

**Pass when:** The worker is Ready with the repaired command and ConfigMap reference, and its runtime status is `queue=orders`. Save the final inspection report to `answers/day07-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab10.txt
```

## Exercise 07.11 — Recover a workload with a missing claim (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** An archive writer is Pending because its requested storage claim has never been created.

1. Diagnose seeded Pod `lab11-archive` and preserve its claim reference `lab11-missing`.
2. Create the missing PVC with ReadWriteOnce and 100Mi from the default StorageClass.
3. Provide ConfigMap `lab11-backup` with `record.txt=recovered-record`. Recreate the Pod with init container `restore` copying that file from `/backup` to `/data` on the claim.
4. Keep a busybox main container running with the claim at `/data`; verify the restored file is readable and save the Pod and claim state.

**Pass when:** The previously missing claim is Bound, the archive Pod is Ready, and its PVC holds `recovered-record`. Save the final inspection report to `answers/day07-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab11.txt
```

## Exercise 07.12 — Repair an impossible scheduling request (20 min)

**Workspace:** `cka-d07-workshop`. Use `kubectl -n cka-d07-workshop` for every namespaced operation in this exercise.

**Your mission:** Two replicas cannot schedule because their template requests a nonexistent node and an impossible amount of CPU.

1. Inspect Deployment `lab12-pending` and its FailedScheduling events.
2. Remove the obsolete nodeSelector `workshop.invalid/node=missing`; do not add that label to a node.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Keep 2 nginx:1.27 replicas.
4. Expose Service `lab12-pending`, create client `lab12-client`, verify HTTP and record the final node placement.

**Pass when:** The obsolete selector is gone, requests and limits are reasonable, both replicas run and the Service is reachable. Save the final inspection report to `answers/day07-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d07-workshop get pods,deploy,svc,job,pvc
cat answers/day07-lab12.txt
```
