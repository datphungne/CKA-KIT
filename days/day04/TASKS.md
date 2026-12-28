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
