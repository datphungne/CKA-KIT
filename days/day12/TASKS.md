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
