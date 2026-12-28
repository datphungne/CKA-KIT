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
