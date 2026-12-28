"""Chapter 10: troubleshooting. Every lesson starts from something already broken."""
from builder import DOCS as K, Chapter, execs, field, has, missing, ready, resource

ch = Chapter(10, 'Troubleshooting')
APP = K + 'tasks/debug/debug-application/'
CLUSTER = K + 'tasks/debug/debug-cluster/'
NS = 'cka-d30'
W1 = 'cka-14d-worker'
W2 = 'cka-14d-worker2'
STATIC = '/etc/kubernetes/manifests/ch10-web.yaml'


def apply(manifest, *after):
    return "cat > /tmp/answer.yaml <<'EOF'\n" + manifest.strip() + '\nEOF\nkubectl apply -f /tmp/answer.yaml\n' + '\n'.join(after)


def rollout(name):
    return f'kubectl rollout status deployment/{name} --timeout=180s'


def wait(name):
    return f'kubectl wait --for=condition=Ready pod/{name} --timeout=180s'


def page(pod, url):
    return execs(pod, ['wget', '-T', '3', '-qO-', url], contains='Welcome to nginx')


def runs(name, image):
    return resource('Deployment', name, {'spec': {'template': {'spec': {'containers': [{'image': image}]}}}})


ch.lesson('The app keeps crashing', 10,
    'Deployment `crasher` restarts again and again. Find the reason and make it run.',
    '`crasher` is ready.',
    'kubectl get pods\nkubectl logs deploy/crasher',
    'The log says exactly what is missing.',
    [('Debug running pods', APP + 'debug-running-pod/')],
    'kubectl set env deployment/crasher MODE=prod\n' + rollout('crasher'),
    [ready('Deployment', 'crasher')],
    f'''
## Là gì

`CrashLoopBackOff` = container chạy rồi **thoát**, kubelet chạy lại, giãn dần thời gian chờ. Lỗi nằm **trong ứng dụng hoặc cấu hình của nó**, không phải ở lịch xếp node.

Quy trình chung cho mọi câu troubleshooting:

1. `get`: xem trạng thái
2. `describe`: đọc Events
3. `logs`: đọc log
4. Sửa, rồi `get` lại

## Lệnh và YAML mẫu

```bash
kubectl get pods
kubectl describe pod <tên>        # Last State, Exit Code
kubectl logs deploy/crasher
kubectl set env deployment/crasher MODE=prod
```

| Exit code | Gợi ý |
|---|---|
| 1 | ứng dụng tự báo lỗi |
| 126, 127 | lệnh không chạy được / không tồn tại |
| 137 | bị kill (thường OOMKilled) |

## Lỗi hay gặp

- Đoán mò trước khi đọc log.

## Mẹo thi

Xem [Debug running pods]({APP}debug-running-pod/).
''')

ch.lesson('The image never arrives', 8,
    'Deployment `typo` never starts. Fix it so that it runs `nginx:1.27`.',
    '`typo` is ready with that image.',
    'kubectl get pods\nkubectl describe pod -l app=typo',
    'Read the Events.',
    [('Debug pods', APP + 'debug-pods/')],
    'kubectl set image deployment/typo nginx=nginx:1.27\n' + rollout('typo'),
    [ready('Deployment', 'typo'), runs('typo', 'nginx:1.27')],
    f'''
## Là gì

`ErrImagePull` / `ImagePullBackOff` = kubelet không kéo được image: sai tên, sai tag, registry riêng thiếu `imagePullSecrets`, hoặc mất mạng.

## Lệnh và YAML mẫu

```bash
kubectl describe pod <tên>                 # Events: manifest unknown / unauthorized
kubectl set image deployment/typo nginx=nginx:1.27
```

`set image` dùng `<tên container>=<image>`.

## Lỗi hay gặp

- Nhầm tên container với tên Deployment.

## Mẹo thi

Xem [Debug Pods]({APP}debug-pods/).
''')

ch.lesson('Read the log of a dead container', 8,
    'Pod `flaky` prints an error code and dies. Save the code to `answers/30-03-code.txt`.',
    'the file holds the code.',
    'cat answers/30-03-code.txt',
    'The current container may have printed nothing yet: ask for the previous one.',
    [('Debug running pods', APP + 'debug-running-pod/')],
    "for i in $(seq 1 60); do n=$(kubectl get pod flaky -o jsonpath='{.status.containerStatuses[0].restartCount}'); [ \"${n:-0}\" -ge 1 ] && break; sleep 3; done\n"
    'kubectl logs flaky --previous | grep -o "K8S-[0-9]*" > answers/30-03-code.txt',
    [has('30-03-code.txt', words=['K8S-7391'])],
    f'''
## Là gì

Sau khi restart, log hiện tại là của container mới. Lỗi làm chết container cũ nằm ở `--previous`.

## Lệnh và YAML mẫu

```bash
kubectl logs flaky --previous
kubectl logs flaky -c <container> --previous
kubectl logs deploy/web --all-containers
kubectl logs flaky --since=10m --tail=50
kubectl get pod flaky -o jsonpath='{{.status.containerStatuses[0].lastState}}'
```

## Lỗi hay gặp

- Thấy log trống rồi kết luận ứng dụng không ghi log.

## Mẹo thi

`--previous` là phản xạ đầu tiên khi thấy `RESTARTS > 0`. Xem [Debug running pods]({APP}debug-running-pod/).
''')

ch.lesson('Stuck in Pending', 10,
    'Pod `hungry` is never scheduled. Make it run; it only needs `100m` CPU.',
    '`hungry` is ready.',
    'kubectl describe pod hungry',
    'The scheduler explains itself in Events. Resource requests of a Pod cannot be edited: recreate it.',
    [('Debug pods', APP + 'debug-pods/')],
    'kubectl delete pod hungry --grace-period=1\nkubectl run hungry --image=nginx:1.27 --overrides=\'{"spec":{"containers":[{"name":"hungry","image":"nginx:1.27","resources":{"requests":{"cpu":"100m"}}}]}}\'\n' + wait('hungry'),
    [ready('Pod', 'hungry')],
    f'''
## Là gì

`Pending` = **chưa được xếp node**. Lý do nằm trong Events của scheduler.

| Thông báo | Nghĩa |
|---|---|
| Insufficient cpu/memory | request lớn hơn chỗ trống |
| node(s) had untolerated taint | thiếu toleration |
| didn't match node selector/affinity | không node nào có label đó |
| unbound PersistentVolumeClaims | PVC chưa Bound |

## Lệnh và YAML mẫu

```bash
kubectl describe pod hungry
kubectl describe node <node>          # Allocated resources
kubectl get pod hungry -o yaml > hungry.yaml
kubectl replace --force -f hungry.yaml
```

## Lỗi hay gặp

- Tìm log của Pod `Pending`: chưa có container nên không có log.

## Mẹo thi

Xem [Debug Pods]({APP}debug-pods/).
''')

ch.lesson('The Service answers nothing', 10,
    'Pod `client` cannot open `http://shop`, although the `shop` Pods are healthy. Fix the Service.',
    '`client` gets the nginx page from `http://shop`.',
    'kubectl get endpoints shop\nkubectl exec client -- wget -T 3 -qO- http://shop',
    'Compare the Service selector with the Pod labels.',
    [('Debug services', APP + 'debug-service/')],
    'kubectl patch service shop -p \'{"spec":{"selector":{"app":"shop"}}}\'\nsleep 3',
    [field('Service', 'shop', ['spec', 'selector', 'app'], 'shop'), page('client', 'http://shop')],
    f'''
## Là gì

Service chỉ là danh sách **endpoint** chọn theo label. Không có endpoint thì không ai trả lời.

Kiểm tra theo thứ tự:

1. Selector có khớp label của Pod?
2. Pod đã Ready?
3. `targetPort` đúng?
4. Có NetworkPolicy chặn?

## Lệnh và YAML mẫu

```bash
kubectl get endpoints shop            # <none> = selector sai hoặc Pod chưa Ready
kubectl get pods --show-labels
kubectl describe service shop
```

## Lỗi hay gặp

- Sửa label của Pod trong khi đề yêu cầu sửa Service (và ngược lại).

## Mẹo thi

Xem [Debug Services]({APP}debug-service/).
''')

ch.lesson('Running but never Ready', 10,
    'Deployment `api` runs nginx on port 80, but never becomes Ready. Fix the probe.',
    '`api` is ready and still has a readiness probe.',
    'kubectl describe pod -l app=api',
    'The Events show which request fails.',
    [('Probes', K + 'tasks/configure-pod-container/configure-liveness-readiness-startup-probes/')],
    'kubectl patch deployment api --type=json -p \'[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/port","value":80}]\'\n' + rollout('api'),
    [ready('Deployment', 'api'), resource('Deployment', 'api', {'spec': {'template': {'spec': {'containers': [{'readinessProbe': {'httpGet': {'port': 80}}}]}}}})],
    f'''
## Là gì

`Running` nhưng `0/1`: **readiness probe** thất bại, Pod bị loại khỏi Service. Liveness probe thất bại thì container bị restart.

## Lệnh và YAML mẫu

```bash
kubectl describe pod <tên>        # Readiness probe failed: ... connection refused
kubectl edit deployment api
```

```yaml
readinessProbe:
  httpGet: {{path: /, port: 80}}
  periodSeconds: 5
```

## Lỗi hay gặp

- Xóa probe cho "xanh": mất điểm và mất an toàn.

## Mẹo thi

Xem [Probes]({K}tasks/configure-pod-container/configure-liveness-readiness-startup-probes/).
''')

ch.lesson('Stuck in ContainerCreating', 8,
    'Pod `needs-config` never leaves `ContainerCreating`. Give it what it waits for, with `mode=safe`.',
    '`needs-config` is ready.',
    'kubectl describe pod needs-config',
    'A volume cannot be mounted. Read which object is missing.',
    [('Debug pods', APP + 'debug-pods/')],
    'kubectl create configmap app-conf --from-literal=mode=safe\nkubectl wait --for=condition=Ready pod/needs-config --timeout=240s',
    [ready('Pod', 'needs-config'), field('ConfigMap', 'app-conf', ['data', 'mode'], 'safe')],
    f'''
## Là gì

`ContainerCreating` lâu = node đã nhận Pod nhưng chưa dựng được: thiếu ConfigMap/Secret làm volume, PVC chưa gắn, hoặc lỗi CNI.

## Lệnh và YAML mẫu

```bash
kubectl describe pod needs-config     # FailedMount: configmap "app-conf" not found
kubectl get events --sort-by=.lastTimestamp
kubectl get events --field-selector involvedObject.name=needs-config
```

Thiếu key dùng làm biến môi trường thì trạng thái là `CreateContainerConfigError`.

## Lỗi hay gặp

- Tạo object ở sai namespace.

## Mẹo thi

Xem [Debug Pods]({APP}debug-pods/).
''')

ch.lesson('One of two containers fails', 12,
    'Pod `duo` shows `1/2`. The `helper` container must stay running; fix it (it may simply `sleep 3600`).',
    'both containers of `duo` are ready.',
    'kubectl logs duo -c helper --previous',
    'Name the container with `-c`. A container command cannot be edited: recreate the Pod.',
    [('Debug running pods', APP + 'debug-running-pod/')],
    'kubectl delete pod duo --grace-period=1\n' + apply('''apiVersion: v1
kind: Pod
metadata:
  name: duo
spec:
  nodeSelector: {kubernetes.io/hostname: cka-14d-worker}
  containers:
  - name: web
    image: nginx:1.27
  - name: helper
    image: busybox:1.36
    command: ["sleep", "3600"]''', wait('duo')),
    [ready('Pod', 'duo'), resource('Pod', 'duo', {'spec': {'containers': [{'name': 'web'}, {'name': 'helper'}]}})],
    f'''
## Là gì

Cột `READY 1/2` cho biết một trong hai container hỏng. Phải chỉ rõ container khi xem log hay exec.

## Lệnh và YAML mẫu

```bash
kubectl describe pod duo               # xem State của từng container
kubectl logs duo -c helper --previous
kubectl exec -it duo -c web -- sh
kubectl get pod duo -o yaml > duo.yaml && kubectl replace --force -f duo.yaml
```

Image tối giản không có shell thì dùng ephemeral container:

```bash
kubectl debug -it duo --image=busybox:1.36 --target=web
```

## Lỗi hay gặp

- `kubectl logs duo` không có `-c` chỉ hiện container đầu.

## Mẹo thi

Xem [Debug running pods]({APP}debug-running-pod/).
''')

ch.lesson('Names do not resolve', 10,
    'Pod `lost` cannot open `http://echo`, while other Pods can. Fix `lost`.',
    '`lost` gets the nginx page from `http://echo`.',
    'kubectl exec lost -- cat /etc/resolv.conf\nkubectl exec lost -- nslookup echo',
    'Compare `resolv.conf` with the one in `client`. Look at `dnsPolicy`.',
    [('Debug DNS resolution', K + 'tasks/administer-cluster/dns-debugging-resolution/')],
    'kubectl delete pod lost --grace-period=1\nkubectl run lost --image=busybox:1.36 --overrides=\'{"spec":{"nodeSelector":{"kubernetes.io/hostname":"cka-14d-worker"}}}\' -- sleep 3600\n' + wait('lost'),
    [ready('Pod', 'lost'), field('Pod', 'lost', ['spec', 'dnsPolicy'], 'ClusterFirst'), page('lost', 'http://echo')],
    f'''
## Là gì

Trong cluster, tên Service do **CoreDNS** phân giải. Pod phải trỏ DNS về CoreDNS (`dnsPolicy: ClusterFirst`, mặc định).

## Lệnh và YAML mẫu

```bash
kubectl exec lost -- cat /etc/resolv.conf        # nameserver nên là IP của kube-dns
kubectl -n kube-system get svc kube-dns
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system logs -l k8s-app=kube-dns
kubectl -n kube-system get configmap coredns -o yaml
```

| dnsPolicy | Dùng DNS của |
|---|---|
| ClusterFirst | cluster |
| Default | node (không biết tên Service) |
| None | tự khai trong `dnsConfig` |

## Lỗi hay gặp

- `Default` **không** phải giá trị mặc định.

## Mẹo thi

Xem [Debugging DNS]({K}tasks/administer-cluster/dns-debugging-resolution/).
''')

ch.lesson('A policy blocks the traffic', 12,
    'Pod `client` cannot open `http://vault`. Keep NetworkPolicy `lockdown`, and allow `client` (label `run=client`) through on port 80.',
    '`client` reaches `vault` and `lockdown` still exists.',
    'kubectl get networkpolicy\nkubectl exec client -- wget -T 3 -qO- http://vault',
    'Policies only add up: write a second policy that allows the traffic.',
    [('Network policies', K + 'concepts/services-networking/network-policies/')],
    apply('''apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-client
spec:
  podSelector:
    matchLabels: {app: vault}
  ingress:
  - from:
    - podSelector:
        matchLabels: {run: client}
    ports:
    - {port: 80}''', 'sleep 3'),
    [field('NetworkPolicy', 'lockdown', ['metadata', 'name'], 'lockdown'), page('client', 'http://vault')],
    f'''
## Là gì

Triệu chứng của NetworkPolicy: **timeout** (gói bị bỏ), khác với "connection refused" (không có ai nghe). Endpoint vẫn đủ mà vẫn timeout thì nghĩ tới policy.

## Lệnh và YAML mẫu

```bash
kubectl get networkpolicy
kubectl describe networkpolicy lockdown
```

```yaml
spec:
  podSelector: {{matchLabels: {{app: vault}}}}
  ingress:
  - from:
    - podSelector: {{matchLabels: {{run: client}}}}
    ports: [{{port: 80}}]
```

## Lỗi hay gặp

- Xóa policy chặn: đề thường cấm.

## Mẹo thi

Xem [Network Policies]({K}concepts/services-networking/network-policies/).
''')

ch.lesson('A broken static Pod', 15,
    f'Static Pod `ch10-web` on node `{W1}` does not start. Fix its manifest on the node so that it runs `nginx:1.27`.',
    f'`ch10-web-{W1}` is ready.',
    'kubectl get pods',
    'Editing the mirror Pod does nothing. The file is in `/etc/kubernetes/manifests/`.',
    [('Static Pods', K + 'tasks/configure-pod-container/static-pod/'), ('Debug nodes', CLUSTER + 'kubectl-node-debug/')],
    f"""out=$(kubectl debug node/{W1} --profile=sysadmin --image=busybox:1.36 -- chroot /host sed -i s/nginx:1.27-broken/nginx:1.27/ {STATIC} 2>&1)
p=$(echo "$out" | grep -o 'node-debugger-[a-z0-9-]*' | head -1)
kubectl wait --for=jsonpath='{{.status.phase}}'=Succeeded pod/$p --timeout=120s
kubectl delete pod $p --wait=false
for i in $(seq 1 60); do kubectl wait --for=condition=Ready pod/ch10-web-{W1} --timeout=5s 2>/dev/null && break; sleep 3; done""",
    [ready('Pod', f'ch10-web-{W1}'), resource('Pod', f'ch10-web-{W1}', {'spec': {'containers': [{'image': 'nginx:1.27'}]}})],
    f'''
## Là gì

Control plane cũng là static Pod. Một manifest sai làm cả `kube-apiserver` hay `scheduler` không chạy; cách sửa luôn là **sửa file trên node**.

## Lệnh và YAML mẫu

```bash
kubectl debug node/{W1} -it --profile=sysadmin --image=busybox:1.36
chroot /host
vi /etc/kubernetes/manifests/ch10-web.yaml
journalctl -u kubelet --since "5 min ago" | tail -30
crictl ps -a
crictl logs <container-id>
```

Khi API server chết, `kubectl` vô dụng: dùng `crictl` và log ở `/var/log/pods/`.

Node `NotReady`:

```bash
systemctl status kubelet
journalctl -u kubelet | tail -30
systemctl enable --now kubelet
```

## Lỗi hay gặp

- Để file backup `.yaml` trong thư mục manifests: kubelet chạy cả bản backup.

## Mẹo thi

Xem [Troubleshooting clusters]({CLUSTER}).
''')

ch.lesson('A node refuses work', 10,
    f'Pod `pinned` must run on node `{W2}` and stays `Pending`. Make it run there.',
    '`pinned` is ready and the node accepts Pods.',
    'kubectl get nodes\nkubectl describe pod pinned',
    'Look at the node status.',
    [('Debug clusters', CLUSTER)],
    f'kubectl uncordon {W2}\nkubectl wait --for=condition=Ready pod/pinned --timeout=180s',
    [ready('Pod', 'pinned'), resource('Pod', 'pinned', {'spec': {'nodeSelector': {'kubernetes.io/hostname': W2}}}),
     missing('Node', W2, ['spec', 'unschedulable'])],
    f'''
## Là gì

Lỗi "Pod" đôi khi là lỗi **node**: bị cordon, có taint, `NotReady`, hoặc hết đĩa (`DiskPressure`).

## Lệnh và YAML mẫu

```bash
kubectl get nodes
kubectl describe node {W2}          # Conditions, Taints, Unschedulable
kubectl uncordon {W2}
kubectl taint node {W2} <key>-      # gỡ taint
```

## Lỗi hay gặp

- Bỏ `nodeSelector` để Pod chạy chỗ khác: sai yêu cầu.

## Mẹo thi

Xem [Troubleshooting clusters]({CLUSTER}).
''')

ch.lesson('Find the greedy Pod', 8,
    'One of the Pods labelled `group=batch` burns CPU. Save its name to `answers/30-13-top.txt`.',
    'the file names the right Pod.',
    'kubectl top pods -l group=batch',
    '`kubectl top` can sort by CPU.',
    [('Resource metrics pipeline', CLUSTER + 'resource-metrics-pipeline/')],
    "for i in $(seq 1 60); do n=$(kubectl top pods -l group=batch --no-headers 2>/dev/null | wc -l); [ \"$n\" -ge 3 ] && break; sleep 3; done\n"
    "kubectl top pods -l group=batch --sort-by=cpu --no-headers | head -1 | awk '{print $1}' > answers/30-13-top.txt",
    [has('30-13-top.txt', 'batch-b', excludes=['batch-a', 'batch-c'])],
    f'''
## Là gì

**metrics-server** thu CPU/memory hiện tại; `kubectl top` và HPA dùng số liệu đó.

## Lệnh và YAML mẫu

```bash
kubectl top nodes
kubectl top pods -A --sort-by=cpu
kubectl top pods --sort-by=memory
kubectl top pods -l group=batch --containers
```

## Lỗi hay gặp

- Pod mới tạo chưa có số liệu; đợi khoảng một phút.

## Mẹo thi

Đề hay yêu cầu ghi tên Pod vào file: chỉ ghi **tên**. Xem [Resource metrics]({CLUSTER}resource-metrics-pipeline/).
''')

ch.lesson('Chapter challenge', 20,
    '`client` must get the nginx page from `http://checkout`. More than one thing is wrong. The app must run `nginx:1.27`.',
    'the Deployment is ready and the page loads.',
    'kubectl exec client -- wget -T 3 -qO- http://checkout',
    'Work from the Pods up to the Service.',
    [('Debug applications', APP)],
    'kubectl set image deployment/checkout nginx=nginx:1.27\n' + rollout('checkout') + '\n'
    'kubectl patch service checkout --type=json -p \'[{"op":"replace","path":"/spec/ports/0/targetPort","value":80}]\'\nsleep 3',
    [ready('Deployment', 'checkout'), runs('checkout', 'nginx:1.27'), page('client', 'http://checkout')],
    f'''
## Là gì

Bài tổng hợp: nhiều lỗi chồng nhau. Sửa một lỗi xong phải kiểm tra lại từ đầu.

## Lệnh và YAML mẫu

| Triệu chứng | Xem |
|---|---|
| `Pending` | `describe`: thông báo của scheduler |
| `ContainerCreating` | `describe`: volume, CNI |
| `ImagePullBackOff` | tên image |
| `CrashLoopBackOff` | `logs --previous` |
| `Running` mà `0/1` | readiness probe |
| Ready nhưng không vào được | endpoints, `targetPort`, NetworkPolicy, DNS |

## Lỗi hay gặp

- Sửa được một chỗ rồi dừng, không thử lại bằng request thật.

## Mẹo thi

Xem [Debug applications]({APP}).
''')

PIN = {'kubernetes.io/hostname': W1}


def deployment(name, image='nginx:1.27', labels=None, **extra):
    meta = {'app': name, **(labels or {})}
    return {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': name},
            'spec': {'replicas': 1, 'selector': {'matchLabels': {'app': name}},
                     'template': {'metadata': {'labels': meta},
                                  'spec': {'nodeSelector': PIN, 'terminationGracePeriodSeconds': 1,
                                           'containers': [{'name': 'nginx', 'image': image, **extra}]}}}}


def pod(name, containers, labels=None, **spec):
    return {'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': name, 'labels': labels or {'run': name}},
            'spec': {'nodeSelector': PIN, 'terminationGracePeriodSeconds': 1, **spec, 'containers': containers}}


def box(name, command):
    return {'name': name, 'image': 'busybox:1.36', 'command': ['sh', '-c', command]}


def service(name, selector=None, target=80):
    return {'apiVersion': 'v1', 'kind': 'Service', 'metadata': {'name': name},
            'spec': {'selector': {'app': selector or name}, 'ports': [{'port': 80, 'targetPort': target}]}}


ch.setup_before = 'ensure_metrics_server'
ch.seed(
    deployment('crasher', 'busybox:1.36', command=['sh', '-c', 'if [ -z "$MODE" ]; then echo "fatal: environment variable MODE is not set"; exit 1; fi; sleep 3600']),
    deployment('typo', 'nginx:1.27-doesnotexist'),
    pod('flaky', [box('main', 'echo "fatal: cannot start, code K8S-7391"; sleep 5; exit 1')]),
    pod('hungry', [{'name': 'hungry', 'image': 'nginx:1.27', 'resources': {'requests': {'cpu': '100'}}}]),
    deployment('shop'), service('shop', 'shp'),
    deployment('api', readinessProbe={'httpGet': {'path': '/', 'port': 8080}, 'periodSeconds': 3}),
    pod('needs-config', [{**box('main', 'sleep 3600'), 'volumeMounts': [{'name': 'conf', 'mountPath': '/conf'}]}],
        volumes=[{'name': 'conf', 'configMap': {'name': 'app-conf'}}]),
    pod('duo', [{'name': 'web', 'image': 'nginx:1.27'}, box('helper', 'cat /var/log/missing.log')]),
    pod('client', [box('main', 'sleep 3600')]),
    deployment('echo'), service('echo'),
    pod('lost', [box('main', 'sleep 3600')], dnsPolicy='Default'),
    deployment('vault'), service('vault'),
    {'apiVersion': 'networking.k8s.io/v1', 'kind': 'NetworkPolicy', 'metadata': {'name': 'lockdown'},
     'spec': {'podSelector': {'matchLabels': {'app': 'vault'}}, 'policyTypes': ['Ingress']}},
    {'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': 'pinned'},
     'spec': {'nodeSelector': {'kubernetes.io/hostname': W2}, 'containers': [{'name': 'main', 'image': 'nginx:1.27'}]}},
    pod('batch-a', [box('main', 'sleep 3600')], {'group': 'batch'}),
    pod('batch-b', [{**box('main', 'while :; do :; done'), 'resources': {'limits': {'cpu': '200m'}}}], {'group': 'batch'}),
    pod('batch-c', [box('main', 'sleep 3600')], {'group': 'batch'}),
    deployment('checkout', 'nginx:1.27-oops'), service('checkout', target=8080))
ch.setup_after = f'''for name in shop echo vault; do wait_rollout "$name"; done
kubectl -n "$NS" wait --for=condition=Ready pod/client pod/batch-a pod/batch-b pod/batch-c --timeout=180s
node_exec {W1} sh -c 'printf "apiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: ch10-web\\n  namespace: {NS}\\nspec:\\n  containers:\\n  - name: web\\n    image: nginx:1.27-broken\\n" > {STATIC}'
kubectl cordon {W2}'''

if __name__ == '__main__':
    ch.write()
