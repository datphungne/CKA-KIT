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
