# Recover node services and certificates

**Your mission:** Diagnose actual Linux node failures and certificate lifecycle
on the disposable VMs. Keep a working SSH session on cp1 throughout.

1. On worker, stop containerd. From cp1 inspect Ready conditions/events; on worker inspect journalctl, systemctl and crictl. Restart containerd and verify recovery.
2. Repeat for kubelet. Explain why stopping kubelet alone does not immediately stop already running containers.
3. On cp3, inspect kubeadm certificate expiry, back up PKI and renew apiserver certificate. Restart its static Pod and verify TLS/API health through HAProxy.
4. Inspect kubelet configuration, static manifests and logs. Compare node-service failure with an invalid static-Pod argument from the kind recovery drills.

**Pass when:** `bash verify.sh recovery` passes on cp1 after each fault is
repaired; all nodes recover, expiry output is recorded and the renewed API server
is healthy. Do not stop containerd on all control planes at once.

<!-- SOLUTION -->
```bash
# WORKER root shell: diagnose and restore before moving to the next fault.
systemctl stop containerd
systemctl status containerd --no-pager || true
journalctl -u containerd -n 50 --no-pager
crictl info || true
systemctl start containerd
crictl info
systemctl stop kubelet
journalctl -u kubelet -n 50 --no-pager
systemctl start kubelet
# CP1 after each repair
export KUBECONFIG=/etc/kubernetes/admin.conf
kubectl get nodes
kubectl wait --for=condition=Ready nodes --all --timeout=300s
bash verify.sh recovery
# CP3 ONLY: renew and restart this API server; other control planes stay running.
kubeadm certs check-expiration
cp -a /etc/kubernetes/pki /root/cka-pki-before-renew
kubeadm certs renew apiserver
mv /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.cka.yaml
sleep 25
mv /root/kube-apiserver.cka.yaml /etc/kubernetes/manifests/kube-apiserver.yaml
sleep 25
kubeadm certs check-expiration
# CP1
kubectl get --raw='/readyz?verbose'
bash verify.sh recovery
```
