"""Chapter 8: nodes, maintenance, static Pods, etcd and kubeadm."""
from builder import DOCS as K, Chapter, field, has, missing, ready

ch = Chapter(8, 'Cluster: node, drain, etcd, kubeadm')
ADMIN = K + 'tasks/administer-cluster/'
KUBEADM = ADMIN + 'kubeadm/'
ETCD = ADMIN + 'configure-upgrade-etcd/'
CP = 'cka-14d-control-plane'
W1 = 'cka-14d-worker'
W2 = 'cka-14d-worker2'
PKI = '--endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key'


def on_node(node, command, save=''):
    """Run a command on a node the way the exam does it, without a TTY, and print its output."""
    text = (f"out=$(kubectl debug node/{node} --profile=sysadmin --image=busybox:1.36 -- chroot /host sh -c '{command}' 2>&1)\n"
            "p=$(echo \"$out\" | grep -o 'node-debugger-[a-z0-9-]*' | head -1)\n"
            "kubectl wait --for=jsonpath='{.status.phase}'=Succeeded pod/$p --timeout=120s\n"
            "kubectl logs $p" + (f' > {save}' if save else '') + '\n'
            "kubectl delete pod $p --wait=false")
    return text


def node_file(node, path):
    return {'type': 'node_file', 'node': node, 'path': path}


ACCESS = f'''
Vào node giống `ssh` trong phòng thi:

```bash
kubectl debug node/{CP} -it --profile=sysadmin --image=busybox:1.36
chroot /host
```
'''

ch.lesson('Know your nodes', 8,
    'Save the wide node list (with versions and OS) to `answers/28-01-nodes.txt`.',
    'the file lists all three nodes with their kubelet version.',
    'cat answers/28-01-nodes.txt',
    '`kubectl get nodes -o wide`.',
    [('Nodes', K + 'concepts/architecture/nodes/')],
    'kubectl get nodes -o wide > answers/28-01-nodes.txt\ncat answers/28-01-nodes.txt',
    [has('28-01-nodes.txt', 'v1.', 'containerd', words=[CP, W1, W2])],
    f'''
## Là gì

**Node** là máy trong cluster. Mỗi node chạy **kubelet** (nhận việc từ API server), **container runtime** (containerd) và kube-proxy. Kubelet liên tục báo tình trạng về; im lặng quá lâu thì node thành `NotReady`.

## Lệnh và YAML mẫu

```bash
kubectl get nodes -o wide
kubectl describe node {W1}
kubectl top nodes
```

`describe node` cho: **Conditions** (Ready, MemoryPressure, DiskPressure, PIDPressure), **Capacity/Allocatable**, **Taints**, danh sách Pod và Events.

## Lỗi hay gặp

- Chỉ nhìn `Ready` mà bỏ qua các condition pressure.

## Mẹo thi

Node `NotReady` thì kiểm tra kubelet trên node đó trước. Xem [Nodes]({K}concepts/architecture/nodes/).
''')

ch.lesson('Bring a cordoned node back', 8,
    f'Node `{W2}` accepts no new Pods. Find out why and make it schedulable again.',
    'the node is no longer unschedulable.',
    'kubectl get nodes',
    'The status shows `SchedulingDisabled`.',
    [('Safely drain a node', ADMIN + 'safely-drain-node/')],
    f'kubectl uncordon {W2}',
    [field('Node', W2, ['metadata', 'name'], W2), missing('Node', W2, ['spec', 'unschedulable'])],
    f'''
## Là gì

**cordon** đánh dấu node "không nhận Pod mới". Pod đang chạy **vẫn chạy**. **uncordon** mở lại.

## Lệnh và YAML mẫu

```bash
kubectl get nodes                  # Ready,SchedulingDisabled
kubectl cordon {W2}
kubectl uncordon {W2}
```

## Lỗi hay gặp

- Quên uncordon sau bảo trì: Pod dồn hết sang node khác hoặc `Pending`.

## Mẹo thi

Đề yêu cầu bảo trì node thì việc cuối cùng thường là `uncordon`. Xem [Safely Drain a Node]({ADMIN}safely-drain-node/).
''')

ch.lesson('Drain a node for maintenance', 12,
    f'Prepare `{W1}` for maintenance by draining it, saving the output to `answers/28-03-drain.txt`. Then put it back into service.',
    'the output shows the node was drained, and it is schedulable again.',
    'kubectl get nodes\ncat answers/28-03-drain.txt',
    'DaemonSet Pods and emptyDir data need their flags.',
    [('Safely drain a node', ADMIN + 'safely-drain-node/')],
    f'kubectl drain {W1} --ignore-daemonsets --delete-emptydir-data --force --timeout=180s > answers/28-03-drain.txt\nkubectl uncordon {W1}',
    [has('28-03-drain.txt', f'{W1} drained'), missing('Node', W1, ['spec', 'unschedulable']), ready('Deployment', 'movable')],
    f'''
## Là gì

**drain** = cordon + đuổi Pod đi node khác, để bảo trì an toàn.

## Lệnh và YAML mẫu

```bash
kubectl drain {W1} --ignore-daemonsets --delete-emptydir-data
kubectl uncordon {W1}
```

| Cờ | Cần khi |
|---|---|
| `--ignore-daemonsets` | node có Pod của DaemonSet (gần như luôn) |
| `--delete-emptydir-data` | Pod dùng emptyDir |
| `--force` | có Pod không do controller nào quản lý (sẽ **mất hẳn**) |

## Lỗi hay gặp

- PodDisruptionBudget quá chặt làm drain đứng mãi.
- Dùng `--force` mà không để ý Pod đơn lẻ bị xóa vĩnh viễn.

## Mẹo thi

Đọc thông báo lỗi: nó nói đúng cờ còn thiếu. Xem [Safely Drain a Node]({ADMIN}safely-drain-node/).
''')

ch.lesson('Run a static Pod', 15,
    f'On node `{W1}`, create a **static** Pod named `ch8-web` (namespace `cka-d28`, image `nginx:1.27`) by writing its manifest to `/etc/kubernetes/manifests/ch8-web.yaml`.',
    f'the mirror Pod `ch8-web-{W1}` is Ready.',
    'kubectl get pods -o wide',
    'Get onto the node with `kubectl debug node/...` and `chroot /host`. The kubelet picks the file up by itself.',
    [('Static Pods', K + 'tasks/configure-pod-container/static-pod/')],
    on_node(W1, 'printf "apiVersion: v1\\nkind: Pod\\nmetadata:\\n  name: ch8-web\\n  namespace: cka-d28\\nspec:\\n  containers:\\n  - name: web\\n    image: nginx:1.27\\n" > /etc/kubernetes/manifests/ch8-web.yaml')
    + f'\nfor i in $(seq 1 40); do kubectl get pod ch8-web-{W1} >/dev/null 2>&1 && break; sleep 3; done\nkubectl wait --for=condition=Ready pod/ch8-web-{W1} --timeout=180s',
    [ready('Pod', f'ch8-web-{W1}')],
    f'''
## Là gì

**Static Pod** do **kubelet** chạy trực tiếp từ một file trên node, không cần scheduler. Control plane (apiserver, etcd, scheduler, controller-manager) chính là các static Pod. API server chỉ thấy một bản sao gọi là **mirror Pod**, tên có hậu tố tên node.

## Lệnh và YAML mẫu
{ACCESS}
```bash
grep staticPodPath /var/lib/kubelet/config.yaml    # /etc/kubernetes/manifests
vi /etc/kubernetes/manifests/ch8-web.yaml
```

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: ch8-web
  namespace: cka-d28
spec:
  containers:
  - name: web
    image: nginx:1.27
```

## Lỗi hay gặp

- `kubectl delete` mirror Pod: nó hiện lại. Muốn xóa phải xóa **file**.
- YAML sai thì không có lỗi nào hiện ra ở `kubectl`: xem `journalctl -u kubelet` trên node.

## Mẹo thi

Đọc đúng tên node trong đề. Xem [Static Pods]({K}tasks/configure-pod-container/static-pod/).
''')

ch.lesson('Back up etcd', 15,
    f'Take an etcd snapshot and store it on the control plane node at `/opt/cka-ch8/snap.db`.',
    'the snapshot file exists on the node.',
    '',
    'etcdctl needs the endpoint, CA, certificate and key; you find them in the etcd static Pod manifest.',
    [('Operating etcd', ETCD)],
    on_node(CP, f'mkdir -p /opt/cka-ch8 && etcdctl {PKI} snapshot save /opt/cka-ch8/snap.db'),
    [node_file(CP, '/opt/cka-ch8/snap.db')],
    f'''
## Là gì

**etcd** giữ toàn bộ trạng thái cluster. Có snapshot thì dựng lại được mọi object. Đây là câu gần như chắc chắn gặp trong đề.

## Lệnh và YAML mẫu
{ACCESS}
```bash
grep -E 'cert-file|key-file|trusted-ca-file|listen-client' /etc/kubernetes/manifests/etcd.yaml

etcdctl {PKI} \\
  snapshot save /opt/cka-ch8/snap.db
```

**Restore** (làm kỹ ở lab VM và ngày 15):

```bash
etcdutl snapshot restore snap.db --data-dir=/var/lib/etcd-new
# sửa hostPath của volume etcd-data trong /etc/kubernetes/manifests/etcd.yaml thành thư mục mới
```

## Lỗi hay gặp

- Thiếu một trong bốn tham số TLS: lệnh treo hoặc báo lỗi chứng chỉ.
- Lưu file trong debug Pod thay vì trên node (quên `chroot /host`).

## Mẹo thi

Lấy đúng đường dẫn chứng chỉ từ manifest, đừng đoán. Xem [Operating etcd]({ETCD}).
''')

ch.lesson('Verify a snapshot', 8,
    'Save the status table of `/opt/cka-ch8/snap.db` to `answers/28-06-status.txt`.',
    'the file shows hash, revision and key count.',
    'cat answers/28-06-status.txt',
    'Use `etcdutl snapshot status` with `--write-out=table` on the control plane, and save the output here.',
    [('Operating etcd', ETCD)],
    on_node(CP, 'etcdutl snapshot status /opt/cka-ch8/snap.db --write-out=table', 'answers/28-06-status.txt'),
    [has('28-06-status.txt', 'HASH', 'REVISION', 'TOTAL KEYS')],
    f'''
## Là gì

Backup chưa kiểm tra thì chưa phải backup. `etcdutl snapshot status` đọc file và cho biết nó hợp lệ, có bao nhiêu key.

## Lệnh và YAML mẫu

```bash
etcdutl snapshot status /opt/cka-ch8/snap.db --write-out=table
```

Lấy kết quả về terminal của bạn từ node: chạy lệnh trong debug Pod rồi `kubectl logs <debug-pod> > answers/...`, hoặc copy dán.

- `etcdctl` nói chuyện với etcd đang chạy; `etcdutl` làm việc với **file**.

## Lỗi hay gặp

- Dùng cờ TLS cho `etcdutl`: không cần, nó chỉ đọc file.

## Mẹo thi

Xem [Operating etcd]({ETCD}).
''')

ch.lesson('Certificate expiry', 8,
    'Save the certificate expiration report of the control plane to `answers/28-07-certs.txt`.',
    'the file lists the API server certificate and `admin.conf`.',
    'cat answers/28-07-certs.txt',
    '`kubeadm certs` has a subcommand for this.',
    [('Certificate management with kubeadm', KUBEADM + 'kubeadm-certs/')],
    on_node(CP, 'kubeadm certs check-expiration', 'answers/28-07-certs.txt'),
    [has('28-07-certs.txt', 'apiserver', 'admin.conf', 'EXPIRES')],
    f'''
## Là gì

Các thành phần nói chuyện với nhau bằng TLS. Chứng chỉ do kubeadm cấp sống **1 năm** (CA 10 năm). Hết hạn thì cluster ngừng hoạt động. `kubeadm upgrade` tự gia hạn.

## Lệnh và YAML mẫu
{ACCESS}
```bash
kubeadm certs check-expiration
kubeadm certs renew all
openssl x509 -in /etc/kubernetes/pki/apiserver.crt -noout -enddate
```

Sau khi renew phải khởi động lại static Pod control plane (chuyển manifest ra rồi vào lại).

## Lỗi hay gặp

- Renew xong không restart: tiến trình vẫn dùng chứng chỉ cũ.
- Quên cập nhật `~/.kube/config` từ `admin.conf` mới.

## Mẹo thi

Xem [kubeadm certs]({KUBEADM}kubeadm-certs/).
''')

ch.lesson('Print a join command', 8,
    'Generate a command that would join a new worker to this cluster and save it to `answers/28-08-join.txt`.',
    'the file holds a complete `kubeadm join` command.',
    'cat answers/28-08-join.txt',
    '`kubeadm token create` can print the whole command.',
    [('Adding Linux worker nodes', KUBEADM + 'adding-linux-nodes/')],
    on_node(CP, 'kubeadm token create --print-join-command', 'answers/28-08-join.txt'),
    [has('28-08-join.txt', 'kubeadm join', '--token', '--discovery-token-ca-cert-hash')],
    f'''
## Là gì

Dựng cluster bằng kubeadm: `kubeadm init` trên control plane, cài CNI, rồi `kubeadm join` trên từng worker. Token mặc định sống 24 giờ.

## Lệnh và YAML mẫu

```bash
kubeadm init --pod-network-cidr=192.168.0.0/16       # control plane
kubectl apply -f <manifest CNI>
kubeadm token create --print-join-command            # in lệnh cho worker
kubeadm token list
```

Chuẩn bị máy trước khi init/join: tắt swap, bật `net.ipv4.ip_forward`, cài containerd, kubeadm, kubelet, kubectl. Phần này tập thật trên VM: xem `admin/vm/README.md`.

**HA control plane:** ít nhất 3 control plane sau một load balancer, init với `--control-plane-endpoint`, node sau join thêm `--control-plane --certificate-key`.

## Lỗi hay gặp

- Token hết hạn: tạo token mới.

## Mẹo thi

Xem [Adding Linux nodes]({KUBEADM}adding-linux-nodes/) và [HA with kubeadm](https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/).
''')

ch.lesson('Before an upgrade, know the versions', 10,
    'On the control plane, record the output of `kubeadm version` and `kubelet --version` in `answers/28-09-versions.txt`.',
    'the file shows both versions.',
    'cat answers/28-09-versions.txt',
    'Run both commands on the node.',
    [('Upgrading kubeadm clusters', KUBEADM + 'kubeadm-upgrade/')],
    on_node(CP, 'kubeadm version; kubelet --version', 'answers/28-09-versions.txt'),
    [has('28-09-versions.txt', 'kubeadm version', 'Kubernetes v1.')],
    f'''
## Là gì

Nâng cấp kubeadm mỗi lần **một minor** (1.36 → 1.37), control plane trước, worker sau, từng node một.

## Lệnh và YAML mẫu

Control plane:

```bash
apt-get update && apt-get install -y kubeadm=<phiên bản>
kubeadm upgrade plan
kubeadm upgrade apply v1.x.y
kubectl drain <node> --ignore-daemonsets
apt-get install -y kubelet=<phiên bản> kubectl=<phiên bản>
systemctl daemon-reload && systemctl restart kubelet
kubectl uncordon <node>
```

Worker: cài kubeadm mới, `kubeadm upgrade node`, drain, cài kubelet, restart, uncordon.

Lab kind không nâng cấp bằng apt được; tập đầy đủ trên VM (`admin/vm/04-upgrade.md`).

## Lỗi hay gặp

- Nhảy hai minor một lúc.
- Quên đổi repo apt sang minor mới.
- Quên `daemon-reload` và restart kubelet.

## Mẹo thi

Mở sẵn trang [Upgrading kubeadm clusters]({KUBEADM}kubeadm-upgrade/) và làm đúng từng dòng.
''')

ch.lesson('Read the kubelet configuration', 10,
    f'Find the directory `{W1}` watches for static Pods, by reading the kubelet configuration on the node. Save the line to `answers/28-10-static-path.txt`.',
    'the file shows the static Pod path.',
    'cat answers/28-10-static-path.txt',
    'The kubelet config file is `/var/lib/kubelet/config.yaml`.',
    [('Kubelet configuration file', ADMIN + 'kubelet-config-file/')],
    on_node(W1, 'grep staticPodPath /var/lib/kubelet/config.yaml', 'answers/28-10-static-path.txt'),
    [has('28-10-static-path.txt', 'staticPodPath', '/etc/kubernetes/manifests')],
    f'''
## Là gì

kubelet là **dịch vụ systemd** trên node, không phải Pod. Khi nó hỏng, `kubectl` không cho bạn biết lý do; phải lên node.

## Lệnh và YAML mẫu
{ACCESS}
```bash
systemctl status kubelet
journalctl -u kubelet --since "10 min ago" | tail -30
cat /var/lib/kubelet/config.yaml
cat /etc/kubernetes/kubelet.conf          # kubeconfig của kubelet
systemctl restart kubelet
crictl ps -a                               # container, khi API server chết
```

## Lỗi hay gặp

- Sửa cấu hình mà không restart.
- `systemctl stop` rồi quên `start`, `enable`.

## Mẹo thi

Node `NotReady`: `status` → `journalctl` → sửa → `restart`. Xem [Kubelet config file]({ADMIN}kubelet-config-file/).
''')

ch.lesson('Chapter challenge', 20,
    f'1) Take a second etcd snapshot at `/opt/cka-ch8/final.db` on the control plane. 2) Save the image of the etcd Pod to `answers/28-11-image.txt`. 3) Label node `{W2}` with `ch8-checked=yes` and make sure it is schedulable.',
    'all three are done.',
    '', 'Every step is covered by an earlier lesson of this chapter.',
    [('Operating etcd', ETCD)],
    on_node(CP, f'mkdir -p /opt/cka-ch8 && etcdctl {PKI} snapshot save /opt/cka-ch8/final.db')
    + f"\nkubectl -n kube-system get pod etcd-{CP} -o jsonpath='{{.spec.containers[0].image}}' > answers/28-11-image.txt\nkubectl label node {W2} ch8-checked=yes --overwrite",
    [node_file(CP, '/opt/cka-ch8/final.db'), has('28-11-image.txt', 'etcd:'),
     field('Node', W2, ['metadata', 'labels', 'ch8-checked'], 'yes'), missing('Node', W2, ['spec', 'unschedulable'])],
    f'''
## Là gì

Bài tổng hợp, không hướng dẫn từng bước.

## Lệnh và YAML mẫu

| Việc | Lệnh |
|---|---|
| Bảo trì | `cordon`, `drain`, `uncordon` |
| Vào node | `kubectl debug node/X ...` rồi `chroot /host` |
| etcd | `etcdctl snapshot save`, `etcdutl snapshot status/restore` |
| Chứng chỉ | `kubeadm certs check-expiration` |
| Join | `kubeadm token create --print-join-command` |
| kubelet | `systemctl`, `journalctl -u kubelet` |

## Lỗi hay gặp

- Làm đúng lệnh nhưng sai node.

## Mẹo thi

Xem [Operating etcd]({ETCD}).
''')

ch.setup_before = 'ensure_node_etcdctl'
ch.setup_after = f'wait_rollout movable\nkubectl cordon {W2}'
ch.seed({'apiVersion': 'apps/v1', 'kind': 'Deployment', 'metadata': {'name': 'movable'},
         'spec': {'replicas': 2, 'selector': {'matchLabels': {'app': 'movable'}},
                  'template': {'metadata': {'labels': {'app': 'movable'}},
                               'spec': {'containers': [{'name': 'nginx', 'image': 'nginx:1.27'}]}}}})

if __name__ == '__main__':
    ch.write()
