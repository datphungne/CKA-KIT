# Day 03 — Services, DNS & NetworkPolicies

**Initialize:** From the kit root, `bash days/day03/setup.sh`. **Score:** `bash days/day03/verify.sh`.

**Workspace:** All task artifacts go to `answers/` (already included). All Kubernetes resources go to namespace `cka-d03` unless the task explicitly says otherwise.

## Exercise 03.1 — ClusterIP (10 min)

**Your mission:** `api` Deployment (3 nginx replicas) exists. Create `api-svc` ClusterIP Service with port 8080 → targetPort 80 and selector `app=api`.

**Pass when:** Service has three ready endpoints; in-cluster curl returns HTTP 200.

**Check yourself:**

```bash
kubectl -n cka-d03 get endpointslice -l kubernetes.io/service-name=api-svc
```

## Exercise 03.2 — NodePort (10 min)

**Your mission:** Expose existing `frontend` Deployment with a `frontend-nodeport` Service on NodePort **30080**, service port 80 and target port 80. From host, test `curl http://127.0.0.1:30080` (requires kind worker port mapping).

**Pass when:** HTTP succeeds via mapped NodePort.

**Check yourself:**

```bash
kubectl -n cka-d03 get svc frontend-nodeport
```

## Exercise 03.3 — Cluster DNS (10 min)

**Your mission:** Create Service `database` targeting the seeded `database` Deployment, port 80. From `dns-client`, resolve `database.cka-d03.svc.cluster.local` and write output into `answers/day03-dns.txt`.

**Pass when:** FQDN resolves; file records the query result.

**Check yourself:**

```bash
kubectl -n cka-d03 exec dns-client -- nslookup database.cka-d03.svc.cluster.local
```

## Exercise 03.4 — Enforced network policy (20 min)

**Your mission:** Apply NetworkPolicy `database-ingress` selecting `app=database`. Allow TCP/80 ingress only from Pods labeled `role=frontend` in this namespace (`trusted` is allowed, `outsider` must be denied). Default deny applies to that selected backend.

**Pass when:** Curl from trusted succeeds; outsider fails/times out. Calico must be healthy.

**Check yourself:**

```bash
kubectl -n cka-d03 get networkpolicy database-ingress -o yaml
```

## Exercise 03.5 — Ingress and Gateway API (25 min)

**Your mission:** Setup installs Traefik with IngressClass and GatewayClass `cka-traefik`. Create Ingress `api-ingress` routing host `cka.local`, path `/` (Prefix), to `api-svc` port 8080. Create Gateway `api-gateway` with HTTP listener `http` on port 8000, hostname `gateway.cka.local`. Attach HTTPRoute `api-route` to that listener, routing host `gateway.cka.local` and path `/` to `api-svc` port 8080. Use the Service from exercise 03.1, or create it if needed.

**Pass when:** Gateway is Programmed, HTTPRoute is Accepted with ResolvedRefs at its current generation, and `dns-client` receives nginx HTTP responses for both Host headers through `http://cka-traefik.cka-network-system.svc.cluster.local`. This is required and auto-graded.

**Check yourself:**

```bash
kubectl -n cka-d03 get ingress,gateway,httproute
kubectl -n cka-d03 exec dns-client -- wget -qO- --header='Host: cka.local' http://cka-traefik.cka-network-system.svc.cluster.local
kubectl -n cka-d03 exec dns-client -- wget -qO- --header='Host: gateway.cka.local' http://cka-traefik.cka-network-system.svc.cluster.local
```

## End of day

Run:

```bash
bash days/day03/verify.sh
```

Write down any failed steps and repeat them from a clean `setup.sh`.

<!-- MULTI-STEP WORKSHOPS -->

## Exercise 03.6 — Repair a two-layer Service routing failure (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** A healthy-looking Service has no useful backend because both its selector and named target port are wrong.

1. Inspect seeded Deployment `lab06-web` and Service `lab06-web`. Keep the Deployment name, image nginx:1.27 and its 2 replicas.
2. Label template Pods `app=lab06-web`. Give the web container a named port `http` on 80.
3. Repair the Service selector and use targetPort `http` with Service port 8080 named `http`.
4. Create busybox Pod `lab06-client`, verify `http://lab06-web:8080`, then report the Service and ready EndpointSlices.

**Pass when:** The named-port Service selects the correct Ready replicas and returns HTTP successfully on port 8080. Save the final inspection report to `answers/day03-lab06.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab06.txt
```

## Exercise 03.7 — Cut traffic over to a green release (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** Run blue and green versions together, validate green, then direct production traffic only to green.

1. Create Deployments `lab07-blue` and `lab07-green`, 1 nginx:1.27 replica each, labelled by their app names.
2. Give each a ConfigMap-backed index.html: `lab07-blue-content` serves `release=blue`; `lab07-green-content` serves `release=green`.
3. Create Service `lab07-live` on port 80, targeting only the green Deployment. Keep the blue Deployment healthy for rollback.
4. Create busybox client `lab07-client`, retrieve the page through `lab07-live`, and record its `release=green` response.

**Pass when:** Both releases remain Ready, the live selector points to green, and its HTTP response is `release=green`. Save the final inspection report to `answers/day03-lab07.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab07.txt
```

## Exercise 03.8 — Restrict backend traffic to approved clients (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** An internal backend must answer approved clients while rejecting unrelated Pods.

1. Create Deployment `lab08-backend`, 2 nginx:1.27 replicas, and Service `lab08-backend` on port 80.
2. Create busybox Pods `lab08-trusted` and `lab08-outsider`. Label only the trusted one `access=lab08-approved`.
3. Create NetworkPolicy `lab08-backend-ingress` selecting only `app=lab08-backend`. Permit ingress TCP/80 from Pods with `access=lab08-approved` in this namespace.
4. Verify that trusted HTTP succeeds and outsider HTTP times out; save both outcomes. Leave other exercises unaffected.

**Pass when:** Both backend replicas are Ready, trusted HTTP works, and the healthy outsider cannot reach the existing Service. Save the final inspection report to `answers/day03-lab08.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab08.txt
```

## Exercise 03.9 — Allow DNS and one application egress destination (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** An application client may resolve cluster names and contact its API, but must not contact an unrelated web service.

1. Create Deployments and port-80 Services `lab09-api` and `lab09-decoy`, one nginx replica each.
2. Create busybox Pod `lab09-client` labelled `role=lab09-restricted`.
3. Create egress-only NetworkPolicy `lab09-egress` selecting that client. Permit UDP/TCP 53 to Pods labelled `k8s-app=kube-dns` in namespace `kube-system`, plus TCP/80 to `app=lab09-api` Pods in this namespace.
4. Prove the client resolves the API, can fetch its page, and cannot fetch the decoy. Save allowed/blocked outcomes.

**Pass when:** The selected client reaches the API through DNS while HTTP to the healthy decoy is denied. Save the final inspection report to `answers/day03-lab09.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab09.txt
```

## Exercise 03.10 — Give a stateful workload stable identity (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** Build a two-member web archive with one persistent claim per ordinal.

1. Create headless Service `lab10-headless` with port 80, selecting `app=lab10-archive`.
2. Create StatefulSet `lab10-archive`, 2 nginx:1.27 replicas, serviceName `lab10-headless`.
3. Use volumeClaimTemplate `data`, ReadWriteOnce, 100Mi; mount it at `/usr/share/nginx/html`. In an init container named `seed`, write the Pod hostname into index.html.
4. Create busybox client `lab10-client`, request `lab10-archive-0.lab10-headless` and `lab10-archive-1.lab10-headless`, and save both responses to prove stable per-Pod routing.

**Pass when:** Both members are Ready with their own claims and each ordinal DNS endpoint returns its own identity. Save the final inspection report to `answers/day03-lab10.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab10.txt
```

## Exercise 03.11 — Build content before serving traffic (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** The web container must start only after its content has been assembled.

1. Create ConfigMap `lab11-source` with key `index.html` containing `workshop-ready`.
2. Create Pod `lab11-site` with an init container `prepare` (busybox:1.36) that copies the source into a shared emptyDir named `content`.
3. Run container `web` (nginx:1.27), mounting the shared directory at `/usr/share/nginx/html`. Mount the ConfigMap into the init container at `/source`.
4. Label the Pod `app=lab11-site`, expose it through Service `lab11-site`, and use client Pod `lab11-client` to fetch the prepared page.

**Pass when:** The init container succeeds, nginx is Ready, and the client receives exactly `workshop-ready`. Save the final inspection report to `answers/day03-lab11.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab11.txt
```

## Exercise 03.12 — Release a configured application (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** A small API needs its runtime settings and credentials supplied independently of its image.

1. Create ConfigMap `lab12-settings` with `MODE=production` and `REGION=local`, and Secret `lab12-credentials` with `TOKEN=practice-token`.
2. Create Deployment `lab12-api` with 2 replicas of `nginx:1.27`. Inject `MODE` and `REGION` from the ConfigMap and `TOKEN` from the Secret using key references.
3. Set HTTP readiness on `/` port 80. Expose the Deployment with a ClusterIP Service of the same name, port 80 to 80.
4. Create busybox Pod `lab12-client`, prove the Service answers HTTP, and inspect the injected variables in an API Pod.

**Pass when:** Both API replicas are Ready, their configuration uses the required references, and the Service is reachable from the client. Save the final inspection report to `answers/day03-lab12.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab12.txt
```

## Exercise 03.13 — Serve traffic through a real LoadBalancer (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** MetalLB is installed by setup. Expose an application through an assigned external address, then test that address from a Pod.

1. Create Deployment `lb-web` (2 nginx:1.27 replicas) and Service `lb-web`, type LoadBalancer, port 80 to 80.
2. Create busybox Pod `lb-client`. Wait for status.loadBalancer.ingress to contain an IP.
3. Use that assigned IP, rather than clusterIP or port-forward, to fetch HTTP. Inspect the ready EndpointSlices.
4. Save the Service status and the successful HTTP response in the inspection report.

**Pass when:** The LoadBalancer has an assigned IP and HTTP through that IP succeeds. Save the final inspection report to `answers/day03-lab13.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab13.txt
```

## Exercise 03.14 — Repair a rejected Gateway HTTPRoute (20 min)

**Workspace:** `cka-d03-workshop`. Use `kubectl -n cka-d03-workshop` for every namespaced operation in this exercise.

**Your mission:** A seeded HTTPRoute refers to a nonexistent backend port. Diagnose status.parents conditions before repairing it.

1. Inspect `route-gateway` and HTTPRoute `broken-route`, including Accepted and ResolvedRefs.
2. Keep hostname `repair.cka.local`, Gateway listener port 8000, and prefix `/`. Correct the backend to Service `route-web` port 80.
3. Create client `route-client`. Verify HTTP with Host repair.cka.local through cka-traefik.cka-network-system.svc.cluster.local port 80.
4. Wait for the Gateway to be Programmed and the route Accepted with ResolvedRefs, then save the route status.

**Pass when:** The Gateway and route report current successful conditions, and host-based traffic reaches nginx. Save the final inspection report to `answers/day03-lab14.txt`.

**Check yourself:**

```bash
kubectl -n cka-d03-workshop get pods,deploy,svc,job,pvc
cat answers/day03-lab14.txt
```
