"""Chapter 2: Deployments, ReplicaSets, rollouts and DaemonSets."""
from builder import DOCS as K, Chapter, field, has, ready, resource

ch = Chapter(2, 'Deployment, ReplicaSet, rollout')
DEPLOY = K + 'concepts/workloads/controllers/deployment/'


def deployment(name, image, replicas=2):
    return {'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': name},
            'spec': {'replicas': replicas, 'selector': {'matchLabels': {'app': name}},
                     'template': {'metadata': {'labels': {'app': name}},
                                  'spec': {'containers': [{'name': 'nginx', 'image': image}]}}}}


def image_is(name, image):
    return field('Deployment', name, ['spec', 'template', 'spec', 'containers', 0, 'image'], image)


ch.lesson('Create a Deployment', 8,
    'Create a Deployment named `frontend` with image `nginx:1.27` and 3 replicas.',
    'all 3 replicas are ready.',
    'kubectl get deploy,rs,pods -l app=frontend',
    '`kubectl create deployment` accepts --image and --replicas.',
    [('Deployments', DEPLOY)],
    'kubectl create deployment frontend --image=nginx:1.27 --replicas=3\nkubectl rollout status deployment/frontend --timeout=120s',
    [ready('Deployment', 'frontend'), field('Deployment', 'frontend', ['spec', 'replicas'], 3), image_is('frontend', 'nginx:1.27')],
    f'''
## Là gì

Pod bạn tạo ở Chương 1 chết là mất hẳn. **Deployment** giải quyết việc đó: bạn khai báo "tôi muốn 3 bản chạy image này", và controller giữ đúng như vậy.

Ba tầng lồng nhau: **Deployment** (khai báo image, số replica, cách cập nhật) tạo **ReplicaSet** (giữ đủ N Pod của một phiên bản), ReplicaSet tạo các **Pod**.

Bạn chỉ làm việc với Deployment; ReplicaSet và Pod do nó tạo ra. Ba tầng nối với nhau bằng **label selector** (bài 1.5).

## Lệnh và YAML mẫu

```bash
kubectl create deployment frontend --image=nginx:1.27 --replicas=3
kubectl get deploy,rs,pods
```

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: frontend      # phải khớp label trong template
  template:              # khuôn để tạo Pod, giống spec của Pod
    metadata:
      labels:
        app: frontend
    spec:
      containers:
      - name: nginx
        image: nginx:1.27
```

- `create deployment`: tạo nhanh, tự đặt label `app=<tên>`.
- Cột `READY 3/3`: số Pod sẵn sàng / số mong muốn.

## Lỗi hay gặp

- `selector` không khớp label trong `template`: API từ chối ngay.
- Dùng `kubectl run` để tạo Deployment: `run` chỉ tạo Pod.

## Mẹo thi

Sinh YAML: `kubectl create deployment x --image=nginx $do > d.yaml`. Chi tiết: [Deployments]({DEPLOY}).
''')

ch.lesson('Watch it heal itself', 8,
    'Deployment `healer` runs 3 Pods. Delete one of its Pods and watch a replacement appear. Then save the name of the ReplicaSet that owns the Pods to `answers/22-02-rs.txt`.',
    '`healer` is back to 3 ready replicas and the file names its ReplicaSet.',
    'kubectl get rs -l app=healer\ncat answers/22-02-rs.txt',
    'The ReplicaSet name is the Deployment name plus a hash. `kubectl get rs -l app=healer -o name`.',
    [('ReplicaSet', K + 'concepts/workloads/controllers/replicaset/')],
    'kubectl rollout status deployment/healer --timeout=120s\npod=$(kubectl get pods -l app=healer -o name | head -1)\nkubectl delete "$pod"\nkubectl rollout status deployment/healer --timeout=120s\nkubectl get rs -l app=healer -o name > answers/22-02-rs.txt',
    [ready('Deployment', 'healer'), has('22-02-rs.txt', 'healer-')],
    f'''
## Là gì

Controller chạy một vòng lặp: **so trạng thái mong muốn với trạng thái thật, rồi sửa cho khớp**. Xóa một Pod thì ReplicaSet thấy còn 2/3 và tạo thêm một Pod mới, tên mới, IP mới.

Ví dụ: bạn muốn 3 Pod, controller đếm được 2 thì tạo thêm 1; đếm đủ 3 thì không làm gì.

## Lệnh và YAML mẫu

```bash
kubectl get pods -w                      # mở ở một tab, rồi xóa Pod ở tab khác
kubectl delete pod <tên-pod>
kubectl get rs
kubectl describe rs <tên-rs>             # Events: SuccessfulCreate
kubectl get pod <tên-pod> -o jsonpath='{{.metadata.ownerReferences[0].name}}'
```

- Tên Pod: `<deployment>-<hash của template>-<5 ký tự ngẫu nhiên>`.
- `ownerReferences`: Pod ghi lại ai tạo ra nó.

## Lỗi hay gặp

- Muốn "tắt" ứng dụng mà đi xóa Pod: nó mọc lại. Phải scale về 0 hoặc xóa Deployment.
- Sửa trực tiếp một Pod của Deployment: thay đổi mất khi Pod bị tạo lại. Luôn sửa Deployment.

## Mẹo thi

Thấy Pod cứ mọc lại thì tìm chủ của nó: [ReplicaSet]({K}concepts/workloads/controllers/replicaset/).
''')

ch.lesson('Scale up and down', 6,
    'Deployment `api` runs 2 replicas. Scale it to 5.',
    '`api` has 5 ready replicas.',
    'kubectl get deploy api',
    '`kubectl scale deployment <name> --replicas=N`.',
    [('Scaling a Deployment', DEPLOY + '#scaling-a-deployment')],
    'kubectl scale deployment api --replicas=5\nkubectl rollout status deployment/api --timeout=120s',
    [ready('Deployment', 'api'), field('Deployment', 'api', ['spec', 'replicas'], 5)],
    f'''
## Là gì

Scale là đổi số bản sao. Template không đổi nên không có phiên bản mới, không có rollout: chỉ thêm hoặc bớt Pod.

## Lệnh và YAML mẫu

```bash
kubectl scale deployment api --replicas=5
kubectl scale deployment api --replicas=0
kubectl edit deployment api              # sửa spec.replicas
```

- `--replicas=0`: dừng ứng dụng nhưng giữ cấu hình.

## Lỗi hay gặp

- Scale ReplicaSet thay vì Deployment: Deployment sẽ kéo số lượng về lại.
- Scale xong không kiểm tra: Pod có thể đứng `Pending` vì thiếu tài nguyên (Chương 4).

## Mẹo thi

Một trong những câu nhanh nhất đề, làm trước lấy điểm. Xem [Scaling a Deployment]({DEPLOY}#scaling-a-deployment).
''')

ch.lesson('Roll out a new version', 10,
    'Deployment `store` runs `nginx:1.26`. Update it to `nginx:1.27` and record the reason in the annotation `kubernetes.io/change-cause` with the value `upgrade to 1.27`.',
    '`store` is fully updated to `nginx:1.27` and carries the annotation.',
    'kubectl rollout history deployment/store',
    '`kubectl set image deployment/<name> <container>=<image>`, then `kubectl annotate`.',
    [('Updating a Deployment', DEPLOY + '#updating-a-deployment')],
    'kubectl rollout status deployment/store --timeout=120s\nkubectl set image deployment/store nginx=nginx:1.27\nkubectl annotate deployment/store kubernetes.io/change-cause="upgrade to 1.27" --overwrite\nkubectl rollout status deployment/store --timeout=180s',
    [ready('Deployment', 'store'), image_is('store', 'nginx:1.27'),
     field('Deployment', 'store', ['metadata', 'annotations', 'kubernetes.io/change-cause'], 'upgrade to 1.27')],
    f'''
## Là gì

Đổi bất cứ thứ gì trong `spec.template` là tạo **phiên bản mới**. Deployment dựng ReplicaSet mới, tăng dần nó và giảm dần ReplicaSet cũ, nên ứng dụng không bị gián đoạn. Đó là **rolling update**.

ReplicaSet cũ giảm dần từ 3 về 0, trong khi ReplicaSet mới tăng dần từ 0 lên 3.

## Lệnh và YAML mẫu

```bash
kubectl set image deployment/store nginx=nginx:1.27
kubectl rollout status deployment/store
kubectl annotate deployment/store kubernetes.io/change-cause="upgrade to 1.27" --overwrite
kubectl rollout history deployment/store
kubectl get rs
```

- `nginx=nginx:1.27`: vế trái là **tên container**, vế phải là image.
- `rollout status`: chờ đến khi cập nhật xong.
- `change-cause`: ghi chú hiện trong `history`. **annotate** giống label nhưng để ghi thông tin, không dùng để lọc.

## Lỗi hay gặp

- Sai tên container: xem bằng `kubectl get deploy store -o yaml`.
- Coi như xong ngay sau `set image`: phải chờ `rollout status`.

## Mẹo thi

`scale` không tạo phiên bản mới, đổi image hoặc env thì có. Xem [Updating a Deployment]({DEPLOY}#updating-a-deployment).
''')

ch.lesson('Roll back a bad release', 10,
    'Deployment `catalog` was updated to an image that cannot be pulled. Return it to the previous working version.',
    '`catalog` is fully ready on `nginx:1.27`.',
    'kubectl rollout history deployment/catalog',
    '`kubectl rollout undo` goes back one revision.',
    [('Rolling back', DEPLOY + '#rolling-back-a-deployment')],
    'kubectl rollout undo deployment/catalog\nkubectl rollout status deployment/catalog --timeout=180s',
    [ready('Deployment', 'catalog'), image_is('catalog', 'nginx:1.27')],
    f'''
## Là gì

ReplicaSet cũ vẫn được giữ lại (scale về 0). Rollback chỉ là tăng nó lên lại, nên rất nhanh.

## Lệnh và YAML mẫu

```bash
kubectl rollout history deployment/catalog
kubectl rollout history deployment/catalog --revision=1
kubectl rollout undo deployment/catalog
kubectl rollout undo deployment/catalog --to-revision=1
```

- `history --revision=N`: xem image của một phiên bản cụ thể.
- `undo`: về phiên bản ngay trước.
- `spec.revisionHistoryLimit`: số ReplicaSet cũ được giữ, mặc định 10.

## Lỗi hay gặp

- Bản lỗi không làm sập cả ứng dụng: rolling update giữ Pod cũ chạy tiếp, nên dễ tưởng là ổn. Nhìn `READY` và `UP-TO-DATE`.

## Mẹo thi

Đề nói "roll back" thì dùng `undo`, đừng tự sửa image nếu không được yêu cầu. Xem [Rolling Back]({DEPLOY}#rolling-back-a-deployment).
''')

ch.lesson('Control the update strategy', 10,
    'Change Deployment `billing` so that a rolling update never has fewer than all replicas available (`maxUnavailable: 0`) and creates at most 1 extra Pod (`maxSurge: 1`).',
    'the strategy holds exactly those values and `billing` stays ready.',
    "kubectl get deploy billing -o jsonpath='{.spec.strategy}'",
    'Edit `spec.strategy.rollingUpdate`.',
    [('Strategy', DEPLOY + '#strategy')],
    "kubectl patch deployment billing --type=merge -p '{\"spec\":{\"strategy\":{\"type\":\"RollingUpdate\",\"rollingUpdate\":{\"maxSurge\":1,\"maxUnavailable\":0}}}}'\nkubectl rollout status deployment/billing --timeout=120s",
    [ready('Deployment', 'billing'), field('Deployment', 'billing', ['spec', 'strategy', 'rollingUpdate', 'maxSurge'], 1),
     field('Deployment', 'billing', ['spec', 'strategy', 'rollingUpdate', 'maxUnavailable'], 0)],
    f'''
## Là gì

Hai con số quyết định rolling update nhanh hay an toàn:

| Field | Ý nghĩa | Mặc định |
|---|---|---|
| `maxSurge` | được tạo **thêm** bao nhiêu Pod so với replicas | 25% |
| `maxUnavailable` | được **thiếu** bao nhiêu Pod sẵn sàng | 25% |

Kiểu còn lại là `Recreate`: xóa hết Pod cũ rồi mới tạo mới. Có downtime, dùng khi hai phiên bản không được chạy cùng lúc.

## Lệnh và YAML mẫu

```yaml
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
```

```bash
kubectl edit deployment billing
kubectl explain deployment.spec.strategy
```

- `maxUnavailable: 0`: Pod mới phải Ready thì Pod cũ mới bị xóa.

## Lỗi hay gặp

- Đặt cả hai bằng 0: API từ chối, vì không thể tiến bước nào.
- Đặt `type: Recreate` mà còn để `rollingUpdate`: bị từ chối.

## Mẹo thi

`kubectl explain` cho bạn đúng tên field khi quên. Xem [Strategy]({DEPLOY}#strategy).
''')

ch.lesson('Batch changes with pause and resume', 10,
    'On Deployment `gateway`, change the image to `nginx:1.27` and set environment variable `MODE=prod` so that both changes ship as **one** rollout.',
    '`gateway` is ready with both changes and is not paused.',
    'kubectl rollout history deployment/gateway',
    'Pause the rollout, make both changes, then resume.',
    [('Pausing and resuming', DEPLOY + '#pausing-and-resuming-a-deployment')],
    'kubectl rollout status deployment/gateway --timeout=120s\nkubectl rollout pause deployment/gateway\nkubectl set image deployment/gateway nginx=nginx:1.27\nkubectl set env deployment/gateway MODE=prod\nkubectl rollout resume deployment/gateway\nkubectl rollout status deployment/gateway --timeout=180s',
    [ready('Deployment', 'gateway'), image_is('gateway', 'nginx:1.27'),
     resource('Deployment', 'gateway', {'spec': {'template': {'spec': {'containers': [{'env': [{'name': 'MODE', 'value': 'prod'}]}]}}}}),
     {'type': 'missing_field', 'kind': 'Deployment', 'name': 'gateway', 'path': ['spec', 'paused']},
     field('Deployment', 'gateway', ['metadata', 'annotations', 'deployment.kubernetes.io/revision'], '2')],
    f'''
## Là gì

Mỗi lần sửa template là một rollout. Sửa hai thứ liên tiếp thì có hai rollout. **Pause** để gom lại: sửa thoải mái, **resume** mới triển khai một lần.

## Lệnh và YAML mẫu

```bash
kubectl rollout pause deployment/gateway
kubectl set image deployment/gateway nginx=nginx:1.27
kubectl set env deployment/gateway MODE=prod
kubectl rollout resume deployment/gateway
kubectl rollout restart deployment/gateway     # tạo lại Pod, không đổi gì
```

- `set env KEY=VALUE`: thêm hoặc đổi biến môi trường; `KEY-` để gỡ.
- `restart`: hữu ích khi cần Pod đọc lại cấu hình (Chương 3).

## Lỗi hay gặp

- Quên `resume`: mọi thay đổi nằm im, `rollout status` báo đang chờ.

## Mẹo thi

Nếu kết quả không đổi gì, kiểm tra `spec.paused` trước. Xem [Pausing and Resuming]({DEPLOY}#pausing-and-resuming-a-deployment).
''')

ch.lesson('Unstick a rollout', 10,
    'The latest rollout of Deployment `search` never finishes. Find the cause and fix it, keeping the new image `nginx:1.27`.',
    'every replica of `search` is updated and ready on `nginx:1.27`.',
    'kubectl rollout status deployment/search',
    'Look at the new Pods and their Events. The image is fine; something else in the template is not.',
    [('Deployment status', DEPLOY + '#deployment-status'), ('Debug Pods', K + 'tasks/debug/debug-application/debug-pods/')],
    'kubectl patch deployment search --type=json -p \'[{"op":"remove","path":"/spec/template/spec/containers/0/command"}]\'\nkubectl rollout status deployment/search --timeout=180s',
    [ready('Deployment', 'search'), image_is('search', 'nginx:1.27'),
     {'type': 'missing_field', 'kind': 'Deployment', 'name': 'search', 'path': ['spec', 'template', 'spec', 'containers', 0, 'command']}],
    f'''
## Là gì

Rollout kẹt khi Pod mới không bao giờ Ready. Rolling update dừng lại giữa chừng: Pod cũ còn phục vụ, Pod mới lỗi. Sau `progressDeadlineSeconds` (mặc định 600 giây) Deployment báo `ProgressDeadlineExceeded`.

## Lệnh và YAML mẫu

```bash
kubectl rollout status deployment/search
kubectl get pods -l app=search
kubectl describe pod <pod mới>
kubectl logs <pod mới> --previous
kubectl get rs -l app=search
kubectl edit deployment search
```

- Cách phân biệt Pod mới với Pod cũ: hash trong tên khác nhau, `AGE` nhỏ hơn.
- Áp dụng lại quy trình Chương 1: `get` → `describe` → Events → `logs`.

## Lỗi hay gặp

- Sửa Pod thay vì sửa Deployment: Pod mới tạo ra vẫn lỗi.
- `undo` khi đề yêu cầu giữ image mới.

## Mẹo thi

Image đúng mà vẫn crash thì xem `command`, `args`, `env` trong template. Xem [Deployment Status]({DEPLOY}#deployment-status).
''')

ch.lesson('One Pod per node with a DaemonSet', 10,
    'Create a DaemonSet named `node-agent` (image `busybox:1.36`, command `sleep 3600`) that runs one Pod on **every** node, including the control plane.',
    'the DaemonSet has a ready Pod on all 3 nodes.',
    'kubectl get ds node-agent\nkubectl get pods -l app=node-agent -o wide',
    'There is no `kubectl create daemonset`: start from a Deployment YAML. The control plane has a taint, so add a toleration.',
    [('DaemonSet', K + 'concepts/workloads/controllers/daemonset/')],
    '''cat > /tmp/ds.yaml <<'EOF'
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-agent
spec:
  selector:
    matchLabels: {app: node-agent}
  template:
    metadata:
      labels: {app: node-agent}
    spec:
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      containers:
      - name: agent
        image: busybox:1.36
        command: ["sleep", "3600"]
EOF
kubectl apply -f /tmp/ds.yaml
kubectl rollout status daemonset/node-agent --timeout=180s''',
    [field('DaemonSet', 'node-agent', ['status', 'numberReady'], 3),
     resource('DaemonSet', 'node-agent', {'spec': {'template': {'spec': {'containers': [{'image': 'busybox:1.36'}]}}}})],
    f'''
## Là gì

**DaemonSet** chạy đúng một Pod trên mỗi node: agent thu log, giám sát, mạng (`kube-proxy` và Calico chính là DaemonSet). Không có `replicas`: số Pod bằng số node phù hợp.

Control plane có **taint** `node-role.kubernetes.io/control-plane:NoSchedule`, nghĩa là "không nhận Pod thường". Muốn chạy ở đó, Pod cần **toleration** tương ứng (học kỹ ở Chương 4).

## Lệnh và YAML mẫu

```yaml
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: node-agent
spec:
  selector:
    matchLabels: {{app: node-agent}}
  template:
    metadata:
      labels: {{app: node-agent}}
    spec:
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      containers:
      - name: agent
        image: busybox:1.36
        command: ["sleep", "3600"]
```

Mẹo tạo nhanh: `kubectl create deployment x --image=busybox $do > ds.yaml`, rồi đổi `kind: DaemonSet`, xóa `replicas` và `strategy`.

```bash
kubectl get ds -A
kubectl rollout status daemonset/node-agent
```

## Lỗi hay gặp

- Chỉ có 2 Pod thay vì 3: thiếu toleration cho control plane.
- Để nguyên `replicas` sau khi đổi kind: API từ chối.

## Mẹo thi

Trang [DaemonSet]({K}concepts/workloads/controllers/daemonset/) có sẵn YAML mẫu để copy.
''')

ch.lesson('Chapter challenge', 15,
    'In `cka-d22`: 1) create Deployment `shop` with image `nginx:1.26` and 4 replicas, strategy `maxSurge: 2`, `maxUnavailable: 1`. 2) Update it to `nginx:1.27`. 3) Deployment `legacy` has a broken release: roll it back. 4) Scale `legacy` to 3.',
    'all four requirements hold at the same time.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Deployments', DEPLOY)],
    '''kubectl create deployment shop --image=nginx:1.26 --replicas=4
kubectl patch deployment shop --type=merge -p '{"spec":{"strategy":{"rollingUpdate":{"maxSurge":2,"maxUnavailable":1}}}}'
kubectl rollout status deployment/shop --timeout=180s
kubectl set image deployment/shop nginx=nginx:1.27
kubectl rollout undo deployment/legacy
kubectl scale deployment legacy --replicas=3
kubectl rollout status deployment/shop --timeout=180s
kubectl rollout status deployment/legacy --timeout=180s''',
    [ready('Deployment', 'shop'), field('Deployment', 'shop', ['spec', 'replicas'], 4), image_is('shop', 'nginx:1.27'),
     field('Deployment', 'shop', ['spec', 'strategy', 'rollingUpdate', 'maxSurge'], 2),
     field('Deployment', 'shop', ['spec', 'strategy', 'rollingUpdate', 'maxUnavailable'], 1),
     ready('Deployment', 'legacy'), image_is('legacy', 'nginx:1.27'), field('Deployment', 'legacy', ['spec', 'replicas'], 3)],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Cần làm | Lệnh |
|---|---|
| Tạo | `create deployment X --image=... --replicas=N` |
| Scale | `scale deployment X --replicas=N` |
| Cập nhật | `set image deployment/X container=image`, `set env` |
| Theo dõi | `rollout status`, `rollout history` |
| Quay lại | `rollout undo` |
| Gom thay đổi | `rollout pause` / `resume` |
| Chiến lược | `spec.strategy.rollingUpdate` |
| Mỗi node một Pod | DaemonSet |

## Lỗi hay gặp

- Không chờ `rollout status` rồi đã làm câu khác, lỗi còn nằm lại.

## Mẹo thi

Mở sẵn trang [Deployments]({DEPLOY}): mọi ví dụ cần thiết đều nằm ở đó.
''')

ch.seed(deployment('healer', 'nginx:1.27', 3), deployment('api', 'nginx:1.27', 2), deployment('store', 'nginx:1.26', 3),
        deployment('billing', 'nginx:1.27', 3), deployment('gateway', 'nginx:1.26', 2))
# A working first revision, then a broken second one, so that rollback has somewhere to go.
BROKEN = '''wait_rollout catalog; wait_rollout legacy; wait_rollout search
kubectl -n "$NS" set image deployment/catalog nginx=nginx:1.27-missing
kubectl -n "$NS" set image deployment/legacy nginx=nginx:1.27-missing
kubectl -n "$NS" patch deployment search --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/image","value":"nginx:1.27"},{"op":"add","path":"/spec/template/spec/containers/0/command","value":["sh","-c","echo bad start command; exit 1"]}]\''''
ch.setup_after = BROKEN
ch.seed(deployment('catalog', 'nginx:1.27', 3), deployment('legacy', 'nginx:1.27', 2), deployment('search', 'nginx:1.26', 3))

if __name__ == '__main__':
    ch.write()
