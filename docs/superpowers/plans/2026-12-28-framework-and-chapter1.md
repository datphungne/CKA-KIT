# Khung chương + Chương 1 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thêm mô hình "chương" có tab Kiến thức và lưu tiến độ, kèm Chương 1 hoàn chỉnh (Kiến trúc, kubectl, YAML, Pod).

**Architecture:** Chương 1 là "day" số 21, dùng lại toàn bộ cơ chế ngày (namespace `cka-d21`, setup/verify/cleanup, terminal). Khác ở: chấm khai báo trong `checks.json` (dùng lại `workshops.check_task`), kiến thức Markdown theo từng bài, và nhãn hiển thị "Chương 1" / `1.x`. 20 ngày cũ giữ nguyên.

**Tech Stack:** Python 3.12, FastAPI, pytest, bash, JS thuần, kind.

**Spec:** `docs/superpowers/specs/2026-12-28-zero-to-hero-design.md`

## Global Constraints

- Người học biết Linux và Docker, chưa biết Kubernetes.
- Kiến thức viết tiếng Việt, giữ thuật ngữ tiếng Anh; đề bài tiếng Anh.
- Bài sau không được cần thứ chưa dạy.
- Link docs chỉ tới `kubernetes.io`, `helm.sh`, `gateway-api.sigs.k8s.io`.
- 20 ngày cũ vẫn dùng được. Không viết lại terminal, cluster, bộ chấm.
- Không push.
- Chạy test: `.venv\Scripts\python.exe -m pytest -q`. Mốc trước khi sửa: **17 failed, 382 passed, 148 skipped** (lỗi shell syntax/exec bit trên Windows). Không được thêm lỗi mới.

## Review Focus

- Tải lại trang hoặc End lab: tiến độ đã đạt phải còn.
- `progress.json` hỏng hoặc rỗng: console vẫn chạy, coi như chưa có tiến độ.
- Kiến thức chứa HTML hoặc link `javascript:`: không được thực thi.
- Chạy lại `materials/workshops/build.py`: chương không bị mất khỏi `curriculum.json`.
- Chấm trước khi Start lab: mọi bài FAIL, không crash.

---

### Task 1: Đăng ký chương như một đơn vị lab

**Files:**
- Create: `lib/chapters.py`, `days/day21/{TASKS.md,HINTS.yaml,checks.json,setup.sh,verify.sh,cleanup.sh}`, `tests/test_chapters.py`
- Modify: `lib/safety.py` (`MAX_DAY = 21`), `lib/common.sh` (`ns_for_day` nhận 21), `lib/workshops.py` (`load_workshop`), `web/static/curriculum.json`, `materials/workshops/build.py`, `tests/{test_app,test_coverage,test_repository,test_solutions}.py`

**Interfaces — Produces:**
- `chapters.is_chapter(day: int) -> bool`
- `chapters.load_chapter(day: int) -> dict` = `{"namespace": "cka-d21", "tasks": [{"id","title","checks"}]}`; `ValueError` nếu namespace hoặc id không khớp `21.1..21.N`.
- Mục catalog: `{"day":21,"kind":"chapter","chapter":1,"title":"Kiến trúc, kubectl, YAML, Pod","exerciseCount":1,"manualCount":0}`; `totalExercises` cộng cả chương.
- `load_workshop(day)` với chương trả `{"namespace":"cka-d21-workshop","tasks":[]}` (để `cleanup_day` không lỗi).

Ở task này Chương 1 chỉ có bài 21.3 của Task 6 (tạo Pod `web`), đánh số tạm `21.1`.

- [ ] Viết test trong `tests/test_chapters.py`: `test_chapter_is_registered` (`is_chapter(21) and not is_chapter(1)`, `exercise_count(21)==len(load_chapter(21)['tasks'])`), `test_chapter_ids_match_files` (id trong TASKS.md, HINTS.yaml, checks.json trùng nhau và đúng thứ tự), `test_chapter_has_empty_workshop` (`load_workshop(21)['tasks']==[]`), `test_build_keeps_chapters` (hàm gộp catalog trong `build.py` giữ nguyên mục `kind=="chapter"`).
- [ ] Chạy `pytest tests/test_chapters.py -q` → FAIL.
- [ ] Làm các thay đổi trên. `build.py`: tách phần ghi catalog thành `merge_catalog(generated_days: list, existing: dict) -> dict`; `WORKBOOK.md` không đổi (chương không đưa vào workbook).
- [ ] Sửa test cũ: các giá trị "ngoài khoảng" `21` đổi thành `22` (`test_app.py` dòng 72, 99, 200; `test_ns_for_day_rejects`); `range(1,21)` ở `test_app.py:55` và `test_solutions.py` thành `range(1,22)`; phép đếm 20 ngày / 253 bài lọc bỏ `kind=="chapter"`. `test_grader_has_checks_for_all_exercises` giữ `range(1,21)`.
- [ ] Chạy toàn bộ test → không có lỗi mới so với mốc.
- [ ] Commit `feat: register chapter units`.

### Task 2: Chấm bài chương theo `checks.json`

**Files:** Modify `bin/grade.py`; Test `tests/test_chapters.py`

**Interfaces — Consumes:** `load_chapter`, `workshops.grade_task(task, namespace, run)`. **Produces:** output `  [PASS]   21.1 <title>` cùng định dạng ngày cũ.

- [ ] Test `test_checks_are_known_types`: mọi `checks[].type` thuộc `{"resource","ready","field","missing_field","exec","logs","file"}` và mỗi bài có ít nhất một check.
- [ ] Test `test_empty_cluster_fails_every_task`: với `run=lambda *a: (False, "")` và thư mục answers rỗng, `check_task(t, ns, run, tmp_path)` trả danh sách lỗi không rỗng cho mọi bài (`missing_field` đã đòi object tồn tại).
- [ ] Trong `grade.py`: nếu `is_chapter(DAY)`, dựng `TASKS[DAY]` từ `load_chapter(DAY)`, bỏ qua workshop.
- [ ] `pytest tests/test_chapters.py -q` → PASS. Commit `feat: grade chapter exercises from checks.json`.

### Task 3: API kiến thức

**Files:** Create `lib/knowledge.py`, `days/day21/knowledge/21.1.md`; Modify `web/server/app.py` (`get_day`), `web/server/requirements.txt` (`markdown-it-py>=3,<4`); Test `tests/test_knowledge.py`

**Interfaces — Produces:** `knowledge.load_knowledge(day: int) -> dict[str,str]` (id bài → HTML, `{}` nếu không có thư mục); `GET /api/day/{day}` thêm khóa `"knowledge"`.

- [ ] `.venv\Scripts\python.exe -m pip install "markdown-it-py>=3,<4"`.
- [ ] Test: `test_raw_html_is_escaped` (`render('<script>x</script>')` không chứa `<script`), `test_javascript_link_not_rendered` (`'href="javascript:' not in render('[a](javascript:alert(1))')`), `test_every_chapter_task_has_knowledge` (khóa trả về == id trong `load_chapter`), `test_knowledge_structure` (mỗi file có `## Là gì`, `## Lệnh và YAML mẫu`, `## Lỗi hay gặp`, `## Mẹo thi`; mọi link thuộc `hints.EXAM_DOC_HOSTS`), `test_day_api_returns_knowledge`, `test_old_day_has_no_knowledge` (`load_knowledge(1)=={}`).
- [ ] Chạy → FAIL. Viết `render(text: str) -> str` bằng `MarkdownIt('commonmark', {'html': False}).enable('table')`; link mở tab mới với `rel="noopener noreferrer"`.
- [ ] Chạy → PASS. Commit `feat: serve per-exercise knowledge`.

### Task 4: Lưu tiến độ

**Files:** Create `lib/progress.py`, `tests/test_progress.py`; Modify `web/server/app.py`

**Interfaces — Produces:**
- `progress.load(path: Path = PATH) -> dict[str,str]` (id bài → thời điểm ISO đạt lần đầu); `PATH = ROOT/'answers'/'progress.json'`, nội dung `{"version":1,"passed":{...}}`.
- `progress.record(output: str, day: int, path: Path = PATH) -> None`: chỉ ghi dòng `[PASS]` của đúng `day`; ghi nguyên tử (`os.replace`).
- `GET /api/progress` → `{"passed": {...}}`. `launch_job` gọi `record` khi job `verify` kết thúc (kể cả exit code 1). Trình duyệt không được ghi.

- [ ] Test: `test_records_only_pass` (output có PASS 21.1, FAIL 21.2, PASS 01.1; `record(out,21)` → khóa đúng `{"21.1"}`), `test_later_fail_keeps_pass`, `test_corrupt_file_is_empty` (`'{oops'` và `''` → `{}`, rồi `record` ghi đè được), `test_survives_clear_answers` (`clear_answers(21)` với ROOT tạm không xóa `progress.json`), `test_no_write_endpoint` (`POST /api/progress` → 405).
- [ ] Chạy → FAIL. Viết code. Chạy → PASS, rồi toàn bộ test.
- [ ] Commit `feat: persist passed exercises`.

### Task 5: Giao diện

**Files:** Modify `web/static/{index.html,app.js,style.css}`; Test `tests/test_app.py`

**Interfaces — Consumes:** khóa `knowledge`, `GET /api/progress`, catalog `kind`/`chapter`.

- Tab `Kiến thức` (`data-left-tab="knowledge"`, panel `knowledgePanel`) đứng trước `Task`; hiện HTML của bài đang chọn; ẩn với ngày không có kiến thức; là tab mặc định khi mở chương.
- Thư viện lab: nhóm "LỘ TRÌNH" (các chương) ở trên, rồi "BOOTCAMP", "TOPIC LABS". Mỗi mục hiện `đã đạt/tổng`.
- Hàm `unitLabel(day)` → `"Chương 1"` hoặc `"Day 01"`, dùng ở mọi tiêu đề, breadcrumb, toast, hộp xác nhận. Bài của chương hiện `1.x`.
- Nút số câu có dấu "đã đạt trước đó", khác với PASS/FAIL của lần chấm này.
- Mở web mặc định vào Chương 1. Bỏ các câu nói "không lưu gì" trên giao diện.

- [ ] Test trong `test_app.py`: `test_index_has_knowledge_tab` (`data-left-tab="knowledge"` và `id="knowledgePanel"` có trong `/`).
- [ ] Chạy → FAIL. Sửa giao diện. Chạy → PASS; `node --check web/static/app.js` không lỗi.
- [ ] Commit `feat: chapter navigation, knowledge tab and progress marks`.

### Task 6: Chương 1, bài 1–5

**Files:** `days/day21/{TASKS.md,HINTS.yaml,checks.json,setup.sh}`, `days/day21/knowledge/21.{1..5}.md`, `curriculum.json` (`exerciseCount` 5)

Mỗi bài: đề tiếng Anh theo mẫu `days/day01/TASKS.md` (mission, pass when, check yourself), kiến thức theo cấu trúc Task 3 (giải thích từng dòng lệnh/YAML, sơ đồ dạng code block khi giúp hiểu), hint + lời giải `automated: true`. File đáp án trong `answers/`.

| Id | Bài | Kiến thức dạy | Seed | Đạt khi |
|---|---|---|---|---|
| 21.1 | Map the cluster | control plane, node, từng thành phần, kubectl là client của API server | — | `21-01-nodes.txt` chứa 3 node `cka-14d-control-plane`, `-worker`, `-worker2`; `21-01-system.txt` chứa `etcd-`, `kube-apiserver-`, `kube-scheduler-`, `kube-controller-manager-` + `cka-14d-control-plane` |
| 21.2 | Investigate a Pod | `get -o wide`, `describe`, `explain`, context/namespace | Pod `mystery`, `httpd:2.4`, label `team=payments`, nodeSelector hostname `cka-14d-worker2` | `21-02-image.txt` chứa `httpd:2.4`; `21-02-node.txt` chứa `cka-14d-worker2` |
| 21.3 | Run your first Pod | Pod là gì, `kubectl run`, vòng đời | — | Pod `web` Ready, `nginx:1.27`, label `app=web`, containerPort 80 |
| 21.4 | Write a Pod in YAML | apiVersion/kind/metadata/spec, `--dry-run=client -o yaml`, `apply` | — | `21-04-pod.yaml` chứa `kind: Pod`; Pod `greeter` `busybox:1.36` Ready, `printenv GREETING` = `hello` |
| 21.5 | Organise with labels | label, selector `-l` | Pod `inv-a` (`env=prod`, `nginx:1.27`), `inv-b` (`env=dev`, `redis:7`), `inv-c` (`env=prod`, `busybox:1.36`) | `inv-a`, `inv-c` có label `audited=yes`; `inv-b` không có |

- [ ] Viết 5 bài (thay bài tạm của Task 1; "Run your first Pod" về đúng `21.3`).
- [ ] `pytest tests/test_chapters.py tests/test_knowledge.py tests/test_hints.py tests/test_repository.py -q` → không lỗi mới.
- [ ] Commit `feat(ch1): lessons 1-5`.

### Task 7: Chương 1, bài 6–11

**Files:** như Task 6, `knowledge/21.{6..11}.md`, `exerciseCount` 11

| Id | Bài | Kiến thức dạy | Seed | Đạt khi |
|---|---|---|---|---|
| 21.6 | Extract data with JSONPath | `-o jsonpath`, `--sort-by` | dùng `inv-*` | `21-06-images.txt` chứa `nginx:1.27`, `redis:7`, `busybox:1.36` |
| 21.7 | Command and args | ENTRYPOINT/CMD của Docker ↔ `command`/`args`, restartPolicy | — | Pod `counter` `busybox:1.36` Ready, log chứa `count-1`, `count-2`, `count-3` |
| 21.8 | Look inside a running Pod | `logs`, `exec`, `cp` | Pod `vault` in `token=LOG-5521` ra log và ghi `K8S-7Q2` vào `/data/code.txt` | `21-08-token.txt` chứa `LOG-5521`; `21-08-code.txt` chứa `K8S-7Q2` |
| 21.9 | Fix an image pull error | Events, `ImagePullBackOff`, `kubectl edit` | Pod `shop`, image `nginx:1.27-missing` | `shop` Ready, `nginx:1.27` |
| 21.10 | Fix a crashing Pod | `CrashLoopBackOff`, `logs --previous`, field bất biến, `replace --force` | Pod `worker`, `busybox:1.36`, command `["sh","-c","echo config missing; exit 1"]` | `worker` Ready, command = `["sleep","3600"]` |
| 21.11 | Chapter challenge (không hướng dẫn) | bảng tóm tắt lệnh của chương | Pod `db-backend` (`tier=backend`, `redis:7`), `broken-front` (`tier=frontend`, `nginx:1.27-missing`) | Pod `api` `httpd:2.4`, `tier=backend`, env `MODE=live`, Ready; `broken-front` Ready với `nginx:1.27`; `api` và `db-backend` có `release=v1`; `21-11-backend.txt` chứa `api`, `db-backend` |

- [ ] Viết 6 bài. Đề 21.11 chỉ nêu yêu cầu, không gợi cách làm.
- [ ] Chạy các test ở Task 6 → không lỗi mới. Commit `feat(ch1): lessons 6-11 and challenge`.

### Task 8: Kiểm chứng trên cluster thật và tài liệu

**Files:** Modify `README.md`; `tests/test_solutions.py` nếu cần cho bài có seed

**Cần:** Docker Desktop đang chạy (hiện đang tắt).

- [ ] `docker compose up -d --build`, mở `http://127.0.0.1:8765`, tạo cluster nếu chưa có.
- [ ] Start Chương 1, bấm Check ngay: cả 11 bài FAIL, không traceback.
- [ ] `$env:CKA_INTEGRATION='1'; $env:CKA_DAYS='21'; .venv\Scripts\python.exe -m pytest tests/test_solutions.py -v` → PASS.
- [ ] Trên trình duyệt: tab Kiến thức hiển thị đúng; Check, tải lại trang, End lab → dấu đã đạt còn.
- [ ] Ngày 1: Start và Check vẫn chạy như cũ.
- [ ] Thêm mục Chương và tiến độ vào README, chạy toàn bộ test, commit `docs: chapters and progress`.
