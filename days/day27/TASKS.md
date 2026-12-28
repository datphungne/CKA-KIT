# Chapter 7 — RBAC, ServiceAccount và bảo mật

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d27` unless the task says otherwise.

## Exercise 27.1 — An identity for your app (10 min)

**Your mission:** Create ServiceAccount `app-sa` and Pod `sa-pod` (image `nginx:1.27`) that runs as it.

**Pass when:** `sa-pod` is Ready with that ServiceAccount.

**Check yourself:**

```bash
kubectl get pod sa-pod -o jsonpath='{.spec.serviceAccountName}'
```

## Exercise 27.2 — Grant read access with a Role (12 min)

**Your mission:** ServiceAccount `viewer` must be able to `get`, `list` and `watch` Pods in `cka-d27`, and nothing else. Use a Role `pod-reader` and a RoleBinding `viewer-binding`.

**Pass when:** `viewer` can list Pods and cannot delete them.

**Check yourself:**

```bash
kubectl auth can-i list pods --as=system:serviceaccount:cka-d27:viewer
```

## Exercise 27.3 — Check permissions (8 min)

**Your mission:** For ServiceAccount `viewer`: save the answer of "may it delete Pods?" to `answers/27-03-delete.txt` and "may it list Pods?" to `answers/27-03-list.txt`.

**Pass when:** the files hold `no` and `yes`.

**Check yourself:**

```bash
cat answers/27-03-delete.txt answers/27-03-list.txt
```

## Exercise 27.4 — Permissions on other API groups (10 min)

**Your mission:** ServiceAccount `deployer` must be able to `create`, `get`, `list` and `update` Deployments, but not delete them.

**Pass when:** the permissions are exactly that.

**Check yourself:**

```bash
kubectl auth can-i create deployments --as=system:serviceaccount:cka-d27:deployer
```

## Exercise 27.5 — Cluster-wide permissions (10 min)

**Your mission:** ServiceAccount `auditor` (namespace `cka-d27`) must be able to `get` and `list` **nodes**. Name both the ClusterRole and the ClusterRoleBinding `ch7-node-viewer`.

**Pass when:** `auditor` can list nodes and cannot delete them.

**Check yourself:**

```bash
kubectl auth can-i list nodes --as=system:serviceaccount:cka-d27:auditor
```

## Exercise 27.6 — Reuse a ClusterRole in one namespace (10 min)

**Your mission:** Give ServiceAccount `reader` the built-in ClusterRole `view`, but **only** in namespace `cka-d27`, with a binding named `reader-view`.

**Pass when:** `reader` can list Pods here and cannot list nodes.

**Check yourself:**

```bash
kubectl auth can-i list pods --as=system:serviceaccount:cka-d27:reader
kubectl auth can-i list pods --as=system:serviceaccount:cka-d27:reader -n default
```

## Exercise 27.7 — Call the API from inside a Pod (12 min)

**Your mission:** Create Pod `api-client` (image `nginx:1.27`) running as ServiceAccount `viewer`. From inside it, list the Pods of `cka-d27` through the API with the mounted token, and save the response to `answers/27-07-pods.json`.

**Pass when:** the file contains a `PodList`.

**Check yourself:**

```bash
head -20 answers/27-07-pods.json
```

## Exercise 27.8 — Do not hand out tokens (8 min)

**Your mission:** Create Pod `no-token` (image `nginx:1.27`) that has **no** ServiceAccount token mounted.

**Pass when:** the token directory does not exist in the Pod.

**Check yourself:**

```bash
kubectl exec no-token -- ls /var/run/secrets/kubernetes.io/serviceaccount
```

## Exercise 27.9 — A certificate for a new user (15 min)

**Your mission:** Onboard user `ch7-dev`: generate a key and CSR with openssl, submit it as CertificateSigningRequest `ch7-dev`, approve it, save the certificate to `answers/27-09-dev.crt`, and let the user `list` Pods in `cka-d27`.

**Pass when:** the certificate is saved and `ch7-dev` may list Pods but not delete them.

**Check yourself:**

```bash
kubectl get csr ch7-dev
kubectl auth can-i list pods --as=ch7-dev
```

## Exercise 27.10 — Enforce Pod Security Standards (12 min)

**Your mission:** Namespace `cka-d27-secure` exists. Make it **enforce** the `restricted` Pod Security Standard, then run Pod `safe` (image `busybox:1.36`, `sleep 3600`) in it.

**Pass when:** the label is set and `safe` is Ready.

**Check yourself:**

```bash
kubectl get ns cka-d27-secure --show-labels
```

## Exercise 27.11 — Chapter challenge (20 min)

**Your mission:** ServiceAccount `ci` must be able to `get`, `list` and `create` ConfigMaps in `cka-d27` and nothing else. Create it, grant the rights, run Pod `ci-runner` (`nginx:1.27`) as it, and save the answer of "may `ci` delete ConfigMaps?" to `answers/27-11-delete.txt`.

**Pass when:** permissions, Pod and file are all correct.

