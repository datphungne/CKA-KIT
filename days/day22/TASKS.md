# Chapter 2 — Deployment, ReplicaSet, rollout

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d22` unless the task says otherwise.

## Exercise 22.1 — Create a Deployment (8 min)

**Your mission:** Create a Deployment named `frontend` with image `nginx:1.27` and 3 replicas.

**Pass when:** all 3 replicas are ready.

**Check yourself:**

```bash
kubectl get deploy,rs,pods -l app=frontend
```

## Exercise 22.2 — Watch it heal itself (8 min)

**Your mission:** Deployment `healer` runs 3 Pods. Delete one of its Pods and watch a replacement appear. Then save the name of the ReplicaSet that owns the Pods to `answers/22-02-rs.txt`.

**Pass when:** `healer` is back to 3 ready replicas and the file names its ReplicaSet.

**Check yourself:**

```bash
kubectl get rs -l app=healer
cat answers/22-02-rs.txt
```

## Exercise 22.3 — Scale up and down (6 min)

**Your mission:** Deployment `api` runs 2 replicas. Scale it to 5.

**Pass when:** `api` has 5 ready replicas.

**Check yourself:**

```bash
kubectl get deploy api
```

## Exercise 22.4 — Roll out a new version (10 min)

**Your mission:** Deployment `store` runs `nginx:1.26`. Update it to `nginx:1.27` and record the reason in the annotation `kubernetes.io/change-cause` with the value `upgrade to 1.27`.

**Pass when:** `store` is fully updated to `nginx:1.27` and carries the annotation.

**Check yourself:**

```bash
kubectl rollout history deployment/store
```

## Exercise 22.5 — Roll back a bad release (10 min)

**Your mission:** Deployment `catalog` was updated to an image that cannot be pulled. Return it to the previous working version.

**Pass when:** `catalog` is fully ready on `nginx:1.27`.

**Check yourself:**

```bash
kubectl rollout history deployment/catalog
```

## Exercise 22.6 — Control the update strategy (10 min)

**Your mission:** Change Deployment `billing` so that a rolling update never has fewer than all replicas available (`maxUnavailable: 0`) and creates at most 1 extra Pod (`maxSurge: 1`).

**Pass when:** the strategy holds exactly those values and `billing` stays ready.

**Check yourself:**

```bash
kubectl get deploy billing -o jsonpath='{.spec.strategy}'
```

## Exercise 22.7 — Batch changes with pause and resume (10 min)

**Your mission:** On Deployment `gateway`, change the image to `nginx:1.27` and set environment variable `MODE=prod` so that both changes ship as **one** rollout.

**Pass when:** `gateway` is ready with both changes and is not paused.

**Check yourself:**

```bash
kubectl rollout history deployment/gateway
```

## Exercise 22.8 — Unstick a rollout (10 min)

**Your mission:** The latest rollout of Deployment `search` never finishes. Find the cause and fix it, keeping the new image `nginx:1.27`.

**Pass when:** every replica of `search` is updated and ready on `nginx:1.27`.

**Check yourself:**

```bash
kubectl rollout status deployment/search
```

## Exercise 22.9 — One Pod per node with a DaemonSet (10 min)

**Your mission:** Create a DaemonSet named `node-agent` (image `busybox:1.36`, command `sleep 3600`) that runs one Pod on **every** node, including the control plane.

**Pass when:** the DaemonSet has a ready Pod on all 3 nodes.

**Check yourself:**

```bash
kubectl get ds node-agent
kubectl get pods -l app=node-agent -o wide
```

## Exercise 22.10 — Chapter challenge (15 min)

**Your mission:** In `cka-d22`: 1) create Deployment `shop` with image `nginx:1.26` and 4 replicas, strategy `maxSurge: 2`, `maxUnavailable: 1`. 2) Update it to `nginx:1.27`. 3) Deployment `legacy` has a broken release: roll it back. 4) Scale `legacy` to 3.

**Pass when:** all four requirements hold at the same time.

