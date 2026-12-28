# CKA-KIT: lộ trình zero to hero

Ngày 28/12/2026. Trạng thái: chờ duyệt.

## Mục đích

Biến CKA-KIT từ 20 "ngày" lab thành một lộ trình học theo chương: học kiến thức, làm lab ngay cạnh, xong lộ trình là nắm vững, kết thúc bằng 5 đề mô phỏng CKA.

**Người học:** đã biết Linux và Docker, chưa biết Kubernetes. Vào thẳng Pod; kiến thức Linux chỉ giải thích khi bài cần tới.

## Mục tiêu, không làm, điều phải tránh

**Mục tiêu**
- Các chương xếp theo thứ tự học, từ dễ đến khó.
- Mỗi bài có tab Kiến thức cạnh Task.
- 5 đề mô phỏng ở cuối.

**Không làm**
- Không dạy Linux hay Docker từ đầu.
- Không viết lại phần đã chạy tốt (terminal, cluster kind, bộ chấm).

**Coi là thất bại nếu**
- Chương chỉ là bài cũ xếp lại, kiến thức sơ sài.
- Bài sau cần thứ chưa được dạy.
- Đề thi lặp lại bài đã làm, làm được nhờ nhớ.

## Hiện trạng

- 253 bài trong 20 ngày, nhưng chỉ có 134 tên bài khác nhau. Ví dụ "Give an application least-privilege access" xuất hiện 10 lần.
- Mỗi bài có hint, lời giải và phần lớn có chấm tự động. Chưa có phần dạy.
- 3 mock nằm xen giữa (ngày 10, 12, 14).
- Code gắn với số ngày: namespace `cka-dXX`, giới hạn 1–20 (`lib/common.sh`, `lib/day_session.py`), bộ chấm `bin/grade.py`, dọn dẹp và workspace theo ngày.

## Các cách đã xét

| Cách | Được | Mất | Kết quả |
|---|---|---|---|
| A. Xếp bài cũ thành chương, viết thêm kiến thức | Đúng kiểu zero to hero, dùng lại lời giải và bộ chấm | Phải sửa cách web và bộ chấm gom bài theo ngày | **Đã chọn** |
| B. Giữ 20 ngày, thêm tab Kiến thức và 2 đề | Nhanh, ít rủi ro | Chủ đề vẫn lặp và nhảy cóc | Loại |
| C. Viết lại từ đầu | Mạch liền nhất | Tốn nhất, bỏ phí phần đã có | Loại |

## Các chương

1. Kiến trúc, kubectl, YAML, Pod
2. Deployment, ReplicaSet, rollout/rollback
3. Cấu hình và thiết kế Pod: ConfigMap, Secret, probe, init, sidecar, securityContext, Job/CronJob
4. Scheduling và tài nguyên: affinity, taint, quota, PDB, HPA
5. Network: Service, DNS, NetworkPolicy, Ingress, Gateway API
6. Storage: PV, PVC, StorageClass, StatefulSet
7. RBAC, ServiceAccount, chứng chỉ
8. Cluster: kubeadm, upgrade, HA, etcd, drain (có phần VM, chấm thủ công)
9. Mở rộng: Helm, Kustomize, CRD, Operator, CNI/CSI/CRI
10. Troubleshooting tổng hợp
Sau đó: **5 đề thi**.

## Chuẩn của một chương (đề xuất)

- Chương gồm các bài nhỏ theo thứ tự; mỗi bài dạy một ý mới.
- **Tab Kiến thức** (tiếng Việt, giữ thuật ngữ tiếng Anh) có: nó là gì và giải quyết vấn đề gì, sơ đồ khi giúp hiểu, lệnh và YAML mẫu giải thích từng phần, lỗi hay gặp và cách tìm ra, mẹo thi kèm link docs chính thức.
- Đề bài giữ tiếng Anh như thi thật.
- Cuối chương có một bài tổng hợp, không có hướng dẫn từng bước.
- Gộp bài trùng: mỗi kỹ năng giữ bản tốt nhất, chỉ giữ biến thể khi nó dạy điều khác.
- Mọi lời giải có chấm tự động phải chạy đạt trên cluster thật trước khi coi chương là xong.
- Các chương mở tự do, không khóa.

## 5 đề thi (đề xuất)

- Mỗi đề 2 giờ, khoảng 17 câu, đạt từ 66%.
- Tỷ trọng: Troubleshooting 30, Kiến trúc/cài đặt 25, Service và network 20, Workload 15, Storage 10.
- Tình huống mới, không chép từ lab. Chỉ dùng câu chấm tự động được trên kind.
- Trong lúc thi ẩn Kiến thức, Hint, Solution; nộp bài xong mới xem.

## Lưu tiến độ (đề xuất)

Lưu bài đã đạt và điểm từng đề trên máy (server/volume), còn sau khi tải lại trang và khi End lab. Đây là thay đổi có chủ ý so với bản hiện tại (không lưu gì). File làm bài trong workspace vẫn bị xóa như cũ.

## Thứ tự làm

Mỗi đợt có kế hoạch riêng; bạn xem xong đợt này mới làm đợt sau.

1. Khung: mô hình chương trên web và bộ chấm, tab Kiến thức, lưu tiến độ, kèm **Chương 1 hoàn chỉnh** làm mẫu.
2. Chương 2–10, mỗi lần một chương.
3. 5 đề thi.

Trong lúc chuyển, 20 ngày cũ vẫn dùng được; chỉ bỏ khi mọi chương đã xong.

## Ràng buộc

- Chạy local bằng Docker và kind như hiện nay.
- Đang có 130 file đã `git add` chưa commit; cần commit trước khi bắt đầu sửa.

## Để người làm quyết định

Định dạng file chương và kiến thức, cách đặt id/namespace thay cho số ngày, số bài mỗi chương, chi tiết giao diện.
