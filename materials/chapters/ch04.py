"""Chapter 4: scheduling and resources."""
from builder import DOCS as K, Chapter, execs, field, ready, resource

ch = Chapter(4, 'Scheduling và tài nguyên')
RES = K + 'concepts/configuration/manage-resources-containers/'
ASSIGN = K + 'concepts/scheduling-eviction/assign-pod-node/'
TAINT = K + 'concepts/scheduling-eviction/taint-and-toleration/'
QUOTA = K + 'concepts/policy/resource-quotas/'
QNS = 'cka-d24-quota'


def apply(manifest, *after):
    return "cat > /tmp/answer.yaml <<'EOF'\n" + manifest.strip() + '\nEOF\nkubectl apply -f /tmp/answer.yaml\n' + '\n'.join(after)


def wait(name, ns=''):
    return f'kubectl wait --for=condition=Ready pod/{name} {ns}--timeout=180s'


def rollout(name):
    return f'kubectl rollout status deployment/{name} --timeout=180s'


def deployment(name, replicas, requests=None, image='nginx:1.27'):
    box = {'name': 'main', 'image': image}
    if requests:
        box['resources'] = {'requests': requests}
    return {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': name},
            'spec': {'replicas': replicas, 'selector': {'matchLabels': {'app': name}},
                     'template': {'metadata': {'labels': {'app': name}}, 'spec': {'containers': [box]}}}}


def box(expected):
    return {'spec': {'containers': [expected]}}


def template(expected):
    return {'spec': {'template': {'spec': expected}}}


ch.lesson('Requests and limits', 10,
    'Create Pod `sized` (image `nginx:1.27`) that requests `100m` CPU and `64Mi` memory, and is limited to `200m` CPU and `128Mi` memory.',
    'the Pod is Ready with exactly those values.',
    "kubectl get pod sized -o jsonpath='{.spec.containers[0].resources}'",
    'Set `resources.requests` and `resources.limits` on the container.',
    [('Resource management', RES)],
    apply('''
apiVersion: v1
kind: Pod
metadata:
  name: sized
spec:
  containers:
  - name: main
    image: nginx:1.27
    resources:
      requests: {cpu: 100m, memory: 64Mi}
      limits: {cpu: 200m, memory: 128Mi}''', wait('sized')),
    [resource('Pod', 'sized', box({'resources': {'requests': {'cpu': '100m', 'memory': '64Mi'}, 'limits': {'cpu': '200m', 'memory': '128Mi'}}})),
     ready('Pod', 'sized')],
    f'''
## Là gì

**Request** là phần tài nguyên được giữ chỗ: scheduler chỉ đặt Pod lên node còn đủ. **Limit** là trần: dùng quá CPU thì bị bóp (throttle), quá memory thì bị kill.

```text
node 4 CPU: [request A][request B][ còn trống ]  <- scheduler nhìn request, không nhìn mức dùng thật
```

## Lệnh và YAML mẫu

```yaml
    resources:
      requests:
        cpu: 100m          # 1000m = 1 CPU
        memory: 64Mi       # Mi = 1024*1024 byte
      limits:
        cpu: 200m
        memory: 128Mi
```

```bash
kubectl set resources deployment web --requests=cpu=100m,memory=64Mi --limits=memory=128Mi
kubectl describe node cka-14d-worker      # phần Allocated resources
```

Request và limit quyết định **QoS class**: `Guaranteed` (bằng nhau), `Burstable`, `BestEffort` (không khai gì, bị đuổi đầu tiên).

## Lỗi hay gặp

- Viết `128M` thay vì `128Mi`: khác đơn vị.
- Request lớn hơn limit: API từ chối.

## Mẹo thi

`kubectl set resources` nhanh hơn sửa YAML. Xem [Resource Management]({RES}).
''')

ch.lesson('Out of memory', 12,
    'Pod `hog` keeps being killed. Raise its memory limit to `256Mi` without changing what it runs.',
    '`hog` is Ready with a `256Mi` memory limit.',
    'kubectl describe pod hog',
    'Look at the last state and its reason. Resources of an existing Pod need export and `replace --force`.',
    [('Resource management', RES)],
    "kubectl get pod hog -o yaml > /tmp/hog.yaml\nsed -i 's/16Mi/256Mi/g' /tmp/hog.yaml\nkubectl replace --force -f /tmp/hog.yaml\n" + wait('hog'),
    [ready('Pod', 'hog'), resource('Pod', 'hog', box({'image': 'busybox:1.36', 'resources': {'limits': {'memory': '256Mi'}}}))],
    f'''
## Là gì

Container vượt memory limit bị kernel kill: `OOMKilled`, **exit code 137**. Kubelet khởi động lại, nó lại bị kill, thành `CrashLoopBackOff`.

## Lệnh và YAML mẫu

```bash
kubectl describe pod hog          # Last State: Terminated, Reason: OOMKilled
kubectl get pod hog -o jsonpath='{{.status.containerStatuses[0].lastState.terminated.reason}}'
kubectl get pod hog -o yaml > hog.yaml
vim hog.yaml                      # sửa limits.memory
kubectl replace --force -f hog.yaml
```

## Lỗi hay gặp

- Chỉ tăng `requests` mà quên `limits`: vẫn bị kill.
- Đọc log không thấy gì: tiến trình bị kill đột ngột, lý do nằm ở `describe`.

## Mẹo thi

137 = 128 + 9 (SIGKILL). Xem [Resource Management]({RES}).
''')

ch.lesson('A Pod that cannot be scheduled', 10,
    'Deployment `big` stays `Pending`. Fix it so that its 2 replicas run, with a CPU request of `100m`.',
    '`big` has 2 ready replicas requesting `100m`.',
    'kubectl get pods -l app=big',
    'The Events of a Pending Pod come from the scheduler.',
    [('Resource management', RES)],
    'kubectl set resources deployment big --requests=cpu=100m\n' + rollout('big'),
    [ready('Deployment', 'big'), field('Deployment', 'big', ['spec', 'replicas'], 2),
     resource('Deployment', 'big', template({'containers': [{'resources': {'requests': {'cpu': '100m'}}}]}))],
    f'''
## Là gì

**Pending** nghĩa là chưa có node nào nhận Pod. Scheduler ghi lý do vào Events:

| Thông báo | Nguyên nhân |
|---|---|
| `Insufficient cpu` / `memory` | request lớn hơn phần còn trống |
| `didn't match Pod's node affinity/selector` | không node nào có label cần |
| `had untolerated taint` | node cấm Pod này |

## Lệnh và YAML mẫu

```bash
kubectl describe pod -l app=big        # Events: FailedScheduling
kubectl describe node cka-14d-worker   # Capacity, Allocatable, Allocated
kubectl set resources deployment big --requests=cpu=100m
```

- `cpu: "100"` là **100 CPU**, còn `100m` là 0,1 CPU. Nhầm rất hay gặp.

## Lỗi hay gặp

- Tìm lỗi trong `logs`: Pod chưa chạy nên không có log.

## Mẹo thi

Pending → `describe`, đọc dòng `FailedScheduling`. Xem [Resource Management]({RES}).
''')

ch.lesson('Label a node and select it', 10,
    'Label node `cka-14d-worker` with `ch4-disk=ssd`. Create Pod `on-ssd` (image `nginx:1.27`) that may only run on nodes with that label.',
    'the node is labelled and `on-ssd` runs on it because of a `nodeSelector`.',
    'kubectl get pod on-ssd -o wide',
    '`kubectl label node`, then `spec.nodeSelector`.',
    [('Assign Pods to nodes', ASSIGN)],
    'kubectl label node cka-14d-worker ch4-disk=ssd --overwrite\n' + apply('''
apiVersion: v1
kind: Pod
metadata:
  name: on-ssd
spec:
  nodeSelector:
    ch4-disk: ssd
  containers:
  - name: main
    image: nginx:1.27''', wait('on-ssd')),
    [field('Node', 'cka-14d-worker', ['metadata', 'labels', 'ch4-disk'], 'ssd'),
     field('Pod', 'on-ssd', ['spec', 'nodeSelector', 'ch4-disk'], 'ssd'),
     field('Pod', 'on-ssd', ['spec', 'nodeName'], 'cka-14d-worker'), ready('Pod', 'on-ssd')],
    f'''
## Là gì

Node cũng có label. **nodeSelector** là cách đơn giản nhất để nói "Pod này chỉ chạy trên node có label X".

## Lệnh và YAML mẫu

```bash
kubectl get nodes --show-labels
kubectl label node cka-14d-worker ch4-disk=ssd
kubectl label node cka-14d-worker ch4-disk-          # gỡ
```

```yaml
spec:
  nodeSelector:
    ch4-disk: ssd
```

Còn một cách ép thẳng: `spec.nodeName: <node>` bỏ qua scheduler hoàn toàn.

## Lỗi hay gặp

- Gõ sai key hoặc value: Pod `Pending` mãi, không có cảnh báo lúc tạo.

## Mẹo thi

Giá trị label luôn là chuỗi; `"true"` phải bọc nháy trong YAML. Xem [Assign Pods to Nodes]({ASSIGN}).
''')

ch.lesson('Node affinity', 10,
    'Create Pod `affine` (image `nginx:1.27`) with a **required** node affinity: `ch4-disk` must be `In` `ssd`. (The node label comes from the previous exercise.)',
    '`affine` is Ready and uses `requiredDuringSchedulingIgnoredDuringExecution`.',
    'kubectl get pod affine -o wide',
    'Copy the affinity block from the docs and change the key and value.',
    [('Node affinity', ASSIGN + '#node-affinity')],
    apply('''
apiVersion: v1
kind: Pod
metadata:
  name: affine
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - {key: ch4-disk, operator: In, values: [ssd]}
  containers:
  - name: main
    image: nginx:1.27''', wait('affine')),
    [ready('Pod', 'affine'), resource('Pod', 'affine', {'spec': {'affinity': {'nodeAffinity': {'requiredDuringSchedulingIgnoredDuringExecution':
        {'nodeSelectorTerms': [{'matchExpressions': [{'key': 'ch4-disk', 'operator': 'In', 'values': ['ssd']}]}]}}}}})],
    f'''
## Là gì

**Node affinity** là nodeSelector nhiều khả năng hơn: có toán tử, có mức "bắt buộc" và "ưu tiên".

| Loại | Ý nghĩa |
|---|---|
| `requiredDuringScheduling...` | không thỏa thì không xếp |
| `preferredDuringScheduling...` | cố gắng, không được vẫn xếp chỗ khác |

`IgnoredDuringExecution`: đổi label sau đó không đuổi Pod đang chạy. Toán tử: `In`, `NotIn`, `Exists`, `DoesNotExist`, `Gt`, `Lt`.

## Lệnh và YAML mẫu

```yaml
spec:
  affinity:
    nodeAffinity:
      requiredDuringSchedulingIgnoredDuringExecution:
        nodeSelectorTerms:
        - matchExpressions:
          - {{key: ch4-disk, operator: In, values: [ssd]}}
      preferredDuringSchedulingIgnoredDuringExecution:
      - weight: 50
        preference:
          matchExpressions:
          - {{key: zone, operator: In, values: [a]}}
```

## Lỗi hay gặp

- Nhầm cấu trúc: `required` chứa `nodeSelectorTerms`, `preferred` là danh sách có `weight` và `preference`.

## Mẹo thi

Đừng thuộc lòng, copy từ [Node affinity]({ASSIGN}#node-affinity).
''')

ch.lesson('Keep replicas apart', 10,
    'Create Deployment `spread-web` (image `nginx:1.27`, 2 replicas) whose Pods must never share a node.',
    'both replicas are ready and on different nodes.',
    'kubectl get pods -l app=spread-web -o wide',
    'Use required `podAntiAffinity` with `topologyKey: kubernetes.io/hostname`.',
    [('Inter-pod affinity', ASSIGN + '#inter-pod-affinity-and-anti-affinity')],
    apply('''
apiVersion: apps/v1
kind: Deployment
metadata:
  name: spread-web
spec:
  replicas: 2
  selector:
    matchLabels: {app: spread-web}
  template:
    metadata:
      labels: {app: spread-web}
    spec:
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchLabels: {app: spread-web}
            topologyKey: kubernetes.io/hostname
      containers:
      - name: main
        image: nginx:1.27''', rollout('spread-web')),
    [ready('Deployment', 'spread-web'), {'type': 'spread', 'selector': 'app=spread-web', 'count': 2},
     resource('Deployment', 'spread-web', template({'affinity': {'podAntiAffinity': {'requiredDuringSchedulingIgnoredDuringExecution': [{'topologyKey': 'kubernetes.io/hostname'}]}}}))],
    f'''
## Là gì

**Pod anti-affinity**: "đừng đặt tôi cùng chỗ với Pod có label X". "Cùng chỗ" do `topologyKey` định nghĩa: `kubernetes.io/hostname` là cùng node. **Pod affinity** là ngược lại: muốn ở gần.

Cách khác: `topologySpreadConstraints` chia đều Pod giữa các node.

## Lệnh và YAML mẫu

```yaml
      affinity:
        podAntiAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
          - labelSelector:
              matchLabels: {{app: spread-web}}
            topologyKey: kubernetes.io/hostname
```

```yaml
      topologySpreadConstraints:
      - maxSkew: 1
        topologyKey: kubernetes.io/hostname
        whenUnsatisfiable: DoNotSchedule
        labelSelector:
          matchLabels: {{app: spread-web}}
```

## Lỗi hay gặp

- Số replica nhiều hơn số node với anti-affinity bắt buộc: phần dư `Pending`. Cluster này có 2 worker. Nếu bạn đã taint một worker (bài sau) thì gỡ trước khi làm lại bài này.

## Mẹo thi

Đề nói "không được chung node" thì dùng `required`. Xem [Inter-pod affinity]({ASSIGN}#inter-pod-affinity-and-anti-affinity).
''')

ch.lesson('Taints and tolerations', 12,
    'Taint node `cka-14d-worker2` with `ch4-team=red:NoSchedule`. Then create Pod `red-pod` (image `nginx:1.27`) that tolerates the taint and runs on that node.',
    'the taint is set and `red-pod` is Ready on `cka-14d-worker2`.',
    'kubectl get pod red-pod -o wide\nkubectl describe node cka-14d-worker2 | grep -i taint',
    'A toleration only permits; add a nodeSelector to also steer the Pod there.',
    [('Taints and tolerations', TAINT)],
    'kubectl taint node cka-14d-worker2 ch4-team=red:NoSchedule --overwrite\n' + apply('''
apiVersion: v1
kind: Pod
metadata:
  name: red-pod
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-14d-worker2
  tolerations:
  - {key: ch4-team, operator: Equal, value: red, effect: NoSchedule}
  containers:
  - name: main
    image: nginx:1.27''', wait('red-pod')),
    [resource('Node', 'cka-14d-worker2', {'spec': {'taints': [{'key': 'ch4-team', 'value': 'red', 'effect': 'NoSchedule'}]}}),
     resource('Pod', 'red-pod', {'spec': {'tolerations': [{'key': 'ch4-team'}]}}),
     field('Pod', 'red-pod', ['spec', 'nodeName'], 'cka-14d-worker2'), ready('Pod', 'red-pod')],
    f'''
## Là gì

**Taint** đặt trên node để **đẩy Pod ra**. **Toleration** đặt trên Pod để **được phép** vào. Toleration không kéo Pod tới node đó; muốn vậy phải thêm nodeSelector hoặc affinity.

| Effect | Tác dụng |
|---|---|
| `NoSchedule` | không nhận Pod mới |
| `PreferNoSchedule` | hạn chế nhận |
| `NoExecute` | đuổi cả Pod đang chạy |

## Lệnh và YAML mẫu

```bash
kubectl taint node cka-14d-worker2 ch4-team=red:NoSchedule
kubectl taint node cka-14d-worker2 ch4-team-            # gỡ
kubectl describe node cka-14d-worker2 | grep -i taint
```

```yaml
  tolerations:
  - key: ch4-team
    operator: Equal        # hoặc Exists (không cần value)
    value: red
    effect: NoSchedule
```

## Lỗi hay gặp

- Nghĩ toleration sẽ đưa Pod lên node bị taint: nó chỉ cho phép.

## Mẹo thi

Gỡ taint bằng dấu `-` ở cuối. Xem [Taints and Tolerations]({TAINT}).
''')

ch.lesson('Quota and default limits', 12,
    f'In namespace `{QNS}`: create ResourceQuota `team-quota` (`pods: 4`, `requests.cpu: 1`) and LimitRange `team-defaults` giving containers a default request of `100m` CPU. Then create Pod `q-pod` (image `nginx:1.27`) there **without** writing any resources.',
    'both objects exist and `q-pod` received the default request.',
    f'kubectl -n {QNS} describe quota,limitrange\nkubectl -n {QNS} get pod q-pod -o yaml',
    'A LimitRange fills in `defaultRequest`; a quota on CPU requests requires every Pod to have one.',
    [('Resource quotas', QUOTA), ('Limit ranges', K + 'concepts/policy/limit-range/')],
    apply(f'''
apiVersion: v1
kind: ResourceQuota
metadata: {{name: team-quota, namespace: {QNS}}}
spec:
  hard: {{pods: "4", requests.cpu: "1"}}
---
apiVersion: v1
kind: LimitRange
metadata: {{name: team-defaults, namespace: {QNS}}}
spec:
  limits:
  - type: Container
    defaultRequest: {{cpu: 100m}}''', f'sleep 3\nkubectl -n {QNS} run q-pod --image=nginx:1.27', wait('q-pod', f'-n {QNS} ')),
    [{'type': 'resource', 'kind': 'ResourceQuota', 'name': 'team-quota', 'namespace': QNS, 'expected': {'spec': {'hard': {'pods': '4', 'requests.cpu': '1'}}}},
     {'type': 'resource', 'kind': 'LimitRange', 'name': 'team-defaults', 'namespace': QNS, 'expected': {'spec': {'limits': [{'type': 'Container', 'defaultRequest': {'cpu': '100m'}}]}}},
     {'type': 'resource', 'kind': 'Pod', 'name': 'q-pod', 'namespace': QNS, 'expected': box({'resources': {'requests': {'cpu': '100m'}}})},
     {'type': 'ready', 'kind': 'Pod', 'name': 'q-pod', 'namespace': QNS}],
    f'''
## Là gì

Hai công cụ giới hạn theo **namespace**:

- **ResourceQuota**: tổng mức cả namespace được dùng (số Pod, tổng CPU, tổng memory...).
- **LimitRange**: giá trị mặc định và min/max cho **từng** container.

Khi có quota cho `requests.cpu`, Pod nào không khai request sẽ bị từ chối, nên hai thứ này thường đi cặp.

## Lệnh và YAML mẫu

```bash
kubectl create quota team-quota --hard=pods=4,requests.cpu=1 -n {QNS}
kubectl describe quota -n {QNS}
```

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: team-defaults
spec:
  limits:
  - type: Container
    defaultRequest: {{cpu: 100m}}
    default: {{cpu: 200m}}       # limit mặc định
```

## Lỗi hay gặp

- LimitRange chỉ áp cho Pod tạo **sau** nó.
- Vượt quota: `create` báo `exceeded quota`; với Deployment thì lỗi nằm ở Events của ReplicaSet.

## Mẹo thi

Không quên `-n`. Xem [Resource Quotas]({QUOTA}).
''')

ch.lesson('Priority classes', 10,
    'Create PriorityClass `ch4-critical` with value `100000` (not the default), and Pod `vip` (image `nginx:1.27`) that uses it.',
    '`vip` is Ready with that priority.',
    "kubectl get pod vip -o jsonpath='{.spec.priority}'",
    '`kubectl create priorityclass`, then `spec.priorityClassName`.',
    [('Priority and preemption', K + 'concepts/scheduling-eviction/pod-priority-preemption/')],
    'kubectl create priorityclass ch4-critical --value=100000\n' + apply('''
apiVersion: v1
kind: Pod
metadata:
  name: vip
spec:
  priorityClassName: ch4-critical
  containers:
  - name: main
    image: nginx:1.27''', wait('vip')),
    [field('PriorityClass', 'ch4-critical', ['value'], 100000), field('Pod', 'vip', ['spec', 'priorityClassName'], 'ch4-critical'),
     field('Pod', 'vip', ['spec', 'priority'], 100000), ready('Pod', 'vip')],
    f'''
## Là gì

Khi cluster hết chỗ, Pod ưu tiên cao được xếp trước, và có thể **đuổi** (preempt) Pod ưu tiên thấp. PriorityClass là object cấp cluster, không thuộc namespace nào.

## Lệnh và YAML mẫu

```bash
kubectl create priorityclass ch4-critical --value=100000 --description="quan trọng"
kubectl get priorityclass
```

```yaml
spec:
  priorityClassName: ch4-critical
```

- `globalDefault: true`: áp cho Pod không khai gì; chỉ nên có một.
- `preemptionPolicy: Never`: xếp trước nhưng không đuổi ai.

## Lỗi hay gặp

- Đổi `value` của class đã có: không được phép, tạo class mới.

## Mẹo thi

Có lệnh `create priorityclass`, không cần YAML. Xem [Priority and Preemption]({K}concepts/scheduling-eviction/pod-priority-preemption/).
''')

ch.lesson('Protect availability with a disruption budget', 10,
    'Deployment `guarded` has 3 replicas. Create PodDisruptionBudget `guarded-pdb` so that at least 2 stay available during voluntary disruptions.',
    'the budget selects `app=guarded` with `minAvailable: 2`.',
    'kubectl get pdb',
    '`kubectl create pdb` with --selector and --min-available.',
    [('Disruption budget', K + 'tasks/run-application/configure-pdb/')],
    'kubectl create pdb guarded-pdb --selector=app=guarded --min-available=2\n' + rollout('guarded'),
    [field('PodDisruptionBudget', 'guarded-pdb', ['spec', 'minAvailable'], 2),
     field('PodDisruptionBudget', 'guarded-pdb', ['spec', 'selector', 'matchLabels', 'app'], 'guarded'), ready('Deployment', 'guarded')],
    f'''
## Là gì

`kubectl drain` để bảo trì node sẽ đuổi Pod. **PodDisruptionBudget** bảo đảm việc đuổi **tự nguyện** đó không làm ứng dụng còn ít hơn mức cho phép. Nó không chống được node hỏng.

## Lệnh và YAML mẫu

```bash
kubectl create pdb guarded-pdb --selector=app=guarded --min-available=2
kubectl get pdb              # ALLOWED DISRUPTIONS
```

- `minAvailable` hoặc `maxUnavailable`, chọn một.

## Lỗi hay gặp

- `minAvailable` bằng số replica: `drain` kẹt vĩnh viễn.

## Mẹo thi

Kiểm tra `ALLOWED DISRUPTIONS` lớn hơn 0. Xem [Configure a PDB]({K}tasks/run-application/configure-pdb/).
''')

ch.lesson('Autoscale on CPU', 12,
    'Create a HorizontalPodAutoscaler named `scaled` for Deployment `scaled`: between 2 and 5 replicas, target average CPU utilisation `60%`.',
    'the autoscaler has those limits and target.',
    'kubectl get hpa',
    '`kubectl autoscale deployment`, or an `autoscaling/v2` manifest.',
    [('Horizontal Pod Autoscaling', K + 'tasks/run-application/horizontal-pod-autoscale/')],
    apply('''
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: scaled
spec:
  scaleTargetRef: {apiVersion: apps/v1, kind: Deployment, name: scaled}
  minReplicas: 2
  maxReplicas: 5
  metrics:
  - type: Resource
    resource:
      name: cpu
      target: {type: Utilization, averageUtilization: 60}''', rollout('scaled')),
    [resource('HorizontalPodAutoscaler', 'scaled', {'spec': {'scaleTargetRef': {'kind': 'Deployment', 'name': 'scaled'}, 'minReplicas': 2, 'maxReplicas': 5,
        'metrics': [{'resource': {'name': 'cpu', 'target': {'averageUtilization': 60}}}]}}), ready('Deployment', 'scaled')],
    f'''
## Là gì

**HPA** tự đổi số replica theo tải. Phần trăm CPU tính trên **request**, nên Pod phải có `requests.cpu`, và cluster phải có **metrics-server** (lab đã cài khi Start).

```text
replicas mong muốn = replicas hiện tại x (mức dùng / mục tiêu)
```

## Lệnh và YAML mẫu

```bash
kubectl autoscale deployment scaled --min=2 --max=5 --cpu=60%
kubectl get hpa
kubectl describe hpa scaled
kubectl top pods
```

## Lỗi hay gặp

- `TARGETS <unknown>`: thiếu request hoặc metrics chưa có (chờ khoảng một phút).

## Mẹo thi

Phiên bản kubectl cũ dùng `--cpu-percent=60`. Xem [HPA]({K}tasks/run-application/horizontal-pod-autoscale/).
''')

ch.lesson('Chapter challenge', 20,
    'In `cka-d24`: create Deployment `final-sched` (image `nginx:1.27`, 2 replicas) that requests `50m` CPU, is limited to `64Mi` memory, runs only on nodes labelled `ch4-disk=ssd`, and is protected by PodDisruptionBudget `final-pdb` with `maxUnavailable: 1`. Label `cka-14d-worker` if it is not labelled yet.',
    'all requirements hold and both replicas run on the labelled node.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Assign Pods to nodes', ASSIGN)],
    'kubectl label node cka-14d-worker ch4-disk=ssd --overwrite\n' + apply('''
apiVersion: apps/v1
kind: Deployment
metadata:
  name: final-sched
spec:
  replicas: 2
  selector:
    matchLabels: {app: final-sched}
  template:
    metadata:
      labels: {app: final-sched}
    spec:
      nodeSelector: {ch4-disk: ssd}
      containers:
      - name: main
        image: nginx:1.27
        resources:
          requests: {cpu: 50m}
          limits: {memory: 64Mi}''', 'kubectl create pdb final-pdb --selector=app=final-sched --max-unavailable=1', rollout('final-sched')),
    [ready('Deployment', 'final-sched'), field('Deployment', 'final-sched', ['spec', 'replicas'], 2),
     resource('Deployment', 'final-sched', template({'nodeSelector': {'ch4-disk': 'ssd'}, 'containers': [{'resources': {'requests': {'cpu': '50m'}, 'limits': {'memory': '64Mi'}}}]})),
     field('PodDisruptionBudget', 'final-pdb', ['spec', 'maxUnavailable'], 1),
     field('PodDisruptionBudget', 'final-pdb', ['spec', 'selector', 'matchLabels', 'app'], 'final-sched'),
     field('Node', 'cka-14d-worker', ['metadata', 'labels', 'ch4-disk'], 'ssd')],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Cần làm | Từ khóa |
|---|---|
| Tài nguyên | `resources.requests/limits`, `set resources` |
| Chọn node | `nodeSelector`, `nodeAffinity` |
| Tách / gom Pod | `podAntiAffinity`, `topologySpreadConstraints` |
| Cấm / cho phép | `taint`, `tolerations` |
| Giới hạn namespace | ResourceQuota, LimitRange |
| Ưu tiên, bảo trì, tải | PriorityClass, PDB, HPA |

## Lỗi hay gặp

- Quên kiểm tra Pod nằm ở node nào: `get pods -o wide`.

## Mẹo thi

Xem [Assign Pods to Nodes]({ASSIGN}).
''')

ch.setup_before = f'''ensure_metrics_server
kubectl create namespace {QNS}
kubectl label namespace {QNS} app.kubernetes.io/part-of=cka-14day-practice --overwrite'''
ch.seed({'apiVersion': 'v1', 'kind': 'Pod', 'metadata': {'name': 'hog'},
         'spec': {'containers': [{'name': 'main', 'image': 'busybox:1.36',
                                  'command': ['sh', '-c', 'x=$(head -c 30000000 /dev/zero | tr "\\0" a); echo loaded; sleep 86400'],
                                  'resources': {'limits': {'memory': '16Mi'}}}]}},
        deployment('big', 2, {'cpu': '100'}), deployment('guarded', 3), deployment('scaled', 2, {'cpu': '50m'}))

if __name__ == '__main__':
    ch.write()
