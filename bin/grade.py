#!/usr/bin/env python3
"""Read-only practical CKA lab verifier. No external Python dependencies.

The grader checks observable Kubernetes state; some administration work requires
manual proof and is explicitly labelled MANUAL, never silently marked passed.
"""
from __future__ import annotations
import json
import pathlib
import re
import subprocess
import sys
import os
import atexit
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED_CONTEXT = "kind-cka-14d"
sys.path.insert(0, str(ROOT / 'lib'))
from safety import MAX_DAY, snapshot
if len(sys.argv) != 2 or not sys.argv[1].isdigit() or not 1 <= int(sys.argv[1]) <= MAX_DAY:
    sys.exit(f"Usage: python3 bin/grade.py <1..{MAX_DAY}>")
DAY = int(sys.argv[1]); NS = f"cka-d{DAY:02d}"
from session_files import answer_root
ANSWERS = answer_root(DAY)


def cmd(*args: str, timeout: int = 12) -> tuple[bool, str]:
    try:
        run = subprocess.run(list(args), text=True, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return False, ""
    return run.returncode == 0, run.stdout.strip()


try:
    config = snapshot(DAY)
except Exception as exc:
    sys.exit(f'REFUSED: {exc}')
os.environ['KUBECONFIG'] = config
atexit.register(lambda: pathlib.Path(config).unlink(missing_ok=True))


def obj(kind: str, name: str, ns: str | None = NS) -> dict[str, Any]:
    args = ["kubectl"] + (["-n", ns] if ns else []) + ["get", kind, name, "-o", "json"]
    good, out = cmd(*args)
    if not good:
        return {}
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {}


def path(data: dict, *parts: str | int, default: Any = None) -> Any:
    cur: Any = data
    for part in parts:
        try:
            cur = cur[part]
        except (IndexError, TypeError, KeyError):
            return default
    return cur


def image(kind: str, name: str) -> str:
    r = obj(kind, name)
    p = ("spec", "template", "spec", "containers", 0, "image") if kind in ("deploy", "ds") else ("spec", "containers", 0, "image")
    return path(r, *p, default="")


def ready(kind: str, name: str, count: int = 1) -> bool:
    r = obj(kind, name)
    if not r:
        return False
    if kind == "pod":
        return path(r, "status", "phase") == "Running" and all(x.get("ready") for x in path(r, "status", "containerStatuses", default=[])) and len(path(r, "status", "containerStatuses", default=[])) > 0
    return path(r, "spec", "replicas", default=1) == count and path(r, "status", "readyReplicas", default=0) == count and path(r, "status", "updatedReplicas", default=0) == count


def all_nodes_ready() -> bool:
    good, raw = cmd("kubectl", "get", "nodes", "-o", "json")
    if not good:
        return False
    nodes = json.loads(raw).get("items", [])
    return len(nodes) >= 3 and all(not n["spec"].get("unschedulable", False) and any(c["type"] == "Ready" and c["status"] == "True" for c in n["status"]["conditions"]) for n in nodes)


def svc(name: str, selector: dict[str, str], service_port: int, target: int | None = None, node_port: int | None = None) -> bool:
    s = obj("svc", name); ports = path(s, "spec", "ports", default=[])
    return (bool(s) and all(path(s, "spec", "selector", k) == v for k, v in selector.items()) and any(p.get("port") == service_port and (target is None or p.get("targetPort") == target) and (node_port is None or p.get("nodePort") == node_port) for p in ports))


def endpoints(name: str) -> bool:
    good, raw = cmd("kubectl", "-n", NS, "get", "endpointslice", "-l", f"kubernetes.io/service-name={name}", "-o", "json")
    if not good:
        return False
    return any(ep.get("conditions", {}).get("ready", True) for item in json.loads(raw).get("items", []) for ep in item.get("endpoints", []))


def volume(name: str, size: str | None = None) -> bool:
    p = obj("pvc", name)
    return bool(p) and path(p, "status", "phase") == "Bound" and (size is None or path(p, "spec", "resources", "requests", "storage") == size)


def has_mount(pod_name: str, claim: str, at: str) -> bool:
    p = obj("pod", pod_name)
    volumes = {v.get("name") for v in path(p, "spec", "volumes", default=[]) if v.get("persistentVolumeClaim", {}).get("claimName") == claim}
    return ready("pod", pod_name) and any(m.get("name") in volumes and m.get("mountPath") == at for c in path(p, "spec", "containers", default=[]) for m in c.get("volumeMounts", []))


def proof(pod: str, filename: str, expected: str) -> bool:
    good, output = cmd("kubectl", "-n", NS, "exec", pod, "--", "cat", filename)
    return good and output == expected


def can(sa: str, verb: str, resource: str, namespace: str | None = NS) -> bool:
    args = ["kubectl", "auth", "can-i", verb, resource, "--as", f"system:serviceaccount:{NS}:{sa}"]
    if namespace:
        args += ["-n", namespace]
    good, out = cmd(*args)
    return good and out == "yes"


def policies(name: str, selected_label: dict[str, str], from_label: dict[str, str]) -> bool:
    p = obj("networkpolicy", name)
    ingresses = path(p, "spec", "ingress", default=[])
    rules = [r for ingress in ingresses for r in ingress.get("from", [])]
    ports = [p for ingress in ingresses for p in ingress.get("ports", [])]
    return bool(p) and all(path(p, "spec", "podSelector", "matchLabels", k) == v for k,v in selected_label.items()) and all(any(rule.get("podSelector", {}).get("matchLabels", {}).get(k) == v for rule in rules) for k,v in from_label.items()) and any(x.get("port") == 80 and x.get("protocol", "TCP") == "TCP" for x in ports)


def traffic(client: str, service: str, expect_success: bool = True) -> bool:
    if not ready("pod", client):
        return False
    # If no Service exists, target a backend Pod IP directly.
    target = service
    if not obj("svc", service):
        good, raw = cmd("kubectl", "-n", NS, "get", "pods", "-l", f"app={service}", "-o", "json")
        if not good:
            return False
        pods = json.loads(raw).get("items", [])
        if not pods:
            return False
        target = pods[0].get("status", {}).get("podIP", "")
        if not target:
            return False
    good, _ = cmd("kubectl", "-n", NS, "exec", client, "--", "wget", "-T", "3", "-q", "-O", "/dev/null", f"http://{target}:80", timeout=8)
    return good if expect_success else not good


def env_source(kind: str, name: str, key: str, source_type: str, source_name: str) -> bool:
    r = obj(kind, name)
    p = ("spec", "template", "spec", "containers") if kind == "deploy" else ("spec", "containers")
    envs = [e for c in path(r, *p, default=[]) for e in c.get("env", [])]
    field = "configMapKeyRef" if source_type == "configmap" else "secretKeyRef"
    return any(e.get("name") == key and e.get("valueFrom", {}).get(field, {}).get("name") == source_name for e in envs)


def probe(name: str, probe_type: str, port: int) -> bool:
    d = obj("deploy", name)
    return any(path(c, probe_type, "httpGet", "port") == port for c in path(d, "spec", "template", "spec", "containers", default=[]))


def file_contains(filename: str, *parts: str) -> bool:
    target = ANSWERS / filename
    return target.is_file() and all(p in target.read_text(errors="replace") for p in parts)


def role_ok(sa: str, allowed: str, forbidden: str, resource: str) -> bool:
    return bool(obj("sa", sa)) and can(sa, allowed, resource) and not can(sa, forbidden, resource)


SAFE_USER_KEYS = {"client-certificate-data", "client-key-data", "token", "username", "password"}
SAFE_CLUSTER_KEYS = {"server", "certificate-authority-data", "tls-server-name", "insecure-skip-tls-verify"}


def learner_kubeconfig_works(filename: str) -> bool:
    """Run `kubectl cluster-info` against a learner-written kubeconfig without trusting it.

    The grader runs in the console container (which holds the Docker socket). A kubeconfig can
    make kubectl execute programs (users[].user.exec / auth-provider) or read arbitrary files
    (*-file / tokenFile keys), so only inline credentials are accepted, and kubectl reads a
    re-serialised copy so the file cannot be swapped between validation and use.
    """
    import tempfile
    import yaml
    try:
        data = yaml.safe_load((ANSWERS / filename).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return False
    if not isinstance(data, dict):
        return False
    users = [u.get("user") or {} for u in data.get("users") or [] if isinstance(u, dict)]
    clusters = [c.get("cluster") or {} for c in data.get("clusters") or [] if isinstance(c, dict)]
    if not all(isinstance(u, dict) and set(u) <= SAFE_USER_KEYS for u in users):
        print("  [INFO] kubeconfig rejected: only inline credentials (no exec/auth-provider/file paths) are graded")
        return False
    if not all(isinstance(c, dict) and set(c) <= SAFE_CLUSTER_KEYS for c in clusters):
        print("  [INFO] kubeconfig rejected: unsupported cluster fields (e.g. proxy-url, certificate-authority path)")
        return False
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as copy:
        yaml.safe_dump(data, copy)
    try:
        return cmd("kubectl", "--kubeconfig", copy.name, "cluster-info")[0]
    finally:
        pathlib.Path(copy.name).unlink(missing_ok=True)


def rescheduled(deploy: str, label: str, min_age_gap: int = 30) -> bool:
    """True when at least one Pod was recreated well after the Deployment (e.g. evicted by a drain).

    A cordon/drain/uncordon round-trip leaves nodes and replica counts exactly as seeded,
    so the end state alone cannot prove the work was done.
    """
    from datetime import datetime
    created = path(obj("deploy", deploy), "metadata", "creationTimestamp")
    good, raw = cmd("kubectl", "-n", NS, "get", "pods", "-l", f"app={label}", "-o", "json")
    if not created or not good:
        return False
    parse = lambda ts: datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
    start = parse(created)
    return any((parse(p["metadata"]["creationTimestamp"]) - start).total_seconds() >= min_age_gap
               for p in json.loads(raw).get("items", []))


LAB_NODES = {"cka-14d-control-plane", "cka-14d-worker", "cka-14d-worker2"}


def node_sh(node: str, script: str, timeout: int = 25) -> tuple[bool, str]:
    """Read-only inspection of a kind node (the grader runs in the console, which owns Docker)."""
    if node not in LAB_NODES:
        return False, ""
    return cmd("docker", "exec", node, "sh", "-c", script, timeout=timeout)


def can_user(user: str, verb: str, resource: str) -> bool:
    good, out = cmd("kubectl", "auth", "can-i", verb, resource, "--as", user, "-n", NS)
    return good and out == "yes"


def epoch(ts: str | None) -> float:
    from datetime import datetime, timezone
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() if ts else 0.0


def etcd_data_dir() -> str:
    good, out = node_sh("cka-14d-control-plane", "grep -E '^ +path: /var/lib/etcd' /etc/kubernetes/manifests/etcd.yaml")
    return out.split("path:")[-1].strip() if good and "path:" in out else ""


def etcd_backup_fresh() -> bool:
    drill = obj("cm", "etcd-drill")
    good, out = node_sh("cka-14d-control-plane", "etcdutl snapshot status /opt/cka-etcd/backup.db -w json && stat -c %Y /opt/cka-etcd/backup.db")
    lines = out.splitlines()
    if not drill or not good or len(lines) < 2:
        return False
    try:
        status = json.loads(lines[-2])
    except json.JSONDecodeError:
        return False
    return status.get("revision", 0) > 0 and float(lines[-1]) >= epoch(path(drill, "metadata", "creationTimestamp"))


def apiserver_restarted_after_etcd() -> bool:
    """A kube-apiserver that survived the restore serves a stale watch cache."""
    good, out = node_sh("cka-14d-control-plane", "crictl ps -o json")
    if not good:
        return False
    created = {c["metadata"]["name"]: int(c.get("createdAt", 0)) for c in json.loads(out).get("containers", [])}
    return created.get("kube-apiserver", 0) > created.get("etcd", 0) > 0


def etcd_restored() -> bool:
    want = path(obj("cm", "etcd-drill"), "data", "restoreDir")
    return (bool(want) and etcd_data_dir() == want and apiserver_restarted_after_etcd()
            and bool(obj("cm", "keep-me")) and not obj("cm", "after-backup") and all_nodes_ready())


def csr_issued(name: str) -> bool:
    c = obj("csr", name, None)
    approved = any(x.get("type") == "Approved" and x.get("status", "True") == "True" for x in path(c, "status", "conditions", default=[]))
    return approved and bool(path(c, "status", "certificate")) and path(c, "spec", "signerName") == "kubernetes.io/kube-apiserver-client"


def quota_ok() -> bool:
    hard = path(obj("quota", "ns-quota"), "spec", "hard", default={})
    want = {"pods": "20", "requests.cpu": "2", "requests.memory": "2Gi", "limits.cpu": "4", "limits.memory": "4Gi"}
    return all(str(hard.get(k)) == v for k, v in want.items())


def limitrange_ok() -> bool:
    items = path(obj("limitrange", "ns-limits"), "spec", "limits", default=[])
    c = next((i for i in items if i.get("type") == "Container"), {})
    return (c.get("default", {}).get("cpu") == "200m" and c.get("default", {}).get("memory") == "128Mi"
            and c.get("defaultRequest", {}).get("cpu") == "100m" and c.get("defaultRequest", {}).get("memory") == "64Mi")


def pods_on_distinct_nodes(label: str, count: int) -> bool:
    good, raw = cmd("kubectl", "-n", NS, "get", "pods", "-l", label, "-o", "json")
    if not good:
        return False
    nodes = [p["spec"].get("nodeName") for p in json.loads(raw).get("items", []) if p.get("status", {}).get("phase") == "Running"]
    return len(nodes) == count and len(set(nodes)) == count


def hpa_ok() -> bool:
    h = obj("hpa", "hpa-app")
    metrics = path(h, "spec", "metrics", default=[])
    cpu = any(path(m, "resource", "name") == "cpu" and path(m, "resource", "target", "averageUtilization") == 50 for m in metrics)
    current = any(path(m, "resource", "current", "averageUtilization") is not None for m in path(h, "status", "currentMetrics", default=[]) or [])
    return (path(h, "spec", "scaleTargetRef", "name") == "hpa-app" and path(h, "spec", "minReplicas") == 1
            and path(h, "spec", "maxReplicas") == 5 and cpu and current)


def secure_pod_ok() -> bool:
    p = obj("pod", "secure-pod")
    pod_sc = path(p, "spec", "securityContext", default={})
    c_sc = path(p, "spec", "containers", 0, "securityContext", default={})
    good, uid = cmd("kubectl", "-n", NS, "exec", "secure-pod", "--", "id", "-u")
    return (ready("pod", "secure-pod") and good and uid == "1000"
            and pod_sc.get("runAsUser") == 1000 and pod_sc.get("runAsGroup") == 3000 and pod_sc.get("fsGroup") == 2000
            and (pod_sc.get("runAsNonRoot") or c_sc.get("runAsNonRoot")) is True
            and c_sc.get("allowPrivilegeEscalation") is False and c_sc.get("readOnlyRootFilesystem") is True
            and "ALL" in path(c_sc, "capabilities", "drop", default=[]))


def native_sidecar(pod: str, name: str) -> bool:
    inits = path(obj("pod", pod), "spec", "initContainers", default=[])
    return any(c.get("name") == name and c.get("restartPolicy") == "Always" for c in inits)


def http_from(namespace: str, pod: str, url: str) -> bool:
    good, _ = cmd("kubectl", "-n", namespace, "exec", pod, "--", "wget", "-T", "3", "-q", "-O", "/dev/null", url, timeout=10)
    return good


def resolves(pod: str, name: str) -> bool:
    # busybox nslookup can exit 1 on short names even when the A record resolved; read the output.
    out = cmd("kubectl", "-n", NS, "exec", pod, "--", "nslookup", name, timeout=12)[1]
    return "canonical name" in out or ("Name:" in out and "Address" in out.split("Name:", 1)[1])


def default_deny_ok() -> bool:
    spec = path(obj("networkpolicy", "default-deny"), "spec", default={})
    return (spec.get("podSelector") in ({}, None) and set(spec.get("policyTypes", [])) == {"Ingress", "Egress"}
            and not spec.get("ingress") and not spec.get("egress") and bool(obj("networkpolicy", "allow-dns")))


def crd_ok() -> bool:
    c = obj("crd", "backups.cka.io", None)
    v1 = next((v for v in path(c, "spec", "versions", default=[]) if v.get("name") == "v1"), {})
    spec_schema = path(v1, "schema", "openAPIV3Schema", "properties", "spec", default={})
    established = any(x.get("type") == "Established" and x.get("status") == "True" for x in path(c, "status", "conditions", default=[]))
    return (established and path(c, "spec", "scope") == "Namespaced" and path(c, "spec", "names", "kind") == "Backup"
            and "bk" in path(c, "spec", "names", "shortNames", default=[]) and v1.get("served") and v1.get("storage")
            and "schedule" in spec_schema.get("required", []) and path(spec_schema, "properties", "retention", "minimum") == 1)


def helm_rolled_back() -> bool:
    good, raw = cmd("helm", "-n", NS, "history", "rollback-web", "-o", "json")
    if not good:
        return False
    history = json.loads(raw)
    return (len(history) >= 3 and history[-1].get("status") == "deployed" and "Rollback to 1" in history[-1].get("description", "")
            and ready("deploy", "mini-web") and image("deploy", "mini-web") == "nginx:1.27")


def kustomized() -> bool:
    good, raw = cmd("kubectl", "-n", NS, "get", "configmaps", "-o", "json")
    generated = [c for c in json.loads(raw).get("items", []) if c["metadata"]["name"].startswith("prod-web-config-")] if good else []
    return (ready("deploy", "prod-overlay-web") and path(obj("deploy", "prod-overlay-web"), "metadata", "labels", "env") == "prod"
            and any(path(c, "data", "MODE") == "prod" and path(c, "metadata", "labels", "env") == "prod" for c in generated))


def no_taint(key: str) -> bool:
    good, out = cmd("kubectl", "get", "nodes", "-o", "json")
    return good and not any(t.get("key") == key for n in json.loads(out).get("items", []) for t in n.get("spec", {}).get("taints", []))


def ingress_gateway_ok() -> bool:
    from workshops import check_task
    ingress = obj('ingress', 'api-ingress')
    rules = path(ingress, 'spec', 'rules', default=[])
    ingress_spec = (path(ingress, 'spec', 'ingressClassName') == 'cka-traefik'
        and any(r.get('host') == 'cka.local' and any(
            p.get('path') == '/' and p.get('pathType') == 'Prefix'
            and path(p, 'backend', 'service', 'name') == 'api-svc'
            and path(p, 'backend', 'service', 'port', 'number') == 8080
            for p in r.get('http', {}).get('paths', [])) for r in rules))
    route = obj('HTTPRoute', 'api-route')
    route_spec = ('gateway.cka.local' in path(route, 'spec', 'hostnames', default=[])
        and any(b.get('name') == 'api-svc' and b.get('port') == 8080
                for r in path(route, 'spec', 'rules', default=[]) for b in r.get('backendRefs', [])))
    checks = [
        {'type':'condition','kind':'Gateway','name':'api-gateway','condition':'Programmed'},
        {'type':'route_conditions','name':'api-route','gateway':'api-gateway'},
    ]
    for host in ('cka.local', 'gateway.cka.local'):
        checks.append({'type':'exec','pod':'dns-client','args':['wget','-T','5','-qO-',
            f'--header=Host: {host}','http://cka-traefik.cka-network-system.svc.cluster.local'],
            'contains':['Welcome to nginx']})
    return ingress_spec and route_spec and not check_task({'checks':checks}, NS, cmd, ANSWERS)


TASKS: dict[int, list[tuple[str, Any]]] = {
  1: [
    ("Pod web-pod spec and Ready", lambda: ready("pod", "web-pod") and image("pod", "web-pod") == "nginx:1.27" and path(obj("pod", "web-pod"), "metadata", "labels", "app") == "web"),
    ("Deployment frontend 3/3", lambda: ready("deploy", "frontend", 3) and image("deploy", "frontend") == "nginx:1.27"),
    ("Redis Pod and generated YAML", lambda: ready("pod", "cache-pod") and file_contains("day01-cache.yaml", "cache-pod", "redis:7")),
    ("Filtered frontend file", lambda: (ANSWERS / "day01-frontend.txt").is_file() and sorted((ANSWERS / "day01-frontend.txt").read_text().split()) == ["sample-front-a", "sample-front-b"]),
    ("All current Pod names exported", lambda: (ANSWERS / "day01-pods.txt").is_file() and (lambda a: a == sorted(a) and a == sorted(item["metadata"]["name"] for item in json.loads(cmd("kubectl", "-n", NS, "get", "pods", "-o", "json")[1]).get("items", [])))((ANSWERS / "day01-pods.txt").read_text().split())),
  ],
  2: [
    ("Store rolled back to 1.26; 4/4", lambda: ready("deploy", "store", 4) and image("deploy", "store") == "nginx:1.26" and path(obj("deploy", "store"), "metadata", "annotations", "deployment.kubernetes.io/revision") not in (None,"1")),
    ("ConfigMap/Secret injected into Pod", lambda: path(obj("cm", "app-config"), "data", "MODE") == "production" and bool(obj("secret", "app-secret")) and ready("pod", "config-test") and env_source("pod", "config-test", "MODE", "configmap", "app-config") and env_source("pod", "config-test", "TOKEN", "secret", "app-secret")),
    ("Required node affinity", lambda: ready("pod", "ssd-pod") and bool(path(obj("pod", "ssd-pod"), "spec", "affinity", "nodeAffinity", "requiredDuringSchedulingIgnoredDuringExecution"))),
    ("Toleration target and taint cleanup", lambda: ready("pod", "tolerant-pod") and any(t.get("key") == "dedicated" and t.get("value") == "exam" and t.get("effect") == "NoSchedule" for t in path(obj("pod", "tolerant-pod"), "spec", "tolerations", default=[])) and no_taint("dedicated")),
    ("Healthy deployment probes/limits", lambda: ready("deploy", "healthy-web", 2) and probe("healthy-web", "readinessProbe", 80) and probe("healthy-web", "livenessProbe", 80) and path(obj("deploy", "healthy-web"), "spec", "template", "spec", "containers", 0, "resources", "requests", "cpu") == "100m" and path(obj("deploy", "healthy-web"), "spec", "template", "spec", "containers", 0, "resources", "limits", "memory") == "128Mi"),
  ],
  3: [
    ("ClusterIP service with ready endpoints", lambda: svc("api-svc", {"app":"api"},8080,80) and endpoints("api-svc")),
    ("NodePort 30080", lambda: svc("frontend-nodeport",{"app":"frontend"},80,80,30080) and endpoints("frontend-nodeport")),
    ("DNS resolves from client, evidence saved", lambda: svc("database",{"app":"database"},80,80) and file_contains("day03-dns.txt", "database")),
    ("NetworkPolicy enforced: trusted yes, outsider no", lambda: policies("database-ingress",{"app":"database"},{"role":"frontend"}) and traffic("trusted","database") and traffic("outsider","database",False)),
    ("Ingress and Gateway route real HTTP", lambda: ingress_gateway_ok()),
  ],
  4: [
    ("PV+PVC bound to static local volume", lambda: volume("data-claim", "500Mi") and path(obj("pvc","data-claim"),"spec","volumeName") == "cka-d04-local-pv"),
    ("Persistence after Pod recreation", lambda: has_mount("data-writer","data-claim","/data") and proof("data-writer","/data/proof.txt","hello-cka")),
    ("Dynamic claim mounted", lambda: volume("dynamic-claim","1Gi") and has_mount("dynamic-reader","dynamic-claim","/data")),
    ("Access modes and Filesystem", lambda: volume("mode-claim","200Mi") and "ReadWriteOnce" in path(obj("pvc","mode-claim"),"spec","accessModes",default=[]) and path(obj("pvc","mode-claim"),"spec","volumeMode") in (None,"Filesystem")),
    ("Retain: Released, re-bound, data kept", lambda: path(obj("pv","cka-d04-local-pv",None),"spec","persistentVolumeReclaimPolicy") == "Retain" and file_contains("day04-reclaim.txt", "Released") and proof("data-writer","/data/proof.txt","hello-cka")),
  ],
  5: [
    ("Control-plane discovery notes", lambda: file_contains("day05-cluster.txt","cka-14d")),
    ("Redacted kubeadm join command", lambda: file_contains("day05-join.txt", "kubeadm", "join") and not re.search(r"--token\s+[a-z0-9]{6}\.[a-z0-9]{16}", (ANSWERS / "day05-join.txt").read_text())),
    ("Four static Pod summary", lambda: file_contains("day05-static-pods.txt", "kube-apiserver", "kube-controller-manager", "kube-scheduler", "etcd")),
    ("etcd snapshot validated [MANUAL]", None),
    ("VM kubeadm and restore [MANUAL]", None),
  ],
  6: [
    ("All worker nodes schedulable; app 3/3", lambda: all_nodes_ready() and ready("deploy","maintenance-app",3) and rescheduled("maintenance-app","maintenance-app")),
    ("Namespace pod-reader Role+RoleBinding", lambda: role_ok("auditor","list","delete","pods") and bool(obj("role","pod-reader")) and bool(obj("rolebinding","auditor-binding"))),
    ("Cluster node-reader RoleBinding", lambda: bool(obj("clusterrole","cka-d06-node-reader",None)) and bool(obj("clusterrolebinding","cka-d06-node-reader",None)) and bool(obj("sa","node-auditor")) and can("node-auditor","list","nodes",None) and not can("node-auditor","patch","nodes",None)),
    ("Helm chart deployed at 3 replicas", lambda: ready("deploy","mini-web",3) and bool(cmd("helm","-n",NS,"status","cka-d06-web")[0])),
    ("Kustomize overlay deployed", lambda: ready("deploy","overlay-web",2) and image("deploy","overlay-web") == "nginx:1.27"),
  ],
  7: [
    ("CrashLoopBackOff repaired", lambda: ready("pod","broken-app") and path(obj("pod","broken-app"),"status","containerStatuses",0,"restartCount",default=999) <= 2),
    ("Bad image repaired", lambda: ready("deploy","broken-image",1) and image("deploy","broken-image") == "nginx:1.27"),
    ("Pending CPU request reduced", lambda: ready("pod","pending-app") and path(obj("pod","pending-app"),"spec","containers",0,"resources","requests","cpu") == "100m"),
    ("Service selector repaired", lambda: svc("backend-svc",{"app":"backend"},80,80) and endpoints("backend-svc")),
    ("Probe corrected", lambda: ready("deploy","broken-probe",2) and probe("broken-probe","readinessProbe",80)),
  ],
  8: [
    ("Service targetPort repaired", lambda: svc("upstream-svc",{"app":"upstream"},80,80) and endpoints("upstream-svc")),
    ("DNS evidence", lambda: file_contains("day08-dns.txt","dns-backend-svc") and ready("deploy","dns-backend",1)),
    ("Pinned Pod on restored worker", lambda: ready("pod","pinned-app") and all_nodes_ready()),
    ("kubelet stop/restore exercise [MANUAL]", None),
    ("API server break/restore exercise [MANUAL]", None),
  ],
  9: [
    ("RollingUpdate Deployment 4/4", lambda: ready("deploy","payments",4) and image("deploy","payments") == "nginx:1.27" and path(obj("deploy","payments"),"spec","strategy","rollingUpdate","maxUnavailable") in (1,"1")),
    ("RBAC viewer config-reader", lambda: role_ok("viewer","list","delete","configmaps") and can("viewer","get","configmaps") and not can("viewer","get","secrets") and bool(obj("rolebinding","viewer-config"))),
    ("Database allow-only NetworkPolicy", lambda: policies("db-allow-api",{"app":"db"},{"role":"api"}) and traffic("role-client","db") and traffic("random-client","db",False)),
    ("2Gi claim mounted", lambda: volume("payments-data","2Gi") and has_mount("payments-writer","payments-data","/var/lib/data")),
    ("Service selector fixed", lambda: svc("bad-svc",{"app":"api"},80,80) and endpoints("bad-svc")),
  ],
  10: [
    ("Cluster admin snapshot/evidence [MANUAL]", None),
    ("Endpoints, image and policy", lambda: svc("backend-svc",{"app":"backend"},80,80) and endpoints("backend-svc") and ready("deploy","bad-image") and svc("bad-image-svc",{"app":"bad-image"},80,80) and policies("trusted-only",{"app":"backend"},{"role":"trusted"}) and traffic("trusted-client","backend-svc") and traffic("untrusted-client","backend-svc",False)),
    ("Workload with probe and ConfigMap", lambda: ready("deploy","mock-web",3) and image("deploy","mock-web") == "nginx:1.27" and probe("mock-web","readinessProbe",80) and env_source("deploy","mock-web","MODE","configmap","mock-config")),
    ("Role read-only and nodes ready", lambda: role_ok("mock-viewer","list","delete","pods") and bool(obj("role","mock-reader")) and all_nodes_ready() and file_contains("day10-maintenance.txt")),
    ("PVC storage and proof", lambda: volume("mock-data","1Gi") and has_mount("mock-writer","mock-data","/data") and proof("mock-writer","/data/proof.txt","mock-10")),
  ],
  11: [
    ("OOMKilled repaired with 512Mi limit", lambda: ready("pod","memory-hog") and path(obj("pod","memory-hog"),"spec","containers",0,"resources","limits","memory") == "512Mi"),
    ("Readiness corrected", lambda: ready("deploy","probe-failure",2) and probe("probe-failure","readinessProbe",80)),
    ("Service targetPort fixed", lambda: svc("web-svc",{"app":"web"},80,80) and endpoints("web-svc")),
    ("Fixed kubeconfig copy", lambda: learner_kubeconfig_works("day11-kubeconfig.yaml")),
    ("Scheduler fault drill [MANUAL]", None),
  ],
  12: [
    ("Admin snapshot and drain evidence [MANUAL]", None),
    ("Image/selector repaired + nodes healthy", lambda: ready("deploy","faulty-image") and image("deploy","faulty-image") == "nginx:1.27" and svc("payments-svc",{"app":"payments"},80,80) and endpoints("payments-svc") and all_nodes_ready()),
    ("NodePort and network policy", lambda: svc("payments-nodeport",{"app":"payments"},80,80,30080) and policies("payments-allow",{"app":"payments"},{"role":"allowed"}) and traffic("allowed-client","payments-svc") and traffic("net-client","payments-svc",False)),
    ("DaemonSet CronJob and ConfigMap", lambda: bool(obj("ds","log-agent")) and bool(obj("cronjob","daily-job")) and path(obj("cronjob","daily-job"),"spec","schedule") == "*/5 * * * *" and path(obj("cm","runtime-settings"),"data","MODE") == "test"),
    ("Backup claim mounted", lambda: volume("backup-claim","1Gi") and has_mount("backup-pod","backup-claim","/backup")),
  ],
  13: [
    ("Pods+Deployments sprint", lambda: all(ready("pod",n) for n in ("alpha","beta")) and ready("deploy","rapid-a",2) and ready("deploy","rapid-b",3)),
    ("Gateway service and policy", lambda: svc("gateway-svc",{"app":"gateway"},80,80) and endpoints("gateway-svc") and policies("gateway-allow",{"app":"gateway"},{"role":"tester"})),
    ("500Mi storage mounted", lambda: volume("speed-data","500Mi") and has_mount("speed-writer","speed-data","/data")),
    ("Read-only ConfigMap RBAC", lambda: role_ok("speed-auditor","list","delete","configmaps") and bool(obj("rolebinding","speed-binding"))),
    ("Broken rollout repaired", lambda: ready("deploy","broken-rollout") and image("deploy","broken-rollout") == "nginx:1.27"),
  ],
  14: [
    ("Cluster snapshot [MANUAL]", None),
    ("Billing, orders and logs", lambda: ready("deploy","billing") and image("deploy","billing") == "nginx:1.27" and svc("orders-svc",{"app":"orders"},80,80) and endpoints("orders-svc") and file_contains("day14-troubleshooting.txt")),
    ("Billing service and orders policy", lambda: svc("billing-svc",{"app":"billing"},8080,80) and endpoints("billing-svc") and policies("orders-allow",{"app":"orders"},{"role":"trusted"}) and traffic("trusted-client","orders-svc") and traffic("untrusted-client","orders-svc",False)),
    ("Final-web 3 replicas with Secret+probe", lambda: ready("deploy","final-web",3) and image("deploy","final-web") == "nginx:1.27" and env_source("deploy","final-web","TOKEN","secret","final-secret") and probe("final-web","readinessProbe",80)),
    ("Final proof stored", lambda: volume("final-claim","1Gi") and has_mount("final-writer","final-claim","/data") and proof("final-writer","/data/proof.txt","cka-final")),
  ],
  15: [
    ("etcd snapshot saved after setup and valid", etcd_backup_fresh),
    ("etcd restored into restoreDir; data rolled back", etcd_restored),
    ("kubeadm certificate expiration report", lambda: file_contains("day15-certs.txt", "apiserver", "RESIDUAL TIME")),
    ("CSR user jane: issued, read-only Pods, kubeconfig", lambda: csr_issued("jane") and can_user("jane","list","pods") and not can_user("jane","delete","pods") and file_contains("day15-jane.kubeconfig", "jane", "client-certificate-data")),
    ("Static Pod static-web on cka-14d-worker", lambda: ready("pod","static-web-cka-14d-worker") and bool(path(obj("pod","static-web-cka-14d-worker"),"metadata","annotations","kubernetes.io/config.mirror"))),
  ],
  16: [
    ("ResourceQuota + LimitRange defaults applied", lambda: quota_ok() and limitrange_ok() and ready("pod","defaulted") and path(obj("pod","defaulted"),"spec","containers",0,"resources") == {"requests": {"cpu": "100m", "memory": "64Mi"}, "limits": {"cpu": "200m", "memory": "128Mi"}}),
    ("PriorityClass critical-batch used by urgent", lambda: path(obj("priorityclass","critical-batch",None),"value") == 1000000 and path(obj("priorityclass","critical-batch",None),"preemptionPolicy") == "PreemptLowerPriority" and ready("pod","urgent") and path(obj("pod","urgent"),"spec","priorityClassName") == "critical-batch" and path(obj("pod","urgent"),"spec","priority") == 1000000),
    ("PodDisruptionBudget web-pdb", lambda: str(path(obj("pdb","web-pdb"),"spec","minAvailable")) == "2" and path(obj("pdb","web-pdb"),"spec","selector","matchLabels","app") == "web" and path(obj("pdb","web-pdb"),"status","disruptionsAllowed") == 1),
    ("spread-web replicas on distinct nodes", lambda: ready("deploy","spread-web",2) and any(t.get("topologyKey") == "kubernetes.io/hostname" for t in path(obj("deploy","spread-web"),"spec","template","spec","affinity","podAntiAffinity","requiredDuringSchedulingIgnoredDuringExecution",default=[])) and pods_on_distinct_nodes("app=spread-web", 2)),
    ("HPA hpa-app 1-5 @ 50% CPU with live metrics", hpa_ok),
  ],
  17: [
    ("Init container prepared nginx content", lambda: ready("pod","init-web") and len(path(obj("pod","init-web"),"spec","initContainers",default=[])) >= 1 and proof("init-web","/usr/share/nginx/html/index.html","ready from init")),
    ("Native sidecar streams app log", lambda: ready("pod","log-pair") and native_sidecar("log-pair","log-tail") and "tick" in cmd("kubectl","-n",NS,"logs","log-pair","-c","log-tail","--tail=5")[1]),
    ("secure-pod hardened security context", secure_pod_ok),
    ("Pod Security Admission baseline enforced", lambda: path(obj("ns",NS,None),"metadata","labels","pod-security.kubernetes.io/enforce") == "baseline" and path(obj("ns",NS,None),"metadata","labels","pod-security.kubernetes.io/warn") == "restricted" and not obj("pod","priv-test") and file_contains("day17-psa.txt","violates PodSecurity")),
    ("StatefulSet db with headless Service and claims", lambda: ready("sts","db",2) and path(obj("svc","db-headless"),"spec","clusterIP") == "None" and volume("data-db-0") and volume("data-db-1") and file_contains("day17-dns.txt","db-0.db-headless")),
  ],
  18: [
    ("default-deny both ways, DNS still allowed", lambda: default_deny_ok() and ready("pod","client") and resolves("client","web") and not http_from(NS,"client","http://web")),
    ("Only client -> api:80 allowed", lambda: bool(obj("networkpolicy","client-egress")) and bool(obj("networkpolicy","api-ingress")) and http_from(NS,"client","http://api") and not http_from(NS,"client","http://web") and not http_from(NS,"other-client","http://api")),
    ("web reachable from team=frontend namespace only", lambda: bool(obj("networkpolicy","web-from-frontend")) and http_from("cka-d18-frontend","fe-client","http://web.cka-d18") and not http_from(NS,"client","http://web")),
    ("ExternalName legacy-db", lambda: path(obj("svc","legacy-db"),"spec","type") == "ExternalName" and path(obj("svc","legacy-db"),"spec","externalName") == "api.cka-d18.svc.cluster.local" and resolves("client","legacy-db")),
    ("Selector-less manual-svc with EndpointSlice", lambda: bool(obj("svc","manual-svc")) and not path(obj("svc","manual-svc"),"spec","selector") and endpoints("manual-svc") and http_from(NS,"client","http://manual-svc")),
  ],
  19: [
    ("Previous-run error saved; crashy fixed", lambda: file_contains("day19-crash.txt","DB_HOST is not set") and ready("deploy","crashy") and any(e.get("name") == "DB_HOST" and e.get("value") == "db.local" for e in path(obj("deploy","crashy"),"spec","template","spec","containers",0,"env",default=[]))),
    ("Missing ConfigMap created", lambda: path(obj("cm","app-settings"),"data","LEVEL") == "info" and ready("deploy","config-app")),
    ("Missing PVC created", lambda: volume("logs-claim","200Mi") and ready("pod","needs-storage")),
    ("Bad nodeSelector removed", lambda: ready("deploy","wrong-node") and not path(obj("deploy","wrong-node"),"spec","template","spec","nodeSelector","disktype") and not cmd("kubectl","get","nodes","-l","disktype","-o","name")[1]),
    ("Top CPU consumer identified", lambda: (ANSWERS / "day19-top.txt").is_file() and (ANSWERS / "day19-top.txt").read_text().strip() == "cpu-burner"),
  ],
  20: [
    ("CRD backups.cka.io with schema", crd_ok),
    ("Backup nightly valid; broken rejected", lambda: path(obj("backups.cka.io","nightly"),"spec","schedule") == "0 2 * * *" and path(obj("backups.cka.io","nightly"),"spec","retention") == 7 and not obj("backups.cka.io","broken") and file_contains("day20-invalid.txt","retention")),
    ("Helm release rolled back to revision 1", helm_rolled_back),
    ("Own Kustomize overlay applied", kustomized),
    ("CRI, CNI and provisioner identified", lambda: (ANSWERS / "day20-interfaces.txt").is_file() and all(w in (ANSWERS / "day20-interfaces.txt").read_text(errors="replace").lower() for w in ("containerd", "calico", "rancher.io/local-path"))),
  ],
}

from workshops import load_workshop, grade_task
from chapters import chapter_graders, is_chapter
if is_chapter(DAY):
    TASKS[DAY] = chapter_graders(DAY, grade_task, cmd)
else:
    workshop = load_workshop(DAY)
    TASKS[DAY].extend((task['title'], None if task.get('manual') else lambda task=task: grade_task(task, workshop['namespace'], cmd)) for task in workshop['tasks'])

POINTS = {10:[25,20,15,25,15],12:[25,30,20,15,10],14:[25,30,20,15,10]}
TITLE = f"Chapter {DAY - 20}" if is_chapter(DAY) else f"Day {DAY:02d}"
print(f"CKA Practice {TITLE} — {NS} (read-only checks)")
passed = failed = manual = earned = 0
for index,(label,fn) in enumerate(TASKS[DAY],start=1):
    pts = POINTS.get(DAY,[0]*5)[index-1] if index <= 5 else 0
    if fn is None:
        manual += 1
        print(f"  [MANUAL] {DAY:02d}.{index} {label}" + (f" ({pts} pts ungraded)" if pts else ""))
        continue
    try:
        result = bool(fn())
    except Exception as exc:
        print(f"  [WARN] checker exception: {exc}")
        result = False
    if result:
        passed += 1
        earned += pts
        print(f"  [PASS]   {DAY:02d}.{index} {label}" + (f" (+{pts})" if pts else ""))
    else:
        failed += 1
        print(f"  [FAIL]   {DAY:02d}.{index} {label}")
print(f"Summary: {passed} passed, {failed} failed, {manual} manual")
if DAY in POINTS:
    print(f"Auto-verified minimum: {earned}/100. Manually score the {manual} admin task(s) before claiming a full mock score. Exercises 6-12 are extra practice outside the 100-point score.")
if failed:
    sys.exit(1)
