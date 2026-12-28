#!/usr/bin/env bash
# Read-only VM verifier. No repair commands and no dependence on learner evidence files.
set -euo pipefail
mode="${1:-}"
case "$mode" in infrastructure|cluster|ha|upgraded|interfaces|recovery|capstone) ;; *) echo 'Usage: bash verify.sh infrastructure|cluster|ha|upgraded|interfaces|recovery|capstone' >&2; exit 2 ;; esac
failures=0
check() {
  local label="$1"; shift
  if "$@"; then printf '[PASS] %s\n' "$label"; else printf '[FAIL] %s\n' "$label"; failures=$((failures+1)); fi
}
if [[ "$mode" == infrastructure ]]; then
  check 'containerd active' systemctl is-active --quiet containerd
  check 'swap disabled' bash -c '[[ $(wc -l < /proc/swaps) -eq 1 ]]'
  check 'IPv4 forwarding enabled' bash -c '[[ $(sysctl -n net.ipv4.ip_forward) == 1 ]]'
  check 'bridge netfilter enabled' bash -c '[[ $(sysctl -n net.bridge.bridge-nf-call-iptables) == 1 ]]'
  check 'systemd cgroups configured' grep -Eq 'SystemdCgroup[[:space:]]*=[[:space:]]*true' /etc/containerd/config.toml
  check 'CRI RuntimeReady' bash -c 'crictl info | python3 -c '\''import json,sys; c=json.load(sys.stdin)["status"]["conditions"]; sys.exit(not any(x["type"]=="RuntimeReady" and x["status"] for x in c))'\'''
  check 'kubeadm installed' kubeadm version -o short
  check 'kubelet installed' kubelet --version
  check 'kubectl installed' kubectl version --client=true
else
  export KUBECONFIG="${KUBECONFIG:-/etc/kubernetes/admin.conf}"
  check 'API healthy' kubectl --request-timeout=15s get --raw=/readyz
  min_nodes=2
  case "$mode" in ha|upgraded|recovery|capstone) min_nodes=4 ;; esac
  check 'all expected nodes Ready and schedulable' bash -o pipefail -c 'kubectl get nodes -o json | python3 -c '\''import json,sys; ns=json.load(sys.stdin)["items"]; sys.exit(not(len(ns)>=int(sys.argv[1]) and all(not n["spec"].get("unschedulable") and any(c["type"]=="Ready" and c["status"]=="True" for c in n["status"]["conditions"]) for n in ns)))'\'' "$1"' _ "$min_nodes"
  check 'load-balanced API endpoint' bash -o pipefail -c 'kubectl config view --minify -o jsonpath="{.clusters[0].cluster.server}" | grep -Fx https://192.168.56.10:6443'
  check 'application HTTP' kubectl -n vm-check exec client -- wget -T 5 -qO- http://web
  check 'cluster DNS' kubectl -n vm-check exec client -- nslookup kubernetes.default.svc.cluster.local
  case "$mode" in ha|upgraded|recovery|capstone)
    check 'three Ready control planes' bash -o pipefail -c 'kubectl get nodes -l node-role.kubernetes.io/control-plane -o json | python3 -c '\''import json,sys; ns=json.load(sys.stdin)["items"]; sys.exit(not(len(ns)==3 and all(any(c["type"]=="Ready" and c["status"]=="True" for c in n["status"]["conditions"]) for n in ns)))'\'''
    ETCD_ID="$(crictl ps --name etcd -q | head -1)"
    check 'all etcd endpoints healthy' crictl exec "$ETCD_ID" etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/healthcheck-client.crt --key=/etc/kubernetes/pki/etcd/healthcheck-client.key endpoint health --cluster
    check 'three etcd members' bash -o pipefail -c 'crictl exec "$1" etcdctl --endpoints=https://127.0.0.1:2379 --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/healthcheck-client.crt --key=/etc/kubernetes/pki/etcd/healthcheck-client.key member list -w json | python3 -c '\''import json,sys; sys.exit(len(json.load(sys.stdin)["members"])!=3)'\''' _ "$ETCD_ID"
    ;;
  esac
  case "$mode" in upgraded|capstone)
    check 'all kubelets upgraded to v1.37.0' bash -o pipefail -c 'kubectl get nodes -o json | python3 -c '\''import json,sys; ns=json.load(sys.stdin)["items"]; sys.exit(not ns or not all(n["status"]["nodeInfo"]["kubeletVersion"]=="v1.37.0" for n in ns))'\'''
    ;;
  esac
  case "$mode" in interfaces|capstone)
    check 'CSI driver registered' kubectl get csidriver hostpath.csi.k8s.io
    check 'CSI claim Bound and uses CSI PV' bash -o pipefail -c 'PV=$(kubectl -n vm-check get pvc csi-proof -o jsonpath="{.spec.volumeName}"); test -n "$PV" && kubectl get pv "$PV" -o json | python3 -c '\''import json,sys; p=json.load(sys.stdin); sys.exit(not(p["status"]["phase"]=="Bound" and p["spec"].get("csi",{}).get("driver")=="hostpath.csi.k8s.io"))'\'''
    check 'CSI data readable' bash -o pipefail -c 'kubectl -n vm-check exec csi-proof -- cat /data/proof | grep -Fx csi-ready'
    ;;
  esac
fi
printf 'VM checks: %d failure(s). Review the runbook functional evidence as well.\n' "$failures"
[[ "$failures" -eq 0 ]]
