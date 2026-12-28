# Day 19 — Troubleshooting II: Logs, Config Errors, Pending Pods, Metrics [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day19/setup.sh`. **Score:** `bash days/day19/verify.sh`.

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d19`. Every workload below is broken on purpose; find the cause from Kubernetes itself (`describe`, `logs`, events) before fixing it.

## Exercise 19.1 — Read the previous container's logs (10 min)

**Your mission:** Deployment `crashy` is in CrashLoopBackOff. Find the error line in the logs of the **previous** container run and save it to `answers/day19-crash.txt`. Fix the Deployment by giving it the missing environment variable with value `db.local`.

**Pass when:** File contains the error line; `crashy` is 1/1 Ready.

**Check yourself:**

```bash
kubectl -n cka-d19 logs deploy/crashy --previous
```

## Exercise 19.2 — CreateContainerConfigError (8 min)

**Your mission:** Deployment `config-app` never starts. Find out why and fix it by creating what is missing, with `LEVEL=info`.

**Pass when:** `config-app` is 1/1 Ready.

**Check yourself:**

```bash
kubectl -n cka-d19 describe pod -l app=config-app | tail -5
```

## Exercise 19.3 — Pod stuck Pending on storage (8 min)

**Your mission:** Pod `needs-storage` is Pending. Fix it without changing the Pod: create the missing object (200Mi, default StorageClass).

**Pass when:** Pod Running and its claim Bound.

**Check yourself:**

```bash
kubectl -n cka-d19 describe pod needs-storage | grep -A3 Events
```

## Exercise 19.4 — Pod stuck Pending on scheduling (8 min)

**Your mission:** Deployment `wrong-node` is Pending. It may run on any worker. Fix the Deployment itself — do **not** label any node.

**Pass when:** `wrong-node` is 1/1 Ready and no node carries a `disktype` label.

**Check yourself:**

```bash
kubectl -n cka-d19 get events --field-selector reason=FailedScheduling
```

## Exercise 19.5 — Resource monitoring (8 min)

**Your mission:** Using `kubectl top`, find the Pod in `cka-d19` that uses the most CPU and write **only its name** to `answers/day19-top.txt`.

**Pass when:** The file names the heaviest CPU consumer.

**Check yourself:**

```bash
kubectl -n cka-d19 top pods --sort-by=cpu
```

## End of day

Run:

```bash
bash days/day19/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 19.6 — Diagnose and repair a crashing process (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** A worker repeatedly exits because its startup command and configuration disagree.

1. Inspect seeded Pod `lab06-worker`; use describe and container logs to identify its startup failure.
2. Create ConfigMap `lab06-worker-config` with `QUEUE=orders` and inject QUEUE through a key reference.
3. Recreate the busybox Pod with command `sh -c`, validate QUEUE equals orders, write `queue=orders` to `/tmp/worker.status`, and sleep 86400.
4. Wait for Ready, read the status file inside the worker, and save the inspected Pod state.

**Pass when:** The worker is Ready with the repaired command and ConfigMap reference, and its runtime status is `queue=orders`. Save the final inspection report to `answers/day19-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab06.txt
```

## Exercise 19.7 — Repair missing keys and stale application configuration (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** An application cannot start because its environment and volume refer to configuration keys that do not exist.

1. Inspect seeded Deployment `lab07-config-app` and ConfigMap `lab07-settings`; preserve their names.
2. Provide ConfigMap keys `MODE=production` and `index.html=config-repaired`, and Secret `lab07-token` key `TOKEN=recovered-token`.
3. Run 2 nginx:1.27 replicas. Inject MODE and TOKEN with key references; mount index.html into nginx using a subPath mount. Restart the Deployment after repairing the configuration so the subPath mount is recreated.
4. Expose Service `lab07-config-app` and create client `lab07-client`; verify the repaired page and runtime MODE.

**Pass when:** Both replicas recover from configuration errors, use key references, and serve `config-repaired` through the Service. Save the final inspection report to `answers/day19-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab07.txt
```

## Exercise 19.8 — Recover a workload with a missing claim (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** An archive writer is Pending because its requested storage claim has never been created.

1. Diagnose seeded Pod `lab08-archive` and preserve its claim reference `lab08-missing`.
2. Create the missing PVC with ReadWriteOnce and 100Mi from the default StorageClass.
3. Provide ConfigMap `lab08-backup` with `record.txt=recovered-record`. Recreate the Pod with init container `restore` copying that file from `/backup` to `/data` on the claim.
4. Keep a busybox main container running with the claim at `/data`; verify the restored file is readable and save the Pod and claim state.

**Pass when:** The previously missing claim is Bound, the archive Pod is Ready, and its PVC holds `recovered-record`. Save the final inspection report to `answers/day19-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab08.txt
```

## Exercise 19.9 — Repair an impossible scheduling request (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** Two replicas cannot schedule because their template requests a nonexistent node and an impossible amount of CPU.

1. Inspect Deployment `lab09-pending` and its FailedScheduling events.
2. Remove the obsolete nodeSelector `workshop.invalid/node=missing`; do not add that label to a node.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Keep 2 nginx:1.27 replicas.
4. Expose Service `lab09-pending`, create client `lab09-client`, verify HTTP and record the final node placement.

**Pass when:** The obsolete selector is gone, requests and limits are reasonable, both replicas run and the Service is reachable. Save the final inspection report to `answers/day19-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab09.txt
```

## Exercise 19.10 — Recover traffic from an incorrect readiness gate (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** The containers run but never enter Service endpoints because the health URL and port are wrong.

1. Inspect Deployment `lab10-unready` and Service `lab10-unready`.
2. Create ConfigMap `lab10-page` containing `health.txt=ready-now`, mount it at `/usr/share/nginx/html/health.txt` using subPath.
3. Repair the nginx readiness probe to HTTP `/health.txt` port 80, periodSeconds 2. Keep 2 replicas on nginx:1.27.
4. Create client `lab10-client`, verify the Service serves `/health.txt`, and record the Deployment readiness and Service state.

**Pass when:** Both replicas are Ready, the corrected probe checks the mounted file, and the Service returns `ready-now`. Save the final inspection report to `answers/day19-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab10.txt
```

## Exercise 19.11 — Recover an application blocked by its init container (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** The application image is correct, but its prerequisite check fails before the main container can start.

1. Inspect Pod `lab11-blocked` and the previous output of its init container `validate`.
2. Create ConfigMap `lab11-input` with key `STATUS=ready`; mount it in the init container at `/input`.
3. The busybox init container must validate STATUS and write `validated` to an emptyDir named `work`. Container `app` must read that file and stay running.
4. Recreate the Pod if its immutable fields need changes. Verify both successful initialization and the running app, and save an inspection report.

**Pass when:** The repaired init container terminates successfully, the main container is Ready and its shared status file reads `validated`. Save the final inspection report to `answers/day19-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab11.txt
```

## Exercise 19.12 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d19-workshop`. Use `kubectl -n cka-d19-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab12-web` and Service `lab12-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab12-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab12-client`, verify `http://lab12-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day19-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d19-workshop get pods,deploy,svc,job,pvc
cat answers/day19-lab12.txt
```
