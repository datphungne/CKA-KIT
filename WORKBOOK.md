# CKA 14-Day Hands-on Workbook + Topic Labs

This workbook contains **253 practice exercises** across 20 days, with the number of exercises shown for each day. All object names and specs are intentionally precise. Attempt each task without a solution, then run `verify.sh` for feedback. These are **practice exercises, not official CKA exam questions**.

[Curriculum coverage](CURRICULUM.md) maps every published competency. All 240 original exercises are retained; additional lessons follow exercise 12 on their respective days. Complete the kind lessons and the [required VM track](admin/vm/README.md); Day 05 exercises 13–19 run over SSH on separate VMs and are MANUAL in the web grader.

## Usage

```bash
KIT_ROOT="$PWD"
bash "$KIT_ROOT/cluster/create-kind.sh"   # once; needs Docker, kind, kubectl, curl
bash "$KIT_ROOT/days/day01/setup.sh"
cd "$KIT_ROOT/answers/day01"             # CLI: use this day's disposable workspace
cat "$KIT_ROOT/days/day01/TASKS.md"
# Solve here; write evidence into answers/ relative to this workspace.
bash "$KIT_ROOT/days/day01/verify.sh"
cd "$KIT_ROOT"
bash "$KIT_ROOT/days/day01/cleanup.sh"    # discards the entire day workspace
```

For **Day 5/6/8/11/12/14 node administration**, review `admin/VM-TRACK.md` and `admin/host-fault.sh`. Host failures require a **disposable kind cluster or separate VMs**; do not do them on a shared cluster. `setup.sh` itself does not break a host.

## Timing

Only one day runs at a time. Starting another day ends existing days and discards their workloads and answer files. Switching days in the console performs this cleanup before opening the selected day; if cleanup fails, the transition stops.

Use the minutes per exercise as a soft time limit. Days 10/12/14: exercises 1–5 form the original 2-hour, 100-point mock; exercises 6–12 are additional practice outside that score and timebox. Kind workshops take about 20 minutes each; VM lessons take 45–90 minutes. Split a day into multiple sessions if needed.

---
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

---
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

---
# Day 03 — Services, DNS & NetworkPolicies

**Initialize:** From the kit root, `bash days/day03/setup.sh`. **Score:** `bash days/day03/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d03` unless the task explicitly says otherwise.

## Exercise 03.1 — ClusterIP (10 min)

**Your mission:** `api` Deployment (3 nginx replicas) exists. Create `api-svc` ClusterIP Service with port 8080 → targetPort 80 and selector `app=api`.

**Pass when:** Service has three ready endpoints; in-cluster curl returns HTTP 200.

**Check yourself:**

```bash
kubectl -n cka-d03 get endpointslice -l kubernetes.io/service-name=api-svc
```

## Exercise 03.2 — NodePort (10 min)

**Your mission:** Expose existing `frontend` Deployment with a `frontend-nodeport` Service on NodePort **30080**, service port 80 and target port 80. From host, test `curl http://127.0.0.1:30080` (requires kind worker port mapping).

**Pass when:** HTTP succeeds via mapped NodePort.

**Check yourself:**

```bash
kubectl -n cka-d03 get svc frontend-nodeport
```

## Exercise 03.3 — Cluster DNS (10 min)

**Your mission:** Create Service `database` targeting the seeded `database` Deployment, port 80. From `dns-client`, resolve `database.cka-d03.svc.cluster.local` and write output into `answers/day03-dns.txt`.

**Pass when:** FQDN resolves; file records the query result.

**Check yourself:**

```bash
kubectl -n cka-d03 exec dns-client -- nslookup database.cka-d03.svc.cluster.local
```

## Exercise 03.4 — Enforced network policy (20 min)

**Your mission:** Apply NetworkPolicy `database-ingress` selecting `app=database`. Allow TCP/80 ingress only from Pods labeled `role=frontend` in this namespace (`trusted` is allowed, `outsider` must be denied). Default deny applies to that selected backend.

**Pass when:** Curl from trusted succeeds; outsider fails/times out. Calico must be healthy.

**Check yourself:**

```bash
kubectl -n cka-d03 get networkpolicy database-ingress -o yaml
```

## Exercise 03.5 — Ingress and Gateway API (25 min)

**Your mission:** Setup installs Traefik with IngressClass and GatewayClass `cka-traefik`. Create Ingress `api-ingress` routing host `cka.local`, path `/` (Prefix), to `api-svc` port 8080. Create Gateway `api-gateway` with HTTP listener `http` on port 8000, hostname `gateway.cka.local`. Attach HTTPRoute `api-route` to that listener, routing host `gateway.cka.local` and path `/` to `api-svc` port 8080. Use the Service from exercise 03.1, or create it if needed.

**Pass when:** Gateway is Programmed, HTTPRoute is Accepted with ResolvedRefs at its current generation, and `dns-client` receives nginx HTTP responses for both Host headers through `http://cka-traefik.cka-network-system.svc.cluster.local`. This is required and auto-graded.

**Check yourself:**

```bash
kubectl -n cka-d03 get ingress,gateway,httproute
kubectl -n cka-d03 exec dns-client -- wget -qO- --header='Host: cka.local' http://cka-traefik.cka-network-system.svc.cluster.local
kubectl -n cka-d03 exec dns-client -- wget -qO- --header='Host: gateway.cka.local' http://cka-traefik.cka-network-system.svc.cluster.local
```

## End of day

Run:

```bash
bash days/day03/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 03.6 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab06-web` and Service `lab06-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab06-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab06-client`, verify `http://lab06-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day03-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab06.txt
```

## Exercise 03.7 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab07-blue` and `lab07-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab07-blue-content` serves `release=blue`; `lab07-green-content` serves `release=green`.
3. Create Service `lab07-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab07-client`, retrieve the page through `lab07-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day03-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab07.txt
```

## Exercise 03.8 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab08-backend`, 2 nginx:1.27 replicas, and Service `lab08-backend` on port 80.
2. Create busybox Pods `lab08-trusted` and `lab08-outsider`. Label only the trusted one `access=lab08-approved`.
3. Create NetworkPolicy `lab08-backend-ingress` selecting only `app=lab08-backend`. Permit ingress TCP/80 from Pods with `access=lab08-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day03-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab08.txt
```

## Exercise 03.9 — Allow DNS and one application egress destination (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.

1. Create Deployments and port-80 Services `lab09-api` and `lab09-decoy`, one nginx replica each.
2. Create busybox Pod `lab09-client` labelled `role=lab09-restricted`.
3. Create egress-only NetworkPolicy `lab09-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app=lab09-api` Pods in this namespace.
4. Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.

**Pass when:** The selected client reaches the API through DNS while HTTP to the healthy decoy is denied. Save the final inspection report to `answers/day03-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab09.txt
```

## Exercise 03.10 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab10-headless` with port 80, selecting `app=lab10-archive`.
2. Create StatefulSet `lab10-archive`, 2 nginx:1.27 replicas, serviceName `lab10-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab10-client`, request `lab10-archive-0.lab10-headless` and `lab10-archive-1.lab10-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day03-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab10.txt
```

## Exercise 03.11 — Build content before serving traffic (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** The web container must start only after its content has been assembled.

1. Create ConfigMap `lab11-source` with key `index.html` containing `workshop-ready`.
2. Create Pod `lab11-site` with an init container `prepare` (busybox:1.36) that copies the source into a shared emptyDir named `content`.
3. Run container `web` (nginx:1.27), mounting the shared directory at `/usr/share/nginx/html`. Mount the ConfigMap into the init container at `/source`.
4. Label the Pod `app=lab11-site`, expose it through Service `lab11-site`, and use client Pod `lab11-client` to fetch the prepared page.

**Pass when:** The init container succeeds, nginx is Ready, and the client receives exactly `workshop-ready`. Save the final inspection report to `answers/day03-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab11.txt
```

## Exercise 03.12 — Release a configured application (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab12-settings` with `MODE=production` and `REGION=local`, and Secret `lab12-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab12-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab12-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day03-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab12.txt
```

## Exercise 03.13 — Serve traffic through a real LoadBalancer (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** MetalLB is installed by setup. Expose an application through an assigned external address, then test that address from a Pod.

1. Create Deployment `lb-web` (2 nginx:1.27 replicas) and Service `lb-web`, type LoadBalancer, port 80 to 80.
2. Create busybox Pod `lb-client`. Wait for status.loadBalancer.ingress to contain an IP.
3. Use that assigned IP, rather than clusterIP or port-forward, to fetch HTTP. Inspect the ready EndpointSlices.
4. Save the Service status and the successful HTTP response in the inspection report.

**Pass when:** The LoadBalancer has an assigned IP and HTTP through that IP succeeds. Save the final inspection report to `answers/day03-lab13.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab13.txt
```

## Exercise 03.14 — Repair a rejected Gateway HTTPRoute (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** A seeded HTTPRoute refers to a nonexistent backend port. Diagnose status.parents conditions before repairing it.

1. Inspect `route-gateway` and HTTPRoute `broken-route`, including Accepted and ResolvedRefs.
2. Keep hostname `repair.cka.local`, Gateway listener port 8000, and prefix `/`. Correct the backend to Service `route-web` port 80.
3. Create client `route-client`. Verify HTTP with Host repair.cka.local through cka-traefik.cka-network-system.svc.cluster.local port 80.
4. Wait for the Gateway to be Programmed and the route Accepted with ResolvedRefs, then save the route status.

**Pass when:** The Gateway and route report current successful conditions, and host-based traffic reaches nginx. Save the final inspection report to `answers/day03-lab14.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab14.txt
```

---
# Day 04 — Persistent Volumes and Claims

**Initialize:** From the kit root, `bash days/day04/setup.sh`. **Score:** `bash days/day04/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d04` unless the task explicitly says otherwise.

## Exercise 04.1 — Static local PV / PVC (20 min)

**Your mission:** Setup creates directory `/var/local/cka-d04` inside kind node `cka-14d-worker`. Create local PV `cka-d04-local-pv`, `1Gi`, access `ReadWriteOnce`, reclaim `Retain`, StorageClass `manual`, with nodeAffinity to `kubernetes.io/hostname=cka-14d-worker`. Then create PVC `data-claim` in `cka-d04`, request `500Mi`, class `manual`, volumeName `cka-d04-local-pv`.

**Pass when:** PVC `Bound` to the correct PV.

**Check yourself:**

```bash
kubectl -n cka-d04 get pvc data-claim
```

## Exercise 04.2 — Persistence after recreation (15 min)

**Your mission:** Create Pod `data-writer`, image `busybox:1.36`, mounting `data-claim` at `/data` and sleeping. Write `hello-cka` into `/data/proof.txt`. Delete and re-create Pod `data-writer` (do not delete PVC).

**Pass when:** The file can be read after Pod recreation.

**Check yourself:**

```bash
kubectl -n cka-d04 exec data-writer -- cat /data/proof.txt
```

## Exercise 04.3 — Dynamic provisioning (15 min)

**Your mission:** Find an existing working StorageClass (kind often provides `standard`). Create PVC `dynamic-claim` for 1Gi with that class, then mount it at `/data` to a Pod named `dynamic-reader`. If no provisioner exists, mark this task as blocked and install one in your lab.

**Pass when:** Dynamic PVC Bound and mounted.

**Check yourself:**

```bash
kubectl -n cka-d04 get pvc dynamic-claim
```

## Exercise 04.4 — Inspect access modes (8 min)

**Your mission:** Create `mode-claim` of 200Mi, `ReadWriteOnce`, `Filesystem`, using a dynamic StorageClass. Describe it and inspect its resulting PV.

**Pass when:** PVC has requested access mode and volume mode.

**Check yourself:**

```bash
kubectl -n cka-d04 get pvc mode-claim -o yaml
```

## Exercise 04.5 — Reclaim policy (12 min)

**Your mission:** Confirm `cka-d04-local-pv` uses `Retain`. Delete `data-writer` and `data-claim`, observe the PV turn `Released`, and write your observations (include the word `Released`) to `answers/day04-reclaim.txt`. Then make the PV `Available` again by clearing its `claimRef`, recreate `data-claim` and `data-writer`, and confirm `/data/proof.txt` survived.

**Pass when:** PV is `Retain`, the observations file mentions `Released`, and the recreated claim/Pod still read `hello-cka` from the retained volume.

**Check yourself:**

```bash
kubectl get pv cka-d04-local-pv
```

## End of day

Run:

```bash
bash days/day04/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 04.6 — Persist and serve a generated page (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** An initialization step must place data on persistent storage before a web process serves it.

1. Create PVC `lab06-data`, ReadWriteOnce, 100Mi, using the default StorageClass.
2. Create Pod `lab06-writer` with init container `seed` (busybox:1.36) writing `persistent-order-42` into `/data/index.html` on this claim.
3. Run nginx:1.27 container `web` mounting the claim at `/usr/share/nginx/html`. Set Pod label app to its name.
4. Expose Service `lab06-writer`, create client `lab06-client`, fetch the persisted page through the Service and record the response.

**Pass when:** The PVC is Bound, the initialized web Pod is Ready, and its Service serves the page from the claim. Save the final inspection report to `answers/day04-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab06.txt
```

## Exercise 04.7 — Recover a workload with a missing claim (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** An archive writer is Pending because its requested storage claim has never been created.

1. Diagnose seeded Pod `lab07-archive` and preserve its claim reference `lab07-missing`.
2. Create the missing PVC with ReadWriteOnce and 100Mi from the default StorageClass.
3. Provide ConfigMap `lab07-backup` with `record.txt=recovered-record`. Recreate the Pod with init container `restore` copying that file from `/backup` to `/data` on the claim.
4. Keep a busybox main container running with the claim at `/data`; verify the restored file is readable and save the Pod and claim state.

**Pass when:** The previously missing claim is Bound, the archive Pod is Ready, and its PVC holds `recovered-record`. Save the final inspection report to `answers/day04-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab07.txt
```

## Exercise 04.8 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab08-headless` with port 80, selecting `app=lab08-archive`.
2. Create StatefulSet `lab08-archive`, 2 nginx:1.27 replicas, serviceName `lab08-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab08-client`, request `lab08-archive-0.lab08-headless` and `lab08-archive-1.lab08-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day04-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab08.txt
```

## Exercise 04.9 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab09-config` with `APP_ENV=stage` and Secret `lab09-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab09-agent`, labelled `app=lab09-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day04-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab09.txt
```

## Exercise 04.10 — Build content before serving traffic (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** The web container must start only after its content has been assembled.

1. Create ConfigMap `lab10-source` with key `index.html` containing `workshop-ready`.
2. Create Pod `lab10-site` with an init container `prepare` (busybox:1.36) that copies the source into a shared emptyDir named `content`.
3. Run container `web` (nginx:1.27), mounting the shared directory at `/usr/share/nginx/html`. Mount the ConfigMap into the init container at `/source`.
4. Label the Pod `app=lab10-site`, expose it through Service `lab10-site`, and use client Pod `lab10-client` to fetch the prepared page.

**Pass when:** The init container succeeds, nginx is Ready, and the client receives exactly `workshop-ready`. Save the final inspection report to `answers/day04-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab10.txt
```

## Exercise 04.11 — Run a reproducible batch calculation (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** An operations report must be computed from configuration and finish successfully.

1. Create ConfigMap `lab11-input` with `COUNT=7` and mount it at `/input` in Job `lab11-report`.
2. Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.
3. Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.
4. Wait for completion, inspect the Job and copy its log into `answers/day04-lab11.txt`.

**Pass when:** The Job is Complete, uses the mounted configuration, and its real log contains `total=28`. Save the final inspection report to `answers/day04-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab11.txt
```

## Exercise 04.12 — Constrain storage and configuration object growth (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** A team can accidentally create too many claims and configuration objects. Set scoped object budgets without restricting other workshop Pods.

1. Create ResourceQuota `lab12-budget` with hard limits `count/configmaps=30`, `count/secrets=30`, `persistentvolumeclaims=20`.
2. Create ConfigMap `lab12-settings` with `MODE=bounded`, Secret `lab12-key` with `KEY=budget-key`, and PVC `lab12-data` (100Mi, ReadWriteOnce).
3. Create busybox Pod `lab12-consumer`, inject MODE from the ConfigMap, mount the Secret read-only at `/key` and mount the PVC at `/data`.
4. Write the runtime MODE to `/data/mode.txt`. Verify it reads `bounded`, the claim binds, and the quota status reports its object usage.

**Pass when:** The quota exists with the specified object budgets, its consumer is Ready, and the mounted claim contains the configured mode. Save the final inspection report to `answers/day04-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab12.txt
```

## Exercise 04.13 — Create a StorageClass and verify topology-aware provisioning (20 min)

**Workspace:** `cka-d04-workshop`. Use `kubectl -n cka-d04-workshop` for every namespaced operation in this exercise.

**Your mission:** Configure a new class instead of relying on the default. The installed local-path provisioner supports delayed binding.

1. Create StorageClass `cka-d04-delayed`: provisioner rancher.io/local-path, reclaimPolicy Delete, volumeBindingMode WaitForFirstConsumer. Do not make it default.
2. Create PVC `delayed-data`, ReadWriteOnce, 100Mi, explicitly selecting that class. Observe Pending before adding a consumer.
3. Create busybox Pod `delayed-writer` mounting the claim at `/data`, write `class-ready` to `/data/proof.txt`.
4. Inspect the resulting PV class, reclaim policy and node affinity; record why binding waited for the consumer.

**Pass when:** The custom class provisions a Bound claim with node affinity, and its consumer reads class-ready. Save the final inspection report to `answers/day04-lab13.txt`.

**Check yourself:**

```bash
kubectl -n cka-d04-workshop get pods,deploy,svc,job,pvc
cat answers/day04-lab13.txt
```

---
# Day 05 — kubeadm, Control Plane & etcd [ADMIN TRACK]

**Initialize:** From the kit root, `bash days/day05/setup.sh`. **Score:** `bash days/day05/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d05` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

**Node access:** the lab terminal has no Docker access. Open a shell on a node the way you would `ssh` in the exam: `kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36`, then `chroot /host`. Delete the `node-debugger-*` Pods when you are done.

## Exercise 05.1 — Inspect kubeadm init setup (15 min)

**Your mission:** On the disposable kind control-plane container, locate `/etc/kubernetes/manifests/` and `/etc/kubernetes/admin.conf`. Save results of `kubeadm version` and `kubectl get nodes` into `answers/day05-cluster.txt`.

**Pass when:** You identify 1 control plane and 2 workers.

**Check yourself:**

```bash
kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36 -- chroot /host kubeadm version
```

## Exercise 05.2 — Create a join command (12 min)

**Your mission:** Inside the kind control-plane container, use `kubeadm token create --print-join-command`. Record a **redacted** form in `answers/day05-join.txt`. Do not publish a live token.

**Pass when:** Valid join-command structure, token redacted.

**Check yourself:**

```bash
kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36 -- chroot /host kubeadm token list
```

## Exercise 05.3 — Static control-plane Pods (12 min)

**Your mission:** Inspect API server, scheduler, controller-manager, and etcd static Pod manifest paths. Save a summary of at least 2 flags for each into `answers/day05-static-pods.txt`.

**Pass when:** All four components, two actual flags each.

**Check yourself:**

```bash
kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36 -- chroot /host ls /etc/kubernetes/manifests
```

## Exercise 05.4 — etcd snapshot (20 min)

**Your mission:** On an isolated disposable cluster, run `etcdctl snapshot save` inside the etcd container using Kubernetes-managed TLS credentials and save backup to an accessible path. Verify snapshot status (or inspect with `etcdutl`). Never run restore against your shared lab cluster.

**Pass when:** Snapshot verified and saved outside the live data directory.

**Check yourself:**

```bash
kubectl -n kube-system get pod -l component=etcd
```

## Exercise 05.5 — kubeadm join / restore [VM ONLY] (40 min)

**Your mission:** Using a **separate pair of throwaway Linux VMs**, initialize a control plane using kubeadm, install a CNI and join worker; practice restoring a snapshot on a disposable clone. This cannot be honestly simulated by creating an extra Pod in kind.

**Pass when:** VM cluster Ready and restored resources verified.

**Check yourself:**

```bash
Manual host check; use admin/VM-TRACK.md
```

## End of day

Run:

```bash
bash days/day05/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 05.6 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab06-reader`, Role `lab06-read` and RoleBinding `lab06-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab06-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day05-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab06.txt
```

## Exercise 05.7 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab07-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab07-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab07-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day05-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab07.txt
```

## Exercise 05.8 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab08-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab08-frontend` and create PodDisruptionBudget `lab08-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day05-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab08.txt
```

## Exercise 05.9 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab09-headless` with port 80, selecting `app=lab09-archive`.
2. Create StatefulSet `lab09-archive`, 2 nginx:1.27 replicas, serviceName `lab09-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab09-client`, request `lab09-archive-0.lab09-headless` and `lab09-archive-1.lab09-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day05-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab09.txt
```

## Exercise 05.10 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab10-config` with `APP_ENV=stage` and Secret `lab10-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab10-agent`, labelled `app=lab10-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day05-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab10.txt
```

## Exercise 05.11 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab11-app` and busybox Pod `lab11-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day05-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab11.txt
```

## Exercise 05.12 — Constrain storage and configuration object growth (20 min)

**Workspace:** `cka-d05-workshop`. Use `kubectl -n cka-d05-workshop` for every namespaced operation in this exercise.

**Your mission:** A team can accidentally create too many claims and configuration objects. Set scoped object budgets without restricting other workshop Pods.

1. Create ResourceQuota `lab12-budget` with hard limits `count/configmaps=30`, `count/secrets=30`, `persistentvolumeclaims=20`.
2. Create ConfigMap `lab12-settings` with `MODE=bounded`, Secret `lab12-key` with `KEY=budget-key`, and PVC `lab12-data` (100Mi, ReadWriteOnce).
3. Create busybox Pod `lab12-consumer`, inject MODE from the ConfigMap, mount the Secret read-only at `/key` and mount the PVC at `/data`.
4. Write the runtime MODE to `/data/mode.txt`. Verify it reads `bounded`, the claim binds, and the quota status reports its object usage.

**Pass when:** The quota exists with the specified object budgets, its consumer is Ready, and the mounted claim contains the configured mode. Save the final inspection report to `answers/day05-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d05-workshop get pods,deploy,svc,job,pvc
cat answers/day05-lab12.txt
```

## Exercise 05.13 — Prepare Linux, containerd and Kubernetes packages [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** On cp1, cp2, cp3 and worker, configure the host prerequisites,
containerd and versioned Kubernetes packages. On lb, install HAProxy in lesson 02.
Use the network plan in `admin/vm/README.md` and confirm the actual VM addresses first.

1. Check hostname, UUID, IP, time synchronization, RAM and CPU. Give each VM its role's hostname.
2. Disable swap persistently, enable IPv4 forwarding and bridge netfilter.
3. Install containerd, select the systemd cgroup driver and verify the CRI socket.
4. Install matching kubeadm/kubelet/kubectl 1.36.0 packages from the versioned repository and hold them.

**Pass when:** `bash verify.sh infrastructure` passes on every Kubernetes VM;
containerd is active, swap is off after reboot and the CRI reports RuntimeReady.
Before CNI installation NetworkReady may be false. Explain why kubelet can restart
before `kubeadm init` supplies its configuration.

**Full runbook and reference answer:** `admin/vm/01-infrastructure.md`. Read `admin/vm/README.md` first.

## Exercise 05.14 — Bootstrap kubeadm and join a worker [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Build a working two-node cluster behind a stable API endpoint.
Complete infrastructure preparation first. Run role-specific commands over SSH.

1. On lb, configure HAProxy TCP/6443 to the three future control-plane addresses; initially cp2/cp3 are unavailable.
2. On cp1, run kubeadm init with controlPlaneEndpoint 192.168.56.10:6443, Pod CIDR 10.244.0.0/16 and containerd CRI socket.
3. Install Calico through its operator, configure the matching Pod CIDR and VXLAN, and join worker using a fresh token.
4. Create two web replicas on worker, expose ClusterIP and verify HTTP and DNS from a client Pod.

**Pass when:** `bash verify.sh cluster` passes on cp1 with at least two Ready
nodes, Calico reports Available, both web replicas are Ready, HTTP works and
`kubernetes.default.svc.cluster.local` resolves. The kubeconfig uses the load
balancer address, not cp1's individual address.

**Full runbook and reference answer:** `admin/vm/02-bootstrap.md`. Read `admin/vm/README.md` first.

## Exercise 05.15 — Build and test a highly available control plane [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Extend the existing cluster to three control-plane VMs and a
three-member stacked etcd cluster behind the HAProxy endpoint.

1. Prepare cp2/cp3 using lesson 01; verify unique identities and connectivity to cp1/lb.
2. Upload certificates on cp1, generate a fresh token and join each new control plane using its own advertise address.
3. Verify all three control planes, all three etcd members and API health through HAProxy. Inspect the difference between stacked and external etcd topologies.
4. Stop the Kubernetes services on cp3; from cp1 prove API writes and application HTTP continue through the load balancer. Restore cp3 and verify all nodes recover.

**Pass when:** `bash verify.sh ha` passes on cp1 before and after the outage;
API create/read/delete operations and HTTP succeed during the outage. Explain
why two etcd members cannot tolerate losing one, and why the single HAProxy VM
remains a failure point (production needs a redundant LB/VIP).

**Full runbook and reference answer:** `admin/vm/03-ha.md`. Read `admin/vm/README.md` first.

## Exercise 05.16 — Upgrade a kubeadm cluster one minor version [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Upgrade the VM cluster from 1.36.0 to 1.37.0 while observing
version skew, draining one node at a time and maintaining application availability.
Read the version-specific official kubeadm upgrade page first.

1. Back up etcd on cp1 and save current node versions. Check kubeadm upgrade plan.
2. Change package repositories to v1.37 on each node as you reach it. Upgrade kubeadm first.
3. On cp1 run kubeadm upgrade apply; on cp2/cp3 and worker run kubeadm upgrade node. Never run apply on the worker.
4. Drain the node, upgrade kubelet/kubectl, reload systemd, restart kubelet, uncordon and wait for Ready before moving to the next node. Lesson 03 spreads the web replicas and adds a disruption budget. Standalone teaching Pods need `--force` and must be recreated afterward; controller-managed applications reschedule automatically.

**Pass when:** `bash verify.sh upgraded` passes on cp1, all four nodes are
Ready at v1.37.0, the API through HAProxy is healthy and application HTTP works.
Retain pre-upgrade snapshot validation and node-version reports. Explain why
skipping minor versions or upgrading kubelet ahead of the API server is invalid.

**Full runbook and reference answer:** `admin/vm/04-upgrade.md`. Read `admin/vm/README.md` first.

## Exercise 05.17 — Diagnose CRI, CNI and CSI interfaces [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Trace the runtime, network and storage interfaces from node
configuration to working workloads. Use the VM cluster and compare with kind.

1. Inspect containerd CRI info, kubelet runtime endpoint and cgroup drivers. Map a Kubernetes Pod to its sandbox/container with crictl.
2. Inspect /etc/cni/net.d and /opt/cni/bin, Calico DaemonSet, Pod CIDRs, routes and cross-node traffic. Identify where NetworkPolicy is enforced.
3. Install the pinned upstream CSI hostpath driver on this disposable lab. Inspect CSIDriver/CSINode objects, controller and node plugins, then create a StorageClass using hostpath.csi.k8s.io.
4. Create and consume a claim; inspect its PV spec.csi, volumeHandle and node affinity. Explain why CSI hostpath is a single-node teaching driver and why local-path is not a CSI driver.

**Pass when:** `bash verify.sh interfaces` passes on cp1, crictl info shows
RuntimeReady, cross-node traffic and policy tests succeed, and a real CSI-backed
PVC is Bound and readable. Record the CRI endpoint, CNI config and CSI driver name.

**Full runbook and reference answer:** `admin/vm/05-interfaces.md`. Read `admin/vm/README.md` first.

## Exercise 05.18 — Recover node services and control-plane certificates [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Diagnose actual Linux node failures and certificate lifecycle
on the disposable VMs. Keep a working SSH session on cp1 throughout.

1. On worker, stop containerd. From cp1 inspect Ready conditions/events; on worker inspect journalctl, systemctl and crictl. Restart containerd and verify recovery.
2. Repeat for kubelet. Explain why stopping kubelet alone does not immediately stop already running containers.
3. On cp3, inspect kubeadm certificate expiry, back up PKI and renew apiserver certificate. Restart its static Pod and verify TLS/API health through HAProxy.
4. Inspect kubelet configuration, static manifests and logs. Compare node-service failure with an invalid static-Pod argument from the kind recovery drills.

**Pass when:** `bash verify.sh recovery` passes on cp1 after each fault is
repaired; all nodes recover, expiry output is recorded and the renewed API server
is healthy. Do not stop containerd on all control planes at once.

**Full runbook and reference answer:** `admin/vm/06-recovery.md`. Read `admin/vm/README.md` first.

## Exercise 05.19 — Complete a VM cluster operations capstone [VM ONLY · MANUAL] (45–90 min)

**Workspace:** Separate disposable Linux VMs accessed by SSH. The browser terminal remains connected to kind; it cannot operate these VMs.

**Your mission:** Complete a 90-minute practical review using the HA cluster
without opening the reference answer. Collect live evidence for every requirement.

1. Confirm three control planes, healthy etcd quorum, all nodes on 1.37.0 and the load-balanced API endpoint.
2. Create a least-privilege ServiceAccount in namespace vm-check that can list Pods but cannot read Secrets. Prove both permissions using impersonation.
3. Deploy two web replicas with probes and requests/limits, expose their Service, and restrict ingress to the test client using NetworkPolicy. Prove allowed and denied traffic using the Service IP.
4. Recreate a consumer of the CSI claim and verify its data persists. Drain/uncordon the worker and inspect rescheduling and any local-storage constraints.
5. Back up etcd, validate the snapshot, repair one node-service fault, then rerun the full acceptance checklist.

**Pass when:** `bash verify.sh capstone` passes on cp1; RBAC allowed/denied,
NetworkPolicy allowed/denied, CSI data after Pod recreation, and the validated
snapshot are all demonstrated. Review these functional results manually; the
verifier checks cluster health and CSI state but does not award an official score.

**Full runbook and reference answer:** `admin/vm/07-capstone.md`. Read `admin/vm/README.md` first.

---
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

---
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

---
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

---
# Day 09 — Mixed Speed Challenge

**Initialize:** From the kit root, `bash days/day09/setup.sh`. **Score:** `bash days/day09/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d09` unless the task explicitly says otherwise.

## Exercise 09.1 — Deployment rollout (8 min)

**Your mission:** Create `payments` Deployment, 4 replicas, `nginx:1.27`, RollingUpdate with maxUnavailable=1 and maxSurge=1.

**Pass when:** 4/4 Ready and specified strategy.

**Check yourself:**

```bash
kubectl -n cka-d09 get deploy payments -o yaml
```

## Exercise 09.2 — RBAC under time (10 min)

**Your mission:** Create ServiceAccount `viewer`, Role `config-reader` to get/list ConfigMaps and RoleBinding `viewer-config` in `cka-d09`.

**Pass when:** SA can list ConfigMaps but not Secrets.

**Check yourself:**

```bash
kubectl auth can-i list configmaps --as=system:serviceaccount:cka-d09:viewer -n cka-d09
```

## Exercise 09.3 — NetworkPolicy under time (12 min)

**Your mission:** Apply policy `db-allow-api` to Pods `app=db` in `cka-d09`: allow ingress TCP/80 only from Pods labeled `role=api`.

**Pass when:** Role-client allowed; random-client blocked.

**Check yourself:**

```bash
kubectl -n cka-d09 get netpol db-allow-api -o yaml
```

## Exercise 09.4 — Dynamic PVC (12 min)

**Your mission:** Create `payments-data` PVC for 2Gi using a working StorageClass. Mount to Pod `payments-writer` at `/var/lib/data`.

**Pass when:** PVC Bound and Pod Ready with mount.

**Check yourself:**

```bash
kubectl -n cka-d09 get pvc payments-data
```

## Exercise 09.5 — Broken Service (10 min)

**Your mission:** `bad-svc` was deliberately created with selector `app=missing`. Repair to expose seeded `api` Deployment.

**Pass when:** Service has ready endpoints.

**Check yourself:**

```bash
kubectl -n cka-d09 get endpointslice -l kubernetes.io/service-name=bad-svc
```

## End of day

Run:

```bash
bash days/day09/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 09.6 — Release a configured application (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab06-settings` with `MODE=production` and `REGION=local`, and Secret `lab06-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab06-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab06-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day09-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab06.txt
```

## Exercise 09.7 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab07-backend`, 2 nginx:1.27 replicas, and Service `lab07-backend` on port 80.
2. Create busybox Pods `lab07-trusted` and `lab07-outsider`. Label only the trusted one `access=lab07-approved`.
3. Create NetworkPolicy `lab07-backend-ingress` selecting only `app=lab07-backend`. Permit ingress TCP/80 from Pods with `access=lab07-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day09-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab07.txt
```

## Exercise 09.8 — Persist and serve a generated page (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** An initialization step must place data on persistent storage before a web process serves it.

1. Create PVC `lab08-data`, ReadWriteOnce, 100Mi, using the default StorageClass.
2. Create Pod `lab08-writer` with init container `seed` (busybox:1.36) writing `persistent-order-42` into `/data/index.html` on this claim.
3. Run nginx:1.27 container `web` mounting the claim at `/usr/share/nginx/html`. Set Pod label app to its name.
4. Expose Service `lab08-writer`, create client `lab08-client`, fetch the persisted page through the Service and record the response.

**Pass when:** The PVC is Bound, the initialized web Pod is Ready, and its Service serves the page from the claim. Save the final inspection report to `answers/day09-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab08.txt
```

## Exercise 09.9 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab09-reader`, Role `lab09-read` and RoleBinding `lab09-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab09-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day09-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab09.txt
```

## Exercise 09.10 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab10-blue` and `lab10-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab10-blue-content` serves `release=blue`; `lab10-green-content` serves `release=green`.
3. Create Service `lab10-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab10-client`, retrieve the page through `lab10-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day09-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab10.txt
```

## Exercise 09.11 — Run a reproducible batch calculation (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** An operations report must be computed from configuration and finish successfully.

1. Create ConfigMap `lab11-input` with `COUNT=7` and mount it at `/input` in Job `lab11-report`.
2. Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.
3. Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.
4. Wait for completion, inspect the Job and copy its log into `answers/day09-lab11.txt`.

**Pass when:** The Job is Complete, uses the mounted configuration, and its real log contains `total=28`. Save the final inspection report to `answers/day09-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab11.txt
```

## Exercise 09.12 — Separate startup, readiness and liveness (20 min)

**Workspace:** `cka-d09-workshop`. Use `kubectl -n cka-d09-workshop` for every namespaced operation in this exercise.

**Your mission:** A web service needs three independent health gates and predictable resource use.

1. Create Deployment `lab12-health`, 2 nginx:1.27 replicas.
2. Set startupProbe, readinessProbe and livenessProbe to HTTP `/` on port 80. Set startup failureThreshold 30 and periodSeconds 2.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Use a named container port `http` at 80.
4. Expose Service `lab12-health` using targetPort `http`; create client `lab12-client` and verify HTTP through the named-port Service.

**Pass when:** Both replicas are Ready, all three probes and resources are configured, and the named-port Service returns HTTP successfully. Save the final inspection report to `answers/day09-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d09-workshop get pods,deploy,svc,job,pvc
cat answers/day09-lab12.txt
```

---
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

---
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

---
# Day 12 — Timed Mock Exam B — 100 Points

**Initialize:** From the kit root, `bash days/day12/setup.sh`. **Score:** `bash days/day12/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d12` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

> **Mock rule:** Complete all five sections within **120 minutes**. Each section carries the points shown in its title. Automated verification is partial and is **not** the official CKA scoring system.

## Exercise 12.1 — Cluster ops [25 pts] (25 min)

**Your mission:** Record kubeadm version, take snapshot of etcd in disposable lab, then cordon/drain/uncordon one worker. Write `answers/day12-admin.txt`.

**Pass when:** Snapshot verified; worker Ready and schedulable.

**Check yourself:**

```bash
Manual snapshot check + kubectl get nodes
```

## Exercise 12.2 — Troubleshooting [30 pts] (30 min)

**Your mission:** Fix `faulty-image` invalid nginx tag and `payments-svc` wrong selector. Identify one simulated node failure by using `admin/host-fault.sh kubelet` on worker2, then restore.

**Pass when:** Deployments Ready, Service endpoints present, all nodes Ready.

**Check yourself:**

```bash
kubectl -n cka-d12 get deploy,svc
```

## Exercise 12.3 — Networking [20 pts] (25 min)

**Your mission:** Create NodePort Service `payments-nodeport` for `payments` with nodePort 30080 and service port 80. Create policy `payments-allow` selecting `app=payments` and allow only `role=allowed` TCP/80.

**Pass when:** NodePort works; policy restricts unauthorized clients.

**Check yourself:**

```bash
kubectl -n cka-d12 get svc,netpol
```

## Exercise 12.4 — Workloads [15 pts] (20 min)

**Your mission:** Create DaemonSet `log-agent` with `busybox:1.36` sleep; CronJob `daily-job` scheduled `*/5 * * * *` with busybox echo; ConfigMap `runtime-settings` MODE=test.

**Pass when:** DaemonSet available on schedulable worker nodes; CronJob and ConfigMap valid.

**Check yourself:**

```bash
kubectl -n cka-d12 get ds,cj,configmap
```

## Exercise 12.5 — Storage [10 pts] (20 min)

**Your mission:** Create `backup-claim` PVC 1Gi dynamic StorageClass and Pod `backup-pod` mounting claim at `/backup`.

**Pass when:** PVC Bound, Pod Ready with mount.

**Check yourself:**

```bash
kubectl -n cka-d12 get pvc backup-claim
```

## End of day

Run:

```bash
bash days/day12/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 12.6 — Repair missing keys and stale application configuration (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** An application cannot start because its environment and volume refer to configuration keys that do not exist.

1. Inspect seeded Deployment `lab06-config-app` and ConfigMap `lab06-settings`; preserve their names.
2. Provide ConfigMap keys `MODE=production` and `index.html=config-repaired`, and Secret `lab06-token` key `TOKEN=recovered-token`.
3. Run 2 nginx:1.27 replicas. Inject MODE and TOKEN with key references; mount index.html into nginx using a subPath mount. Restart the Deployment after repairing the configuration so the subPath mount is recreated.
4. Expose Service `lab06-config-app` and create client `lab06-client`; verify the repaired page and runtime MODE.

**Pass when:** Both replicas recover from configuration errors, use key references, and serve `config-repaired` through the Service. Save the final inspection report to `answers/day12-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab06.txt
```

## Exercise 12.7 — Allow DNS and one application egress destination (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.

1. Create Deployments and port-80 Services `lab07-api` and `lab07-decoy`, one nginx replica each.
2. Create busybox Pod `lab07-client` labelled `role=lab07-restricted`.
3. Create egress-only NetworkPolicy `lab07-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app=lab07-api` Pods in this namespace.
4. Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.

**Pass when:** The selected client reaches the API through DNS while HTTP to the healthy decoy is denied. Save the final inspection report to `answers/day12-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab07.txt
```

## Exercise 12.8 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab08-headless` with port 80, selecting `app=lab08-archive`.
2. Create StatefulSet `lab08-archive`, 2 nginx:1.27 replicas, serviceName `lab08-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab08-client`, request `lab08-archive-0.lab08-headless` and `lab08-archive-1.lab08-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day12-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab08.txt
```

## Exercise 12.9 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab09-app` and busybox Pod `lab09-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day12-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab09.txt
```

## Exercise 12.10 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab10-blue` and `lab10-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab10-blue-content` serves `release=blue`; `lab10-green-content` serves `release=green`.
3. Create Service `lab10-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab10-client`, retrieve the page through `lab10-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day12-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab10.txt
```

## Exercise 12.11 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab11-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab11-frontend` and create PodDisruptionBudget `lab11-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day12-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab11.txt
```

## Exercise 12.12 — Promote an application through a Kustomize overlay (20 min)

**Workspace:** `cka-d12-workshop`. Use `kubectl -n cka-d12-workshop` for every namespaced operation in this exercise.

**Your mission:** Create an editable base and a production overlay instead of copying a generated manifest by hand.

1. Create a base under `answers/day12-lab12/base` for Deployment `lab12-app` (nginx:1.26, 1 replica) and its port-80 Service.
2. Create an overlay under `answers/day12-lab12/prod`. Set namespace `cka-d12-workshop`, change the image to nginx:1.27 and replicas to 2, and apply label `environment=prod` to both resources and Pod templates.
3. Generate ConfigMap `lab12-settings` using configMapGenerator with `MODE=production`; disable the name suffix hash for this exercise.
4. Render with kubectl kustomize, apply with kubectl apply -k, and save the rendered YAML as the inspection report. Verify the live Deployment and Service.

**Pass when:** The production overlay files exist, the rendered report includes the required transformations, and the live resources match. Save the final inspection report to `answers/day12-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d12-workshop get pods,deploy,svc,job,pvc
cat answers/day12-lab12.txt
```

---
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

---
# Day 14 — Final Mock Exam — 100 Points

**Initialize:** From the kit root, `bash days/day14/setup.sh`. **Score:** `bash days/day14/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d14` unless the task explicitly says otherwise.

> **Admin safety:** Cluster-wide or host actions must be performed only on the dedicated `cka-14d` kind lab or separate throwaway VMs. Read `admin/VM-TRACK.md`.

> **Mock rule:** Complete all five sections within **120 minutes**. Each section carries the points shown in its title. Automated verification is partial and is **not** the official CKA scoring system.

## Exercise 14.1 — Cluster [25 pts] (25 min)

**Your mission:** Take an etcd snapshot on isolated kind CP, record control-plane static Pod path and kubelet service status in `answers/day14-admin.txt`. **Do not restore over live etcd.**

**Pass when:** Validated snapshot and correct observed cluster state.

**Check yourself:**

```bash
Manual snapshot evidence + node Ready
```

## Exercise 14.2 — Troubleshooting [30 pts] (30 min)

**Your mission:** Fix seeded `billing` Deployment bad image and `orders-svc` bad selector; additionally inspect kubelet logs inside worker2 and summarize in `answers/day14-troubleshooting.txt`.

**Pass when:** Both Deployments healthy and Service endpoints Ready.

**Check yourself:**

```bash
kubectl -n cka-d14 get deploy,svc
```

## Exercise 14.3 — Networking [20 pts] (25 min)

**Your mission:** Create ClusterIP `billing-svc` port 8080→80 to billing. Apply NetworkPolicy `orders-allow` selecting `app=orders`, allow TCP/80 only from Pods labeled `role=trusted`.

**Pass when:** Service usable; trusted client allowed, untrusted blocked.

**Check yourself:**

```bash
kubectl -n cka-d14 get svc,netpol
```

## Exercise 14.4 — Workloads [15 pts] (20 min)

**Your mission:** Create Deployment `final-web`, 3 replicas, nginx:1.27, rollingUpdate maxUnavailable=1; Secret `final-secret` TOKEN=pass; mount it as environment variable TOKEN; readiness probe `/` port 80.

**Pass when:** 3/3 Ready with correct rollout, env and readiness.

**Check yourself:**

```bash
kubectl -n cka-d14 get deploy final-web -o yaml
```

## Exercise 14.5 — Storage [10 pts] (20 min)

**Your mission:** Create `final-claim` PVC 1Gi dynamic StorageClass, Pod `final-writer` mounts `/data`; write `cka-final` in `/data/proof.txt` and verify it.

**Pass when:** PVC Bound; proof readable from running container.

**Check yourself:**

```bash
kubectl -n cka-d14 exec final-writer -- cat /data/proof.txt
```

## End of day

Run:

```bash
bash days/day14/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 14.6 — Recover a failed rollout without losing service (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** A release contains an invalid image. Restore a healthy version and configure a safe update strategy.

1. Diagnose seeded Deployment `lab06-release` and Service `lab06-release`. Its image tag is invalid and its readiness port is wrong.
2. Run 3 replicas of nginx:1.27 with readiness HTTP `/` on port 80.
3. Use RollingUpdate with `maxSurge: 1`, `maxUnavailable: 0`, `revisionHistoryLimit: 3` and `minReadySeconds: 2`.
4. Confirm rollout completion and ready Service endpoints. Test HTTP from `lab06-client` and record the final Deployment state.

**Pass when:** All 3 updated replicas are Ready, both rollout controls are set, and the client reaches the release Service. Save the final inspection report to `answers/day14-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab06.txt
```

## Exercise 14.7 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab07-backend`, 2 nginx:1.27 replicas, and Service `lab07-backend` on port 80.
2. Create busybox Pods `lab07-trusted` and `lab07-outsider`. Label only the trusted one `access=lab07-approved`.
3. Create NetworkPolicy `lab07-backend-ingress` selecting only `app=lab07-backend`. Permit ingress TCP/80 from Pods with `access=lab07-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day14-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab07.txt
```

## Exercise 14.8 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab08-headless` with port 80, selecting `app=lab08-archive`.
2. Create StatefulSet `lab08-archive`, 2 nginx:1.27 replicas, serviceName `lab08-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab08-client`, request `lab08-archive-0.lab08-headless` and `lab08-archive-1.lab08-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day14-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab08.txt
```

## Exercise 14.9 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab09-reader`, Role `lab09-read` and RoleBinding `lab09-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab09-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day14-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab09.txt
```

## Exercise 14.10 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab10-app` and busybox Pod `lab10-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day14-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab10.txt
```

## Exercise 14.11 — Persist and serve a generated page (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** An initialization step must place data on persistent storage before a web process serves it.

1. Create PVC `lab11-data`, ReadWriteOnce, 100Mi, using the default StorageClass.
2. Create Pod `lab11-writer` with init container `seed` (busybox:1.36) writing `persistent-order-42` into `/data/index.html` on this claim.
3. Run nginx:1.27 container `web` mounting the claim at `/usr/share/nginx/html`. Set Pod label app to its name.
4. Expose Service `lab11-writer`, create client `lab11-client`, fetch the persisted page through the Service and record the response.

**Pass when:** The PVC is Bound, the initialized web Pod is Ready, and its Service serves the page from the claim. Save the final inspection report to `answers/day14-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab11.txt
```

## Exercise 14.12 — Promote an application through a Kustomize overlay (20 min)

**Workspace:** `cka-d14-workshop`. Use `kubectl -n cka-d14-workshop` for every namespaced operation in this exercise.

**Your mission:** Create an editable base and a production overlay instead of copying a generated manifest by hand.

1. Create a base under `answers/day14-lab12/base` for Deployment `lab12-app` (nginx:1.26, 1 replica) and its port-80 Service.
2. Create an overlay under `answers/day14-lab12/prod`. Set namespace `cka-d14-workshop`, change the image to nginx:1.27 and replicas to 2, and apply label `environment=prod` to both resources and Pod templates.
3. Generate ConfigMap `lab12-settings` using configMapGenerator with `MODE=production`; disable the name suffix hash for this exercise.
4. Render with kubectl kustomize, apply with kubectl apply -k, and save the rendered YAML as the inspection report. Verify the live Deployment and Service.

**Pass when:** The production overlay files exist, the rendered report includes the required transformations, and the live resources match. Save the final inspection report to `answers/day14-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d14-workshop get pods,deploy,svc,job,pvc
cat answers/day14-lab12.txt
```

---
# Day 15 — etcd Backup & Restore, Certificates, Static Pods [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day15/setup.sh`. **Score:** `bash days/day15/verify.sh`.

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d15` unless the task explicitly says otherwise.

**Node access:** open a node shell like `ssh` in the exam: `kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36`, then `chroot /host`. `etcdctl` and `etcdutl` are installed on the control-plane node.

> **Warning:** 15.2 restores etcd for the **whole lab cluster**. Every change made anywhere between your backup and the restore is rolled back. If the API server does not come back, recreate the cluster from the console.

## Exercise 15.1 — etcd snapshot on the control plane (15 min)

**Your mission:** On `cka-14d-control-plane`, take an etcd snapshot with `etcdctl` to `/opt/cka-etcd/backup.db`, using the endpoint and TLS files that the etcd static Pod manifest uses. Verify it with `etcdutl snapshot status`.

**Pass when:** `/opt/cka-etcd/backup.db` is a valid snapshot taken after this lab was prepared.

**Check yourself:**

```bash
etcdutl snapshot status /opt/cka-etcd/backup.db -w table
```

## Exercise 15.2 — Restore etcd from the snapshot (25 min)

**Your mission:** ConfigMap `keep-me` already exists. After your 15.1 backup, create ConfigMap `after-backup`. Then restore `/opt/cka-etcd/backup.db` with `etcdutl snapshot restore` into the **new** directory named in ConfigMap `etcd-drill` (key `restoreDir`, normally `/var/lib/etcd-from-backup`), and point the etcd static Pod at it by changing only the `hostPath` of its data volume. When etcd is back, restart `kube-apiserver`, `kube-controller-manager` and `kube-scheduler` so none of them keeps serving data cached from before the restore.

**Pass when:** etcd runs from `restoreDir`, kube-apiserver was restarted after etcd, `keep-me` exists, `after-backup` is gone, and all nodes are Ready.

**Check yourself:**

```bash
kubectl -n cka-d15 get configmap keep-me after-backup
```

## Exercise 15.3 — Certificate expiration (10 min)

**Your mission:** On the control plane, check the expiration of all kubeadm-managed certificates and save the full output to `answers/day15-certs.txt`.

**Pass when:** The file contains the kubeadm expiration table including `apiserver`.

**Check yourself:**

```bash
kubeadm certs check-expiration
```

## Exercise 15.4 — Add a user with a CertificateSigningRequest (20 min)

**Your mission:** Create a private key and CSR for user `jane` (group `cka-devs`) with `openssl`. Submit it as CertificateSigningRequest `jane` (signer `kubernetes.io/kube-apiserver-client`, usage `client auth`), approve it, and build `answers/day15-jane.kubeconfig` with the issued certificate. Grant `jane` read-only access to Pods in `cka-d15` with Role `jane-pods` and RoleBinding `jane-binding`.

**Pass when:** CSR approved and issued; `jane` can list but not delete Pods in `cka-d15`; kubeconfig saved.

**Check yourself:**

```bash
kubectl auth can-i list pods --as jane -n cka-d15
```

## Exercise 15.5 — Static Pod on a worker (12 min)

**Your mission:** Make the kubelet on `cka-14d-worker` run a static Pod `static-web` (`nginx:1.27`) in namespace `cka-d15`. Find the kubelet's `staticPodPath` first.

**Pass when:** Mirror Pod `static-web-cka-14d-worker` is Running in `cka-d15`.

**Check yourself:**

```bash
kubectl -n cka-d15 get pod static-web-cka-14d-worker -o wide
```

## End of day

Run:

```bash
bash days/day15/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 15.6 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab06-reader`, Role `lab06-read` and RoleBinding `lab06-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab06-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day15-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab06.txt
```

## Exercise 15.7 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab07-config` with `APP_ENV=stage` and Secret `lab07-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab07-agent`, labelled `app=lab07-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day15-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab07.txt
```

## Exercise 15.8 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab08-app` and busybox Pod `lab08-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day15-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab08.txt
```

## Exercise 15.9 — Place replicas across the worker nodes (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** A replicated service must avoid the control plane and survive a single worker outage.

1. Create Deployment `lab09-spread` with 2 nginx:1.27 replicas.
2. Use required node affinity allowing hostnames `cka-14d-worker` and `cka-14d-worker2`.
3. Use required Pod anti-affinity on `app=lab09-spread` and topologyKey `kubernetes.io/hostname` so the replicas use different workers.
4. Expose Service `lab09-spread`, check that both replicas are Ready on different nodes, and save `get pods -o wide` output.

**Pass when:** The two current replicas run on different allowed workers and the evidence records their node placement. Save the final inspection report to `answers/day15-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab09.txt
```

## Exercise 15.10 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab10-headless` with port 80, selecting `app=lab10-archive`.
2. Create StatefulSet `lab10-archive`, 2 nginx:1.27 replicas, serviceName `lab10-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab10-client`, request `lab10-archive-0.lab10-headless` and `lab10-archive-1.lab10-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day15-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab10.txt
```

## Exercise 15.11 — Protect availability during voluntary disruption (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** A frontend needs one safe disruption at a time while three replicas serve requests.

1. Create Deployment `lab11-frontend`, 3 nginx:1.27 replicas, with HTTP readiness `/` port 80.
2. Expose Service `lab11-frontend` and create PodDisruptionBudget `lab11-budget` selecting only that Deployment.
3. Set minAvailable to 2. Wait until the PDB observes all 3 healthy replicas and allows exactly one disruption.
4. Inspect the PDB status and Deployment availability, then save both in a report. Do not drain shared nodes for this exercise.

**Pass when:** All 3 replicas are Ready, the PDB protects at least 2, and it reports one permitted disruption. Save the final inspection report to `answers/day15-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab11.txt
```

## Exercise 15.12 — Schedule and test a maintenance job (20 min)

**Workspace:** `cka-d15-workshop`. Use `kubectl -n cka-d15-workshop` for every namespaced operation in this exercise.

**Your mission:** Prepare a periodic maintenance task and prove it can run without waiting for the next schedule.

1. Create ConfigMap `lab12-config` with `MESSAGE=maintenance-ok`.
2. Create CronJob `lab12-maintenance`, schedule `*/15 * * * *`, `concurrencyPolicy: Forbid`, `suspend: true`, successful history 2, failed history 1.
3. Its busybox container must read MESSAGE through a ConfigMap key reference, print it and exit; use restartPolicy Never.
4. Create one-off Job `lab12-once` from that CronJob, wait until it is Complete, and save its logs in the evidence file. Leave the CronJob suspended so practice does not accumulate background Jobs.

**Pass when:** The suspended CronJob has the required scheduling settings and the one-off Job completes with `maintenance-ok` in its log. Save the final inspection report to `answers/day15-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d15-workshop get pods,deploy,svc,job,pvc
cat answers/day15-lab12.txt
```

---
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

---
# Day 17 — Pod Design, Security Context & StatefulSets [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day17/setup.sh`. **Score:** `bash days/day17/verify.sh`.

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d17` unless the task explicitly says otherwise.

## Exercise 17.1 — Init container (12 min)

**Your mission:** Create Pod `init-web`: an init container `prepare` (`busybox:1.36`) writes the text `ready from init` to `index.html` in an `emptyDir` volume, and the main container `nginx` (`nginx:1.27`) serves that volume from `/usr/share/nginx/html`.

**Pass when:** Pod Running and nginx serves exactly `ready from init`.

**Check yourself:**

```bash
kubectl -n cka-d17 exec init-web -- cat /usr/share/nginx/html/index.html
```

## Exercise 17.2 — Native sidecar and container logs (12 min)

**Your mission:** Create Pod `log-pair`. Container `app` (`busybox:1.36`) appends `tick <n>` to `/var/log/app/app.log` every 2 seconds. A **native sidecar** `log-tail` (an init container with `restartPolicy: Always`) streams that file to its stdout. Both share an `emptyDir`.

**Pass when:** Pod Running and `kubectl logs log-pair -c log-tail` shows ticks.

**Check yourself:**

```bash
kubectl -n cka-d17 logs log-pair -c log-tail --tail=3
```

## Exercise 17.3 — Security context (12 min)

**Your mission:** Create Pod `secure-pod` (`busybox:1.36`, `sleep 86400`) that runs as user `1000`, group `3000`, `fsGroup` `2000`, with `runAsNonRoot`, no privilege escalation, a read-only root filesystem and **all** Linux capabilities dropped.

**Pass when:** Pod Running as UID 1000 with every listed setting present.

**Check yourself:**

```bash
kubectl -n cka-d17 exec secure-pod -- id
```

## Exercise 17.4 — Pod Security Admission (10 min)

**Your mission:** Label namespace `cka-d17` so Pod Security Admission **enforces** `baseline` and **warns** on `restricted`. Prove it: try to create a privileged Pod `priv-test` and save the rejection message to `answers/day17-psa.txt`.

**Pass when:** Namespace labels set, `priv-test` does not exist, and the file shows the PodSecurity violation.

**Check yourself:**

```bash
kubectl get ns cka-d17 --show-labels
```

## Exercise 17.5 — StatefulSet with headless Service (15 min)

**Your mission:** Create headless Service `db-headless` (port 80, selector `app=db`) and StatefulSet `db` (`nginx:1.27`, 2 replicas, `serviceName: db-headless`) with a `volumeClaimTemplates` entry `data` (100Mi, mounted at `/usr/share/nginx/html`). Resolve `db-0.db-headless.cka-d17.svc.cluster.local` from a Pod and save the output to `answers/day17-dns.txt`.

**Pass when:** 2/2 replicas Ready, claims `data-db-0` and `data-db-1` Bound, Service is headless, per-Pod DNS name recorded.

**Check yourself:**

```bash
kubectl -n cka-d17 get sts,pvc,svc
```

## End of day

Run:

```bash
bash days/day17/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 17.6 — Build content before serving traffic (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** The web container must start only after its content has been assembled.

1. Create ConfigMap `lab06-source` with key `index.html` containing `workshop-ready`.
2. Create Pod `lab06-site` with an init container `prepare` (busybox:1.36) that copies the source into a shared emptyDir named `content`.
3. Run container `web` (nginx:1.27), mounting the shared directory at `/usr/share/nginx/html`. Mount the ConfigMap into the init container at `/source`.
4. Label the Pod `app=lab06-site`, expose it through Service `lab06-site`, and use client Pod `lab06-client` to fetch the prepared page.

**Pass when:** The init container succeeds, nginx is Ready, and the client receives exactly `workshop-ready`. Save the final inspection report to `answers/day17-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab06.txt
```

## Exercise 17.7 — Collect application logs through a sidecar (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** An app writes only to a file. Make its output available through standard container logging.

1. Create Pod `lab07-logs` with shared emptyDir `logs`.
2. Container `writer` (busybox:1.36) must append `order-accepted` to `/logs/app.log` every 2 seconds.
3. Container `collector` (busybox:1.36) must stream that file with tail to its own standard output. Mount the same volume at `/logs` in both containers.
4. Keep both containers running, select the collector explicitly when reading logs, and save at least one collected line to the evidence file.

**Pass when:** Both containers are Ready, share their volume, and the collector actually logs `order-accepted`. Save the final inspection report to `answers/day17-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab07.txt
```

## Exercise 17.8 — Run a restricted application with writable scratch space (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** Harden an application without breaking its need to write temporary files.

1. Create ServiceAccount `lab08-app` and busybox Pod `lab08-secure` using it with service-account token automount disabled.
2. Set Pod runAsUser 1000, runAsGroup 3000, fsGroup 2000 and runAsNonRoot true.
3. For container `app`, disable privilege escalation, set a read-only root filesystem, drop ALL capabilities, and use RuntimeDefault seccomp.
4. Mount emptyDir `scratch` at `/scratch`. Have the app write `secure-ready` to `/scratch/status` and stay running. Inspect its actual UID and the written file.

**Pass when:** The restricted Pod is Ready, actually runs as UID 1000 and can write its scratch file without a writable root filesystem. Save the final inspection report to `answers/day17-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab08.txt
```

## Exercise 17.9 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab09-config` with `APP_ENV=stage` and Secret `lab09-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab09-agent`, labelled `app=lab09-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day17-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab09.txt
```

## Exercise 17.10 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab10-headless` with port 80, selecting `app=lab10-archive`.
2. Create StatefulSet `lab10-archive`, 2 nginx:1.27 replicas, serviceName `lab10-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab10-client`, request `lab10-archive-0.lab10-headless` and `lab10-archive-1.lab10-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day17-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab10.txt
```

## Exercise 17.11 — Prepare and gracefully stop a web process (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** A web container needs lifecycle hooks, a health gate and time to finish during termination.

1. Create Deployment `lab11-lifecycle`, 2 nginx:1.27 replicas.
2. Set postStart exec to write `hook-ready` into `/usr/share/nginx/html/health.txt`, and preStop exec to sleep 3 seconds.
3. Set terminationGracePeriodSeconds 15 and HTTP readiness `/health.txt` on port 80.
4. Expose Service `lab11-lifecycle`, create busybox client `lab11-client` and verify `/health.txt` returns `hook-ready`.

**Pass when:** Both replicas pass the file-based readiness gate, the lifecycle hooks and grace period match, and the Service serves `hook-ready`. Save the final inspection report to `answers/day17-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab11.txt
```

## Exercise 17.12 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d17-workshop`. Use `kubectl -n cka-d17-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab12-reader`, Role `lab12-read` and RoleBinding `lab12-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab12-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day17-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d17-workshop get pods,deploy,svc,job,pvc
cat answers/day17-lab12.txt
```

---
# Day 18 — Advanced Networking: Default Deny, Egress, Namespaces, Endpoints [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day18/setup.sh`. **Score:** `bash days/day18/verify.sh`.

**Workspace:** All Kubernetes resources go to namespace `cka-d18` unless the task explicitly says otherwise. Setup also creates namespace `cka-d18-frontend` (label `team=frontend`) with Pod `fe-client`. In `cka-d18` you have Deployments/Services `web` and `api`, plus Pods `client` (`role=client`) and `other-client`. Do the exercises in order.

## Exercise 18.1 — Default deny with DNS allowed (15 min)

**Your mission:** Create NetworkPolicy `default-deny` that denies **all ingress and egress** for every Pod in `cka-d18`. Then create `allow-dns` so every Pod may still send DNS queries (UDP and TCP 53) to the CoreDNS Pods in `kube-system`.

**Pass when:** `client` can no longer reach `web`, but name resolution still works.

**Check yourself:**

```bash
kubectl -n cka-d18 exec client -- nslookup web; kubectl -n cka-d18 exec client -- wget -T 3 -qO- web
```

## Exercise 18.2 — Egress and ingress for one flow (15 min)

**Your mission:** Allow exactly one flow: Pods `role=client` → Pods `app=api` on TCP/80. You need an egress rule on the client side (`client-egress`) **and** an ingress rule on the server side (`api-ingress`).

**Pass when:** `client` reaches `api`; `client` still cannot reach `web`; `other-client` cannot reach `api`.

**Check yourself:**

```bash
kubectl -n cka-d18 exec client -- wget -T 3 -qO- api
```

## Exercise 18.3 — Traffic from another namespace (12 min)

**Your mission:** Create NetworkPolicy `web-from-frontend` that lets Pods from any namespace labeled `team=frontend` reach `app=web` on TCP/80.

**Pass when:** `fe-client` in `cka-d18-frontend` reaches `web.cka-d18`; `client` in `cka-d18` still cannot.

**Check yourself:**

```bash
kubectl -n cka-d18-frontend exec fe-client -- wget -T 3 -qO- web.cka-d18
```

## Exercise 18.4 — ExternalName Service (8 min)

**Your mission:** Create Service `legacy-db` of type `ExternalName` that aliases `api.cka-d18.svc.cluster.local`.

**Pass when:** `legacy-db` resolves (as a CNAME) from `client`.

**Check yourself:**

```bash
kubectl -n cka-d18 exec client -- nslookup legacy-db
```

## Exercise 18.5 — Service without selector + manual EndpointSlice (15 min)

**Your mission:** Create Service `manual-svc` (port 80, **no selector**) and an EndpointSlice `manual-svc-1` that points it at the current IP of the `api` Pod on port 80.

**Pass when:** `manual-svc` has a ready endpoint and `client` gets an HTTP response through it.

**Check yourself:**

```bash
kubectl -n cka-d18 get endpointslice -l kubernetes.io/service-name=manual-svc
```

## End of day

Run:

```bash
bash days/day18/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 18.6 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab06-backend`, 2 nginx:1.27 replicas, and Service `lab06-backend` on port 80.
2. Create busybox Pods `lab06-trusted` and `lab06-outsider`. Label only the trusted one `access=lab06-approved`.
3. Create NetworkPolicy `lab06-backend-ingress` selecting only `app=lab06-backend`. Permit ingress TCP/80 from Pods with `access=lab06-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day18-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab06.txt
```

## Exercise 18.7 — Allow DNS and one application egress destination (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.

1. Create Deployments and port-80 Services `lab07-api` and `lab07-decoy`, one nginx replica each.
2. Create busybox Pod `lab07-client` labelled `role=lab07-restricted`.
3. Create egress-only NetworkPolicy `lab07-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app=lab07-api` Pods in this namespace.
4. Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.

**Pass when:** The selected client reaches the API through DNS while HTTP to the healthy decoy is denied. Save the final inspection report to `answers/day18-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab07.txt
```

## Exercise 18.8 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab08-web` and Service `lab08-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab08-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab08-client`, verify `http://lab08-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day18-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab08.txt
```

## Exercise 18.9 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab09-blue` and `lab09-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab09-blue-content` serves `release=blue`; `lab09-green-content` serves `release=green`.
3. Create Service `lab09-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab09-client`, retrieve the page through `lab09-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day18-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab09.txt
```

## Exercise 18.10 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab10-headless` with port 80, selecting `app=lab10-archive`.
2. Create StatefulSet `lab10-archive`, 2 nginx:1.27 replicas, serviceName `lab10-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab10-client`, request `lab10-archive-0.lab10-headless` and `lab10-archive-1.lab10-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day18-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab10.txt
```

## Exercise 18.11 — Release a configured application (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab11-settings` with `MODE=production` and `REGION=local`, and Secret `lab11-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab11-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab11-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day18-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab11.txt
```

## Exercise 18.12 — Separate startup, readiness and liveness (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** A web service needs three independent health gates and predictable resource use.

1. Create Deployment `lab12-health`, 2 nginx:1.27 replicas.
2. Set startupProbe, readinessProbe and livenessProbe to HTTP `/` on port 80. Set startup failureThreshold 30 and periodSeconds 2.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Use a named container port `http` at 80.
4. Expose Service `lab12-health` using targetPort `http`; create client `lab12-client` and verify HTTP through the named-port Service.

**Pass when:** Both replicas are Ready, all three probes and resources are configured, and the named-port Service returns HTTP successfully. Save the final inspection report to `answers/day18-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab12.txt
```

---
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

---
# Day 20 — Extensibility: CRDs, Helm Lifecycle, Kustomize, Cluster Interfaces [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day20/setup.sh`. **Score:** `bash days/day20/verify.sh`.

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d20` unless the task explicitly says otherwise.

## Exercise 20.1 — CustomResourceDefinition (15 min)

**Your mission:** Create CRD `backups.cka.io`: group `cka.io`, version `v1` (served and storage), **Namespaced**, kind `Backup`, plural `backups`, short name `bk`. Its OpenAPI schema requires `spec.schedule` (string) and allows `spec.retention` (integer, minimum 1).

**Pass when:** The CRD is Established with that scope, kind and schema.

**Check yourself:**

```bash
kubectl get crd backups.cka.io; kubectl explain backup.spec
```

## Exercise 20.2 — Custom resources and schema validation (8 min)

**Your mission:** Create Backup `nightly` with schedule `0 2 * * *` and retention `7`. Then try to create Backup `broken` with retention `0` and save the API server's rejection to `answers/day20-invalid.txt`.

**Pass when:** `nightly` exists with the right spec; `broken` was rejected by the schema.

**Check yourself:**

```bash
kubectl -n cka-d20 get bk
```

## Exercise 20.3 — Helm upgrade and rollback (15 min)

**Your mission:** Install `charts/mini-web` as release `rollback-web`. Upgrade it with image tag `does-not-exist` and watch the rollout fail. Roll the release back to revision 1.

**Pass when:** History shows install, failed-image upgrade and a rollback to 1; Deployment `mini-web` is Ready on `nginx:1.27`.

**Check yourself:**

```bash
helm -n cka-d20 history rollback-web
```

## Exercise 20.4 — Write your own Kustomize overlay (15 min)

**Your mission:** Under `answers/day20-kustomize/`, build a base from `materials/kustomize/base` and an overlay `overlays/prod` that sets namespace `cka-d20`, name prefix `prod-`, label `env=prod` on everything, and generates ConfigMap `web-config` with `MODE=prod`. Apply the overlay.

**Pass when:** Deployment `prod-overlay-web` Ready with label `env=prod`; a generated `prod-web-config-<hash>` ConfigMap holds `MODE=prod`.

**Check yourself:**

```bash
kubectl kustomize answers/day20-kustomize/overlays/prod
```

## Exercise 20.5 — Identify CRI, CNI and storage plumbing (8 min)

**Your mission:** Find the container runtime (with version) the nodes use, the CNI plugin that provides Pod networking, and the provisioner behind the default StorageClass. Write all three into `answers/day20-interfaces.txt`.

**Pass when:** The file names the runtime, the CNI and the provisioner correctly.

**Check yourself:**

```bash
kubectl get nodes -o wide; kubectl get storageclass
```

## End of day

Run:

```bash
bash days/day20/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 20.6 — Promote an application through a Kustomize overlay (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** Create an editable base and a production overlay instead of copying a generated manifest by hand.

1. Create a base under `answers/day20-lab06/base` for Deployment `lab06-app` (nginx:1.26, 1 replica) and its port-80 Service.
2. Create an overlay under `answers/day20-lab06/prod`. Set namespace `cka-d20-workshop`, change the image to nginx:1.27 and replicas to 2, and apply label `environment=prod` to both resources and Pod templates.
3. Generate ConfigMap `lab06-settings` using configMapGenerator with `MODE=production`; disable the name suffix hash for this exercise.
4. Render with kubectl kustomize, apply with kubectl apply -k, and save the rendered YAML as the inspection report. Verify the live Deployment and Service.

**Pass when:** The production overlay files exist, the rendered report includes the required transformations, and the live resources match. Save the final inspection report to `answers/day20-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab06.txt
```

## Exercise 20.7 — Release a configured application (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab07-settings` with `MODE=production` and `REGION=local`, and Secret `lab07-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab07-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab07-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day20-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab07.txt
```

## Exercise 20.8 — Schedule and test a maintenance job (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** Prepare a periodic maintenance task and prove it can run without waiting for the next schedule.

1. Create ConfigMap `lab08-config` with `MESSAGE=maintenance-ok`.
2. Create CronJob `lab08-maintenance`, schedule `*/15 * * * *`, `concurrencyPolicy: Forbid`, `suspend: true`, successful history 2, failed history 1.
3. Its busybox container must read MESSAGE through a ConfigMap key reference, print it and exit; use restartPolicy Never.
4. Create one-off Job `lab08-once` from that CronJob, wait until it is Complete, and save its logs in the evidence file. Leave the CronJob suspended so practice does not accumulate background Jobs.

**Pass when:** The suspended CronJob has the required scheduling settings and the one-off Job completes with `maintenance-ok` in its log. Save the final inspection report to `answers/day20-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab08.txt
```

## Exercise 20.9 — Give an application least-privilege access (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** A support application needs read access to Pods and ConfigMaps, but must not read credentials or change workloads.

1. Create ServiceAccount `lab09-reader`, Role `lab09-read` and RoleBinding `lab09-binding` in this workspace.
2. Allow get/list/watch on Pods and ConfigMaps only. Do not grant access to Secrets or any write verbs.
3. Create running busybox Pod `lab09-inspector` using this ServiceAccount with `automountServiceAccountToken: false`.
4. Use impersonation to check that list Pods and get ConfigMaps are allowed while delete Pods and get Secrets are denied. Save the four results with the verb and resource names.

**Pass when:** The application runs under the named ServiceAccount with token mounting disabled and all four effective-permission checks match. Save the final inspection report to `answers/day20-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab09.txt
```

## Exercise 20.10 — Assemble a read-only projected configuration (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** A diagnostic agent needs configuration, a credential and its own identity in one directory.

1. Create ConfigMap `lab10-config` with `APP_ENV=stage` and Secret `lab10-secret` with `API_KEY=practice-key`.
2. Create busybox Pod `lab10-agent`, labelled `app=lab10-agent`, with projected volume `settings` mounted read-only at `/settings`.
3. Project the ConfigMap key as `environment`, Secret key as `api-key`, and Downward API metadata.name as `pod-name`.
4. Verify all three files inside the container and save the environment and Pod name to the report; do not write the credential to the report.

**Pass when:** The agent is Ready, all three projected files contain the correct values, and its mount is read-only. Save the final inspection report to `answers/day20-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab10.txt
```

## Exercise 20.11 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab11-blue` and `lab11-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab11-blue-content` serves `release=blue`; `lab11-green-content` serves `release=green`.
3. Create Service `lab11-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab11-client`, retrieve the page through `lab11-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day20-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab11.txt
```

## Exercise 20.12 — Run a reproducible batch calculation (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** An operations report must be computed from configuration and finish successfully.

1. Create ConfigMap `lab12-input` with `COUNT=7` and mount it at `/input` in Job `lab12-report`.
2. Use busybox:1.36 to calculate the sum 1 through COUNT and print exactly `total=28` to the Job log.
3. Set `backoffLimit: 2`, `completions: 1` and Pod `restartPolicy: Never`. The process must terminate after calculation.
4. Wait for completion, inspect the Job and copy its log into `answers/day20-lab12.txt`.

**Pass when:** The Job is Complete, uses the mounted configuration, and its real log contains `total=28`. Save the final inspection report to `answers/day20-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab12.txt
```

## Exercise 20.13 — Install and configure an operator with Helm (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** Install the provided educational WebApp operator. Unlike a CRD alone, its controller reconciles custom resources into running workloads.

1. Install chart charts/training-operator as release web-operator into cka-d20-workshop. Inspect its CRD webapps.training.cka.io, service account, namespaced RBAC and Deployment.
2. Create WebApp `demo`: spec.message=operator-ready, spec.replicas=2.
3. Create busybox client operator-client. Confirm Deployment demo has 2 Ready replicas, ownerReferences point to the WebApp, and Service demo returns operator-ready.
4. Save the Helm release and live custom-resource status. The controller must remain running.

**Pass when:** The real operator is running and its custom resource produces owned, healthy child workloads serving the configured message. Save the final inspection report to `answers/day20-lab13.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab13.txt
```

## Exercise 20.14 — Verify operator updates and self-healing (20 min)

**Workspace:** `cka-d20-workshop`. Use `kubectl -n cka-d20-workshop` for every namespaced operation in this exercise.

**Your mission:** Exercise reconciliation rather than editing generated resources by hand. Install the chart if exercise 20.13 has not been completed.

1. Create WebApp `healing`, spec.message=before, spec.replicas=1; wait for its generated Deployment.
2. Change the custom resource to message=after and replicas=2. Wait until the generated Deployment and the HTTP body converge.
3. Delete only Deployment healing. Leave the WebApp and controller running, and wait for the controller to recreate it.
4. Create client healing-client, prove HTTP returns after, and inspect the regenerated owner reference and current WebApp status.

**Pass when:** The controller recreates an owned Deployment with 2 Ready replicas and the updated HTTP content. Save the final inspection report to `answers/day20-lab14.txt`.

**Check yourself:**

```bash
kubectl -n cka-d20-workshop get pods,deploy,svc,job,pvc
cat answers/day20-lab14.txt
```
