# Chapter 6 — Storage và StatefulSet

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d26` unless the task says otherwise.

## Exercise 26.1 — Offer and claim a volume (12 min)

**Your mission:** Create PersistentVolume `ch6-pv` (200Mi, ReadWriteOnce, class `manual`, reclaim `Retain`, hostPath `/opt/cka-ch6/ch6-pv`) and PersistentVolumeClaim `data-claim` (200Mi, class `manual`).

**Pass when:** `data-claim` is Bound to `ch6-pv`.

**Check yourself:**

```bash
kubectl get pv,pvc
```

## Exercise 26.2 — Data outlives the Pod (12 min)

**Your mission:** Create Pod `writer` on node `cka-14d-worker` mounting `data-claim` at `/data`, write `hello-ch6` into `/data/proof.txt`, delete the Pod, then create Pod `reader` on the same node with the same claim.

**Pass when:** `reader` can read `hello-ch6` from `/data/proof.txt`.

**Check yourself:**

```bash
kubectl exec reader -- cat /data/proof.txt
```

## Exercise 26.3 — Volumes on demand (10 min)

**Your mission:** Create PVC `dyn-claim` (100Mi, class `standard`) and Pod `dyn-user` (image `busybox:1.36`) that mounts it at `/data`.

**Pass when:** a volume is provisioned automatically and the Pod is Ready.

**Check yourself:**

```bash
kubectl get sc,pvc,pv
```

## Exercise 26.4 — Waiting for the first consumer (8 min)

**Your mission:** PVC `waiting-claim` is `Pending`. Make it Bound without changing the claim.

**Pass when:** the claim is Bound and a Pod named `first-consumer` uses it.

**Check yourself:**

```bash
kubectl describe pvc waiting-claim
```

## Exercise 26.5 — Write your own StorageClass (12 min)

**Your mission:** Create StorageClass `ch6-retain` (provisioner `rancher.io/local-path`, reclaim `Retain`, binding `WaitForFirstConsumer`). Create PVC `keep-claim` (50Mi) of that class and Pod `keeper` using it.

**Pass when:** the provisioned volume is Retain and the Pod is Ready.

**Check yourself:**

```bash
kubectl get sc ch6-retain
kubectl get pv
```

## Exercise 26.6 — Reuse a released volume (12 min)

**Your mission:** PV `ch6-released` is `Released`: its old claim is gone. Make it usable again and bind it with a new PVC `reused-claim` (100Mi, class `reuse`).

**Pass when:** `reused-claim` is Bound to `ch6-released`.

**Check yourself:**

```bash
kubectl get pv ch6-released -o yaml
```

## Exercise 26.7 — Debug a Pending claim (10 min)

**Your mission:** PVC `broken-claim` cannot bind to the volume `ch6-fix-pv` that was prepared for it. Fix the claim.

**Pass when:** `broken-claim` is Bound to `ch6-fix-pv`.

**Check yourself:**

```bash
kubectl get pv ch6-fix-pv
kubectl describe pvc broken-claim
```

## Exercise 26.8 — Project several sources into one folder (12 min)

**Your mission:** Create ConfigMap `bundle-config` (`mode=fast`) and Secret `bundle-secret` (`token=t0k`). Create Pod `bundle` (`busybox:1.36`) with one **projected** volume at `/bundle` containing both, plus the Pod name as file `podname`.

**Pass when:** the three files are readable in `/bundle`.

**Check yourself:**

```bash
kubectl exec bundle -- ls /bundle
```

## Exercise 26.9 — StatefulSet with a volume per Pod (15 min)

**Your mission:** Create headless Service `db` and StatefulSet `db` (2 replicas, `busybox:1.36`, `sleep 3600`) whose `volumeClaimTemplates` give every Pod a 50Mi volume named `data` mounted at `/data`.

**Pass when:** Pods `db-0` and `db-1` are ready, each with its own bound claim.

**Check yourself:**

```bash
kubectl get sts,pods,pvc
```

## Exercise 26.10 — Stable identity after deletion (10 min)

**Your mission:** Write `db-0-data` into `/data/id` of Pod `db-0`, delete the Pod and wait for it to return.

**Pass when:** the new `db-0` still has the file.

**Check yourself:**

```bash
kubectl exec db-0 -- cat /data/id
```

## Exercise 26.11 — Chapter challenge (20 min)

**Your mission:** Create PV `ch6-final` (150Mi, class `final`, `Retain`, hostPath `/opt/cka-ch6/ch6-final`), PVC `final-claim` (150Mi), and Pod `final-writer` on node `cka-14d-worker` that mounts it at `/data` and has `done` in `/data/result`.

**Pass when:** the claim is bound to that volume and the file holds `done`.

