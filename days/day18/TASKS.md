# Day 18 — Advanced Networking: Default Deny, Egress, Namespaces, Endpoints [TOPIC LAB]

**Initialize:** From the kit root, `bash days/day18/setup.sh`. **Score:** `bash days/day18/verify.sh`.

**Workspace:** All Kubernetes resources go to namespace `cka-d18` unless the task explicitly says otherwise. Setup also creates namespace `cka-d18-frontend` (label `team=frontend`) with Pod `fe-client`. In `cka-d18` you have Deployments/Services `web` and `api`, plus Pods `client` (`role=client`) and `other-client`. Do the exercises in order.

## Exercise 18.1 — Default deny with DNS allowed (15 min)

**Your mission:** Create NetworkPolicy `default-deny` that denies **all ingress and egress** for every Pod in `cka-d18`. Then create `allow-dns` so every Pod may still send DNS queries (UDP and TCP 53) to the CoreDNS Pods in `kube-system`.

**Pass when:** `client` can no longer reach `web`, but name resolution still works.

**Check yourself:**

```bash
kubectl -n cka-d18 exec client -- nslookup web; kubectl -n cka-d18 exec client -- wget -T 3 -qO- web
```

## Exercise 18.2 — Egress and ingress for one flow (15 min)

**Your mission:** Allow exactly one flow: Pods `role=client` → Pods `app=api` on TCP/80. You need an egress rule on the client side (`client-egress`) **and** an ingress rule on the server side (`api-ingress`).

**Pass when:** `client` reaches `api`; `client` still cannot reach `web`; `other-client` cannot reach `api`.

**Check yourself:**

```bash
kubectl -n cka-d18 exec client -- wget -T 3 -qO- api
```

## Exercise 18.3 — Traffic from another namespace (12 min)

**Your mission:** Create NetworkPolicy `web-from-frontend` that lets Pods from any namespace labeled `team=frontend` reach `app=web` on TCP/80.

**Pass when:** `fe-client` in `cka-d18-frontend` reaches `web.cka-d18`; `client` in `cka-d18` still cannot.

**Check yourself:**

```bash
kubectl -n cka-d18-frontend exec fe-client -- wget -T 3 -qO- web.cka-d18
```

## Exercise 18.4 — ExternalName Service (8 min)

**Your mission:** Create Service `legacy-db` of type `ExternalName` that aliases `api.cka-d18.svc.cluster.local`.

**Pass when:** `legacy-db` resolves (as a CNAME) from `client`.

**Check yourself:**

```bash
kubectl -n cka-d18 exec client -- nslookup legacy-db
```

## Exercise 18.5 — Service without selector + manual EndpointSlice (15 min)

**Your mission:** Create Service `manual-svc` (port 80, **no selector**) and an EndpointSlice `manual-svc-1` that points it at the current IP of the `api` Pod on port 80.

**Pass when:** `manual-svc` has a ready endpoint and `client` gets an HTTP response through it.

**Check yourself:**

```bash
kubectl -n cka-d18 get endpointslice -l kubernetes.io/service-name=manual-svc
```

## End of day

Run:

```bash
bash days/day18/verify.sh
```

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 18.6 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab06-backend`, 2 nginx:1.27 replicas, and Service `lab06-backend` on port 80.
2. Create busybox Pods `lab06-trusted` and `lab06-outsider`. Label only the trusted one `access=lab06-approved`.
3. Create NetworkPolicy `lab06-backend-ingress` selecting only `app=lab06-backend`. Permit ingress TCP/80 from Pods with `access=lab06-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day18-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab06.txt
```

## Exercise 18.7 — Allow DNS and one application egress destination (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.

1. Create Deployments and port-80 Services `lab07-api` and `lab07-decoy`, one nginx replica each.
2. Create busybox Pod `lab07-client` labelled `role=lab07-restricted`.
3. Create egress-only NetworkPolicy `lab07-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app=lab07-api` Pods in this namespace.
4. Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.

**Pass when:** The selected client reaches the API through DNS while HTTP to the healthy decoy is denied. Save the final inspection report to `answers/day18-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab07.txt
```

## Exercise 18.8 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab08-web` and Service `lab08-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab08-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab08-client`, verify `http://lab08-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day18-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab08.txt
```

## Exercise 18.9 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab09-blue` and `lab09-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab09-blue-content` serves `release=blue`; `lab09-green-content` serves `release=green`.
3. Create Service `lab09-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab09-client`, retrieve the page through `lab09-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day18-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab09.txt
```

## Exercise 18.10 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab10-headless` with port 80, selecting `app=lab10-archive`.
2. Create StatefulSet `lab10-archive`, 2 nginx:1.27 replicas, serviceName `lab10-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab10-client`, request `lab10-archive-0.lab10-headless` and `lab10-archive-1.lab10-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day18-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab10.txt
```

## Exercise 18.11 — Release a configured application (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab11-settings` with `MODE=production` and `REGION=local`, and Secret `lab11-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab11-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab11-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day18-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab11.txt
```

## Exercise 18.12 — Separate startup, readiness and liveness (20 min)

**Workspace:** `cka-d18-workshop`. Use `kubectl -n cka-d18-workshop` for every namespaced operation in this exercise.

**Your mission:** A web service needs three independent health gates and predictable resource use.

1. Create Deployment `lab12-health`, 2 nginx:1.27 replicas.
2. Set startupProbe, readinessProbe and livenessProbe to HTTP `/` on port 80. Set startup failureThreshold 30 and periodSeconds 2.
3. Set CPU request 50m, memory request 32Mi, CPU limit 250m, memory limit 128Mi. Use a named container port `http` at 80.
4. Expose Service `lab12-health` using targetPort `http`; create client `lab12-client` and verify HTTP through the named-port Service.

**Pass when:** Both replicas are Ready, all three probes and resources are configured, and the named-port Service returns HTTP successfully. Save the final inspection report to `answers/day18-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d18-workshop get pods,deploy,svc,job,pvc
cat answers/day18-lab12.txt
```
