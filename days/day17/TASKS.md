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
