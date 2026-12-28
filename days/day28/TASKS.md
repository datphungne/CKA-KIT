# Chapter 8 — Cluster: node, drain, etcd, kubeadm

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d28` unless the task says otherwise.

## Exercise 28.1 — Know your nodes (8 min)

**Your mission:** Save the wide node list (with versions and OS) to `answers/28-01-nodes.txt`.

**Pass when:** the file lists all three nodes with their kubelet version.

**Check yourself:**

```bash
cat answers/28-01-nodes.txt
```

## Exercise 28.2 — Bring a cordoned node back (8 min)

**Your mission:** Node `cka-14d-worker2` accepts no new Pods. Find out why and make it schedulable again.

**Pass when:** the node is no longer unschedulable.

**Check yourself:**

```bash
kubectl get nodes
```

## Exercise 28.3 — Drain a node for maintenance (12 min)

**Your mission:** Prepare `cka-14d-worker` for maintenance by draining it, saving the output to `answers/28-03-drain.txt`. Then put it back into service.

**Pass when:** the output shows the node was drained, and it is schedulable again.

**Check yourself:**

```bash
kubectl get nodes
cat answers/28-03-drain.txt
```

## Exercise 28.4 — Run a static Pod (15 min)

**Your mission:** On node `cka-14d-worker`, create a **static** Pod named `ch8-web` (namespace `cka-d28`, image `nginx:1.27`) by writing its manifest to `/etc/kubernetes/manifests/ch8-web.yaml`.

**Pass when:** the mirror Pod `ch8-web-cka-14d-worker` is Ready.

**Check yourself:**

```bash
kubectl get pods -o wide
```

## Exercise 28.5 — Back up etcd (15 min)

**Your mission:** Take an etcd snapshot and store it on the control plane node at `/opt/cka-ch8/snap.db`.

**Pass when:** the snapshot file exists on the node.


## Exercise 28.6 — Verify a snapshot (8 min)

**Your mission:** Save the status table of `/opt/cka-ch8/snap.db` to `answers/28-06-status.txt`.

**Pass when:** the file shows hash, revision and key count.

**Check yourself:**

```bash
cat answers/28-06-status.txt
```

## Exercise 28.7 — Certificate expiry (8 min)

**Your mission:** Save the certificate expiration report of the control plane to `answers/28-07-certs.txt`.

**Pass when:** the file lists the API server certificate and `admin.conf`.

**Check yourself:**

```bash
cat answers/28-07-certs.txt
```

## Exercise 28.8 — Print a join command (8 min)

**Your mission:** Generate a command that would join a new worker to this cluster and save it to `answers/28-08-join.txt`.

**Pass when:** the file holds a complete `kubeadm join` command.

**Check yourself:**

```bash
cat answers/28-08-join.txt
```

## Exercise 28.9 — Before an upgrade, know the versions (10 min)

**Your mission:** On the control plane, record the output of `kubeadm version` and `kubelet --version` in `answers/28-09-versions.txt`.

**Pass when:** the file shows both versions.

**Check yourself:**

```bash
cat answers/28-09-versions.txt
```

## Exercise 28.10 — Read the kubelet configuration (10 min)

**Your mission:** Find the directory `cka-14d-worker` watches for static Pods, by reading the kubelet configuration on the node. Save the line to `answers/28-10-static-path.txt`.

**Pass when:** the file shows the static Pod path.

**Check yourself:**

```bash
cat answers/28-10-static-path.txt
```

## Exercise 28.11 — Chapter challenge (20 min)

**Your mission:** 1) Take a second etcd snapshot at `/opt/cka-ch8/final.db` on the control plane. 2) Save the image of the etcd Pod to `answers/28-11-image.txt`. 3) Label node `cka-14d-worker2` with `ch8-checked=yes` and make sure it is schedulable.

**Pass when:** all three are done.

