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
