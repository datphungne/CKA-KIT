"""Chapter 6: volumes, PV/PVC, StorageClass and StatefulSet."""
from builder import DOCS as K, Chapter, execs, field, ready, resource

ch = Chapter(6, 'Storage và StatefulSet')
PV = K + 'concepts/storage/persistent-volumes/'
SC = K + 'concepts/storage/storage-classes/'
STS = K + 'concepts/workloads/controllers/statefulset/'
NODE = 'cka-14d-worker'


def apply(manifest, *after):
    return "cat > /tmp/answer.yaml <<'EOF'\n" + manifest.strip() + '\nEOF\nkubectl apply -f /tmp/answer.yaml\n' + '\n'.join(after)


def wait(name):
    return f'kubectl wait --for=condition=Ready pod/{name} --timeout=180s'


def box_pod(name, claim, extra='', command='sleep 3600'):
    return f'''apiVersion: v1
kind: Pod
metadata:
  name: {name}
spec:
{extra}  containers:
  - name: main
    image: busybox:1.36
    command: ["sh", "-c", "{command}"]
    volumeMounts:
    - {{name: data, mountPath: /data}}
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: {claim}'''


def static_pv(name, size, cls, policy='Retain'):
    return f'''apiVersion: v1
kind: PersistentVolume
metadata:
  name: {name}
spec:
  capacity: {{storage: {size}}}
  accessModes: [ReadWriteOnce]
  persistentVolumeReclaimPolicy: {policy}
  storageClassName: {cls}
  hostPath: {{path: /opt/cka-ch6/{name}}}'''


def claim(name, size, cls):
    return f'''apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {name}
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: {cls}
  resources:
    requests: {{storage: {size}}}'''


def bound(name, volume):
    return field('PersistentVolumeClaim', name, ['spec', 'volumeName'], volume)


ch.lesson('Offer and claim a volume', 12,
    'Create PersistentVolume `ch6-pv` (200Mi, ReadWriteOnce, class `manual`, reclaim `Retain`, hostPath `/opt/cka-ch6/ch6-pv`) and PersistentVolumeClaim `data-claim` (200Mi, class `manual`).',
    '`data-claim` is Bound to `ch6-pv`.',
    'kubectl get pv,pvc',
    'Capacity, access mode and class must all be compatible.',
    [('Persistent volumes', PV)],
    apply(static_pv('ch6-pv', '200Mi', 'manual') + '\n---\n' + claim('data-claim', '200Mi', 'manual'),
          "kubectl wait --for=jsonpath='{.status.phase}'=Bound pvc/data-claim --timeout=120s"),
    [field('PersistentVolume', 'ch6-pv', ['spec', 'persistentVolumeReclaimPolicy'], 'Retain'),
     ready('PersistentVolumeClaim', 'data-claim'), bound('data-claim', 'ch6-pv')],
    f'''
## Là gì

Filesystem của container mất khi Pod bị xóa. Kubernetes tách hai vai:

- **PersistentVolume (PV)**: một phần dung lượng có thật, thuộc cluster.
- **PersistentVolumeClaim (PVC)**: yêu cầu của ứng dụng ("cho tôi 200Mi").

Pod dùng PVC (thuộc namespace), PVC gắn với một PV (thuộc cluster), PV trỏ tới đĩa thật.

## Lệnh và YAML mẫu

```yaml
kind: PersistentVolume
spec:
  capacity: {{storage: 200Mi}}
  accessModes: [ReadWriteOnce]
  persistentVolumeReclaimPolicy: Retain
  storageClassName: manual
  hostPath: {{path: /opt/cka-ch6/ch6-pv}}
---
kind: PersistentVolumeClaim
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: manual
  resources:
    requests: {{storage: 200Mi}}
```

| Access mode | Nghĩa |
|---|---|
| ReadWriteOnce | một **node** đọc ghi |
| ReadOnlyMany | nhiều node chỉ đọc |
| ReadWriteMany | nhiều node đọc ghi |
| ReadWriteOncePod | đúng một Pod |

Điều kiện ghép: cùng class, PV đủ dung lượng, có access mode được yêu cầu.

## Lỗi hay gặp

- PVC `Pending` vì lệch class hoặc dung lượng. Xem `kubectl describe pvc`.

## Mẹo thi

`hostPath` chỉ dùng cho lab. Copy YAML mẫu từ [Persistent Volumes]({PV}).
''')

ch.lesson('Data outlives the Pod', 12,
    f'Create Pod `writer` on node `{NODE}` mounting `data-claim` at `/data`, write `hello-ch6` into `/data/proof.txt`, delete the Pod, then create Pod `reader` on the same node with the same claim.',
    '`reader` can read `hello-ch6` from `/data/proof.txt`.',
    'kubectl exec reader -- cat /data/proof.txt',
    'Use `spec.nodeName` so both Pods land on the same node (the volume is a hostPath).',
    [('Using claims as volumes', PV + '#claims-as-volumes')],
    apply(box_pod('writer', 'data-claim', f'  nodeName: {NODE}\n'), wait('writer'),
          'kubectl exec writer -- sh -c "echo hello-ch6 > /data/proof.txt"', 'kubectl delete pod writer --grace-period=1')
    + '\n' + apply(box_pod('reader', 'data-claim', f'  nodeName: {NODE}\n'), wait('reader')),
    [ready('Pod', 'reader'), resource('Pod', 'reader', {'spec': {'volumes': [{'persistentVolumeClaim': {'claimName': 'data-claim'}}]}}),
     execs('reader', ['cat', '/data/proof.txt'], equals='hello-ch6')],
    f'''
## Là gì

Pod chỉ tham chiếu **tên claim**. Xóa Pod không xóa PVC, nên dữ liệu còn đó cho Pod sau.

## Lệnh và YAML mẫu

```yaml
spec:
  containers:
  - name: main
    volumeMounts:
    - {{name: data, mountPath: /data}}
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: data-claim
```

```bash
kubectl exec writer -- sh -c "echo hello > /data/proof.txt"
kubectl describe pod reader        # phần Volumes
```

- `volumes` là "lấy gì", `volumeMounts` là "gắn vào đâu".

## Lỗi hay gặp

- PVC ở namespace khác: Pod không thấy, đứng `Pending`.
- hostPath nằm trên từng node: Pod chạy node khác sẽ thấy thư mục trống.

## Mẹo thi

`echo ... > file` phải bọc trong `sh -c` để chạy **trong** container. Xem [Claims as volumes]({PV}#claims-as-volumes).
''')

ch.lesson('Volumes on demand', 10,
    'Create PVC `dyn-claim` (100Mi, class `standard`) and Pod `dyn-user` (image `busybox:1.36`) that mounts it at `/data`.',
    'a volume is provisioned automatically and the Pod is Ready.',
    'kubectl get sc,pvc,pv',
    'No PV to write yourself. With this class the claim binds only once a Pod uses it.',
    [('Dynamic provisioning', K + 'concepts/storage/dynamic-provisioning/')],
    apply(claim('dyn-claim', '100Mi', 'standard') + '\n---\n' + box_pod('dyn-user', 'dyn-claim'), wait('dyn-user')),
    [ready('Pod', 'dyn-user'), {'type': 'claim_provisioning', 'name': 'dyn-claim', 'class': 'standard', 'reclaim': 'Delete'}],
    f'''
## Là gì

Viết PV bằng tay không xuể. **StorageClass** khai báo một "nhà cung cấp"; khi có PVC, nó tự tạo PV. Đó là **dynamic provisioning**.

PVC ghi class `standard`, provisioner tạo một PV mới, rồi PVC thành `Bound`.

## Lệnh và YAML mẫu

```bash
kubectl get storageclass          # (default) là class dùng khi PVC không ghi
kubectl describe sc standard
```

```yaml
kind: PersistentVolumeClaim
spec:
  storageClassName: standard
  accessModes: [ReadWriteOnce]
  resources:
    requests: {{storage: 100Mi}}
```

## Lỗi hay gặp

- Tưởng PVC hỏng vì `Pending` khi chưa có Pod dùng: xem bài sau.
- `storageClassName: ""` nghĩa là **không** dynamic.

## Mẹo thi

Xem [Dynamic Provisioning]({K}concepts/storage/dynamic-provisioning/).
''')

ch.lesson('Waiting for the first consumer', 8,
    'PVC `waiting-claim` is `Pending`. Make it Bound without changing the claim.',
    'the claim is Bound and a Pod named `first-consumer` uses it.',
    'kubectl describe pvc waiting-claim',
    'Read the Events of the claim; it is not broken.',
    [('Volume binding mode', SC + '#volume-binding-mode')],
    apply(box_pod('first-consumer', 'waiting-claim'), wait('first-consumer')),
    [ready('PersistentVolumeClaim', 'waiting-claim'), ready('Pod', 'first-consumer'),
     resource('Pod', 'first-consumer', {'spec': {'volumes': [{'persistentVolumeClaim': {'claimName': 'waiting-claim'}}]}})],
    f'''
## Là gì

`volumeBindingMode` quyết định lúc nào tạo volume:

| Giá trị | Khi nào |
|---|---|
| `Immediate` | ngay khi có PVC |
| `WaitForFirstConsumer` | khi Pod đầu tiên dùng PVC được xếp node |

Chờ Pod để tạo đĩa **đúng node/zone** của Pod.

## Lệnh và YAML mẫu

```bash
kubectl describe pvc waiting-claim
# Events: waiting for first consumer to be created before binding
kubectl get sc standard -o jsonpath='{{.volumeBindingMode}}'
```

## Lỗi hay gặp

- Đi sửa PVC trong khi nó chỉ đang chờ.

## Mẹo thi

Đọc Events trước khi sửa. Xem [Volume binding mode]({SC}#volume-binding-mode).
''')

ch.lesson('Write your own StorageClass', 12,
    'Create StorageClass `ch6-retain` (provisioner `rancher.io/local-path`, reclaim `Retain`, binding `WaitForFirstConsumer`). Create PVC `keep-claim` (50Mi) of that class and Pod `keeper` using it.',
    'the provisioned volume is Retain and the Pod is Ready.',
    'kubectl get sc ch6-retain\nkubectl get pv',
    'Start from `kubectl get sc standard -o yaml`.',
    [('Storage classes', SC)],
    apply('''apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: ch6-retain
provisioner: rancher.io/local-path
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
---
''' + claim('keep-claim', '50Mi', 'ch6-retain') + '\n---\n' + box_pod('keeper', 'keep-claim'), wait('keeper')),
    [field('StorageClass', 'ch6-retain', ['reclaimPolicy'], 'Retain'), ready('Pod', 'keeper'),
     {'type': 'claim_provisioning', 'name': 'keep-claim', 'class': 'ch6-retain', 'reclaim': 'Retain'}],
    f'''
## Là gì

StorageClass gồm: **provisioner** (ai tạo đĩa), **parameters** (loại đĩa), **reclaimPolicy**, **volumeBindingMode**, **allowVolumeExpansion**.

## Lệnh và YAML mẫu

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: ch6-retain
  annotations:
    storageclass.kubernetes.io/is-default-class: "false"
provisioner: rancher.io/local-path
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: false
```

Mở rộng dung lượng: class cho phép (`allowVolumeExpansion: true`) thì chỉ cần tăng `storage` trong PVC. Provisioner của lab không hỗ trợ.

## Lỗi hay gặp

- StorageClass không có `spec`: các field nằm ở cấp cao nhất.
- Đổi provisioner hoặc reclaimPolicy của class đã có: không được.

## Mẹo thi

Copy từ class có sẵn rồi sửa. Xem [Storage Classes]({SC}).
''')

ch.lesson('Reuse a released volume', 12,
    'PV `ch6-released` is `Released`: its old claim is gone. Make it usable again and bind it with a new PVC `reused-claim` (100Mi, class `reuse`).',
    '`reused-claim` is Bound to `ch6-released`.',
    'kubectl get pv ch6-released -o yaml',
    'A Released PV still remembers its old claim in `spec.claimRef`.',
    [('Retain', PV + '#retain')],
    'kubectl patch pv ch6-released --type=json -p \'[{"op":"remove","path":"/spec/claimRef"}]\'\n'
    + apply(claim('reused-claim', '100Mi', 'reuse'), "kubectl wait --for=jsonpath='{.status.phase}'=Bound pvc/reused-claim --timeout=120s"),
    [ready('PersistentVolumeClaim', 'reused-claim'), bound('reused-claim', 'ch6-released')],
    f'''
## Là gì

Xóa PVC thì PV xử lý theo **reclaim policy**:

| Policy | Kết quả |
|---|---|
| `Delete` | xóa luôn PV và đĩa |
| `Retain` | giữ dữ liệu, PV thành `Released` |

PV `Released` không tự ghép lại cho claim mới, để tránh lộ dữ liệu cũ. Quản trị viên gỡ `claimRef` để trả nó về `Available`.

## Lệnh và YAML mẫu

```bash
kubectl get pv
kubectl patch pv ch6-released --type=json -p '[{{"op":"remove","path":"/spec/claimRef"}}]'
kubectl patch pv X -p '{{"spec":{{"persistentVolumeReclaimPolicy":"Retain"}}}}'
```

## Lỗi hay gặp

- Xóa PV rồi tạo lại khi chỉ cần gỡ `claimRef`.

## Mẹo thi

Đổi sang `Retain` **trước** khi xóa PVC quan trọng. Xem [Retain]({PV}#retain).
''')

ch.lesson('Debug a Pending claim', 10,
    'PVC `broken-claim` cannot bind to the volume `ch6-fix-pv` that was prepared for it. Fix the claim.',
    '`broken-claim` is Bound to `ch6-fix-pv`.',
    'kubectl get pv ch6-fix-pv\nkubectl describe pvc broken-claim',
    'Compare size, class and access mode. A claim spec cannot be edited: recreate it.',
    [('Persistent volumes', PV)],
    'kubectl delete pvc broken-claim\n' + apply(claim('broken-claim', '100Mi', 'manual-fix'),
          "kubectl wait --for=jsonpath='{.status.phase}'=Bound pvc/broken-claim --timeout=120s"),
    [ready('PersistentVolumeClaim', 'broken-claim'), bound('broken-claim', 'ch6-fix-pv')],
    f'''
## Là gì

PVC `Pending` với volume tĩnh gần như luôn do **không khớp**.

## Lệnh và YAML mẫu

```bash
kubectl get pv                          # CAPACITY, ACCESS MODES, CLASS, STATUS
kubectl describe pvc broken-claim       # Events
kubectl delete pvc broken-claim
kubectl apply -f claim.yaml
```

Danh sách kiểm tra:

1. `storageClassName` giống nhau?
2. PV đủ dung lượng?
3. PV có access mode được yêu cầu?
4. PV đang `Available`?

## Lỗi hay gặp

- `edit` PVC để đổi dung lượng hoặc class: bị từ chối.

## Mẹo thi

Đặt hai object cạnh nhau mà so. Xem [Persistent Volumes]({PV}).
''')

ch.lesson('Project several sources into one folder', 12,
    'Create ConfigMap `bundle-config` (`mode=fast`) and Secret `bundle-secret` (`token=t0k`). Create Pod `bundle` (`busybox:1.36`) with one **projected** volume at `/bundle` containing both, plus the Pod name as file `podname`.',
    'the three files are readable in `/bundle`.',
    'kubectl exec bundle -- ls /bundle',
    'A `projected` volume takes a list of `sources`; the Pod name comes from the downward API.',
    [('Projected volumes', K + 'concepts/storage/projected-volumes/')],
    'kubectl create configmap bundle-config --from-literal=mode=fast\nkubectl create secret generic bundle-secret --from-literal=token=t0k\n' + apply('''apiVersion: v1
kind: Pod
metadata:
  name: bundle
spec:
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep", "3600"]
    volumeMounts:
    - {name: all, mountPath: /bundle, readOnly: true}
  volumes:
  - name: all
    projected:
      sources:
      - configMap: {name: bundle-config}
      - secret: {name: bundle-secret}
      - downwardAPI:
          items:
          - {path: podname, fieldRef: {fieldPath: metadata.name}}''', wait('bundle')),
    [ready('Pod', 'bundle'), resource('Pod', 'bundle', {'spec': {'volumes': [{'projected': {'sources': [{'configMap': {'name': 'bundle-config'}}, {'secret': {'name': 'bundle-secret'}}]}}]}}),
     execs('bundle', ['cat', '/bundle/mode'], equals='fast'), execs('bundle', ['cat', '/bundle/token'], equals='t0k'),
     execs('bundle', ['cat', '/bundle/podname'], equals='bundle')],
    f'''
## Là gì

**Projected volume** gộp nhiều nguồn vào một thư mục: ConfigMap, Secret, **downward API** (thông tin của chính Pod) và token ServiceAccount.

## Lệnh và YAML mẫu

```yaml
  volumes:
  - name: all
    projected:
      sources:
      - configMap: {{name: bundle-config}}
      - secret: {{name: bundle-secret}}
      - downwardAPI:
          items:
          - path: podname
            fieldRef: {{fieldPath: metadata.name}}
```

Downward API cũng dùng được cho biến môi trường:

```yaml
    env:
    - name: NODE_NAME
      valueFrom:
        fieldRef: {{fieldPath: spec.nodeName}}
```

## Lỗi hay gặp

- Trong `projected`, Secret dùng `name`, còn volume `secret` thường dùng `secretName`.

## Mẹo thi

Xem [Projected Volumes]({K}concepts/storage/projected-volumes/).
''')

ch.lesson('StatefulSet with a volume per Pod', 15,
    'Create headless Service `db` and StatefulSet `db` (2 replicas, `busybox:1.36`, `sleep 3600`) whose `volumeClaimTemplates` give every Pod a 50Mi volume named `data` mounted at `/data`.',
    'Pods `db-0` and `db-1` are ready, each with its own bound claim.',
    'kubectl get sts,pods,pvc',
    'Claims are named `<template>-<statefulset>-<ordinal>`.',
    [('StatefulSets', STS)],
    apply('''apiVersion: v1
kind: Service
metadata:
  name: db
spec:
  clusterIP: None
  selector: {app: db}
  ports:
  - {port: 5432}
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: db
spec:
  serviceName: db
  replicas: 2
  selector:
    matchLabels: {app: db}
  template:
    metadata:
      labels: {app: db}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: main
        image: busybox:1.36
        command: ["sleep", "3600"]
        volumeMounts:
        - {name: data, mountPath: /data}
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests: {storage: 50Mi}''', 'kubectl rollout status statefulset/db --timeout=180s'),
    [field('Service', 'db', ['spec', 'clusterIP'], 'None'), ready('StatefulSet', 'db'), field('StatefulSet', 'db', ['spec', 'serviceName'], 'db'),
     ready('PersistentVolumeClaim', 'data-db-0'), ready('PersistentVolumeClaim', 'data-db-1')],
    f'''
## Là gì

Deployment coi các Pod như nhau. Database thì cần mỗi bản có **tên cố định** và **đĩa riêng**. **StatefulSet** cho: tên `db-0`, `db-1`; tạo lần lượt; mỗi Pod một PVC đi theo nó mãi; DNS riêng `db-0.db` qua headless Service.

## Lệnh và YAML mẫu

```yaml
apiVersion: apps/v1
kind: StatefulSet
spec:
  serviceName: db            # headless Service
  replicas: 2
  selector: ...
  template: ...
  volumeClaimTemplates:
  - metadata: {{name: data}}
    spec:
      accessModes: [ReadWriteOnce]
      resources:
        requests: {{storage: 50Mi}}
```

```bash
kubectl get sts,pods,pvc
kubectl scale statefulset db --replicas=1     # PVC của db-1 được giữ lại
```

## Lỗi hay gặp

- Quên headless Service: không có DNS riêng cho từng Pod.
- `volumeClaimTemplates` nằm ở `spec` của StatefulSet, không nằm trong `template`.

## Mẹo thi

Không có `create statefulset`, copy YAML từ [StatefulSets]({STS}).
''')

ch.lesson('Stable identity after deletion', 10,
    'Write `db-0-data` into `/data/id` of Pod `db-0`, delete the Pod and wait for it to return.',
    'the new `db-0` still has the file.',
    'kubectl exec db-0 -- cat /data/id',
    'The StatefulSet recreates the same name and re-attaches the same claim.',
    [('Stable storage', STS + '#stable-storage')],
    'kubectl exec db-0 -- sh -c "echo db-0-data > /data/id"\nkubectl delete pod db-0\n' + 'sleep 3\n' + wait('db-0'),
    [ready('StatefulSet', 'db'), execs('db-0', ['cat', '/data/id'], equals='db-0-data')],
    f'''
## Là gì

Xóa `db-0`, StatefulSet tạo lại Pod **cùng tên**, gắn lại **đúng PVC cũ**. IP có thể đổi, tên và dữ liệu thì không.

## Lệnh và YAML mẫu

```bash
kubectl exec db-0 -- sh -c "echo x > /data/id"
kubectl delete pod db-0
kubectl get pod db-0 -w
```

`updateStrategy.rollingUpdate.partition: 1` chỉ cập nhật Pod có số thứ tự từ 1 trở lên (canary cho StatefulSet).

## Lỗi hay gặp

- Xóa StatefulSet rồi tưởng đĩa cũng mất: PVC vẫn còn, phải xóa riêng.

## Mẹo thi

Xem [Stable Storage]({STS}#stable-storage).
''')

ch.lesson('Chapter challenge', 20,
    f'Create PV `ch6-final` (150Mi, class `final`, `Retain`, hostPath `/opt/cka-ch6/ch6-final`), PVC `final-claim` (150Mi), and Pod `final-writer` on node `{NODE}` that mounts it at `/data` and has `done` in `/data/result`.',
    'the claim is bound to that volume and the file holds `done`.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Persistent volumes', PV)],
    apply(static_pv('ch6-final', '150Mi', 'final') + '\n---\n' + claim('final-claim', '150Mi', 'final') + '\n---\n'
          + box_pod('final-writer', 'final-claim', f'  nodeName: {NODE}\n', 'echo done > /data/result; sleep 3600'), wait('final-writer'), 'sleep 2'),
    [field('PersistentVolume', 'ch6-final', ['spec', 'persistentVolumeReclaimPolicy'], 'Retain'), bound('final-claim', 'ch6-final'),
     ready('Pod', 'final-writer'), execs('final-writer', ['cat', '/data/result'], equals='done')],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Khái niệm | Nhớ |
|---|---|
| PV | cluster, `capacity`, `accessModes`, `reclaimPolicy` |
| PVC | namespace, `requests.storage`, `storageClassName` |
| StorageClass | `provisioner`, `reclaimPolicy`, `volumeBindingMode` |
| Pod | `volumes.persistentVolumeClaim.claimName` |
| StatefulSet | `volumeClaimTemplates`, headless Service |

## Lỗi hay gặp

- Lệch `storageClassName` giữa PV và PVC.

## Mẹo thi

Xem [Persistent Volumes]({PV}).
''')

ch.seed(claim('waiting-claim', '50Mi', 'standard'),
        static_pv('ch6-released', '100Mi', 'reuse') + '''
  claimRef:
    namespace: cka-d26
    name: old-claim
    uid: 00000000-0000-0000-0000-000000000000''',
        static_pv('ch6-fix-pv', '100Mi', 'manual-fix'), claim('broken-claim', '500Mi', 'manual-fix'))

if __name__ == '__main__':
    ch.write()
