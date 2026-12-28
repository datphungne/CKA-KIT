"""Chapter 3: configuration and pod design."""
from builder import DOCS as K, Chapter, execs, field, has, logs, ready, resource

ch = Chapter(3, 'Cấu hình và thiết kế Pod')
CM = K + 'tasks/configure-pod-container/configure-pod-configmap/'
PROBES = K + 'tasks/configure-pod-container/configure-liveness-readiness-startup-probes/'


def yaml_solution(manifest, *after):
    return "cat > /tmp/answer.yaml <<'EOF'\n" + manifest.strip() + '\nEOF\nkubectl apply -f /tmp/answer.yaml\n' + '\n'.join(after)


def wait(name):
    return f'kubectl wait --for=condition=Ready pod/{name} --timeout=180s'


def container(pod, expected):
    return resource('Pod', pod, {'spec': {'containers': [expected]}})


ch.lesson('Configuration as environment variables', 10,
    'Create ConfigMap `app-config` with `MODE=production` and `REGION=eu`. Create Pod `config-env` (image `busybox:1.36`, command `sleep 3600`) that receives **all** keys of the ConfigMap as environment variables.',
    'inside `config-env`, `printenv MODE` prints `production`.',
    'kubectl exec config-env -- printenv MODE REGION',
    'Use `envFrom` with `configMapRef`.',
    [('Configure a Pod to use a ConfigMap', CM)],
    'kubectl create configmap app-config --from-literal=MODE=production --from-literal=REGION=eu\n' + yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: config-env
spec:
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep", "3600"]
    envFrom:
    - configMapRef:
        name: app-config''', wait('config-env')),
    [field('ConfigMap', 'app-config', ['data', 'MODE'], 'production'), field('ConfigMap', 'app-config', ['data', 'REGION'], 'eu'),
     container('config-env', {'envFrom': [{'configMapRef': {'name': 'app-config'}}]}), ready('Pod', 'config-env'),
     execs('config-env', ['printenv', 'MODE'], equals='production')],
    f'''
## Là gì

Đừng nhét cấu hình vào image. **ConfigMap** giữ cấu hình dạng `key: value` trong cluster, Pod đọc nó lúc chạy. Cùng một image, đổi ConfigMap là đổi môi trường (dev, prod). Giống `docker run -e` / `--env-file`, nhưng là một object riêng.

## Lệnh và YAML mẫu

```bash
kubectl create configmap app-config --from-literal=MODE=production --from-literal=REGION=eu
kubectl create configmap web-config --from-file=app.properties
kubectl create configmap web-config --from-env-file=app.env
kubectl get configmap app-config -o yaml
```

Lấy tất cả key làm biến môi trường:

```yaml
    envFrom:
    - configMapRef:
        name: app-config
```

Lấy một key, đặt tên khác:

```yaml
    env:
    - name: APP_MODE
      valueFrom:
        configMapKeyRef:
          name: app-config
          key: MODE
```

## Lỗi hay gặp

- ConfigMap chưa tồn tại: Pod đứng ở `CreateContainerConfigError`.
- Sửa ConfigMap rồi chờ biến môi trường đổi: **không** đổi, phải tạo lại Pod (`rollout restart` với Deployment).

## Mẹo thi

`kubectl explain pod.spec.containers.envFrom` khi quên field. Xem [Configure a Pod to Use a ConfigMap]({CM}).
''')

ch.lesson('Configuration as files', 10,
    'Create ConfigMap `web-page` with key `index.html` containing `hello from configmap`. Create Pod `page` (image `nginx:1.27`) that serves it from `/usr/share/nginx/html`.',
    'a request to nginx inside the Pod returns that text.',
    'kubectl exec page -- curl -s localhost',
    'Mount the ConfigMap as a volume.',
    [('Add ConfigMap data to a volume', CM + '#add-configmap-data-to-a-volume')],
    'kubectl create configmap web-page --from-literal=index.html="hello from configmap"\n' + yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: page
spec:
  containers:
  - name: nginx
    image: nginx:1.27
    volumeMounts:
    - name: content
      mountPath: /usr/share/nginx/html
  volumes:
  - name: content
    configMap:
      name: web-page''', wait('page'), 'sleep 2'),
    [resource('Pod', 'page', {'spec': {'volumes': [{'configMap': {'name': 'web-page'}}]}}), ready('Pod', 'page'),
     execs('page', ['curl', '-s', 'localhost'], contains=['hello from configmap'])],
    f'''
## Là gì

Ứng dụng đọc file cấu hình thì mount ConfigMap thành **volume**: mỗi key là một file, value là nội dung.

Ví dụ: key `index.html` của ConfigMap `web-page` hiện ra trong Pod thành file `/usr/share/nginx/html/index.html`.

## Lệnh và YAML mẫu

```yaml
spec:
  containers:
  - name: nginx
    image: nginx:1.27
    volumeMounts:
    - name: content                      # trùng tên volume bên dưới
      mountPath: /usr/share/nginx/html
  volumes:
  - name: content
    configMap:
      name: web-page
```

- `volumes` khai báo ở cấp Pod; `volumeMounts` khai báo từng container dùng nó ở đâu.
- Khác biến môi trường: file được cập nhật sau khi sửa ConfigMap (chậm khoảng một phút).

## Lỗi hay gặp

- Mount đè lên thư mục có sẵn file: nội dung cũ bị che mất. Cần giữ thì dùng `subPath`.
- `name` ở `volumeMounts` không khớp `volumes`: API từ chối.

## Mẹo thi

Copy khung YAML từ [docs]({CM}#add-configmap-data-to-a-volume) rồi sửa, nhanh và không sai thụt lề.
''')

ch.lesson('Keep secrets in a Secret', 10,
    'Create Secret `db-cred` with `password=S3cr3t!`. Create Pod `db-client` (image `busybox:1.36`, command `sleep 3600`) with environment variable `DB_PASSWORD` taken from that key. Then decode the value of the Secret into `answers/23-03-password.txt`.',
    'the Pod sees the password and the file contains the decoded value.',
    'kubectl get secret db-cred -o yaml\ncat answers/23-03-password.txt',
    '`kubectl create secret generic`; `secretKeyRef`; values in YAML are base64.',
    [('Secrets', K + 'concepts/configuration/secret/')],
    "kubectl create secret generic db-cred --from-literal=password='S3cr3t!'\n" + yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: db-client
spec:
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep", "3600"]
    env:
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db-cred
          key: password''', wait('db-client'), "kubectl get secret db-cred -o jsonpath='{.data.password}' | base64 -d > answers/23-03-password.txt"),
    [field('Secret', 'db-cred', ['data', 'password'], 'UzNjcjN0IQ=='),
     container('db-client', {'env': [{'name': 'DB_PASSWORD', 'valueFrom': {'secretKeyRef': {'name': 'db-cred', 'key': 'password'}}}]}),
     ready('Pod', 'db-client'), execs('db-client', ['printenv', 'DB_PASSWORD'], equals='S3cr3t!'),
     has('23-03-password.txt', 'S3cr3t!')],
    f'''
## Là gì

**Secret** giống ConfigMap nhưng dành cho dữ liệu nhạy cảm. Cần nhớ: giá trị chỉ được **mã hóa base64**, không phải encrypt. Ai đọc được Secret là đọc được mật khẩu; bảo vệ bằng RBAC (Chương 7).

## Lệnh và YAML mẫu

```bash
kubectl create secret generic db-cred --from-literal=password='S3cr3t!'
kubectl create secret tls web-tls --cert=tls.crt --key=tls.key
kubectl create secret docker-registry regcred --docker-server=... --docker-username=... --docker-password=...
kubectl get secret db-cred -o jsonpath='{{.data.password}}' | base64 -d
```

```yaml
    env:
    - name: DB_PASSWORD
      valueFrom:
        secretKeyRef:
          name: db-cred
          key: password
```

- `generic` / `tls` / `docker-registry`: ba loại hay dùng.
- Mount thành volume cũng được: `volumes: - name: c  secret: {{secretName: db-cred}}`.

## Lỗi hay gặp

- `!` và `$` trong mật khẩu: bọc **nháy đơn** để shell không diễn giải.
- `echo pw | base64` thêm ký tự xuống dòng: dùng `echo -n`.

## Mẹo thi

Cho `kubectl create secret` tự base64, đừng làm tay. Xem [Secrets]({K}concepts/configuration/secret/).
''')

ch.lesson('Only send traffic when ready', 10,
    'Deployment `shop-web` (nginx, 2 replicas) exists. Add a readiness probe: HTTP GET `/` on port 80, every 5 seconds.',
    'the probe is defined and both replicas are ready.',
    'kubectl describe deploy shop-web',
    '`readinessProbe.httpGet` with `path` and `port`, plus `periodSeconds`.',
    [('Probes', PROBES)],
    'kubectl patch deployment shop-web --type=json -p \'[{"op":"add","path":"/spec/template/spec/containers/0/readinessProbe","value":{"httpGet":{"path":"/","port":80},"periodSeconds":5}}]\'\nkubectl rollout status deployment/shop-web --timeout=180s',
    [resource('Deployment', 'shop-web', {'spec': {'template': {'spec': {'containers': [{'readinessProbe': {'httpGet': {'path': '/', 'port': 80}, 'periodSeconds': 5}}]}}}}),
     ready('Deployment', 'shop-web')],
    f'''
## Là gì

`Running` chỉ nghĩa là tiến trình đã chạy, chưa chắc ứng dụng phục vụ được. **Readiness probe** hỏi "nhận request được chưa?". Chưa được thì Pod bị rút khỏi Service và rolling update chờ, nhưng container **không** bị khởi động lại.

## Lệnh và YAML mẫu

```yaml
    readinessProbe:
      httpGet:
        path: /
        port: 80
      initialDelaySeconds: 2
      periodSeconds: 5
      failureThreshold: 3
```

Ba kiểu kiểm tra:

| Kiểu | Đạt khi |
|---|---|
| `httpGet` | mã trả về 200–399 |
| `tcpSocket` | mở được cổng |
| `exec` | lệnh trả exit code 0 |

## Lỗi hay gặp

- Sai `port` hoặc `path`: Pod `Running` nhưng `0/1` mãi. `describe pod` hiện `Readiness probe failed`.

## Mẹo thi

Probe nằm trong **container**, không phải trong `spec` của Pod. Xem [Configure Probes]({PROBES}).
''')

ch.lesson('Restart what is stuck', 10,
    'Create Pod `selfheal` (image `busybox:1.36`) that runs `touch /tmp/healthy; sleep 3600`, with a liveness probe that runs `cat /tmp/healthy` every 5 seconds. Then delete `/tmp/healthy` inside the container and wait until it has been restarted.',
    '`selfheal` has the probe, has restarted at least once and is ready again.',
    'kubectl get pod selfheal',
    'An `exec` liveness probe fails once the file is gone.',
    [('Probes', PROBES)],
    yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: selfheal
spec:
  terminationGracePeriodSeconds: 1
  containers:
  - name: main
    image: busybox:1.36
    command: ["sh", "-c", "touch /tmp/healthy; sleep 3600"]
    livenessProbe:
      exec:
        command: ["cat", "/tmp/healthy"]
      periodSeconds: 5''', wait('selfheal'), 'kubectl exec selfheal -- rm /tmp/healthy',
        "for i in $(seq 1 40); do n=$(kubectl get pod selfheal -o jsonpath='{.status.containerStatuses[0].restartCount}'); [ \"$n\" -ge 1 ] && break; sleep 3; done",
        wait('selfheal')),
    [container('selfheal', {'livenessProbe': {'exec': {'command': ['cat', '/tmp/healthy']}}}),
     ready('Pod', 'selfheal'), {'type': 'exec', 'pod': 'selfheal', 'args': ['ls', '/tmp/healthy'], 'equals': '/tmp/healthy'},
     {'type': 'min', 'kind': 'Pod', 'name': 'selfheal', 'path': ['status', 'containerStatuses', 0, 'restartCount'], 'value': 1}],
    f'''
## Là gì

| Probe | Câu hỏi | Khi thất bại |
|---|---|---|
| readiness | nhận request được chưa? | rút khỏi Service |
| **liveness** | còn sống không? | **khởi động lại container** |
| startup | khởi động xong chưa? | khởi động lại; trong lúc đó tạm tắt hai probe kia |

Liveness dành cho ứng dụng treo mà tiến trình không thoát. **Startup** dành cho ứng dụng khởi động chậm, để liveness không giết nó quá sớm.

## Lệnh và YAML mẫu

```yaml
    startupProbe:
      httpGet: {{path: /, port: 80}}
      failureThreshold: 30       # cho phép tối đa 30 x 10s
      periodSeconds: 10
    livenessProbe:
      exec:
        command: ["cat", "/tmp/healthy"]
      periodSeconds: 5
```

```bash
kubectl get pod selfheal                  # cột RESTARTS
kubectl describe pod selfheal             # "Liveness probe failed"
```

## Lỗi hay gặp

- Liveness quá gắt (delay ngắn, app chậm): Pod khởi động lại vô tận.

## Mẹo thi

Khởi động lại container giữ nguyên Pod và IP; file trong filesystem của container thì mất. Xem [Probes]({PROBES}).
''')

ch.lesson('Prepare with an init container', 10,
    'Create Pod `site` with an init container (`busybox:1.36`) that writes `built by init` into `index.html` on a shared `emptyDir`, and an `nginx:1.27` container that serves it.',
    'nginx returns `built by init`.',
    'kubectl exec site -c web -- curl -s localhost',
    '`initContainers` share volumes with the main containers. Name the nginx container `web`.',
    [('Init containers', K + 'concepts/workloads/pods/init-containers/')],
    yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: site
spec:
  initContainers:
  - name: build
    image: busybox:1.36
    command: ["sh", "-c", "echo built by init > /work/index.html"]
    volumeMounts:
    - {name: content, mountPath: /work}
  containers:
  - name: web
    image: nginx:1.27
    volumeMounts:
    - {name: content, mountPath: /usr/share/nginx/html}
  volumes:
  - name: content
    emptyDir: {}''', wait('site'), 'sleep 2'),
    [resource('Pod', 'site', {'spec': {'initContainers': [{'image': 'busybox:1.36'}], 'volumes': [{'emptyDir': {}}]}}), ready('Pod', 'site'),
     execs('site', ['curl', '-s', 'localhost'], contains=['built by init'])],
    f'''
## Là gì

**Init container** chạy **trước** container chính, lần lượt từng cái, và phải thoát thành công. Dùng để chuẩn bị dữ liệu, chờ dịch vụ khác, sửa quyền file.

Thứ tự: init container thứ nhất chạy xong, rồi tới thứ hai, sau đó các container chính mới chạy song song.

**emptyDir** là thư mục trống sống cùng Pod, dùng để các container trao file cho nhau.

## Lệnh và YAML mẫu

```yaml
spec:
  initContainers:
  - name: build
    image: busybox:1.36
    command: ["sh", "-c", "echo hi > /work/index.html"]
    volumeMounts:
    - {{name: content, mountPath: /work}}
  containers:
  - name: web
    image: nginx:1.27
    volumeMounts:
    - {{name: content, mountPath: /usr/share/nginx/html}}
  volumes:
  - name: content
    emptyDir: {{}}
```

## Lỗi hay gặp

- Pod đứng ở `Init:0/1` hoặc `Init:CrashLoopBackOff`: xem `kubectl logs site -c build`.
- Lệnh init chạy mãi (server): container chính không bao giờ khởi động.

## Mẹo thi

Nhiều container thì luôn nhớ `-c <tên>`. Xem [Init Containers]({K}concepts/workloads/pods/init-containers/).
''')

ch.lesson('Ship logs with a sidecar', 12,
    'Create Pod `audit` with two containers sharing an `emptyDir`: `writer` (`busybox:1.36`) appends `audit-event` to `/var/log/app.log` every 2 seconds, and `shipper` (`busybox:1.36`) streams that file to its stdout.',
    '`kubectl logs audit -c shipper` shows `audit-event`.',
    'kubectl logs audit -c shipper --tail=3',
    '`shipper` runs `tail -F` on the shared file.',
    [('Sidecar containers', K + 'concepts/workloads/pods/sidecar-containers/'), ('Logging architecture', K + 'concepts/cluster-administration/logging/')],
    yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: audit
spec:
  containers:
  - name: writer
    image: busybox:1.36
    command: ["sh", "-c", "while true; do echo audit-event >> /var/log/app.log; sleep 2; done"]
    volumeMounts:
    - {name: logs, mountPath: /var/log}
  - name: shipper
    image: busybox:1.36
    command: ["sh", "-c", "tail -F /var/log/app.log"]
    volumeMounts:
    - {name: logs, mountPath: /var/log}
  volumes:
  - name: logs
    emptyDir: {}''', wait('audit'), 'sleep 5'),
    [ready('Pod', 'audit'), {'type': 'logs', 'kind': 'pod', 'name': 'audit', 'container': 'shipper', 'contains': ['audit-event']},
     resource('Pod', 'audit', {'spec': {'containers': [{'name': 'writer'}, {'name': 'shipper'}], 'volumes': [{'emptyDir': {}}]}})],
    f'''
## Là gì

**Sidecar** là container phụ chạy **cùng lúc** với ứng dụng trong một Pod: thu log, proxy, đồng bộ file. Chúng chung network (gọi nhau qua `localhost`) và có thể chung volume.

Trong bài: `writer` ghi vào volume `emptyDir`, `shipper` đọc từ đó và in ra stdout để `kubectl logs` thấy được.

## Lệnh và YAML mẫu

Cách cổ điển: thêm một phần tử vào `containers`. Cách mới ("native sidecar"): init container có `restartPolicy: Always`, nó khởi động trước app và chạy suốt đời Pod:

```yaml
spec:
  initContainers:
  - name: shipper
    image: busybox:1.36
    restartPolicy: Always
    command: ["sh", "-c", "tail -F /var/log/app.log"]
    volumeMounts:
    - {{name: logs, mountPath: /var/log}}
```

```bash
kubectl logs audit -c shipper
kubectl logs audit --all-containers
```

## Lỗi hay gặp

- Chỉ mount volume ở một container: bên kia không thấy file.
- `tail -f` khi file chưa có thì thoát: dùng `tail -F`.

## Mẹo thi

Không sửa được Pod để thêm container; xuất YAML, thêm, rồi `replace --force`. Xem [Sidecar Containers]({K}concepts/workloads/pods/sidecar-containers/).
''')

ch.lesson('Run without root', 10,
    'Create Pod `locked` (image `busybox:1.36`, command `sleep 3600`) running as user `1000`, group `3000`, with a read-only root filesystem and no privilege escalation.',
    '`id -u` in the Pod prints `1000` and the root filesystem cannot be written.',
    'kubectl exec locked -- id',
    'Set `securityContext` on the Pod and on the container.',
    [('Security context', K + 'tasks/configure-pod-container/security-context/')],
    yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: locked
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 3000
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep", "3600"]
    securityContext:
      readOnlyRootFilesystem: true
      allowPrivilegeEscalation: false''', wait('locked')),
    [ready('Pod', 'locked'), container('locked', {'securityContext': {'readOnlyRootFilesystem': True, 'allowPrivilegeEscalation': False}}),
     execs('locked', ['id', '-u'], equals='1000'), execs('locked', ['id', '-g'], equals='3000')],
    f'''
## Là gì

Mặc định nhiều container chạy bằng **root**. `securityContext` giới hạn điều đó.

| Field | Cấp | Ý nghĩa |
|---|---|---|
| `runAsUser`, `runAsGroup` | Pod hoặc container | UID/GID của tiến trình |
| `runAsNonRoot` | Pod hoặc container | từ chối chạy nếu là root |
| `fsGroup` | Pod | group sở hữu volume |
| `readOnlyRootFilesystem` | container | không ghi được vào image |
| `allowPrivilegeEscalation` | container | chặn `setuid`, `sudo` |
| `capabilities.add/drop` | container | quyền Linux chi tiết |

Cấp container ghi đè cấp Pod.

## Lệnh và YAML mẫu

```yaml
spec:
  securityContext:
    runAsUser: 1000
    runAsGroup: 3000
  containers:
  - name: main
    securityContext:
      readOnlyRootFilesystem: true
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
        add: ["NET_BIND_SERVICE"]
```

```bash
kubectl exec locked -- id
```

## Lỗi hay gặp

- Đặt `capabilities` ở cấp Pod: không có field đó, API từ chối.
- Root filesystem chỉ đọc mà app cần ghi: mount thêm `emptyDir` vào đúng thư mục.

## Mẹo thi

Đọc kỹ đề yêu cầu cấp Pod hay cấp container. Xem [Security Context]({K}tasks/configure-pod-container/security-context/).
''')

ch.lesson('Run a task to completion with a Job', 10,
    'Create Job `report` (image `busybox:1.36`) that prints `report-done`, runs **3** completions with at most **2** in parallel.',
    'the Job has 3 successful completions.',
    'kubectl get job report\nkubectl logs job/report',
    'Generate with `kubectl create job`, then add `completions` and `parallelism`.',
    [('Jobs', K + 'concepts/workloads/controllers/job/')],
    yaml_solution('''
apiVersion: batch/v1
kind: Job
metadata:
  name: report
spec:
  completions: 3
  parallelism: 2
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "-c", "echo report-done"]''', 'kubectl wait --for=condition=Complete job/report --timeout=180s'),
    [field('Job', 'report', ['spec', 'completions'], 3), field('Job', 'report', ['spec', 'parallelism'], 2),
     field('Job', 'report', ['status', 'succeeded'], 3), logs('job', 'report', 'report-done')],
    f'''
## Là gì

Deployment giữ ứng dụng chạy mãi. **Job** chạy một việc **đến khi xong**: migrate database, xuất báo cáo, backup.

## Lệnh và YAML mẫu

```bash
kubectl create job report --image=busybox:1.36 $do -- echo report-done > job.yaml
```

```yaml
spec:
  completions: 3          # cần bao nhiêu lần thành công
  parallelism: 2          # chạy đồng thời tối đa
  backoffLimit: 4         # thử lại tối đa trước khi bỏ
  activeDeadlineSeconds: 100
  template:
    spec:
      restartPolicy: Never   # hoặc OnFailure, không được Always
```

```bash
kubectl get job,pods
kubectl logs job/report
kubectl wait --for=condition=Complete job/report
```

## Lỗi hay gặp

- Để `restartPolicy` mặc định `Always`: API từ chối.
- Sửa Job đã tạo: `template` bất biến, phải xóa rồi tạo lại.

## Mẹo thi

`completions`, `parallelism` nằm ở `spec` của Job, không nằm trong `template`. Xem [Jobs]({K}concepts/workloads/controllers/job/).
''')

ch.lesson('Schedule it with a CronJob', 10,
    'Create CronJob `cleanup` (image `busybox:1.36`, prints `cleaned`) that runs every day at 02:30. Then start one run right now as Job `cleanup-manual`.',
    'the schedule is correct and `cleanup-manual` completed.',
    'kubectl get cronjob,job',
    '`kubectl create cronjob`, then `kubectl create job --from=cronjob/...`.',
    [('CronJob', K + 'concepts/workloads/controllers/cron-jobs/')],
    'kubectl create cronjob cleanup --image=busybox:1.36 --schedule="30 2 * * *" -- echo cleaned\nkubectl create job cleanup-manual --from=cronjob/cleanup\nkubectl wait --for=condition=Complete job/cleanup-manual --timeout=180s',
    [field('CronJob', 'cleanup', ['spec', 'schedule'], '30 2 * * *'), ready('Job', 'cleanup-manual'), logs('job', 'cleanup-manual', 'cleaned')],
    f'''
## Là gì

**CronJob** tạo Job theo lịch, cú pháp giống `crontab` của Linux.

```text
30   2    *      *      *
phút giờ  ngày   tháng  thứ
```

## Lệnh và YAML mẫu

```bash
kubectl create cronjob cleanup --image=busybox:1.36 --schedule="30 2 * * *" -- echo cleaned
kubectl create job cleanup-manual --from=cronjob/cleanup
kubectl get cronjob
```

```yaml
spec:
  schedule: "30 2 * * *"
  concurrencyPolicy: Forbid        # Allow (mặc định) / Forbid / Replace
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  suspend: false
  jobTemplate: {{}}                  # giống spec của Job
```

- `*/5 * * * *` = 5 phút một lần; `0 * * * *` = đầu mỗi giờ.
- `--from=cronjob/...`: chạy thử ngay, không chờ lịch.

## Lỗi hay gặp

- Quên nháy quanh lịch: shell hiểu `*` là tên file.

## Mẹo thi

Kiểm tra cột `SCHEDULE` sau khi tạo. Xem [CronJob]({K}concepts/workloads/controllers/cron-jobs/).
''')

ch.lesson('Chapter challenge', 20,
    'In `cka-d23`: 1) ConfigMap `final-config` with `GREETING=xin-chao`. 2) Secret `final-secret` with `token=abc123`. 3) Pod `final-app` (`busybox:1.36`, `sleep 3600`) with env `GREETING` from the ConfigMap, the Secret mounted at `/etc/secret`, and running as user `1000`. 4) Job `final-job` (`busybox:1.36`) that prints `final-done` once.',
    'all four requirements hold at the same time.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Secrets as files', K + 'concepts/configuration/secret/')],
    'kubectl create configmap final-config --from-literal=GREETING=xin-chao\nkubectl create secret generic final-secret --from-literal=token=abc123\n' + yaml_solution('''
apiVersion: v1
kind: Pod
metadata:
  name: final-app
spec:
  securityContext:
    runAsUser: 1000
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep", "3600"]
    env:
    - name: GREETING
      valueFrom:
        configMapKeyRef: {name: final-config, key: GREETING}
    volumeMounts:
    - {name: secret, mountPath: /etc/secret}
  volumes:
  - name: secret
    secret:
      secretName: final-secret''', 'kubectl create job final-job --image=busybox:1.36 -- echo final-done',
        wait('final-app'), 'kubectl wait --for=condition=Complete job/final-job --timeout=180s'),
    [field('ConfigMap', 'final-config', ['data', 'GREETING'], 'xin-chao'), ready('Pod', 'final-app'),
     resource('Pod', 'final-app', {'spec': {'volumes': [{'secret': {'secretName': 'final-secret'}}]}}),
     container('final-app', {'env': [{'name': 'GREETING', 'valueFrom': {'configMapKeyRef': {'name': 'final-config', 'key': 'GREETING'}}}]}),
     execs('final-app', ['cat', '/etc/secret/token'], equals='abc123'), execs('final-app', ['id', '-u'], equals='1000'),
     ready('Job', 'final-job'), logs('job', 'final-job', 'final-done')],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Cần làm | Từ khóa |
|---|---|
| Cấu hình | `create configmap`, `envFrom`, `configMapKeyRef`, volume `configMap` |
| Bí mật | `create secret generic`, `secretKeyRef`, volume `secret.secretName` |
| Sức khỏe | `readinessProbe`, `livenessProbe`, `startupProbe` |
| Nhiều container | `initContainers`, sidecar, `emptyDir` |
| Quyền | `securityContext` |
| Việc một lần / định kỳ | Job, CronJob |

## Lỗi hay gặp

- Tạo Pod trước ConfigMap/Secret rồi thấy lỗi cấu hình.

## Mẹo thi

Tạo object cấu hình trước, Pod sau. Xem [Secrets]({K}concepts/configuration/secret/).
''')

ch.seed({'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': 'shop-web'},
         'spec': {'replicas': 2, 'selector': {'matchLabels': {'app': 'shop-web'}},
                  'template': {'metadata': {'labels': {'app': 'shop-web'}},
                               'spec': {'containers': [{'name': 'nginx', 'image': 'nginx:1.27'}]}}}})

if __name__ == '__main__':
    ch.write()
