# Upgrade the cluster one minor version

**Your mission:** Upgrade the VM cluster from 1.36.0 to 1.37.0 while observing
version skew, draining one node at a time and maintaining application availability.
Read the version-specific official kubeadm upgrade page first.

1. Back up etcd on cp1 and save current node versions. Check kubeadm upgrade plan.
2. Change package repositories to v1.37 on each node as you reach it. Upgrade kubeadm first.
3. On cp1 run kubeadm upgrade apply; on cp2/cp3 and worker run kubeadm upgrade node. Never run apply on the worker.
4. Drain the node, upgrade kubelet/kubectl, reload systemd, restart kubelet, uncordon and wait for Ready before moving to the next node. Lesson 03 spreads the web replicas and adds a disruption budget. Standalone teaching Pods need `--force` and must be recreated afterward; controller-managed applications reschedule automatically.

**Pass when:** `bash verify.sh upgraded` passes on cp1, all four nodes are
Ready at v1.37.0, the API through HAProxy is healthy and application HTTP works.
Retain pre-upgrade snapshot validation and node-version reports. Explain why
skipping minor versions or upgrading kubelet ahead of the API server is invalid.

<!-- SOLUTION -->
```bash
# CP1: snapshot using etcdctl inside the running etcd container.
export KUBECONFIG=/etc/kubernetes/admin.conf
kubectl get nodes -o wide > /root/cka-before-upgrade.txt
ETCD_ID=$(crictl ps --name etcd -q | head -1)
crictl exec "$ETCD_ID" etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/healthcheck-client.crt --key=/etc/kubernetes/pki/etcd/healthcheck-client.key snapshot save /var/lib/etcd/cka-pre-upgrade.db
crictl exec "$ETCD_ID" etcdutl snapshot status /var/lib/etcd/cka-pre-upgrade.db -w table
# EACH NODE, in order cp1, cp2, cp3, worker (finish a node before proceeding):
sed -i 's@stable:/v1.36/@stable:/v1.37/@' /etc/apt/sources.list.d/kubernetes.list
apt-get update
apt-cache madison kubeadm
apt-mark unhold kubeadm
apt-get install -y kubeadm=1.37.0-1.1
apt-mark hold kubeadm
# CP1 ONLY
kubeadm upgrade plan
kubeadm upgrade apply v1.37.0
# CP2/CP3/WORKER ONLY, when reaching that node:
# kubeadm upgrade node
# FROM CP1: drain the current node (replace NODE with its real hostname).
NODE=cka-vm-cp1
kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data --force
# ON THE CURRENT NODE, after its kubeadm step:
apt-mark unhold kubelet kubectl
apt-get install -y kubelet=1.37.0-1.1 kubectl=1.37.0-1.1
apt-mark hold kubelet kubectl
systemctl daemon-reload
systemctl restart kubelet
# FROM CP1, with NODE still set to that node:
kubectl uncordon "$NODE"
kubectl wait --for=condition=Ready "node/$NODE" --timeout=240s
# Recreate the standalone test client if the drain removed it.
kubectl -n vm-check get pod client >/dev/null 2>&1 || kubectl -n vm-check run client --image=busybox:1.36 --command -- sleep 86400
kubectl -n vm-check wait --for=condition=Ready pod/client --timeout=180s
kubectl -n vm-check rollout status deploy/web --timeout=180s
kubectl -n vm-check exec client -- wget -T 5 -qO- http://web
# Repeat node sequence above for cp2, cp3 and worker, then on CP1:
kubectl get nodes -o wide
bash verify.sh upgraded
```
