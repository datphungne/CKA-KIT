"""Chapter 9: Helm, Kustomize, CRDs, operators and the runtime interfaces."""
from builder import DOCS as K, Chapter, field, has, ready, resource

ch = Chapter(9, 'Helm, Kustomize, CRD và Operator')
HELM = 'https://helm.sh/docs/'
KZ = K + 'tasks/manage-kubernetes-objects/kustomization/'
CRD = K + 'tasks/extend-kubernetes/custom-resources/custom-resource-definitions/'
OP = K + 'concepts/extend-kubernetes/operator/'
EXT = K + 'concepts/extend-kubernetes/'
W1 = 'cka-14d-worker'


def cat(path, text):
    return f"cat > {path} <<'EOF'\n{text.strip()}\nEOF\n"


def release(name, revision):
    return field('Secret', f'sh.helm.release.v1.{name}.v{revision}', ['type'], 'helm.sh/release.v1')


ch.lesson('Install a chart', 12,
    'Install the chart in `charts/mini-web` as release `site`.',
    'release `site` exists and its Deployment `mini-web` is ready.',
    'helm list\nkubectl get deploy mini-web',
    '`helm install <release> <chart directory>`.',
    [('Using Helm', HELM + 'intro/using_helm/')],
    'helm install site charts/mini-web\nkubectl rollout status deployment/mini-web --timeout=180s',
    [release('site', 1), ready('Deployment', 'mini-web')],
    f'''
## Là gì

Một ứng dụng thật gồm nhiều file YAML. **Helm** đóng gói chúng thành **chart** (template + giá trị mặc định). Mỗi lần cài là một **release**; mỗi lần đổi là một **revision**.

`helm install` ghép chart với values thành một **release** (revision 1) và tạo các object trong cluster.

## Lệnh và YAML mẫu

```bash
helm repo add <tên> <url> && helm repo update     # chart từ xa
helm search repo nginx
helm show values charts/mini-web
helm install site charts/mini-web
helm list
helm status site
```

```text
mini-web/
  Chart.yaml          # tên, phiên bản
  values.yaml         # giá trị mặc định
  templates/          # YAML có chỗ trống {{{{ .Values.x }}}}
```

## Lỗi hay gặp

- Quên tên release: `helm install charts/mini-web` là sai.
- Cài vào sai namespace: thêm `-n <ns>` (và `--create-namespace`).

## Mẹo thi

Trang [helm.sh]({HELM}) được mở trong phòng thi. Xem [Using Helm]({HELM}intro/using_helm/).
''')

ch.lesson('Upgrade with new values', 10,
    'Upgrade release `site` so that it runs **3** replicas, then save the values of revision 2 to `answers/29-02-values.txt`.',
    'revision 2 exists and its values show 3 replicas.',
    'helm list\nhelm get values site',
    '`helm upgrade` with `--set`. The value name is in `values.yaml`.',
    [('helm upgrade', HELM + 'helm/helm_upgrade/')],
    'helm upgrade site charts/mini-web --set replicaCount=3\nkubectl rollout status deployment/mini-web --timeout=180s\nhelm get values site --revision 2 > answers/29-02-values.txt',
    [release('site', 2), has('29-02-values.txt', 'replicaCount: 3')],
    f'''
## Là gì

Muốn đổi cấu hình thì đổi **values** rồi `upgrade`, không sửa object bằng tay (lần upgrade sau sẽ ghi đè).

## Lệnh và YAML mẫu

```bash
helm upgrade site charts/mini-web --set replicaCount=3
helm upgrade site charts/mini-web -f my-values.yaml
helm upgrade --install site charts/mini-web     # cài nếu chưa có
helm get values site
helm get manifest site
```

## Lỗi hay gặp

- Upgrade lần sau quên `--set` cũ: giá trị quay về mặc định (dùng `--reuse-values` để giữ).

## Mẹo thi

Xem [helm upgrade]({HELM}helm/helm_upgrade/).
''')

ch.lesson('Roll a release back', 8,
    'Roll release `site` back to revision **1**, then save the manifest of the new revision 3 to `answers/29-03-manifest.yaml`.',
    'revision 3 exists and its manifest has 1 replica.',
    'helm history site',
    '`helm rollback <release> <revision>`.',
    [('helm rollback', HELM + 'helm/helm_rollback/')],
    'helm rollback site 1\nkubectl rollout status deployment/mini-web --timeout=180s\nhelm get manifest site --revision 3 > answers/29-03-manifest.yaml',
    [release('site', 3), has('29-03-manifest.yaml', 'replicas: 1')],
    f'''
## Là gì

Helm giữ lịch sử mọi revision (trong Secret của namespace). Rollback tạo **revision mới** giống cấu hình cũ.

## Lệnh và YAML mẫu

```bash
helm history site
helm rollback site 1
helm uninstall site
```

## Lỗi hay gặp

- Nghĩ rollback về 1 thì revision hiện tại là 1: thực ra là số mới nhất.

## Mẹo thi

Xem [helm rollback]({HELM}helm/helm_rollback/).
''')

ch.lesson('Read the release history', 6,
    'Save the history of release `site` to `answers/29-04-history.txt`.',
    'the file shows the deployed and superseded revisions.',
    'cat answers/29-04-history.txt',
    'One helm subcommand prints it.',
    [('helm history', HELM + 'helm/helm_history/')],
    'helm history site > answers/29-04-history.txt',
    [has('29-04-history.txt', 'REVISION', words=['superseded', 'deployed'])],
    f'''
## Là gì

`history` trả lời "đã đổi gì, lúc nào, revision nào đang chạy". Xem trước khi rollback.

## Lệnh và YAML mẫu

```bash
helm history site
helm get values site --revision 2
helm list -A                       # release ở mọi namespace
```

## Lỗi hay gặp

- `helm list` không thấy release vì đang ở namespace khác: dùng `-A`.

## Mẹo thi

Xem [helm history]({HELM}helm/helm_history/).
''')

ch.lesson('Render without installing', 8,
    'Render `charts/mini-web` with image tag `1.26`, **without installing it**, into `answers/29-05-rendered.yaml`.',
    'the file is a Deployment using `nginx:1.26`.',
    'cat answers/29-05-rendered.yaml',
    '`helm template`.',
    [('helm template', HELM + 'helm/helm_template/')],
    'helm template preview charts/mini-web --set image.tag=1.26 > answers/29-05-rendered.yaml',
    [has('29-05-rendered.yaml', 'kind: Deployment', 'nginx:1.26')],
    f'''
## Là gì

`helm template` sinh YAML từ chart mà không đụng cluster. Dùng để kiểm tra, hoặc lấy manifest rồi `kubectl apply`.

## Lệnh và YAML mẫu

```bash
helm template preview charts/mini-web --set image.tag=1.26 > out.yaml
helm install site charts/mini-web --dry-run
helm template x <chart> --set installCRDs=false     # ví dụ: bỏ CRD khi render
```

## Lỗi hay gặp

- Đề nói "do not install" mà dùng `helm install`.

## Mẹo thi

Xem [helm template]({HELM}helm/helm_template/).
''')

ch.lesson('Your own Kustomize overlay', 15,
    'Create an overlay in `materials/kustomize/overlays/ch9` on top of `../../base`: namespace `cka-d29`, name prefix `prod-`, **2** replicas, image tag `1.27`. Apply it.',
    'Deployment `prod-overlay-web` has 2 ready replicas of `nginx:1.27`.',
    'kubectl kustomize materials/kustomize/overlays/ch9\nkubectl get deploy prod-overlay-web',
    'A `kustomization.yaml` with `resources`, `namespace`, `namePrefix`, `replicas` and `images`.',
    [('Kustomize', KZ)],
    'mkdir -p materials/kustomize/overlays/ch9\n' + cat('materials/kustomize/overlays/ch9/kustomization.yaml', '''
resources:
- ../../base
namespace: cka-d29
namePrefix: prod-
replicas:
- name: overlay-web
  count: 2
images:
- name: nginx
  newTag: "1.27"''') + 'kubectl apply -k materials/kustomize/overlays/ch9\nkubectl rollout status deployment/prod-overlay-web --timeout=180s',
    [field('Deployment', 'prod-overlay-web', ['spec', 'replicas'], 2), ready('Deployment', 'prod-overlay-web'),
     resource('Deployment', 'prod-overlay-web', {'spec': {'template': {'spec': {'containers': [{'image': 'nginx:1.27'}]}}}})],
    f'''
## Là gì

**Kustomize** tùy biến YAML **không dùng template**: giữ một bản `base`, mỗi môi trường là một `overlay` chỉ ghi phần khác. Có sẵn trong `kubectl`.

```text
base/ (deployment.yaml, kustomization.yaml)
overlays/ch9/kustomization.yaml   (resources: ../../base)
```

## Lệnh và YAML mẫu

```yaml
resources:
- ../../base
namespace: cka-d29
namePrefix: prod-
replicas:
- name: overlay-web      # tên TRƯỚC khi thêm prefix
  count: 2
images:
- name: nginx
  newTag: "1.27"
```

```bash
kubectl kustomize overlays/ch9     # xem kết quả
kubectl apply -k overlays/ch9      # áp dụng
kubectl delete -k overlays/ch9
```

## Lỗi hay gặp

- Dùng `-f` thay vì `-k`.
- `newTag` không để trong ngoặc kép, YAML hiểu thành số.

## Mẹo thi

Xem [Kustomize]({KZ}).
''')

ch.lesson('Generate and patch with Kustomize', 12,
    'In a new directory `kz9`, write a `kustomization.yaml` that **generates** ConfigMap `app-settings` (`color=green`, no name hash) and adds label `team=web` to it. Apply it.',
    'ConfigMap `app-settings` exists with that value and label.',
    'kubectl get cm app-settings -o yaml',
    '`configMapGenerator`, `generatorOptions` and `labels` (or `commonLabels`).',
    [('configMapGenerator', KZ + '#configmapgenerator')],
    'mkdir -p kz9\n' + cat('kz9/kustomization.yaml', '''
configMapGenerator:
- name: app-settings
  literals:
  - color=green
generatorOptions:
  disableNameSuffixHash: true
labels:
- pairs:
    team: web''') + 'kubectl apply -k kz9',
    [field('ConfigMap', 'app-settings', ['data', 'color'], 'green'), field('ConfigMap', 'app-settings', ['metadata', 'labels', 'team'], 'web')],
    f'''
## Là gì

`configMapGenerator`/`secretGenerator` tạo object từ literal hoặc file. Mặc định tên có **hậu tố băm** theo nội dung: nội dung đổi thì tên đổi, Deployment tham chiếu tới nó tự rollout.

## Lệnh và YAML mẫu

```yaml
configMapGenerator:
- name: app-settings
  literals: [color=green]
generatorOptions:
  disableNameSuffixHash: true
labels:
- pairs: {{team: web}}
patches:
- target: {{kind: Deployment, name: overlay-web}}
  patch: |-
    - op: replace
      path: /spec/replicas
      value: 3
```

## Lỗi hay gặp

- Đi tìm `app-settings` mà tên thật là `app-settings-7g8h...`.

## Mẹo thi

Xem [configMapGenerator]({KZ}#configmapgenerator).
''')

ch.lesson('Define your own resource type', 15,
    'Create CRD `backups.ch9.cka.io` (group `ch9.cka.io`, version `v1`, kind `Backup`, namespaced) whose `spec` has a string `schedule` and an integer `keep`. Then create a `Backup` named `nightly` with schedule `0 2 * * *` and keep `7`.',
    'the CRD is established and `nightly` exists.',
    'kubectl get crd backups.ch9.cka.io\nkubectl get backups.ch9.cka.io',
    'Copy the example on the CRD documentation page and cut it down.',
    [('CustomResourceDefinitions', CRD)],
    cat('/tmp/crd.yaml', '''
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: backups.ch9.cka.io
spec:
  group: ch9.cka.io
  scope: Namespaced
  names:
    plural: backups
    singular: backup
    kind: Backup
  versions:
  - name: v1
    served: true
    storage: true
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              schedule: {type: string}
              keep: {type: integer}''') + 'kubectl apply -f /tmp/crd.yaml\nkubectl wait --for=condition=Established crd/backups.ch9.cka.io --timeout=60s\n'
    + cat('/tmp/nightly.yaml', '''
apiVersion: ch9.cka.io/v1
kind: Backup
metadata:
  name: nightly
spec:
  schedule: "0 2 * * *"
  keep: 7''') + 'sleep 3\nkubectl apply -f /tmp/nightly.yaml',
    [resource('CustomResourceDefinition', 'backups.ch9.cka.io', {'spec': {'group': 'ch9.cka.io', 'scope': 'Namespaced', 'names': {'kind': 'Backup'}}}),
     field('backups.ch9.cka.io', 'nightly', ['spec', 'keep'], 7), field('backups.ch9.cka.io', 'nightly', ['spec', 'schedule'], '0 2 * * *')],
    f'''
## Là gì

**CRD** (CustomResourceDefinition) dạy API server một loại object mới. Sau đó bạn `get`, `apply`, `delete` nó như Pod. CRD chỉ **lưu dữ liệu**; muốn có hành động thì cần controller.

## Lệnh và YAML mẫu

```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: backups.ch9.cka.io          # = <plural>.<group>
spec:
  group: ch9.cka.io
  scope: Namespaced
  names: {{plural: backups, singular: backup, kind: Backup}}
  versions:
  - name: v1
    served: true
    storage: true
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              schedule: {{type: string}}
              keep: {{type: integer}}
```

## Lỗi hay gặp

- `metadata.name` không đúng dạng `plural.group`.
- Thiếu `schema`: bắt buộc ở `v1`.

## Mẹo thi

Xem [CRD]({CRD}).
''')

ch.lesson('Explore a custom API', 8,
    'Save the documentation of the field `spec` of your `Backup` type to `answers/29-09-explain.txt`, without opening the CRD YAML.',
    'the file lists the fields `schedule` and `keep`.',
    'cat answers/29-09-explain.txt',
    '`kubectl explain` works for custom resources too.',
    [('CustomResourceDefinitions', CRD)],
    'sleep 5\nkubectl explain backups.ch9.cka.io.spec > answers/29-09-explain.txt\ncat answers/29-09-explain.txt',
    [has('29-09-explain.txt', 'schedule', 'keep', 'ch9.cka.io')],
    f'''
## Là gì

Schema trong CRD cũng là tài liệu: `kubectl explain` đọc được. Gặp operator lạ, đây là cách nhanh nhất biết điền gì.

## Lệnh và YAML mẫu

```bash
kubectl get crd
kubectl api-resources --api-group=ch9.cka.io
kubectl explain backups.ch9.cka.io.spec
kubectl explain deployment.spec.strategy --recursive
```

## Lỗi hay gặp

- Vừa tạo CRD đã `explain` ngay: đợi vài giây cho API cập nhật.

## Mẹo thi

`explain` là tài liệu offline, dùng thường xuyên. Xem [CRD]({CRD}).
''')

ch.lesson('Install an operator', 12,
    'Install the chart `charts/training-operator` as release `ops`.',
    'the controller Deployment `web-operator` is ready and the `WebApp` type exists.',
    'helm list\nkubectl get deploy web-operator\nkubectl get crd webapps.training.cka.io',
    'It is an ordinary chart; it brings a CRD, RBAC and a controller.',
    [('Operator pattern', OP)],
    'helm install ops charts/training-operator\nkubectl wait --for=condition=Established crd/webapps.training.cka.io --timeout=60s\nkubectl rollout status deployment/web-operator --timeout=180s',
    [release('ops', 1), ready('Deployment', 'web-operator'),
     resource('CustomResourceDefinition', 'webapps.training.cka.io', {'spec': {'group': 'training.cka.io'}})],
    f'''
## Là gì

**Operator** = CRD + **controller**. Controller chạy vòng lặp: đọc trạng thái mong muốn trong custom resource, tạo/sửa object thật cho khớp.

Bạn viết một `WebApp`; `web-operator` đọc nó rồi tạo Deployment, ConfigMap và Service.

## Lệnh và YAML mẫu

```bash
helm install ops charts/training-operator
kubectl get crd
kubectl get sa,role,rolebinding        # quyền của controller
kubectl logs deploy/web-operator
```

Nhiều operator ngoài thực tế cài bằng một file: `kubectl apply -f <url>`.

## Lỗi hay gặp

- Controller thiếu quyền RBAC: CR tạo được nhưng không có gì xảy ra. Xem log controller.

## Mẹo thi

Xem [Operator pattern]({OP}).
''')

ch.lesson('Let the operator work', 12,
    'Create a `WebApp` named `shop` (`training.cka.io/v1`) with message `hello shop` and **2** replicas.',
    'the operator creates a ready Deployment `shop` and reports `Ready`.',
    'kubectl get webapps,deploy,svc',
    '`kubectl explain webapps.spec` shows the two fields.',
    [('Operator pattern', OP)],
    cat('/tmp/shop.yaml', '''
apiVersion: training.cka.io/v1
kind: WebApp
metadata:
  name: shop
spec:
  message: hello shop
  replicas: 2''') + "kubectl apply -f /tmp/shop.yaml\nkubectl wait --for=condition=Ready webapp/shop --timeout=180s",
    [{'type': 'operator_child', 'name': 'shop', 'replicas': 2}],
    f'''
## Là gì

Bạn chỉ khai báo `WebApp`; controller lo phần còn lại, và **ghi trạng thái** vào `status`. Object con có `ownerReferences` trỏ về `WebApp`, nên xóa `WebApp` thì con bị dọn theo.

## Lệnh và YAML mẫu

```yaml
apiVersion: training.cka.io/v1
kind: WebApp
metadata:
  name: shop
spec:
  message: hello shop
  replicas: 2
```

```bash
kubectl get webapp shop -o yaml                      # xem status
kubectl get deploy shop -o jsonpath='{{.metadata.ownerReferences[0].kind}}'
```

## Lỗi hay gặp

- Sửa thẳng Deployment `shop`: controller sửa ngược lại. Sửa ở `WebApp`.

## Mẹo thi

Xem [Operator pattern]({OP}).
''')

ch.lesson('Runtime and network plugins', 10,
    f'Record the container runtime of node `{W1}` in `answers/29-12-cri.txt`, and the name of the CNI configuration file(s) in `/etc/cni/net.d` on that node in `answers/29-12-cni.txt`.',
    'the files show the runtime with its version and the CNI config.',
    'cat answers/29-12-cri.txt answers/29-12-cni.txt',
    'The runtime is in `status.nodeInfo`. The CNI file needs a shell on the node (`kubectl debug node/...`).',
    [('Network plugins', EXT + 'compute-storage-net/network-plugins/'), ('CRI', K + 'concepts/containers/cri/')],
    f"""kubectl get node {W1} -o jsonpath='{{.status.nodeInfo.containerRuntimeVersion}}' > answers/29-12-cri.txt
out=$(kubectl debug node/{W1} --profile=sysadmin --image=busybox:1.36 -- chroot /host ls /etc/cni/net.d 2>&1)
p=$(echo "$out" | grep -o 'node-debugger-[a-z0-9-]*' | head -1)
kubectl wait --for=jsonpath='{{.status.phase}}'=Succeeded pod/$p --timeout=120s
kubectl logs $p > answers/29-12-cni.txt
kubectl delete pod $p --wait=false""",
    [has('29-12-cri.txt', 'containerd://'), has('29-12-cni.txt', '.conflist', 'calico')],
    f'''
## Là gì

Kubernetes tách ba phần qua giao diện chuẩn, để thay được nhà cung cấp:

| Giao diện | Lo việc | Trong lab | Cấu hình |
|---|---|---|---|
| **CRI** | chạy container | containerd | `/etc/crictl.yaml` |
| **CNI** | mạng cho Pod | Calico | `/etc/cni/net.d/` |
| **CSI** | volume | local-path (không phải CSI) | StorageClass, `csidrivers` |

## Lệnh và YAML mẫu

```bash
kubectl get nodes -o wide                 # cột CONTAINER-RUNTIME
crictl ps                                  # trên node
ls /etc/cni/net.d /opt/cni/bin             # trên node
kubectl get csidrivers
kubectl get pods -n kube-system
```

## Lỗi hay gặp

- Node `NotReady` với "cni plugin not initialized": chưa cài CNI.

## Mẹo thi

Cluster mới bằng kubeadm luôn cần cài CNI; đọc [Network plugins]({EXT}compute-storage-net/network-plugins/).
''')

ch.lesson('Chapter challenge', 20,
    '1) Create a `WebApp` named `blog` (message `hello blog`, 1 replica). 2) Create a second `Backup` named `weekly` (schedule `0 3 * * 0`, keep `4`). 3) Upgrade release `site` to 2 replicas.',
    'all three are in place.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Operator pattern', OP)],
    cat('/tmp/final.yaml', '''
apiVersion: training.cka.io/v1
kind: WebApp
metadata:
  name: blog
spec:
  message: hello blog
  replicas: 1
---
apiVersion: ch9.cka.io/v1
kind: Backup
metadata:
  name: weekly
spec:
  schedule: "0 3 * * 0"
  keep: 4''') + 'kubectl apply -f /tmp/final.yaml\nhelm upgrade site charts/mini-web --set replicaCount=2\nkubectl wait --for=condition=Ready webapp/blog --timeout=180s\nkubectl rollout status deployment/mini-web --timeout=180s',
    [{'type': 'operator_child', 'name': 'blog', 'replicas': 1}, field('backups.ch9.cka.io', 'weekly', ['spec', 'keep'], 4),
     field('Deployment', 'mini-web', ['spec', 'replicas'], 2), ready('Deployment', 'mini-web')],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Việc | Lệnh |
|---|---|
| Helm | `install`, `upgrade`, `rollback`, `history`, `template` |
| Kustomize | `kubectl apply -k` |
| CRD | `get crd`, `explain <type>.spec` |
| Operator | tạo custom resource, xem `status`, log controller |

## Lỗi hay gặp

- Sửa object do Helm hoặc operator quản lý bằng `kubectl edit`.

## Mẹo thi

Xem [Helm]({HELM}) và [Kustomize]({KZ}).
''')

if __name__ == '__main__':
    ch.write()
