# CKA VM administration labs

These seven labs are required for full curriculum practice. Day 05 exercises 13–19
display their tasks in the console, but commands run over **SSH on separate VMs**,
not in the browser's kind terminal. The kind grader reports MANUAL for these tasks.
Complete each lesson's acceptance checks and run the read-only verifier on the
indicated host. A text report alone does not establish a pass.

Use disposable Ubuntu 24.04 VMs on an isolated network. Reserve these addresses
or replace them consistently in all commands:

| Host | Address | Resources | Role |
| --- | --- | --- | --- |
| cka-vm-lb | 192.168.56.10 | 1 CPU / 1 GiB | HAProxy TCP endpoint |
| cka-vm-cp1 | 192.168.56.11 | 2 CPU / 3 GiB | initial control plane |
| cka-vm-cp2 | 192.168.56.12 | 2 CPU / 3 GiB | additional control plane |
| cka-vm-cp3 | 192.168.56.13 | 2 CPU / 3 GiB | additional control plane |
| cka-vm-worker | 192.168.56.14 | 2 CPU / 3 GiB | worker |

Start with lb + cp1 + worker for lesson 02; add cp2/cp3 for lesson 03. Budget about
13 GiB RAM for the full HA track. The Pod CIDR is 10.244.0.0/16 and must not overlap
the VM LAN, Docker, VPN or another reachable network. Allow node-to-node traffic
on the isolated LAN (API 6443, etcd 2379–2380 between control planes, kubelet
10250, Calico VXLAN UDP 4789 and NodePort 30000–32767 for traffic drills).

Use unique hostnames/MACs/product UUIDs. SSH and Internet access to the official
Ubuntu, pkgs.k8s.io, container registries and Calico releases are prerequisites.
Copy this repository's `admin/vm` directory onto each VM at `/root/cka-vm` (or clone
the repository and work in `admin/vm` from a root shell). After switching to root,
change into that directory so `bash verify.sh` finds the verifier. Never copy kind
credentials into these VMs.

The reproducible version pair is Kubernetes **1.36.0 → 1.37.0** with Calico
**v3.33.0**. Package examples assume Debian revision `-1.1`; first inspect
`apt-cache madison` and select the exact available revision if it differs.
This version pair is for lifecycle practice; consult the exam FAQ before your exam.

Work through [01](01-infrastructure.md), [02](02-bootstrap.md), [03](03-ha.md),
[04](04-upgrade.md), [05](05-interfaces.md), [06](06-recovery.md), then
[07](07-capstone.md). Commands marked cp1/cp2/cp3/worker/lb must only run on that role.
Use a root shell (`sudo -i`) where shown. Keep join tokens, uploaded certificate
keys and admin kubeconfigs private; regenerate expired tokens instead of storing
them in a workbook or committing them.

`bash verify.sh infrastructure|cluster|ha|upgraded|interfaces|recovery|capstone`
is read-only. Modes beyond infrastructure require root and
`KUBECONFIG=/etc/kubernetes/admin.conf` on cp1. They inspect live state, return
nonzero on a failed check, and do not install, repair, join or upgrade anything.
Save the output on your own VM as evidence, and review each runbook's functional
checks too (not every learning objective can be certified by a snapshot of state).

Delete the VMs through your hypervisor when finished. The web console's End lab
only cleans kind resources and answer files; it cannot reset these VMs.

Official references:
- https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/install-kubeadm/
- https://kubernetes.io/docs/setup/production-environment/container-runtimes/
- https://kubernetes.io/docs/setup/production-environment/tools/kubeadm/high-availability/
- https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/
