# Day 01 — kubectl Core Objects

**Initialize:** From the kit root, `bash days/day01/setup.sh`. **Score:** `bash days/day01/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d01` unless the task explicitly says otherwise.

## Exercise 01.1 — Create a Pod (6 min)

**Your mission:** Create `web-pod` in `cka-d01`, `nginx:1.27`, container `web`, `containerPort: 80`, label `app=web`. Use an imperative command or YAML.

**Pass when:** Pod Running/Ready and image exactly `nginx:1.27`.

**Check yourself:**

```bash
kubectl -n cka-d01 get pod web-pod -o wide
```

## Exercise 01.2 — Scale a Deployment (8 min)

**Your mission:** Create Deployment `frontend` with image `nginx:1.27` and 3 replicas. Scale up to 5 and down to 3.

**Pass when:** Desired=updated=ready=3.

**Check yourself:**

```bash
kubectl -n cka-d01 get deploy frontend
```

## Exercise 01.3 — Generate YAML without an editor (8 min)

**Your mission:** Create Pod `cache-pod` using `redis:7` by first generating a YAML file at `answers/day01-cache.yaml` with `--dry-run=client -o yaml`; then apply it.

**Pass when:** Pod Ready; file present on your local machine.

**Check yourself:**

```bash
kubectl -n cka-d01 get pod cache-pod -o yaml
```

## Exercise 01.4 — Selectors and filtering (7 min)

**Your mission:** Three example Pods already exist: `sample-front-a`, `sample-front-b`, `sample-back`. Save sorted names of `tier=frontend` Pods to `answers/day01-frontend.txt`, one name per line.

**Pass when:** File contains exactly two frontend Pod names.

**Check yourself:**

```bash
kubectl -n cka-d01 get pods -l tier=frontend
```

## Exercise 01.5 — JSONPath export (8 min)

**Your mission:** Use kubectl JSONPath to export all Pod names in namespace `cka-d01` to `answers/day01-pods.txt`, **sorted**, one name per line.

**Pass when:** File exactly matches the live Pod name set, including your new Pods.

**Check yourself:**

```bash
kubectl -n cka-d01 get pods -o jsonpath="{.items[*].metadata.name}"
```

## End of day

Run:

```bash
bash days/day01/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 01.6 — Release a configured application (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab06-settings` with `MODE=production` and `REGION=local`, and Secret `lab06-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab06-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab06-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day01-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab06.txt
```

## Exercise 01.7 — Build content before serving traffic (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** The web container must start only after its content has been assembled.

1. Create ConfigMap `lab07-source` with key `index.html` containing `workshop-ready`.
2. Create Pod `lab07-site` with an init container `prepare` (busybox:1.36) that copies the source into a shared emptyDir named `content`.
3. Run container `web` (nginx:1.27), mounting the shared directory at `/usr/share/nginx/html`. Mount the ConfigMap into the init container at `/source`.
4. Label the Pod `app=lab07-site`, expose it through Service `lab07-site`, and use client Pod `lab07-client` to fetch the prepared page.

**Pass when:** The init container succeeds, nginx is Ready, and the client receives exactly `workshop-ready`. Save the final inspection report to `answers/day01-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab07.txt
```

## Exercise 01.8 — Run a reproducible batch calculation (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** An operations report must be computed from configuration and finish successfully.

1. Create ConfigMap `lab08-input` with `COUNT=7` and mount it at `/input` in Job `lab08-report`.
2. Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.
3. Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.
4. Wait for completion, inspect the Job and copy its log into `answers/day01-lab08.txt`.

**Pass when:** The Job is Complete, uses the mounted configuration, and its real log contains `total=28`. Save the final inspection report to `answers/day01-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab08.txt
```

## Exercise 01.9 — Schedule and test a maintenance job (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** Prepare a periodic maintenance task and prove it can run without waiting for the next schedule.

1. Create ConfigMap `lab09-config` with `MESSAGE=maintenance-ok`.
2. Create CronJob `lab09-maintenance`, schedule `*/15 * * * *`, `concurrencyPolicy: Forbid`, `suspend: true`, successful history 2, failed history 1.
3. Its busybox container must read MESSAGE through a ConfigMap key reference, print it and exit; use restartPolicy Never.
4. Create one-off Job `lab09-once` from that CronJob, wait until it is Complete, and save its logs in the evidence file. Leave the CronJob suspended so practice does not accumulate background Jobs.

**Pass when:** The suspended CronJob has the required scheduling settings and the one-off Job completes with `maintenance-ok` in its log. Save the final inspection report to `answers/day01-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab09.txt
```

## Exercise 01.10 — Collect application logs through a sidecar (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** An app writes only to a file. Make its output available through standard container logging.

1. Create Pod `lab10-logs` with shared emptyDir `logs`.
2. Container `writer` (busybox:1.36) must append `order-accepted` to `/logs/app.log` every 2 seconds.
3. Container `collector` (busybox:1.36) must stream that file with tail to its own standard output. Mount the same volume at `/logs` in both containers.
4. Keep both containers running, select the collector explicitly when reading logs, and save at least one collected line to the evidence file.

**Pass when:** Both containers are Ready, share their volume, and the collector actually logs `order-accepted`. Save the final inspection report to `answers/day01-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab10.txt
```

## Exercise 01.11 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab11-config` with `APP_ENV=stage` and Secret `lab11-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab11-agent`, labelled `app=lab11-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day01-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab11.txt
```

## Exercise 01.12 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d01-workshop`. Use `kubectl -n cka-d01-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab12-reader`, Role `lab12-read` and RoleBinding `lab12-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab12-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day01-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d01-workshop get pods,deploy,svc,job,pvc
cat answers/day01-lab12.txt
```
