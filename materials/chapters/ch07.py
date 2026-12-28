"""Chapter 7: ServiceAccounts, RBAC, certificates and Pod security."""
from builder import DOCS as K, Chapter, execs, field, has, ready, resource

ch = Chapter(7, 'RBAC, ServiceAccount và bảo mật')
NS = 'cka-d27'
SECURE = 'cka-d27-secure'
RBAC = K + 'reference/access-authn-authz/rbac/'
SA = K + 'tasks/configure-pod-container/configure-service-account/'
CSR = K + 'reference/access-authn-authz/certificate-signing-requests/'
PSA = K + 'concepts/security/pod-security-admission/'


def apply(manifest, *after):
    return "cat > /tmp/answer.yaml <<'EOF'\n" + manifest.strip() + '\nEOF\nkubectl apply -f /tmp/answer.yaml\n' + '\n'.join(after)


def wait(name, ns=''):
    return f'kubectl wait --for=condition=Ready pod/{name} {ns}--timeout=180s'


def can(sa, verb, res, allowed=True):
    return {'type': 'auth', 'sa': sa, 'verb': verb, 'resource': res, 'allowed': allowed}


ch.lesson('An identity for your app', 10,
    'Create ServiceAccount `app-sa` and Pod `sa-pod` (image `nginx:1.27`) that runs as it.',
    '`sa-pod` is Ready with that ServiceAccount.',
    "kubectl get pod sa-pod -o jsonpath='{.spec.serviceAccountName}'",
    '`kubectl create serviceaccount`, then `spec.serviceAccountName`.',
    [('Service accounts', SA)],
    'kubectl create serviceaccount app-sa\n' + apply('''apiVersion: v1
kind: Pod
metadata:
  name: sa-pod
spec:
  serviceAccountName: app-sa
  containers:
  - name: main
    image: nginx:1.27''', wait('sa-pod')),
    [field('ServiceAccount', 'app-sa', ['metadata', 'name'], 'app-sa'), field('Pod', 'sa-pod', ['spec', 'serviceAccountName'], 'app-sa'), ready('Pod', 'sa-pod')],
    f'''
## Là gì

Kubernetes có hai loại danh tính: **user** (con người, xác thực bằng chứng chỉ hoặc token bên ngoài) và **ServiceAccount** (ứng dụng chạy trong Pod). Mỗi namespace có sẵn SA `default`; nên tạo SA riêng cho từng ứng dụng.

Mỗi request qua ba cửa theo thứ tự: **xác thực** (bạn là ai), **phân quyền** (được làm gì), **admission** (object có hợp lệ không).

## Lệnh và YAML mẫu

```bash
kubectl create serviceaccount app-sa
kubectl get sa
kubectl create token app-sa              # token ngắn hạn
```

```yaml
spec:
  serviceAccountName: app-sa
```

## Lỗi hay gặp

- Đổi `serviceAccountName` của Pod đang chạy: bất biến, tạo lại Pod.
- Tưởng tạo SA là có quyền: SA mới **không** có quyền gì.

## Mẹo thi

`kubectl set serviceaccount deployment/x app-sa` cho Deployment. Xem [Service Accounts]({SA}).
''')

ch.lesson('Grant read access with a Role', 12,
    'ServiceAccount `viewer` must be able to `get`, `list` and `watch` Pods in `cka-d27`, and nothing else. Use a Role `pod-reader` and a RoleBinding `viewer-binding`.',
    '`viewer` can list Pods and cannot delete them.',
    f'kubectl auth can-i list pods --as=system:serviceaccount:{NS}:viewer',
    '`kubectl create role` and `kubectl create rolebinding --serviceaccount=namespace:name`.',
    [('RBAC', RBAC)],
    f'kubectl create role pod-reader --verb=get,list,watch --resource=pods\nkubectl create rolebinding viewer-binding --role=pod-reader --serviceaccount={NS}:viewer',
    [field('Role', 'pod-reader', ['metadata', 'name'], 'pod-reader'), field('RoleBinding', 'viewer-binding', ['roleRef', 'name'], 'pod-reader'),
     can('viewer', 'get', 'pods'), can('viewer', 'list', 'pods'), can('viewer', 'watch', 'pods'),
     can('viewer', 'delete', 'pods', False), can('viewer', 'list', 'secrets', False)],
    f'''
## Là gì

**RBAC** gồm hai mảnh: *quyền gì* (Role) và *cho ai* (RoleBinding). Chỉ có cấp quyền, không có cấm: không được cấp nghĩa là không được.

**Role** liệt kê verbs trên resources; **RoleBinding** gắn Role đó cho ServiceAccount.

## Lệnh và YAML mẫu

```bash
kubectl create role pod-reader --verb=get,list,watch --resource=pods
kubectl create rolebinding viewer-binding --role=pod-reader --serviceaccount={NS}:viewer
```

```yaml
kind: Role
rules:
- apiGroups: [""]            # "" là core group
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
---
kind: RoleBinding
subjects:
- kind: ServiceAccount
  name: viewer
  namespace: {NS}
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

## Lỗi hay gặp

- `--serviceaccount` thiếu namespace.
- `roleRef` không sửa được: muốn đổi phải xóa RoleBinding.

## Mẹo thi

Luôn dùng lệnh `create role`, đừng viết YAML. Xem [RBAC]({RBAC}).
''')

ch.lesson('Check permissions', 8,
    'For ServiceAccount `viewer`: save the answer of "may it delete Pods?" to `answers/27-03-delete.txt` and "may it list Pods?" to `answers/27-03-list.txt`.',
    'the files hold `no` and `yes`.',
    'cat answers/27-03-delete.txt answers/27-03-list.txt',
    '`kubectl auth can-i ... --as=system:serviceaccount:<ns>:<name>`.',
    [('Checking API access', K + 'reference/access-authn-authz/authorization/')],
    f'kubectl auth can-i delete pods --as=system:serviceaccount:{NS}:viewer > answers/27-03-delete.txt || true\nkubectl auth can-i list pods --as=system:serviceaccount:{NS}:viewer > answers/27-03-list.txt',
    [has('27-03-delete.txt', words=['no'], excludes=['yes']), has('27-03-list.txt', words=['yes'])],
    f'''
## Là gì

`kubectl auth can-i` hỏi thẳng API server xem một danh tính có quyền không. Đây là cách **kiểm tra bài** RBAC trong phòng thi.

## Lệnh và YAML mẫu

```bash
kubectl auth can-i list pods
kubectl auth can-i delete pods --as=system:serviceaccount:{NS}:viewer
kubectl auth can-i list pods --as=system:serviceaccount:{NS}:viewer -n kube-system
kubectl auth can-i --list --as=system:serviceaccount:{NS}:viewer
kubectl auth whoami
```

- `--as`: mạo danh (bạn là admin nên được phép).
- `--list`: toàn bộ quyền trong namespace.

## Lỗi hay gặp

- Gõ thiếu `system:serviceaccount:`: kết quả luôn `no` và tưởng cấu hình sai.
- `can-i` trả `no` kèm exit code 1; trong script thêm `|| true`.

## Mẹo thi

Làm xong câu RBAC nào cũng kiểm tra cả "được" lẫn "không được". Xem [Authorization]({K}reference/access-authn-authz/authorization/).
''')

ch.lesson('Permissions on other API groups', 10,
    'ServiceAccount `deployer` must be able to `create`, `get`, `list` and `update` Deployments, but not delete them.',
    'the permissions are exactly that.',
    f'kubectl auth can-i create deployments --as=system:serviceaccount:{NS}:deployer',
    'Deployments belong to the `apps` group; `create role --resource=deployments` fills it in.',
    [('RBAC', RBAC)],
    f'kubectl create role deployer-role --verb=create,get,list,update --resource=deployments.apps\nkubectl create rolebinding deployer-binding --role=deployer-role --serviceaccount={NS}:deployer',
    [can('deployer', 'create', 'deployments.apps'), can('deployer', 'update', 'deployments.apps'), can('deployer', 'list', 'deployments.apps'),
     can('deployer', 'delete', 'deployments.apps', False), can('deployer', 'create', 'pods', False)],
    f'''
## Là gì

Mỗi resource thuộc một **API group**. Cấp quyền sai group thì quyền không có tác dụng.

| Resource | apiGroups |
|---|---|
| pods, services, configmaps, secrets | `""` |
| deployments, statefulsets, daemonsets | `apps` |
| jobs, cronjobs | `batch` |
| ingresses, networkpolicies | `networking.k8s.io` |

## Lệnh và YAML mẫu

```bash
kubectl api-resources -o wide          # cột APIVERSION và VERBS
kubectl create role deployer-role --verb=create,get,list,update --resource=deployments.apps
```

Sub-resource viết dạng `pods/log`, `pods/exec`:

```yaml
- apiGroups: [""]
  resources: ["pods/log"]
  verbs: ["get"]
```

## Lỗi hay gặp

- `apiGroups: [""]` cho deployments.

## Mẹo thi

Không nhớ group thì `kubectl api-resources`. Xem [RBAC]({RBAC}).
''')

ch.lesson('Cluster-wide permissions', 10,
    'ServiceAccount `auditor` (namespace `cka-d27`) must be able to `get` and `list` **nodes**. Name both the ClusterRole and the ClusterRoleBinding `ch7-node-viewer`.',
    '`auditor` can list nodes and cannot delete them.',
    f'kubectl auth can-i list nodes --as=system:serviceaccount:{NS}:auditor',
    'Nodes are not namespaced, so a Role cannot grant them.',
    [('Role and ClusterRole', RBAC + '#role-and-clusterrole')],
    f'kubectl create clusterrole ch7-node-viewer --verb=get,list --resource=nodes\nkubectl create clusterrolebinding ch7-node-viewer --clusterrole=ch7-node-viewer --serviceaccount={NS}:auditor',
    [field('ClusterRole', 'ch7-node-viewer', ['metadata', 'name'], 'ch7-node-viewer'), field('ClusterRoleBinding', 'ch7-node-viewer', ['roleRef', 'name'], 'ch7-node-viewer'),
     can('auditor', 'list', 'nodes'), can('auditor', 'get', 'nodes'), can('auditor', 'delete', 'nodes', False)],
    f'''
## Là gì

| Object | Phạm vi |
|---|---|
| Role + RoleBinding | một namespace |
| ClusterRole + ClusterRoleBinding | toàn cluster, gồm cả resource không thuộc namespace (node, PV, namespace) |

## Lệnh và YAML mẫu

```bash
kubectl create clusterrole ch7-node-viewer --verb=get,list --resource=nodes
kubectl create clusterrolebinding ch7-node-viewer --clusterrole=ch7-node-viewer --serviceaccount={NS}:auditor
kubectl api-resources --namespaced=false
```

## Lỗi hay gặp

- Dùng Role cho `nodes`: tạo được nhưng không có tác dụng.

## Mẹo thi

Đề nói "across the cluster" hoặc resource không namespaced thì dùng Cluster*. Xem [Role and ClusterRole]({RBAC}#role-and-clusterrole).
''')

ch.lesson('Reuse a ClusterRole in one namespace', 10,
    'Give ServiceAccount `reader` the built-in ClusterRole `view`, but **only** in namespace `cka-d27`, with a binding named `reader-view`.',
    '`reader` can list Pods here and cannot list nodes.',
    f'kubectl auth can-i list pods --as=system:serviceaccount:{NS}:reader\nkubectl auth can-i list pods --as=system:serviceaccount:{NS}:reader -n default',
    'A RoleBinding may point to a ClusterRole.',
    [('RoleBinding and ClusterRoleBinding', RBAC + '#rolebinding-and-clusterrolebinding')],
    f'kubectl create rolebinding reader-view --clusterrole=view --serviceaccount={NS}:reader',
    [field('RoleBinding', 'reader-view', ['roleRef', 'kind'], 'ClusterRole'), field('RoleBinding', 'reader-view', ['roleRef', 'name'], 'view'),
     can('reader', 'list', 'pods'), can('reader', 'list', 'nodes', False), can('reader', 'delete', 'pods', False)],
    f'''
## Là gì

**RoleBinding** trỏ tới **ClusterRole** thì quyền chỉ có hiệu lực trong namespace của binding. Một định nghĩa dùng lại cho nhiều namespace.

Role có sẵn: `view` (chỉ đọc), `edit` (đọc ghi ứng dụng), `admin` (thêm quản lý RBAC trong namespace), `cluster-admin` (tất cả).

## Lệnh và YAML mẫu

```bash
kubectl create rolebinding reader-view --clusterrole=view --serviceaccount={NS}:reader
kubectl describe clusterrole view
```

## Lỗi hay gặp

- Dùng ClusterRoleBinding: quyền lan ra mọi namespace, sai đề.

## Mẹo thi

`view` không đọc được Secret. Xem [RoleBinding]({RBAC}#rolebinding-and-clusterrolebinding).
''')

ch.lesson('Call the API from inside a Pod', 12,
    'Create Pod `api-client` (image `nginx:1.27`) running as ServiceAccount `viewer`. From inside it, list the Pods of `cka-d27` through the API with the mounted token, and save the response to `answers/27-07-pods.json`.',
    'the file contains a `PodList`.',
    'head -20 answers/27-07-pods.json',
    'The token and CA are in `/var/run/secrets/kubernetes.io/serviceaccount/`; the API is `https://kubernetes.default.svc`. (`viewer` got its rights in an earlier exercise.)',
    [('Accessing the API from a Pod', K + 'tasks/run-application/access-api-from-pod/')],
    apply('''apiVersion: v1
kind: Pod
metadata:
  name: api-client
spec:
  serviceAccountName: viewer
  containers:
  - name: main
    image: nginx:1.27''', wait('api-client'),
          f'''kubectl exec api-client -- sh -c 'S=/var/run/secrets/kubernetes.io/serviceaccount; curl -s --cacert $S/ca.crt -H "Authorization: Bearer $(cat $S/token)" https://kubernetes.default.svc/api/v1/namespaces/{NS}/pods' > answers/27-07-pods.json'''),
    [field('Pod', 'api-client', ['spec', 'serviceAccountName'], 'viewer'), ready('Pod', 'api-client'), has('27-07-pods.json', 'PodList', 'api-client')],
    f'''
## Là gì

Mọi `kubectl` thực chất là HTTP tới API server. Pod được gắn sẵn **token** của ServiceAccount, nên ứng dụng gọi API được, với đúng quyền của SA đó.

## Lệnh và YAML mẫu

```bash
S=/var/run/secrets/kubernetes.io/serviceaccount
curl --cacert $S/ca.crt -H "Authorization: Bearer $(cat $S/token)" \\
  https://kubernetes.default.svc/api/v1/namespaces/{NS}/pods
```

- `ca.crt`: để tin chứng chỉ của API server.
- `namespace`: file chứa namespace của Pod.
- Đường dẫn API: core là `/api/v1/...`, group khác là `/apis/apps/v1/...`.

## Lỗi hay gặp

- `403 Forbidden`: SA thiếu quyền; thông báo ghi rõ verb và resource còn thiếu.
- `401`: token sai.

## Mẹo thi

Xem [Access the API from a Pod]({K}tasks/run-application/access-api-from-pod/).
''')

ch.lesson('Do not hand out tokens', 8,
    'Create Pod `no-token` (image `nginx:1.27`) that has **no** ServiceAccount token mounted.',
    'the token directory does not exist in the Pod.',
    'kubectl exec no-token -- ls /var/run/secrets/kubernetes.io/serviceaccount',
    '`automountServiceAccountToken: false`.',
    [('Opt out of API credential automounting', SA + '#opt-out-of-api-credential-automounting')],
    apply('''apiVersion: v1
kind: Pod
metadata:
  name: no-token
spec:
  automountServiceAccountToken: false
  containers:
  - name: main
    image: nginx:1.27''', wait('no-token')),
    [field('Pod', 'no-token', ['spec', 'automountServiceAccountToken'], False), ready('Pod', 'no-token'),
     execs('no-token', ['sh', '-c', 'test -e /var/run/secrets/kubernetes.io/serviceaccount/token && echo yes || echo no'], equals='no')],
    f'''
## Là gì

Ứng dụng không gọi API thì không cần token. Bị xâm nhập mà không có token thì kẻ tấn công không dùng được API.

## Lệnh và YAML mẫu

```yaml
spec:
  automountServiceAccountToken: false     # ở Pod
```

```yaml
kind: ServiceAccount
automountServiceAccountToken: false       # ở SA: áp cho Pod dùng nó
```

## Lỗi hay gặp

- Đặt field vào trong `containers`.

## Mẹo thi

Khai ở Pod sẽ ghi đè khai ở ServiceAccount. Xem [Opt out]({SA}#opt-out-of-api-credential-automounting).
''')

import ch07b
ch07b.add(ch, apply, wait, can)

ch.setup_before = f"""kubectl create namespace {SECURE}
kubectl label namespace {SECURE} app.kubernetes.io/part-of=cka-14day-practice --overwrite"""
ch.setup_after = 'for sa in viewer deployer auditor reader; do kubectl -n "$NS" create serviceaccount "$sa"; done'

if __name__ == '__main__':
    ch.write()
