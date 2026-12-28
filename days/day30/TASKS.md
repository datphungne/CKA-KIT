# Chapter 10 — Troubleshooting

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d30` unless the task says otherwise.

## Exercise 30.1 — The app keeps crashing (10 min)

**Your mission:** Deployment `crasher` restarts again and again. Find the reason and make it run.

**Pass when:** `crasher` is ready.

**Check yourself:**

```bash
kubectl get pods
kubectl logs deploy/crasher
```

## Exercise 30.2 — The image never arrives (8 min)

**Your mission:** Deployment `typo` never starts. Fix it so that it runs `nginx:1.27`.

**Pass when:** `typo` is ready with that image.

**Check yourself:**

```bash
kubectl get pods
kubectl describe pod -l app=typo
```

## Exercise 30.3 — Read the log of a dead container (8 min)

**Your mission:** Pod `flaky` prints an error code and dies. Save the code to `answers/30-03-code.txt`.

**Pass when:** the file holds the code.

**Check yourself:**

```bash
cat answers/30-03-code.txt
```

## Exercise 30.4 — Stuck in Pending (10 min)

**Your mission:** Pod `hungry` is never scheduled. Make it run; it only needs `100m` CPU.

**Pass when:** `hungry` is ready.

**Check yourself:**

```bash
kubectl describe pod hungry
```

## Exercise 30.5 — The Service answers nothing (10 min)

**Your mission:** Pod `client` cannot open `http://shop`, although the `shop` Pods are healthy. Fix the Service.

**Pass when:** `client` gets the nginx page from `http://shop`.

**Check yourself:**

```bash
kubectl get endpoints shop
kubectl exec client -- wget -T 3 -qO- http://shop
```

## Exercise 30.6 — Running but never Ready (10 min)

**Your mission:** Deployment `api` runs nginx on port 80, but never becomes Ready. Fix the probe.

**Pass when:** `api` is ready and still has a readiness probe.

**Check yourself:**

```bash
kubectl describe pod -l app=api
```

## Exercise 30.7 — Stuck in ContainerCreating (8 min)

**Your mission:** Pod `needs-config` never leaves `ContainerCreating`. Give it what it waits for, with `mode=safe`.

**Pass when:** `needs-config` is ready.

**Check yourself:**

```bash
kubectl describe pod needs-config
```

## Exercise 30.8 — One of two containers fails (12 min)

**Your mission:** Pod `duo` shows `1/2`. The `helper` container must stay running; fix it (it may simply `sleep 3600`).

**Pass when:** both containers of `duo` are ready.

**Check yourself:**

```bash
kubectl logs duo -c helper --previous
```

## Exercise 30.9 — Names do not resolve (10 min)

**Your mission:** Pod `lost` cannot open `http://echo`, while other Pods can. Fix `lost`.

**Pass when:** `lost` gets the nginx page from `http://echo`.

**Check yourself:**

```bash
kubectl exec lost -- cat /etc/resolv.conf
kubectl exec lost -- nslookup echo
```

## Exercise 30.10 — A policy blocks the traffic (12 min)

**Your mission:** Pod `client` cannot open `http://vault`. Keep NetworkPolicy `lockdown`, and allow `client` (label `run=client`) through on port 80.

**Pass when:** `client` reaches `vault` and `lockdown` still exists.

**Check yourself:**

```bash
kubectl get networkpolicy
kubectl exec client -- wget -T 3 -qO- http://vault
```

## Exercise 30.11 — A broken static Pod (15 min)

**Your mission:** Static Pod `ch10-web` on node `cka-14d-worker` does not start. Fix its manifest on the node so that it runs `nginx:1.27`.

**Pass when:** `ch10-web-cka-14d-worker` is ready.

**Check yourself:**

```bash
kubectl get pods
```

## Exercise 30.12 — A node refuses work (10 min)

**Your mission:** Pod `pinned` must run on node `cka-14d-worker2` and stays `Pending`. Make it run there.

**Pass when:** `pinned` is ready and the node accepts Pods.

**Check yourself:**

```bash
kubectl get nodes
kubectl describe pod pinned
```

## Exercise 30.13 — Find the greedy Pod (8 min)

**Your mission:** One of the Pods labelled `group=batch` burns CPU. Save its name to `answers/30-13-top.txt`.

**Pass when:** the file names the right Pod.

**Check yourself:**

```bash
kubectl top pods -l group=batch
```

## Exercise 30.14 — Chapter challenge (20 min)

**Your mission:** `client` must get the nginx page from `http://checkout`. More than one thing is wrong. The app must run `nginx:1.27`.

**Pass when:** the Deployment is ready and the page loads.

**Check yourself:**

```bash
kubectl exec client -- wget -T 3 -qO- http://checkout
```
