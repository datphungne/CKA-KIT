# CKA-KIT · Real Kubernetes Practice Console

**Learn Kubernetes from your first Pod to CKA-style troubleshooting, on a real cluster running on your own machine.**
10 chapters with lessons and graded labs (117 exercises) · 20 extra practice days (253 exercises) · one web console.

> **Tiếng Việt:** Bộ lab ôn CKA chạy trên máy bạn, dành cho người đã biết Linux và Docker nhưng chưa biết Kubernetes. Học theo 10 chương: tab **Kiến thức** (tiếng Việt) nằm ngay cạnh đề bài và terminal thật; bấm **Check lab** để chấm trên cluster. Đề bài viết bằng tiếng Anh, giống thi thật.

The console at `http://127.0.0.1:8765` drives a disposable three-node [kind](https://kind.sigs.k8s.io/) cluster (Kubernetes v1.37, Calico CNI). The terminal is an interactive Bash shell with `kubectl`, `helm` and `vim`. No simulated output, no cloud account.

This is an independent study project, not affiliated with or endorsed by the CNCF or the Linux Foundation. The exercises are original practice material, not real exam questions.

## Start with one command

**Prerequisites**

| Requirement | Notes |
| --- | --- |
| Docker Desktop (Windows/macOS) or Docker Engine + Compose v2 (Linux) | Must be running. Nothing else to install: kind, kubectl, helm and Python live inside the console image. |
| `git` | To clone the repository. |
| 8 GB free RAM, 3+ CPU cores, ~6 GB disk | The cluster is three Docker containers. |
| Internet on first run | Builds the image, pulls `kindest/node` and Calico. Later runs work from the local cache. |

```bash
git clone https://github.com/datphungne/CKA-KIT.git
cd CKA-KIT
docker compose up --build        # or ./start.sh on Linux/macOS/WSL
```

Open **http://127.0.0.1:8765**. The **Giao diện** menu in the top bar switches between the original layout and a code-editor one (explorer, tabs, bottom terminal, `Ctrl+P` quick open); the browser remembers it. The console opens on Chương 1. Press **Create cluster & start** (first time only, ~3–5 minutes), then **Start Lab**.

## Chapters: the zero-to-hero path

| Chương | Topic | Exercises |
| --- | --- | --- |
| 1 | Architecture, kubectl, YAML, Pods | 11 |
| 2 | Deployments, ReplicaSets, rollouts | 10 |
| 3 | Configuration and Pod design | 11 |
| 4 | Scheduling and resources | 12 |
| 5 | Services, DNS, NetworkPolicy, Ingress, Gateway API | 13 |
| 6 | Storage and StatefulSets | 11 |
| 7 | RBAC, ServiceAccounts, Pod security | 11 |
| 8 | Nodes, static Pods, etcd, kubeadm | 11 |
| 9 | Helm, Kustomize, CRDs, operators | 13 |
| 10 | Troubleshooting | 14 |

Take them in order. Each exercise has a **Kiến thức** tab beside **Task**, with commands, common mistakes, exam tips and links to the documentation you may open during the exam. Every exercise is graded automatically, and each chapter ends with a challenge.

After **Check lab**, chapter exercises and workshop tasks list each requirement with ✓ or ✗. Exercises that pass **Check lab** are recorded in `answers/progress.json` (the `cka-kit-answers` volume). They survive reloads and **End lab**; your workspace files do not. `docker compose down -v` erases progress too.

Not included yet: mock exams for the chapter path. The practice days below contain three.

## Working in a lab

The practice screen shows one question on the left and a full-height terminal on the right. Use the numbered buttons or **Next / ←** to move between questions without reconnecting the terminal. **Mark for review** flags a question; review flags and results exist only in the current page session. Apart from the record of passed exercises, nothing is restored after a reload. Open **Lab library** to switch days, drag the divider to resize the panels, or use **⛶** to expand the terminal. **Check lab** grades all tasks for the selected day and shows PASS / FAIL / MANUAL on the question buttons. Use **End lab** to discard that day's resources, evidence and session results. Reset and diagnostics are in the **•••** menu.

The steps below apply to chapters and practice days alike. Chapters keep everything in one namespace (`cka-d21` for Chương 1, up to `cka-d30` for Chương 10).

1. **Choose a chapter**, a **Day 01–14** (bootcamp) or a **Topic Lab 15–20** in the sidebar. All 240 original exercises are retained. Days 03/20 now have 14 exercises, Days 04/08 have 13, Day 05 has 19, and other days have 12. Exercises 1–5 use `cka-dXX`; kind workshops from exercise 6 onward use `cka-dXX-workshop`. The VM lessons (05.13–05.19) run separately over SSH; the Resources and Events tabs follow the selected exercise.
2. **Start Lab** seeds the namespaces with that day's workloads and fault scenarios. Starting a day again discards its existing resources and evidence files.
3. **Solve in the terminal.** The shell opens with the day's namespace as default, `k=kubectl`, tab completion, `vim`, `helm` and `$do` (`--dry-run=client -o yaml`). Save evidence files under `/workspace/answers` (shared with the terminal only for the active lab; **End lab** deletes that day's files).
4. **Resources / Events** tabs show live API data for the namespace. If the API is unreachable they say *Disconnected* instead of showing an empty list.
5. **Stuck?** Every exercise has two levels of help under its description. **💡 Hint** shows links into the documentation you may open during the real exam (kubernetes.io/docs, helm.sh/docs, gateway-api.sigs.k8s.io — check the current Candidate Handbook) plus a one-line nudge. **🔑 Solution** shows a complete, commented reference answer with a Copy button. Solutions tagged **verified** are executed against the grader by the test suite.
6. **Verify all tasks** runs `days/dayXX/verify.sh` against live cluster state and marks each task PASS / FAIL / MANUAL. Results of the current check are held in page memory; passed exercises are also recorded (see Chapters).
7. **End lab** deletes the lab's namespaces and the day's answer files, uncordons the workers and removes the Day 02 scheduling taint/label.

The entire learner `/workspace` belongs to the current day. Files such as `test.yaml`, hidden files, custom folders, edited course templates and everything under `answers/` are kept while that lab is open (including terminal reconnects), then removed together on End/reset/day switch. No filename prefix is required. Each day gets its own file area; the grader reads that day's `answers/` directory.

The initial directory listing contains only `answers/` for evidence and starter files required by that day. Day 06 includes its Helm chart and Kustomize base/overlay; Day 20 includes the mini-web and training-operator charts plus the Kustomize base. Other days need no starter files. The full workbook and curriculum-generation code are not copied into learner workspaces.

**Only one day runs at a time.** Selecting another day automatically ends previous running days before showing the new day. Press **Start Lab** to seed the selected day. Starting a day from the console or CLI also checks the actual cluster and ends any other active days, including leftovers from a previous browser session. A cleanup failure stops the transition so the new day's workloads cannot accumulate on top of the old ones.

### Stop, resume, remove

| Goal | Command |
| --- | --- |
| Stop the console, keep the cluster for tomorrow | `Ctrl+C` or `docker compose down` |
| Resume | `docker compose up` — the console reconnects to the existing cluster |
| Delete the practice cluster | `docker compose exec console bash cluster/delete-kind.sh --confirm-delete` |
| Remove shared workspace volumes and lab credentials | `docker compose down -v` |

## How it is isolated

```text
Browser ── 127.0.0.1:8765 ──► console container (FastAPI)
                                 │  fixed action allow-list: create-cluster / setup / verify / cleanup / doctor
                                 │  Docker socket ──► kind: cka-14d (control-plane + 2 workers, Calico)
                                 │
                                 └─ WebSocket ──► per-session terminal container
                                                   no Docker socket · no host files · all capabilities dropped
                                                   512 MiB / 128 PIDs · lab-only kubeconfig (read-only volume)
```

- **Your own kubeconfig is never mounted.** Lab credentials come from `kind get kubeconfig --name cka-14d`.
- **Every script verifies cluster identity before acting.** `lib/safety.py` checks that the target is the kind control-plane container labelled `cka-14d` and that its CA matches the kubeconfig in use. A context merely *named* `kind-cka-14d` that points elsewhere is refused, so setup/cleanup/grading can never hit a non-lab cluster.
- **Loopback only.** The port is bound to `127.0.0.1`; mutating requests and terminal WebSockets must come from the same origin.
- **Lab workloads cannot reach the console.** The console joins kind's network to talk to the API server, so it refuses every connection whose TCP source is a kind subnet (terminals and Pods), regardless of forged `Host`/`Origin` headers (`lib/netguard.py`).
- **Learner files are never executed.** The Day 11 kubeconfig check only accepts inline credentials — `exec`, `auth-provider` and file-path fields are rejected before `kubectl` sees the file.
- **Caveat:** the *console* container holds the Docker socket so it can manage kind. That is root-equivalent on the Docker host — do not expose port 8765 or run the console on a shared machine.

## What is real vs. not included

| Feature | Implementation |
| --- | --- |
| Pods / Deployments / Services / Nodes | Real `kubectl` against the Kubernetes API |
| Terminal | Real Bash PTY in an isolated container, streamed with xterm.js (bundled locally) |
| Lab setup / reset / cleanup | The `setup.sh` / `cleanup.sh` scripts in each `days/dayXX/` |
| Grading | `bin/grade.py` against live cluster state |
| NetworkPolicy | Enforced by Calico, not simulated |
| kubeadm init/join/upgrade and HA | **Separate disposable VMs** — see `admin/vm/README.md`. VM tasks are MANUAL in the web grader; a read-only VM verifier is provided. |
| etcd restore, kubelet/API server repair | Real kind recovery drills; complete VM node/runtime recovery too for Linux administration practice. |
| Ingress, Gateway API, LoadBalancer | Day 03 installs pinned Traefik, Gateway CRDs and MetalLB, then grades actual traffic — see `cluster/addons.md`. |
| metrics-server | Installed when starting Days 16/19 and Chương 4 and 10. |
| Official CKA score | Not available. Mock-exam scores are self-assessment only. |

## Extra practice: days 01–20

| Day | Focus | Day | Focus |
| --- | --- | --- | --- |
| 01 | Core objects | 08 | Cluster recovery |
| 02 | Workloads / scheduling | 09 | Speed challenge |
| 03 | Networking / services | 10 | Mock exam I |
| 04 | Persistent storage | 11 | Advanced recovery |
| 05 | Cluster architecture, etcd | 12 | Mock exam II |
| 06 | Maintenance, RBAC, Helm | 13 | Final speed drills |
| 07 | App troubleshooting | 14 | Final mock |

**Topic labs** — one CKA domain in depth, every task auto-graded:

| Day | Topic | Exercises |
| --- | --- | --- |
| 15 | etcd & control plane | etcdctl snapshot on the node · **full etcd restore** (new data dir, manifest edit, control-plane restart) · certificate expiry · user via CSR + RBAC · static Pod on a worker |
| 16 | Quotas & autoscaling | ResourceQuota + LimitRange defaults · PriorityClass · PodDisruptionBudget · required pod anti-affinity · HPA with metrics-server |
| 17 | Pod design & security | init container · native sidecar + logs · securityContext hardening · Pod Security Admission · StatefulSet + headless Service |
| 18 | Advanced networking | default deny + DNS egress · egress/ingress pair · namespaceSelector · ExternalName · selector-less Service with a manual EndpointSlice |
| 19 | Troubleshooting II | `logs --previous` · CreateContainerConfigError · missing PVC · bad nodeSelector · `kubectl top` |
| 20 | Extensibility | CRD with schema · custom resources + validation · Helm upgrade/rollback · Kustomize · real operator install, reconciliation and self-healing · CRI/CNI/provisioner |

Day 15.2 restores etcd for the **whole** lab: anything changed elsewhere between your backup and the restore is rolled back. Days 16 and 19 install metrics-server (v0.9.1) on first use.

All 253 instructions for Days 01–20 are in `WORKBOOK.md` and in the **Exercises** tab. Each `days/dayXX/` folder contains `TASKS.md`, `setup.sh`, `verify.sh`, `cleanup.sh`, `HINTS.yaml` and `workshop.json` (docs links, hint and reference solution per exercise). 238 solutions participate in the live-cluster solution test suite. The remaining 15 are explicitly MANUAL: the seven VM workshops plus original node-administration/evidence drills. VM tasks have complete reference runbooks and `admin/vm/verify.sh`; they are not certified by the kind grader.

The additional coverage is appended after the original exercises: **03.13–03.14** add LoadBalancer traffic and Gateway repair; **04.13** creates a StorageClass and checks topology-aware provisioning; **05.13–05.19** form the VM administration track; **08.13** repairs an isolated CoreDNS component through Kustomize; **20.13–20.14** install and exercise a real educational operator with namespaced RBAC and owned workloads. Original exercise **03.5** also now requires functioning Ingress/Gateway routing.

Exercises 6–12 remain the original multi-step application and operations workshops. Further competency lessons are appended from exercise 13 on the relevant days. They cover releases, traffic routing, init containers, logging sidecars, batch/CronJobs, storage, StatefulSets, RBAC, security contexts, NetworkPolicies, operators and seeded failures. Kind workshops have live resource checks plus functional or evidence checks; Day 05 exercises 13–19 require the separate VM track and manual review. Days 10/12/14 keep the original 100-point score for exercises 1-5; exercises 6-12 are additional practice outside that score and two-hour mock timebox. Budget roughly 20 minutes per kind workshop and 45–90 minutes per VM lesson; split a day into sessions as needed.

Workshop content can be regenerated with `python materials/workshops/build.py`. This updates tasks, hints, grader requirements and workbook. Author the additional competency labs in `materials/workshops/coverage_labs.py`; the original networking exercise 03.5 now requires functioning controllers and traffic.

Original kind node exercises (Day 05 exercises 1–4 and the admin parts of the mock exams) use the lab terminal: `kubectl debug node/cka-14d-control-plane -it --profile=sysadmin --image=busybox:1.36`, then `chroot /host`. VM-only exercises, including 05.5 and 05.13–05.19, use SSH to separate VMs. The fault drills in days 08/11/12 (`admin/host-fault.sh`) need Docker and run from your own machine: `docker compose exec console bash admin/host-fault.sh ...`.

## Pinned versions

kind v0.33.0 · `kindest/node:v1.37.0` (digest pinned in `cluster/create-kind.sh`) · kubectl v1.37.0 · Helm v3.22.1 · Calico v3.33.0 · metrics-server v0.9.1 (topic labs). Calico v3.33 requires Kubernetes ≥ 1.36; keep `KUBECTL_VERSION` in the `Dockerfile` in step with the node image.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest                                  # unit + contract tests, no cluster needed
python materials/chapters/live_check.py 21 22     # chapters: untouched lab fails, reference solutions pass

# Full lifecycle on a real cluster (setup → verify → cleanup for all 30 labs, ~25 min):
docker compose up -d --build                      # then create the cluster once in the UI
CKA_INTEGRATION=1 python -m pytest tests/test_integration.py -v
CKA_INTEGRATION=1 python -m pytest tests/test_solutions.py -v   # every verified solution must PASS (~40 min)
CKA_LINKCHECK=1 python -m pytest tests/test_hints.py -k doc_links  # all docs links resolve
```

The unit suite covers the cluster-identity guard, the HTTP/WebSocket contract (origin checks, action allow-list, single-action lock), terminal container isolation flags, shell-script syntax, namespace validation and grader coverage. The integration suite also asserts that a freshly seeded day never auto-passes a task, that a container on the kind network gets 403 from the console, and that a kubeconfig with an `exec` plugin is rejected without running it.

## Troubleshooting

- **Create cluster fails:** open **Diagnose**. Make sure Docker is running with ≥ 8 GB RAM. A failed creation removes the half-built cluster automatically, so you can retry.
- **Cluster shows *Degraded*:** the API is up but some nodes are NotReady. Right after creation this is Calico still starting; otherwise check `kubectl get nodes` / `kubectl describe node`, or recreate the cluster.
- **Terminal disconnected:** press ↻ in the terminal toolbar. Up to four terminals can be open at once.
- **Port 8765 already in use:** another console is running — `docker compose down` in that checkout.
- **A task stays FAIL:** read its *Pass when* line. Some tasks need evidence files in `/workspace/answers`; admin tasks are MANUAL by design.

References: [Kubernetes docs](https://kubernetes.io/docs/) · [kind](https://kind.sigs.k8s.io/) · [Calico on kind](https://docs.tigera.io/calico/latest/getting-started/kubernetes/kind) · [CKA certification](https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/)

## Credits

- Diagrams in the lessons are unmodified copies from the [Kubernetes documentation](https://kubernetes.io/docs/), © The Kubernetes Authors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See `web/static/diagrams/`.
- [xterm.js](https://github.com/xtermjs/xterm.js) is bundled under its MIT licence (`web/static/vendor/`).

