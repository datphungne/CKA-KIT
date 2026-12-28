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
