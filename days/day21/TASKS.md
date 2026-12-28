# Chapter 1 — Architecture, kubectl, YAML, Pods

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d21`.

## Exercise 21.1 — Run your first Pod (6 min)

**Your mission:** Create a Pod named `web` with image `nginx:1.27`, label `app=web` and container port `80`.

**Pass when:** Pod `web` is Ready with exactly that image, label and port.

**Check yourself:**

```bash
kubectl get pod web --show-labels
```
