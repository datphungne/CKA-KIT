# Chapter 9 — Helm, Kustomize, CRD và Operator

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d29` unless the task says otherwise.

## Exercise 29.1 — Install a chart (12 min)

**Your mission:** Install the chart in `charts/mini-web` as release `site`.

**Pass when:** release `site` exists and its Deployment `mini-web` is ready.

**Check yourself:**

```bash
helm list
kubectl get deploy mini-web
```

## Exercise 29.2 — Upgrade with new values (10 min)

**Your mission:** Upgrade release `site` so that it runs **3** replicas, then save the values of revision 2 to `answers/29-02-values.txt`.

**Pass when:** revision 2 exists and its values show 3 replicas.

**Check yourself:**

```bash
helm list
helm get values site
```

## Exercise 29.3 — Roll a release back (8 min)

**Your mission:** Roll release `site` back to revision **1**, then save the manifest of the new revision 3 to `answers/29-03-manifest.yaml`.

**Pass when:** revision 3 exists and its manifest has 1 replica.

**Check yourself:**

```bash
helm history site
```

## Exercise 29.4 — Read the release history (6 min)

**Your mission:** Save the history of release `site` to `answers/29-04-history.txt`.

**Pass when:** the file shows the deployed and superseded revisions.

**Check yourself:**

```bash
cat answers/29-04-history.txt
```

## Exercise 29.5 — Render without installing (8 min)

**Your mission:** Render `charts/mini-web` with image tag `1.26`, **without installing it**, into `answers/29-05-rendered.yaml`.

**Pass when:** the file is a Deployment using `nginx:1.26`.

**Check yourself:**

```bash
cat answers/29-05-rendered.yaml
```

## Exercise 29.6 — Your own Kustomize overlay (15 min)

**Your mission:** Create an overlay in `materials/kustomize/overlays/ch9` on top of `../../base`: namespace `cka-d29`, name prefix `prod-`, **2** replicas, image tag `1.27`. Apply it.

**Pass when:** Deployment `prod-overlay-web` has 2 ready replicas of `nginx:1.27`.

**Check yourself:**

```bash
kubectl kustomize materials/kustomize/overlays/ch9
kubectl get deploy prod-overlay-web
```

## Exercise 29.7 — Generate and patch with Kustomize (12 min)

**Your mission:** In a new directory `kz9`, write a `kustomization.yaml` that **generates** ConfigMap `app-settings` (`color=green`, no name hash) and adds label `team=web` to it. Apply it.

**Pass when:** ConfigMap `app-settings` exists with that value and label.

**Check yourself:**

```bash
kubectl get cm app-settings -o yaml
```

## Exercise 29.8 — Define your own resource type (15 min)

**Your mission:** Create CRD `backups.ch9.cka.io` (group `ch9.cka.io`, version `v1`, kind `Backup`, namespaced) whose `spec` has a string `schedule` and an integer `keep`. Then create a `Backup` named `nightly` with schedule `0 2 * * *` and keep `7`.

**Pass when:** the CRD is established and `nightly` exists.

**Check yourself:**

```bash
kubectl get crd backups.ch9.cka.io
kubectl get backups.ch9.cka.io
```

## Exercise 29.9 — Explore a custom API (8 min)

**Your mission:** Save the documentation of the field `spec` of your `Backup` type to `answers/29-09-explain.txt`, without opening the CRD YAML.

**Pass when:** the file lists the fields `schedule` and `keep`.

**Check yourself:**

```bash
cat answers/29-09-explain.txt
```

## Exercise 29.10 — Install an operator (12 min)

**Your mission:** Install the chart `charts/training-operator` as release `ops`.

**Pass when:** the controller Deployment `web-operator` is ready and the `WebApp` type exists.

**Check yourself:**

```bash
helm list
kubectl get deploy web-operator
kubectl get crd webapps.training.cka.io
```

## Exercise 29.11 — Let the operator work (12 min)

**Your mission:** Create a `WebApp` named `shop` (`training.cka.io/v1`) with message `hello shop` and **2** replicas.

**Pass when:** the operator creates a ready Deployment `shop` and reports `Ready`.

**Check yourself:**

```bash
kubectl get webapps,deploy,svc
```

## Exercise 29.12 — Runtime and network plugins (10 min)

**Your mission:** Record the container runtime of node `cka-14d-worker` in `answers/29-12-cri.txt`, and the name of the CNI configuration file(s) in `/etc/cni/net.d` on that node in `answers/29-12-cni.txt`.

**Pass when:** the files show the runtime with its version and the CNI config.

**Check yourself:**

```bash
cat answers/29-12-cri.txt answers/29-12-cni.txt
```

## Exercise 29.13 — Chapter challenge (20 min)

**Your mission:** 1) Create a `WebApp` named `blog` (message `hello blog`, 1 replica). 2) Create a second `Backup` named `weekly` (schedule `0 3 * * 0`, keep `4`). 3) Upgrade release `site` to 2 replicas.

**Pass when:** all three are in place.

