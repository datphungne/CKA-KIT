# Chapter 1 — Architecture, kubectl, YAML, Pods

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d21` unless the task says otherwise.

## Exercise 21.1 — Map the cluster (8 min)

**Your mission:** Find out what this cluster is made of. Save the node names to `answers/21-01-nodes.txt`. Save the Pod names of the `kube-system` namespace to `answers/21-01-system.txt`.

**Pass when:** the first file lists all three nodes and the second lists the control plane Pods (etcd, API server, scheduler, controller manager).

**Check yourself:**

```bash
cat answers/21-01-nodes.txt answers/21-01-system.txt
```

## Exercise 21.2 — Investigate a Pod (8 min)

**Your mission:** A Pod named `mystery` is already running. Save its image to `answers/21-02-image.txt` and the name of the node it runs on to `answers/21-02-node.txt`.

**Pass when:** both files hold the right values.

**Check yourself:**

```bash
cat answers/21-02-image.txt answers/21-02-node.txt
```

## Exercise 21.3 — Run your first Pod (6 min)

**Your mission:** Create a Pod named `web` with image `nginx:1.27`, label `app=web` and container port `80`.

**Pass when:** Pod `web` is Ready with exactly that image, label and port.

**Check yourself:**

```bash
kubectl get pod web --show-labels
```

## Exercise 21.4 — Write a Pod in YAML (10 min)

**Your mission:** Write a manifest at `answers/21-04-pod.yaml` for a Pod named `greeter` (image `busybox:1.36`, command `sleep 3600`, environment variable `GREETING=hello`) and create the Pod from that file.

**Pass when:** the file exists, `greeter` is Ready and `printenv GREETING` inside it prints `hello`.

**Check yourself:**

```bash
kubectl exec greeter -- printenv GREETING
```

## Exercise 21.5 — Organise with labels (8 min)

**Your mission:** Three Pods `inv-a`, `inv-b` and `inv-c` exist. Add the label `audited=yes` to every Pod that has `env=prod`, and to no other Pod.

**Pass when:** `inv-a` and `inv-c` carry `audited=yes`; `inv-b` does not.

**Check yourself:**

```bash
kubectl get pods --show-labels
```

## Exercise 21.6 — Extract data with JSONPath (8 min)

**Your mission:** Save the image of every Pod labelled `env` (any value) to `answers/21-06-images.txt`, using JSONPath.

**Pass when:** the file contains `nginx:1.27`, `redis:7` and `busybox:1.36`.

**Check yourself:**

```bash
cat answers/21-06-images.txt
```

## Exercise 21.7 — Command and args (10 min)

**Your mission:** Create a Pod named `counter` (image `busybox:1.36`) that prints `count-1`, `count-2` and `count-3` on separate lines and then keeps running.

**Pass when:** `counter` is Ready and its logs show the three lines.

**Check yourself:**

```bash
kubectl logs counter
```

## Exercise 21.8 — Look inside a running Pod (8 min)

**Your mission:** Pod `vault` printed a token in its logs (`token=...`) and stores a code in the file `/data/code.txt`. Save the token line to `answers/21-08-token.txt` and the file content to `answers/21-08-code.txt`.

**Pass when:** each file holds the value taken from the Pod.

**Check yourself:**

```bash
cat answers/21-08-token.txt answers/21-08-code.txt
```

## Exercise 21.9 — Fix an image pull error (8 min)

**Your mission:** Pod `shop` never starts. Find out why and fix it. It must run `nginx:1.27`.

**Pass when:** `shop` is Ready with image `nginx:1.27`.

**Check yourself:**

```bash
kubectl get pod shop
```

## Exercise 21.10 — Fix a crashing Pod (10 min)

**Your mission:** Pod `worker` keeps restarting. Fix it so that it runs `sleep 3600` (same name, same image).

**Pass when:** `worker` is Ready and its command is `["sleep","3600"]`.

**Check yourself:**

```bash
kubectl get pod worker
```

## Exercise 21.11 — Chapter challenge (15 min)

**Your mission:** Do all of the following in `cka-d21`. 1) Create Pod `api` with image `httpd:2.4`, label `tier=backend` and environment variable `MODE=live`. 2) Pod `broken-front` does not run: repair it with image `nginx:1.27`. 3) Every Pod labelled `tier=backend` must also carry `release=v1`. 4) Save the names of the `tier=backend` Pods to `answers/21-11-backend.txt`.

**Pass when:** all four requirements hold at the same time.

