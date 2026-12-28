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
