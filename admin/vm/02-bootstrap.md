# Bootstrap kubeadm and join a worker

**Your mission:** Build a working two-node cluster behind a stable API endpoint.
Complete infrastructure preparation first. Run role-specific commands over SSH.

1. On lb, configure HAProxy TCP/6443 to the three future control-plane addresses; initially cp2/cp3 are unavailable.
2. On cp1, run kubeadm init with controlPlaneEndpoint 192.168.56.10:6443, Pod CIDR 10.244.0.0/16 and containerd CRI socket.
3. Install Calico through its operator, configure the matching Pod CIDR and VXLAN, and join worker using a fresh token.
4. Create two web replicas on worker, expose ClusterIP and verify HTTP and DNS from a client Pod.

**Pass when:** `bash verify.sh cluster` passes on cp1 with at least two Ready
nodes, Calico reports Available, both web replicas are Ready, HTTP works and
`kubernetes.default.svc.cluster.local` resolves. The kubeconfig uses the load
balancer address, not cp1's individual address.

<!-- SOLUTION -->
```bash
# LB ONLY, root shell
apt-get update && apt-get install -y haproxy
cat > /etc/haproxy/haproxy.cfg <<'EOF'
global
  log /dev/log local0
defaults
  mode tcp
  timeout connect 5s
  timeout client 1m
  timeout server 1m
frontend kubernetes
  bind *:6443
  default_backend controlplanes
backend controlplanes
  balance roundrobin
  option tcp-check
  server cp1 192.168.56.11:6443 check
  server cp2 192.168.56.12:6443 check
  server cp3 192.168.56.13:6443 check
EOF
haproxy -c -f /etc/haproxy/haproxy.cfg
systemctl enable --now haproxy
systemctl restart haproxy
# CP1 ONLY, root shell
kubeadm init --kubernetes-version=v1.36.0 --apiserver-advertise-address=192.168.56.11 --control-plane-endpoint=192.168.56.10:6443 --pod-network-cidr=10.244.0.0/16 --cri-socket=unix:///run/containerd/containerd.sock --upload-certs
export KUBECONFIG=/etc/kubernetes/admin.conf
kubectl create -f https://raw.githubusercontent.com/projectcalico/calico/v3.33.0/manifests/v3_projectcalico_org.yaml
kubectl create -f https://raw.githubusercontent.com/projectcalico/calico/v3.33.0/manifests/tigera-operator.yaml
kubectl wait --for=condition=Established crd/installations.operator.tigera.io --timeout=120s
kubectl apply -f - <<'EOF'
apiVersion: operator.tigera.io/v1
kind: Installation
metadata:
  name: default
spec:
  calicoNetwork:
    bgp: Disabled
    ipPools:
    - cidr: 10.244.0.0/16
      blockSize: 26
      encapsulation: VXLAN
      natOutgoing: Enabled
      nodeSelector: all()
EOF
kubeadm token create --print-join-command
# WORKER ONLY: execute the freshly printed join command, append:
# --cri-socket=unix:///run/containerd/containerd.sock
# CP1 ONLY
kubectl wait --for=condition=Ready nodes --all --timeout=420s
kubectl get tigerastatus
kubectl create namespace vm-check
kubectl -n vm-check create deployment web --image=nginx:1.27 --replicas=2
kubectl -n vm-check expose deployment web --port=80
kubectl -n vm-check run client --image=busybox:1.36 --command -- sleep 86400
kubectl -n vm-check rollout status deployment/web --timeout=180s
kubectl -n vm-check wait --for=condition=Ready pod/client --timeout=180s
kubectl -n vm-check exec client -- wget -T 5 -qO- http://web
kubectl -n vm-check exec client -- nslookup kubernetes.default.svc.cluster.local
bash verify.sh cluster
```
