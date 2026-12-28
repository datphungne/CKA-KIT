# Prepare Linux and the container runtime

**Your mission:** On cp1, cp2, cp3 and worker, configure the host prerequisites,
containerd and versioned Kubernetes packages. On lb, install HAProxy in lesson 02.
Use the network plan in `admin/vm/README.md` and confirm the actual VM addresses first.

1. Check hostname, UUID, IP, time synchronization, RAM and CPU. Give each VM its role's hostname.
2. Disable swap persistently, enable IPv4 forwarding and bridge netfilter.
3. Install containerd, select the systemd cgroup driver and verify the CRI socket.
4. Install matching kubeadm/kubelet/kubectl 1.36.0 packages from the versioned repository and hold them.

**Pass when:** `bash verify.sh infrastructure` passes on every Kubernetes VM;
containerd is active, swap is off after reboot and the CRI reports RuntimeReady.
Before CNI installation NetworkReady may be false. Explain why kubelet can restart
before `kubeadm init` supplies its configuration.

<!-- SOLUTION -->
```bash
# EACH KUBERNETES VM, root shell. Set hostname to the role listed in README first.
sudo -i
hostnamectl
ip -br address
cat /sys/class/dmi/id/product_uuid
timedatectl status
free -h
swapoff -a
cp /etc/fstab /etc/fstab.cka-backup
sed -i '/^[^#].*[[:space:]]swap[[:space:]]/s/^/# CKA disabled: /' /etc/fstab
printf 'overlay\nbr_netfilter\n' > /etc/modules-load.d/cka.conf
modprobe overlay
modprobe br_netfilter
cat > /etc/sysctl.d/99-cka.conf <<'EOF'
net.ipv4.ip_forward = 1
net.bridge.bridge-nf-call-iptables = 1
net.bridge.bridge-nf-call-ip6tables = 1
EOF
sysctl --system
apt-get update
apt-get install -y containerd ca-certificates curl gpg conntrack socat python3
mkdir -p /etc/containerd
containerd config default > /etc/containerd/config.toml
sed -i 's/SystemdCgroup = false/SystemdCgroup = true/' /etc/containerd/config.toml
systemctl enable --now containerd
systemctl restart containerd
mkdir -p /etc/apt/keyrings
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.36/deb/Release.key | gpg --dearmor -o /etc/apt/keyrings/kubernetes-apt-keyring.gpg
echo 'deb [signed-by=/etc/apt/keyrings/kubernetes-apt-keyring.gpg] https://pkgs.k8s.io/core:/stable:/v1.36/deb/ /' > /etc/apt/sources.list.d/kubernetes.list
apt-get update
apt-cache madison kubeadm
apt-get install -y kubeadm=1.36.0-1.1 kubelet=1.36.0-1.1 kubectl=1.36.0-1.1
apt-mark hold kubeadm kubelet kubectl
systemctl enable kubelet
cat > /etc/crictl.yaml <<'EOF'
runtime-endpoint: unix:///run/containerd/containerd.sock
image-endpoint: unix:///run/containerd/containerd.sock
timeout: 10
EOF
crictl info
# In the directory containing the copied VM lessons:
bash verify.sh infrastructure
```
