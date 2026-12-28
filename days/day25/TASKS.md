# Chapter 5 — Network: Service, DNS, Policy, Ingress

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d25` unless the task says otherwise.

## Exercise 25.1 — Give Pods one stable address (10 min)

**Your mission:** Deployment `web` is running. Create a ClusterIP Service `web-svc` on port 80 for it.

**Pass when:** a request from Pod `client` to `http://web-svc` returns the nginx page.

**Check yourself:**

```bash
kubectl get svc,endpointslices
kubectl exec client -- wget -qO- http://web-svc
```

## Exercise 25.2 — A Service with no endpoints (10 min)

**Your mission:** Service `orders` does not answer, although Deployment `orders` is healthy. Fix the Service.

**Pass when:** a request from `client` to `http://orders` works.

**Check yourself:**

```bash
kubectl get endpointslices -l kubernetes.io/service-name=orders
```

## Exercise 25.3 — The wrong target port (8 min)

**Your mission:** Service `billing` has endpoints but still does not answer. Fix it without changing port 80.

**Pass when:** a request from `client` to `http://billing` works.

**Check yourself:**

```bash
kubectl describe svc billing
```

## Exercise 25.4 — Names inside the cluster (10 min)

**Your mission:** From Pod `client`, resolve the full DNS name of Service `catalog` and save the output to `answers/25-04-dns.txt`.

**Pass when:** the file shows the fully qualified name of the Service.

**Check yourself:**

```bash
cat answers/25-04-dns.txt
```

## Exercise 25.5 — Open a port on every node (8 min)

**Your mission:** Expose Deployment `web` as a NodePort Service `web-np` on node port `30090`.

**Pass when:** the Service is a NodePort on 30090 and reaches the `web` Pods.

**Check yourself:**

```bash
kubectl get svc web-np
kubectl get nodes -o wide
```

## Exercise 25.6 — A real load balancer address (10 min)

**Your mission:** Expose Deployment `web` as a `LoadBalancer` Service named `web-lb` on port 80.

**Pass when:** the Service receives an external IP and answers on it.

**Check yourself:**

```bash
kubectl get svc web-lb
```

## Exercise 25.7 — Headless Services (10 min)

**Your mission:** Create a headless Service `web-headless` for Deployment `web`, then save the result of resolving it from `client` to `answers/25-07-headless.txt`.

**Pass when:** the Service has no cluster IP and the file lists the DNS answer.

**Check yourself:**

```bash
cat answers/25-07-headless.txt
```

## Exercise 25.8 — Deny all incoming traffic (12 min)

**Your mission:** Create a NetworkPolicy so that **no** Pod can connect to the Pods labelled `app=closed`.

**Pass when:** Pod `stranger` can no longer reach Service `closed`.

**Check yourself:**

```bash
kubectl exec stranger -- wget -T 3 -qO- http://closed
```

## Exercise 25.9 — Allow only the right client (12 min)

**Your mission:** Only Pods labelled `role=friend` may connect to the Pods labelled `app=vault`, on TCP port 80.

**Pass when:** `friend` reaches Service `vault` and `stranger` does not.

**Check yourself:**

```bash
kubectl exec friend -- wget -T 3 -qO- http://vault
kubectl exec stranger -- wget -T 3 -qO- http://vault
```

## Exercise 25.10 — Restrict outgoing traffic (12 min)

**Your mission:** Pods labelled `app=sender` may only make outgoing connections to DNS (UDP and TCP 53) and to Pods labelled `app=catalog` on port 80.

**Pass when:** `sender` still reaches `http://catalog` but no longer `http://other`.

**Check yourself:**

```bash
kubectl exec sender -- wget -T 3 -qO- http://catalog
kubectl exec sender -- wget -T 3 -qO- http://other
```

## Exercise 25.11 — Route HTTP with Ingress (12 min)

**Your mission:** Create Ingress `shop-ingress` with class `cka-traefik` that sends host `shop.local`, path `/`, to Service `catalog` port 80.

**Pass when:** a request with `Host: shop.local` to the controller returns the page.

**Check yourself:**

```bash
kubectl exec client -- wget -qO- --header="Host: shop.local" http://cka-traefik.cka-network-system.svc.cluster.local
```

## Exercise 25.12 — Route HTTP with Gateway API (15 min)

**Your mission:** Create Gateway `shop-gw` (class `cka-traefik`, HTTP listener named `http` on port `8000`, hostname `gw.local`) and HTTPRoute `shop-route` sending `gw.local` to Service `catalog` port 80.

**Pass when:** the route is accepted and a request with `Host: gw.local` returns the page.

**Check yourself:**

```bash
kubectl get gateway,httproute
kubectl exec client -- wget -qO- --header="Host: gw.local" http://cka-traefik.cka-network-system.svc.cluster.local
```

## Exercise 25.13 — Chapter challenge (20 min)

**Your mission:** In `cka-d25`: 1) expose Pod `final-api` as ClusterIP Service `final-svc`, port `8080` to container port 80. 2) Fix Service `final-db`. 3) Only Pods labelled `app=final-api` may connect to Pods labelled `app=final-db`.

**Pass when:** `client` reaches `final-svc:8080`, `final-api` reaches `final-db`, and `stranger` does not reach `final-db`.

