"""Chapter 7, lessons 9-11 (certificates, Pod security, challenge). Imported by ch07.py."""
from builder import DOCS as K, field, has, ready, resource

NS = 'cka-d27'
SECURE = 'cka-d27-secure'
RBAC = K + 'reference/access-authn-authz/rbac/'
CSR = K + 'reference/access-authn-authz/certificate-signing-requests/'
PSA = K + 'concepts/security/pod-security-admission/'


def add(ch, apply, wait, can):
    ch.lesson('A certificate for a new user', 15,
        'Onboard user `ch7-dev`: generate a key and CSR with openssl, submit it as CertificateSigningRequest `ch7-dev`, approve it, save the certificate to `answers/27-09-dev.crt`, and let the user `list` Pods in `cka-d27`.',
        'the certificate is saved and `ch7-dev` may list Pods but not delete them.',
        'kubectl get csr ch7-dev\nkubectl auth can-i list pods --as=ch7-dev',
        'The user name is the CN of the certificate. `request` is the CSR in base64 on one line; signerName `kubernetes.io/kube-apiserver-client`.',
        [('Certificate signing requests', CSR)],
        '''openssl genrsa -out /tmp/dev.key 2048
openssl req -new -key /tmp/dev.key -subj "/CN=ch7-dev" -out /tmp/dev.csr
cat <<EOF | kubectl apply -f -
apiVersion: certificates.k8s.io/v1
kind: CertificateSigningRequest
metadata:
  name: ch7-dev
spec:
  request: $(base64 -w0 < /tmp/dev.csr)
  signerName: kubernetes.io/kube-apiserver-client
  usages: ["client auth"]
EOF
kubectl certificate approve ch7-dev
kubectl wait --for=jsonpath='{.status.certificate}' csr/ch7-dev --timeout=60s
kubectl get csr ch7-dev -o jsonpath='{.status.certificate}' | base64 -d > answers/27-09-dev.crt
kubectl create role dev-reader --verb=list --resource=pods
kubectl create rolebinding dev-reader --role=dev-reader --user=ch7-dev''',
        [resource('CertificateSigningRequest', 'ch7-dev', {'spec': {'signerName': 'kubernetes.io/kube-apiserver-client'}}),
         has('27-09-dev.crt', 'BEGIN CERTIFICATE'),
         {'type': 'auth', 'user': 'ch7-dev', 'verb': 'list', 'resource': 'pods', 'allowed': True},
         {'type': 'auth', 'user': 'ch7-dev', 'verb': 'delete', 'resource': 'pods', 'allowed': False}],
        f'''
## Là gì

Kubernetes không có object "User". Ai cầm chứng chỉ do CA của cluster ký thì được coi là user có tên bằng **CN** (group bằng **O**). Cấp quyền cho tên đó bằng RBAC.

Các bước: tạo key và CSR, gửi object CertificateSigningRequest, approve, lấy certificate, rồi cấp quyền bằng RoleBinding với `--user`.

## Lệnh và YAML mẫu

```bash
openssl genrsa -out dev.key 2048
openssl req -new -key dev.key -subj "/CN=ch7-dev" -out dev.csr
base64 -w0 < dev.csr
kubectl certificate approve ch7-dev
kubectl get csr ch7-dev -o jsonpath='{{.status.certificate}}' | base64 -d > dev.crt
```

Đưa vào kubeconfig:

```bash
kubectl config set-credentials ch7-dev --client-key=dev.key --client-certificate=dev.crt --embed-certs
kubectl config set-context dev --cluster=<cluster> --user=ch7-dev
```

## Lỗi hay gặp

- `request` còn xuống dòng: dùng `base64 -w0`.
- Sai `signerName` hoặc `usages`.

## Mẹo thi

Trang [Certificate Signing Requests]({CSR}) có sẵn YAML và đủ lệnh.
''')

    ch.lesson('Enforce Pod Security Standards', 12,
        f'Namespace `{SECURE}` exists. Make it **enforce** the `restricted` Pod Security Standard, then run Pod `safe` (image `busybox:1.36`, `sleep 3600`) in it.',
        'the label is set and `safe` is Ready.',
        f'kubectl get ns {SECURE} --show-labels',
        'Label the namespace. `restricted` needs runAsNonRoot, a seccomp profile, no privilege escalation and all capabilities dropped. The rejection message lists what is missing.',
        [('Pod security admission', PSA), ('Pod security standards', K + 'concepts/security/pod-security-standards/')],
        f'kubectl label namespace {SECURE} pod-security.kubernetes.io/enforce=restricted --overwrite\n' + apply(f'''apiVersion: v1
kind: Pod
metadata:
  name: safe
  namespace: {SECURE}
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
    seccompProfile: {{type: RuntimeDefault}}
  containers:
  - name: main
    image: busybox:1.36
    command: ["sleep", "3600"]
    securityContext:
      allowPrivilegeEscalation: false
      capabilities: {{drop: ["ALL"]}}''', wait('safe', f'-n {SECURE} ')),
        [field('Namespace', SECURE, ['metadata', 'labels', 'pod-security.kubernetes.io/enforce'], 'restricted'),
         {'type': 'ready', 'kind': 'Pod', 'name': 'safe', 'namespace': SECURE}],
        f'''
## Là gì

**Pod Security Admission** chặn Pod không đạt chuẩn ngay lúc tạo. Ba mức: `privileged` (không hạn chế), `baseline` (chặn điều nguy hiểm rõ ràng), `restricted` (nghiêm ngặt). Ba chế độ: `enforce`, `warn`, `audit`.

## Lệnh và YAML mẫu

```bash
kubectl label namespace {SECURE} pod-security.kubernetes.io/enforce=restricted
```

Pod đạt `restricted`:

```yaml
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 1000
    seccompProfile: {{type: RuntimeDefault}}
  containers:
  - securityContext:
      allowPrivilegeEscalation: false
      capabilities: {{drop: ["ALL"]}}
```

## Lỗi hay gặp

- Deployment tạo được nhưng không có Pod: lỗi nằm ở Events của ReplicaSet.

## Mẹo thi

Cứ thử tạo, thông báo lỗi liệt kê đúng những field còn thiếu. Xem [Pod Security Admission]({PSA}).
''')

    ch.lesson('Chapter challenge', 20,
        'ServiceAccount `ci` must be able to `get`, `list` and `create` ConfigMaps in `cka-d27` and nothing else. Create it, grant the rights, run Pod `ci-runner` (`nginx:1.27`) as it, and save the answer of "may `ci` delete ConfigMaps?" to `answers/27-11-delete.txt`.',
        'permissions, Pod and file are all correct.',
        '', 'Every step is covered by an earlier lesson of this chapter.',
        [('RBAC', RBAC)],
        f'kubectl create serviceaccount ci\nkubectl create role ci-role --verb=get,list,create --resource=configmaps\nkubectl create rolebinding ci-binding --role=ci-role --serviceaccount={NS}:ci\n'
        + apply('''apiVersion: v1
kind: Pod
metadata:
  name: ci-runner
spec:
  serviceAccountName: ci
  containers:
  - name: main
    image: nginx:1.27''', wait('ci-runner'), f'kubectl auth can-i delete configmaps --as=system:serviceaccount:{NS}:ci > answers/27-11-delete.txt || true'),
        [can('ci', 'get', 'configmaps'), can('ci', 'list', 'configmaps'), can('ci', 'create', 'configmaps'),
         can('ci', 'delete', 'configmaps', False), can('ci', 'list', 'secrets', False), can('ci', 'list', 'pods', False),
         field('Pod', 'ci-runner', ['spec', 'serviceAccountName'], 'ci'), ready('Pod', 'ci-runner'), has('27-11-delete.txt', words=['no'], excludes=['yes'])],
        f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Cần làm | Lệnh |
|---|---|
| Danh tính | `create serviceaccount` |
| Quyền | `create role` / `clusterrole` |
| Gán | `create rolebinding` / `clusterrolebinding` |
| Kiểm tra | `auth can-i --as=...` |
| User mới | CSR, `certificate approve` |
| Chuẩn Pod | label `pod-security.kubernetes.io/enforce` |

## Lỗi hay gặp

- Cấp dư quyền (`--verb=*`): đề chấm cả những thứ **không** được làm.

## Mẹo thi

Xem [RBAC]({RBAC}).
''')
