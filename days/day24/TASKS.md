# Chapter 4 — Scheduling và tài nguyên

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d24` unless the task says otherwise.

## Exercise 24.1 — Requests and limits (10 min)

**Your mission:** Create Pod `sized` (image `nginx:1.27`) that requests `100m` CPU and `64Mi` memory, and is limited to `200m` CPU and `128Mi` memory.

**Pass when:** the Pod is Ready with exactly those values.

**Check yourself:**

```bash
kubectl get pod sized -o jsonpath='{.spec.containers[0].resources}'
```

## Exercise 24.2 — Out of memory (12 min)

**Your mission:** Pod `hog` keeps being killed. Raise its memory limit to `256Mi` without changing what it runs.

**Pass when:** `hog` is Ready with a `256Mi` memory limit.

**Check yourself:**

```bash
kubectl describe pod hog
```

## Exercise 24.3 — A Pod that cannot be scheduled (10 min)

**Your mission:** Deployment `big` stays `Pending`. Fix it so that its 2 replicas run, with a CPU request of `100m`.

**Pass when:** `big` has 2 ready replicas requesting `100m`.

**Check yourself:**

```bash
kubectl get pods -l app=big
```

## Exercise 24.4 — Label a node and select it (10 min)

**Your mission:** Label node `cka-14d-worker` with `ch4-disk=ssd`. Create Pod `on-ssd` (image `nginx:1.27`) that may only run on nodes with that label.

**Pass when:** the node is labelled and `on-ssd` runs on it because of a `nodeSelector`.

**Check yourself:**

```bash
kubectl get pod on-ssd -o wide
```

## Exercise 24.5 — Node affinity (10 min)

**Your mission:** Create Pod `affine` (image `nginx:1.27`) with a **required** node affinity: `ch4-disk` must be `In` `ssd`. (The node label comes from the previous exercise.)

**Pass when:** `affine` is Ready and uses `requiredDuringSchedulingIgnoredDuringExecution`.

**Check yourself:**

```bash
kubectl get pod affine -o wide
```

## Exercise 24.6 — Keep replicas apart (10 min)

**Your mission:** Create Deployment `spread-web` (image `nginx:1.27`, 2 replicas) whose Pods must never share a node.

**Pass when:** both replicas are ready and on different nodes.

**Check yourself:**

```bash
kubectl get pods -l app=spread-web -o wide
```

## Exercise 24.7 — Taints and tolerations (12 min)

**Your mission:** Taint node `cka-14d-worker2` with `ch4-team=red:NoSchedule`. Then create Pod `red-pod` (image `nginx:1.27`) that tolerates the taint and runs on that node.

**Pass when:** the taint is set and `red-pod` is Ready on `cka-14d-worker2`.

**Check yourself:**

```bash
kubectl get pod red-pod -o wide
kubectl describe node cka-14d-worker2 | grep -i taint
```

## Exercise 24.8 — Quota and default limits (12 min)

**Your mission:** In namespace `cka-d24-quota`: create ResourceQuota `team-quota` (`pods: 4`, `requests.cpu: 1`) and LimitRange `team-defaults` giving containers a default request of `100m` CPU. Then create Pod `q-pod` (image `nginx:1.27`) there **without** writing any resources.

**Pass when:** both objects exist and `q-pod` received the default request.

**Check yourself:**

```bash
kubectl -n cka-d24-quota describe quota,limitrange
kubectl -n cka-d24-quota get pod q-pod -o yaml
```

## Exercise 24.9 — Priority classes (10 min)

**Your mission:** Create PriorityClass `ch4-critical` with value `100000` (not the default), and Pod `vip` (image `nginx:1.27`) that uses it.

**Pass when:** `vip` is Ready with that priority.

**Check yourself:**

```bash
kubectl get pod vip -o jsonpath='{.spec.priority}'
```

## Exercise 24.10 — Protect availability with a disruption budget (10 min)

**Your mission:** Deployment `guarded` has 3 replicas. Create PodDisruptionBudget `guarded-pdb` so that at least 2 stay available during voluntary disruptions.

**Pass when:** the budget selects `app=guarded` with `minAvailable: 2`.

**Check yourself:**

```bash
kubectl get pdb
```

## Exercise 24.11 — Autoscale on CPU (12 min)

**Your mission:** Create a HorizontalPodAutoscaler named `scaled` for Deployment `scaled`: between 2 and 5 replicas, target average CPU utilisation `60%`.

**Pass when:** the autoscaler has those limits and target.

**Check yourself:**

```bash
kubectl get hpa
```

## Exercise 24.12 — Chapter challenge (20 min)

**Your mission:** In `cka-d24`: create Deployment `final-sched` (image `nginx:1.27`, 2 replicas) that requests `50m` CPU, is limited to `64Mi` memory, runs only on nodes labelled `ch4-disk=ssd`, and is protected by PodDisruptionBudget `final-pdb` with `maxUnavailable: 1`. Label `cka-14d-worker` if it is not labelled yet.

**Pass when:** all requirements hold and both replicas run on the labelled node.

