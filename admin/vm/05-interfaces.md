# Diagnose CRI, CNI and CSI interfaces

**Your mission:** Trace the runtime, network and storage interfaces from node
configuration to working workloads. Use the VM cluster and compare with kind.

1. Inspect containerd CRI info, kubelet runtime endpoint and cgroup drivers. Map a Kubernetes Pod to its sandbox/container with crictl.
2. Inspect /etc/cni/net.d and /opt/cni/bin, Calico DaemonSet, Pod CIDRs, routes and cross-node traffic. Identify where NetworkPolicy is enforced.
3. Install the pinned upstream CSI hostpath driver on this disposable lab. Inspect CSIDriver/CSINode objects, controller and node plugins, then create a StorageClass using hostpath.csi.k8s.io.
4. Create and consume a claim; inspect its PV spec.csi, volumeHandle and node affinity. Explain why CSI hostpath is a single-node teaching driver and why local-path is not a CSI driver.

**Pass when:** `bash verify.sh interfaces` passes on cp1, crictl info shows
RuntimeReady, cross-node traffic and policy tests succeed, and a real CSI-backed
PVC is Bound and readable. Record the CRI endpoint, CNI config and CSI driver name.

<!-- SOLUTION -->
```bash
# CP1 root shell
export KUBECONFIG=/etc/kubernetes/admin.conf
crictl info
crictl pods
crictl ps -a
cat /var/lib/kubelet/instance-config.yaml
ls /etc/cni/net.d /opt/cni/bin
kubectl -n calico-system get daemonsets,pods -o wide
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.podCIDR}{"\n"}{end}'
kubectl -n vm-check apply -f - <<'NET'
apiVersion: v1
kind: Pod
metadata:
  name: net-server
  labels:
    app: net-server
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-vm-cp2
  tolerations:
  - key: node-role.kubernetes.io/control-plane
    operator: Exists
    effect: NoSchedule
  containers:
  - name: nginx
    image: nginx:1.27
---
apiVersion: v1
kind: Pod
metadata:
  name: net-client
  labels:
    role: vm-net-client
spec:
  nodeSelector:
    kubernetes.io/hostname: cka-vm-worker
  containers:
  - name: client
    image: busybox:1.36
    command: [sh, -c, 'sleep 86400']
NET
kubectl -n vm-check wait --for=condition=Ready pod/net-server pod/net-client --timeout=180s
POD_IP=$(kubectl -n vm-check get pod net-server -o jsonpath='{.status.podIP}')
kubectl -n vm-check exec net-client -- wget -T 5 -qO- "http://$POD_IP"
kubectl -n vm-check apply -f - <<'POLICY'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: net-server-isolation
spec:
  podSelector:
    matchLabels:
      app: net-server
  policyTypes: [Ingress]
  ingress: []
POLICY
sleep 5
kubectl -n vm-check exec net-client -- sh -c 'if wget -T 3 -qO- "$1"; then exit 1; else echo blocked; fi' check "http://$POD_IP"
kubectl -n vm-check patch networkpolicy net-server-isolation --type=merge -p '{"spec":{"ingress":[{"from":[{"podSelector":{"matchLabels":{"role":"vm-net-client"}}}],"ports":[{"protocol":"TCP","port":80}]}]}}'
sleep 5
kubectl -n vm-check exec net-client -- wget -T 5 -qO- "http://$POD_IP"
# The official CSI hostpath deployment is a separate disposable-lab addon.
apt-get install -y git
git clone --depth 1 --branch v1.19.0 https://github.com/kubernetes-csi/csi-driver-host-path.git /root/cka-csi-hostpath
# Snapshot CRDs and controller are prerequisites of the upstream demo deployment.
for KIND in volumesnapshotclasses volumesnapshotcontents volumesnapshots; do
  kubectl apply -f "https://raw.githubusercontent.com/kubernetes-csi/external-snapshotter/v8.2.0/client/config/crd/snapshot.storage.k8s.io_${KIND}.yaml"
done
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/external-snapshotter/v8.2.0/deploy/kubernetes/snapshot-controller/rbac-snapshot-controller.yaml
kubectl apply -f https://raw.githubusercontent.com/kubernetes-csi/external-snapshotter/v8.2.0/deploy/kubernetes/snapshot-controller/setup-snapshot-controller.yaml
cd /root/cka-csi-hostpath/deploy/kubernetes-latest
./deploy.sh
kubectl get csidriver,csinode
kubectl apply -f - <<'EOF'
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: cka-csi
provisioner: hostpath.csi.k8s.io
volumeBindingMode: WaitForFirstConsumer
reclaimPolicy: Delete
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: csi-proof
  namespace: vm-check
spec:
  storageClassName: cka-csi
  accessModes: [ReadWriteOnce]
  resources:
    requests:
      storage: 100Mi
---
apiVersion: v1
kind: Pod
metadata:
  name: csi-proof
  namespace: vm-check
spec:
  containers:
  - name: writer
    image: busybox:1.36
    command: [sh, -c, 'echo csi-ready > /data/proof; sleep 86400']
    volumeMounts:
    - name: data
      mountPath: /data
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: csi-proof
EOF
kubectl -n vm-check wait --for=condition=Ready pod/csi-proof --timeout=300s
kubectl -n vm-check exec csi-proof -- cat /data/proof
kubectl get pv -o yaml
# Return to the copied admin/vm directory:
cd -
bash verify.sh interfaces
```
