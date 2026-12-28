# Day 11 — Advanced Troubleshooting

**Initialize:** From the kit root, `bash days/day11/setup.sh`. **Score:** `bash days/day11/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d11` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

## Exercise 11.1 — OOMKilled (15 min)

**Your mission:** `memory-hog` consumes 256Mi with 32Mi memory limit. Repair without removing memory limit entirely: set limit to **512Mi** and recreate Pod.

**Pass when:** Pod Running and not OOMKilled.

**Check yourself:**

```bash
kubectl -n cka-d11 describe pod memory-hog
```

## Exercise 11.2 — Readiness failure (12 min)

**Your mission:** Fix `probe-failure` HTTP readiness port 8088 to match nginx.

**Pass when:** Deployment 2/2 Ready.

**Check yourself:**

```bash
kubectl -n cka-d11 rollout status deploy/probe-failure
```

## Exercise 11.3 — Service targetPort (12 min)

**Your mission:** `web-svc` targets incorrect port 8082. Fix to port 80; use `diagnostics-client` for HTTP verification.

**Pass when:** Service returns HTTP 200.

**Check yourself:**

```bash
kubectl -n cka-d11 get svc web-svc
```

## Exercise 11.4 — Faulty kubeconfig [LOCAL] (15 min)

**Your mission:** Export current **lab** kubeconfig to `answers/day11-kubeconfig.yaml`. In a **copy only**, change server address to wrong endpoint; diagnose and fix the copy. Do not overwrite `~/.kube/config`.

**Pass when:** Corrected copy connects using `KUBECONFIG=... kubectl cluster-info`.

**Check yourself:**

```bash
Manual command on copied kubeconfig
```

## Exercise 11.5 — Scheduler interruption [ISOLATED ONLY] (30 min)

**Your mission:** Break `kube-scheduler` static Pod using `admin/host-fault.sh scheduler break --confirm` on kind CP. Inspect logs with Docker/crictl. Restore and verify scheduler recovery.

**Pass when:** `kube-system/kube-scheduler` Running after restore; new Pods can schedule.

**Check yourself:**

```bash
kubectl -n kube-system get pods -l component=kube-scheduler
```

## End of day

Run:

```bash
bash days/day11/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 11.6 — Repair an impossible scheduling request (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** Two replicas cannot schedule because their template requests a nonexistent node and an impossible amount of CPU.

1. Inspect Deployment `lab06-pending` and its FailedScheduling events.
2. Remove the obsolete nodeSelector `workshop.invalid/node=missing`; do not add that label to a node.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Keep 2 nginx:1.27 replicas.
4. Expose Service `lab06-pending`, create client `lab06-client`, verify HTTP and record the final node placement.

**Pass when:** The obsolete selector is gone, requests and limits are reasonable, both replicas run and the Service is reachable. Save the final inspection report to `answers/day11-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab06.txt
```

## Exercise 11.7 — Recover an application blocked by its init container (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** The application image is correct, but its prerequisite check fails before the main container can start.

1. Inspect Pod `lab07-blocked` and the previous output of its init container `validate`.
2. Create ConfigMap `lab07-input` with key `STATUS=ready`; mount it in the init container at `/input`.
3. The busybox init container must validate STATUS and write `validated` to an emptyDir named `work`. Container `app` must read that file and stay running.
4. Recreate the Pod if its immutable fields need changes. Verify both successful initialization and the running app, and save an inspection report.

**Pass when:** The repaired init container terminates successfully, the main container is Ready and its shared status file reads `validated`. Save the final inspection report to `answers/day11-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab07.txt
```

## Exercise 11.8 — Repair missing keys and stale application configuration (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** An application cannot start because its environment and volume refer to configuration keys that do not exist.

1. Inspect seeded Deployment `lab08-config-app` and ConfigMap `lab08-settings`; preserve their names.
2. Provide ConfigMap keys `MODE=production` and `index.html=config-repaired`, and Secret `lab08-token` key `TOKEN=recovered-token`.
3. Run 2 nginx:1.27 replicas. Inject MODE and TOKEN with key references; mount index.html into nginx using a subPath mount. Restart the Deployment after repairing the configuration so the subPath mount is recreated.
4. Expose Service `lab08-config-app` and create client `lab08-client`; verify the repaired page and runtime MODE.

**Pass when:** Both replicas recover from configuration errors, use key references, and serve `config-repaired` through the Service. Save the final inspection report to `answers/day11-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab08.txt
```

## Exercise 11.9 — Recover traffic from an incorrect readiness gate (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** The containers run but never enter Service endpoints because the health URL and port are wrong.

1. Inspect Deployment `lab09-unready` and Service `lab09-unready`.
2. Create ConfigMap `lab09-page` containing `health.txt=ready-now`, mount it at `/usr/share/nginx/html/health.txt` using subPath.
3. Repair the nginx readiness probe to HTTP `/health.txt` port 80, periodSeconds 2. Keep 2 replicas on nginx:1.27.
4. Create client `lab09-client`, verify the Service serves `/health.txt`, and record the Deployment readiness and Service state.

**Pass when:** Both replicas are Ready, the corrected probe checks the mounted file, and the Service returns `ready-now`. Save the final inspection report to `answers/day11-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab09.txt
```

## Exercise 11.10 — Recover a workload with a missing claim (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** An archive writer is Pending because its requested storage claim has never been created.

1. Diagnose seeded Pod `lab10-archive` and preserve its claim reference `lab10-missing`.
2. Create the missing PVC with ReadWriteOnce and 100Mi from the default StorageClass.
3. Provide ConfigMap `lab10-backup` with `record.txt=recovered-record`. Recreate the Pod with init container `restore` copying that file from `/backup` to `/data` on the claim.
4. Keep a busybox main container running with the claim at `/data`; verify the restored file is readable and save the Pod and claim state.

**Pass when:** The previously missing claim is Bound, the archive Pod is Ready, and its PVC holds `recovered-record`. Save the final inspection report to `answers/day11-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab10.txt
```

## Exercise 11.11 — Diagnose and repair a crashing process (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** A worker repeatedly exits because its startup command and configuration disagree.

1. Inspect seeded Pod `lab11-worker`; use describe and container logs to identify its startup failure.
2. Create ConfigMap `lab11-worker-config` with `QUEUE=orders` and inject QUEUE through a key reference.
3. Recreate the busybox Pod with command `sh -c`, validate QUEUE equals orders, write `queue=orders` to `/tmp/worker.status`, and sleep 86400.
4. Wait for Ready, read the status file inside the worker, and save the inspected Pod state.

**Pass when:** The worker is Ready with the repaired command and ConfigMap reference, and its runtime status is `queue=orders`. Save the final inspection report to `answers/day11-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab11.txt
```

## Exercise 11.12 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d11-workshop`. Use `kubectl -n cka-d11-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab12-web` and Service `lab12-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab12-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab12-client`, verify `http://lab12-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day11-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d11-workshop get pods,deploy,svc,job,pvc
cat answers/day11-lab12.txt
```
