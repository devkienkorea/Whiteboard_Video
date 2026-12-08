# 01 · Thí điểm điều phối với trạng thái video cảnh

## 0. Trạng thái

- Bước hiện tại · Brief đã commit, Claude gọi Codex lập plan (2026-12-08).
- Nhánh dự kiến · `claude/trang-thai-video-canh`.
- SHA gốc · `ba299e2e606a3de65175301427bda24b7532af1d` (`main`).
- Worktree · `/Users/hbm/Claude/Projects/whiteboard-video-trang-thai-video-canh`.
- Người giữ lượt · Claude điều phối khi người dùng giao chạy thí điểm.

## 1. Yêu cầu

Thử một việc Gradio nhỏ để đo bàn giao Claude–Codex. Trong cột **Video cảnh** của bảng trạng thái, đề xuất thay dấu `–` và `✓` bằng **Chưa dựng** và **Đã dựng**. Giữ chữ **cũ, cần dựng lại** cho cảnh cũ. Không đổi trạng thái ảnh hoặc logic xác định trạng thái.

## 2. Kế hoạch

Bản đề xuất để Codex rà trong lượt plan. Thêm test pytest cho `ui.status()` với job giả ba cảnh ở trạng thái thiếu, cũ và hợp lệ (dựng như fixture trong `tests/test_scene_state.py`). Codex chạy lại được test này trong snapshot. Ảnh Gradio trên cổng 7861 với job riêng chỉ là bằng chứng phụ do Claude cung cấp. Không cần TTS, model hình hay video thật.

| Mã | Cách thử | Điều kiện đạt |
| --- | --- | --- |
| NT-1 | Test pytest mới gọi `ui.status()` trên job giả ba cảnh | Đúng nhãn **Chưa dựng**, **cũ, cần dựng lại**, **Đã dựng** ở đúng cảnh; cột Ảnh giữ ký hiệu hiện tại |
| NT-2 | Chạy bộ pytest tại SHA bàn giao | Các test hiện có đạt, lưu lệnh và số ca |

## 3. Duyệt plan

Chưa duyệt.

## 4. Các lượt

Thí điểm điều phối đạt khi JSON của lượt review chứa đúng SHA, kết luận NT-#, quyết định R# nếu phát sinh và số giây mỗi lượt. Ghi mỗi lượt plan/review, thời gian và token Codex từ JSON. Ghi thời gian triển khai của Claude và token nếu phiên cung cấp. Đếm can thiệp của người dùng, ghi riêng lượt duyệt plan, quyết định phạm vi và lỗi hạ tầng.

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái |
| --- | --- | --- | --- |

## 6. Nghiệm thu

Ghi kết quả từng NT-# tại SHA được review, tổng thời gian/token có số liệu và số lần người dùng phải chuyển báo cáo thủ công.
