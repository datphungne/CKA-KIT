# VM cluster operations capstone

**Your mission:** Complete a 90-minute practical review using the HA cluster
without opening the reference answer. Collect live evidence for every requirement.

1. Confirm three control planes, healthy etcd quorum, all nodes on 1.37.0 and the load-balanced API endpoint.
2. Create a least-privilege ServiceAccount in namespace vm-check that can list Pods but cannot read Secrets. Prove both permissions using impersonation.
3. Deploy two web replicas with probes and requests/limits, expose their Service, and restrict ingress to the test client using NetworkPolicy. Prove allowed and denied traffic using the Service IP.
4. Recreate a consumer of the CSI claim and verify its data persists. Drain/uncordon the worker and inspect rescheduling and any local-storage constraints.
5. Back up etcd, validate the snapshot, repair one node-service fault, then rerun the full acceptance checklist.

**Pass when:** `bash verify.sh capstone` passes on cp1; RBAC allowed/denied,
NetworkPolicy allowed/denied, CSI data after Pod recreation, and the validated
snapshot are all demonstrated. Review these functional results manually; the
verifier checks cluster health and CSI state but does not award an official score.

<!-- SOLUTION -->
```bash
# CP1 root shell, after lessons 01–06.
export KUBECONFIG=/etc/kubernetes/admin.conf
kubectl -n vm-check create serviceaccount pod-reader
kubectl -n vm-check create role pod-reader --verb=get,list,watch --resource=pods
kubectl -n vm-check create rolebinding pod-reader --role=pod-reader --serviceaccount=vm-check:pod-reader
kubectl auth can-i list pods -n vm-check --as=system:serviceaccount:vm-check:pod-reader
kubectl auth can-i get secrets -n vm-check --as=system:serviceaccount:vm-check:pod-reader
# Expected answers above are yes and no respectively.
kubectl -n vm-check label pod client access=allowed --overwrite
kubectl -n vm-check apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-client-only
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          access: allowed
    ports:
    - protocol: TCP
      port: 80
EOF
kubectl -n vm-check patch deploy web --type=strategic -p '{"spec":{"template":{"spec":{"containers":[{"name":"nginx","resources":{"requests":{"cpu":"25m","memory":"16Mi"},"limits":{"cpu":"200m","memory":"96Mi"}},"readinessProbe":{"httpGet":{"path":"/","port":80}},"livenessProbe":{"httpGet":{"path":"/","port":80},"initialDelaySeconds":10}}]}}}}'
kubectl -n vm-check rollout status deploy/web --timeout=180s
IP=$(kubectl -n vm-check get svc web -o jsonpath='{.spec.clusterIP}')
kubectl -n vm-check exec client -- wget -T 5 -qO- "http://$IP"
kubectl -n vm-check run denied --image=busybox:1.36 --command -- sleep 86400
kubectl -n vm-check wait --for=condition=Ready pod/denied --timeout=120s
kubectl -n vm-check exec denied -- sh -c 'if wget -T 3 -qO- "$1"; then exit 1; else echo blocked; fi' check "http://$IP"
cat > /root/cka-csi-consumer.yaml <<'CONSUMER'
apiVersion: v1
kind: Pod
metadata:
  name: csi-proof
  namespace: vm-check
spec:
  containers:
  - name: reader
    image: busybox:1.36
    command: [sh, -c, 'test "$(cat /data/proof)" = csi-ready && sleep 86400']
    volumeMounts:
    - name: data
      mountPath: /data
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: csi-proof
CONSUMER
kubectl -n vm-check delete pod csi-proof --wait=true
kubectl apply -f /root/cka-csi-consumer.yaml
kubectl -n vm-check wait --for=condition=Ready pod/csi-proof --timeout=180s
kubectl -n vm-check exec csi-proof -- cat /data/proof
kubectl get pv -o yaml
kubectl drain cka-vm-worker --ignore-daemonsets --delete-emptydir-data --force
kubectl -n vm-check get pods -o wide
# Local CSI storage stays tied to its node; inspect Pending events instead of
# removing PV affinity or replacing the claim. Restore the node, then consumers.
kubectl uncordon cka-vm-worker
kubectl wait --for=condition=Ready node/cka-vm-worker --timeout=180s
kubectl -n vm-check get pod client >/dev/null 2>&1 || kubectl -n vm-check run client --image=busybox:1.36 --labels=access=allowed --command -- sleep 86400
kubectl -n vm-check label pod client access=allowed --overwrite
kubectl apply -f /root/cka-csi-consumer.yaml
kubectl -n vm-check wait --for=condition=Ready pod/client pod/csi-proof --timeout=180s
ETCD_ID=$(crictl ps --name etcd -q | head -1)
crictl exec "$ETCD_ID" etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/healthcheck-client.crt --key=/etc/kubernetes/pki/etcd/healthcheck-client.key snapshot save /var/lib/etcd/cka-capstone.db
crictl exec "$ETCD_ID" etcdutl snapshot status /var/lib/etcd/cka-capstone.db -w table
# WORKER root shell: inspect the failure, then restore this node.
systemctl stop kubelet
journalctl -u kubelet -n 30 --no-pager
systemctl start kubelet
# CP1
kubectl wait --for=condition=Ready nodes --all --timeout=300s
bash verify.sh capstone
```
