# Chapter 3 — Cấu hình và thiết kế Pod

**Workspace:** All task artifacts go to `answers/`. All Kubernetes resources go to namespace `cka-d23` unless the task says otherwise.

## Exercise 23.1 — Configuration as environment variables (10 min)

**Your mission:** Create ConfigMap `app-config` with `MODE=production` and `REGION=eu`. Create Pod `config-env` (image `busybox:1.36`, command `sleep 3600`) that receives **all** keys of the ConfigMap as environment variables.

**Pass when:** inside `config-env`, `printenv MODE` prints `production`.

**Check yourself:**

```bash
kubectl exec config-env -- printenv MODE REGION
```

## Exercise 23.2 — Configuration as files (10 min)

**Your mission:** Create ConfigMap `web-page` with key `index.html` containing `hello from configmap`. Create Pod `page` (image `nginx:1.27`) that serves it from `/usr/share/nginx/html`.

**Pass when:** a request to nginx inside the Pod returns that text.

**Check yourself:**

```bash
kubectl exec page -- curl -s localhost
```

## Exercise 23.3 — Keep secrets in a Secret (10 min)

**Your mission:** Create Secret `db-cred` with `password=S3cr3t!`. Create Pod `db-client` (image `busybox:1.36`, command `sleep 3600`) with environment variable `DB_PASSWORD` taken from that key. Then decode the value of the Secret into `answers/23-03-password.txt`.

**Pass when:** the Pod sees the password and the file contains the decoded value.

**Check yourself:**

```bash
kubectl get secret db-cred -o yaml
cat answers/23-03-password.txt
```

## Exercise 23.4 — Only send traffic when ready (10 min)

**Your mission:** Deployment `shop-web` (nginx, 2 replicas) exists. Add a readiness probe: HTTP GET `/` on port 80, every 5 seconds.

**Pass when:** the probe is defined and both replicas are ready.

**Check yourself:**

```bash
kubectl describe deploy shop-web
```

## Exercise 23.5 — Restart what is stuck (10 min)

**Your mission:** Create Pod `selfheal` (image `busybox:1.36`) that runs `touch /tmp/healthy; sleep 3600`, with a liveness probe that runs `cat /tmp/healthy` every 5 seconds. Then delete `/tmp/healthy` inside the container and wait until it has been restarted.

**Pass when:** `selfheal` has the probe, has restarted at least once and is ready again.

**Check yourself:**

```bash
kubectl get pod selfheal
```

## Exercise 23.6 — Prepare with an init container (10 min)

**Your mission:** Create Pod `site` with an init container (`busybox:1.36`) that writes `built by init` into `index.html` on a shared `emptyDir`, and an `nginx:1.27` container that serves it.

**Pass when:** nginx returns `built by init`.

**Check yourself:**

```bash
kubectl exec site -c web -- curl -s localhost
```

## Exercise 23.7 — Ship logs with a sidecar (12 min)

**Your mission:** Create Pod `audit` with two containers sharing an `emptyDir`: `writer` (`busybox:1.36`) appends `audit-event` to `/var/log/app.log` every 2 seconds, and `shipper` (`busybox:1.36`) streams that file to its stdout.

**Pass when:** `kubectl logs audit -c shipper` shows `audit-event`.

**Check yourself:**

```bash
kubectl logs audit -c shipper --tail=3
```

## Exercise 23.8 — Run without root (10 min)

**Your mission:** Create Pod `locked` (image `busybox:1.36`, command `sleep 3600`) running as user `1000`, group `3000`, with a read-only root filesystem and no privilege escalation.

**Pass when:** `id -u` in the Pod prints `1000` and the root filesystem cannot be written.

**Check yourself:**

```bash
kubectl exec locked -- id
```

## Exercise 23.9 — Run a task to completion with a Job (10 min)

**Your mission:** Create Job `report` (image `busybox:1.36`) that prints `report-done`, runs **3** completions with at most **2** in parallel.

**Pass when:** the Job has 3 successful completions.

**Check yourself:**

```bash
kubectl get job report
kubectl logs job/report
```

## Exercise 23.10 — Schedule it with a CronJob (10 min)

**Your mission:** Create CronJob `cleanup` (image `busybox:1.36`, prints `cleaned`) that runs every day at 02:30. Then start one run right now as Job `cleanup-manual`.

**Pass when:** the schedule is correct and `cleanup-manual` completed.

**Check yourself:**

```bash
kubectl get cronjob,job
```

## Exercise 23.11 — Chapter challenge (20 min)

**Your mission:** In `cka-d23`: 1) ConfigMap `final-config` with `GREETING=xin-chao`. 2) Secret `final-secret` with `token=abc123`. 3) Pod `final-app` (`busybox:1.36`, `sleep 3600`) with env `GREETING` from the ConfigMap, the Secret mounted at `/etc/secret`, and running as user `1000`. 4) Job `final-job` (`busybox:1.36`) that prints `final-done` once.

**Pass when:** all four requirements hold at the same time.

