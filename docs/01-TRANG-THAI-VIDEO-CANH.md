# 01 · Thí điểm điều phối với trạng thái video cảnh

## 0. Trạng thái

- Bước hiện tại · Claude đã triển khai (2026-12-08), chờ lượt Codex review.
- Nhánh dự kiến · `claude/trang-thai-video-canh`.
- SHA gốc · `ba299e2e606a3de65175301427bda24b7532af1d` (`main`).
- Worktree · `/Users/hbm/Claude/Projects/whiteboard-video-trang-thai-video-canh`.
- Người giữ lượt · Claude điều phối khi người dùng giao chạy thí điểm.

## 1. Yêu cầu

Thử một việc Gradio nhỏ để đo bàn giao Claude–Codex. Trong cột **Video cảnh** của bảng trạng thái, đề xuất thay dấu `–` và `✓` bằng **Chưa dựng** và **Đã dựng**. Giữ chữ **cũ, cần dựng lại** cho cảnh cũ. Không đổi trạng thái ảnh hoặc logic xác định trạng thái.

## 2. Kế hoạch

### Phạm vi

- Đối chiếu commit `3b175650eef57f1a9a7f554b37df596a1b734e76` với `ba299e2e606a3de65175301427bda24b7532af1d`. Diff chỉ cập nhật thông tin bàn giao ở mục 0 của hồ sơ.
- Trong bảng Markdown do `ui.status()` trả về, đổi ánh xạ cột **Video cảnh** thành `missing` → **Chưa dựng**, `stale` → **cũ, cần dựng lại**, `ok` → **Đã dựng**. Giữ nguyên `ui.scene_state()`, ký hiệu `–` và `✓` của cột **Ảnh**, thông báo khi chưa chọn job và dòng báo có `final.mp4`.
- Thêm một test trong `tests/test_scene_state.py` theo mẫu fixture hiện có. Dùng `tmp_path` và `monkeypatch` để trỏ `ui.JOBS` vào thư mục tạm, gọi `ui.status()` bằng tên job và đối chiếu nguyên văn từng hàng. Dùng tệp giả và mtime xác định để tạo ba trạng thái.

### Test và nghiệm thu

| Mã | Cách thử | Điều kiện đạt |
| --- | --- | --- |
| NT-1 | Chạy test mới gọi `ui.status()` trên job giả ba cảnh. Cảnh 1 thiếu ảnh và video. Cảnh 2 có ảnh mới hơn video. Cảnh 3 có video mới hơn ảnh và metadata khớp kịch bản. | Ba hàng lần lượt là `\| 1 \| – \| Chưa dựng \|`, `\| 2 \| ✓ \| cũ, cần dựng lại \|`, `\| 3 \| ✓ \| Đã dựng \|`. Ca kiểm tra phải thực sự chạy. |
| NT-2 | Claude chạy toàn bộ pytest tại SHA bàn giao. Codex chạy lại tại cùng SHA trong snapshot bằng lệnh bên dưới. | Bộ test hiện có và ca NT-1 đều đạt. Ghi riêng SHA, lệnh và số ca đạt, hỏng hoặc bỏ qua của từng lượt. |

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider
```

Pytest cần quyền tạo tệp tạm ngoài snapshot cho cơ chế thu đầu ra và fixture `tmp_path`. Claude có thể bổ sung ảnh bảng Gradio ở cổng 7861 với job thử riêng và ghi đường dẫn ảnh trong hồ sơ. NT-1 và NT-2 dùng fixture, không cần TTS, model hay video thật.

### Bằng chứng tại lượt lập kế hoạch

- **Claude báo cáo trong `PROGRESS.md`** — 50 ca pytest đạt khi thiết lập quy trình bàn giao và 50 ca đạt khi thử lệnh trên clone chỉ đọc. Đây là kết quả nền do Claude ghi nhận.
- **Codex tự kiểm** — xác nhận HEAD đúng SHA, đọc diff, `ui.status()`, `ui.scene_state()` và fixture hiện có. Đã chạy lệnh pytest được giao. Pytest dừng trước thu thập ca vì không tìm được thư mục tạm có quyền ghi. Yêu cầu chạy lại ngoài sandbox để tạo tệp tạm bị từ chối. Chưa có số ca tự xác minh. Snapshot và trạng thái Git được giữ nguyên.

### Bàn giao Claude · 2026-12-08

- Hồ sơ và lượt · `docs/01-TRANG-THAI-VIDEO-CANH.md`, lập kế hoạch. Snapshot ở detached HEAD tại `3b175650eef57f1a9a7f554b37df596a1b734e76`. Nhánh triển khai dự kiến là `claude/trang-thai-video-canh`.
- Claude chép mục 2 vào hồ sơ, commit kế hoạch và trình người dùng duyệt đúng SHA. Sau khi được duyệt, triển khai và bàn giao SHA cùng kết quả NT-1, NT-2. Ghi thời gian, token nếu có và số lần can thiệp theo mục 4 của hồ sơ.

## 3. Duyệt plan

- 2026-12-08 · Người dùng: "Duyệt plan" · SHA `6188c4bc00456ae17353de8516a2776c87896df6`.

## 4. Các lượt

Thí điểm điều phối đạt khi JSON của lượt review chứa đúng SHA, kết luận NT-#, quyết định R# nếu phát sinh và số giây mỗi lượt. Ghi mỗi lượt plan/review, thời gian và token Codex từ JSON. Ghi thời gian triển khai của Claude và token nếu phiên cung cấp. Đếm can thiệp của người dùng, ghi riêng lượt duyệt plan, quyết định phạm vi và lỗi hạ tầng.

### Lượt plan · 2026-12-08

- SHA gốc `ba299e2e606a3de65175301427bda24b7532af1d` → SHA brief `3b175650eef57f1a9a7f554b37df596a1b734e76`.
- Codex · 43,2 giây; 127.660 token đầu vào (gồm 91.008 cache), 1.445 token đầu ra.
- Lỗi hạ tầng · sandbox chỉ đọc chặn pytest tạo thư mục tạm, yêu cầu chạy ngoài sandbox bị từ chối (2 lần `approval request failed`). Codex chưa tự xác minh số ca pytest; cần xử lý trước lượt review để NT-2 có kết quả Codex tự chạy.
- Can thiệp người dùng · 1 (giao chạy thí điểm) + 1 lượt duyệt plan.

### Lượt triển khai Claude · 2026-12-08

- Plan đã duyệt `6188c4bc00456ae17353de8516a2776c87896df6`, bắt đầu từ `67798d27de7e860f09d1b530d1617e4c84909f56`. SHA bàn giao ghi trong báo cáo bàn giao (commit chứa dòng này).
- `ui.py` · `status()` đổi nhãn `missing` → **Chưa dựng**, `ok` → **Đã dựng**; giữ **cũ, cần dựng lại**, cột Ảnh và `scene_state()`.
- `tests/test_scene_state.py` · thêm `test_bang_trang_thai_ghi_chu`: job giả 3 cảnh (thiếu / ảnh mới hơn video / đã dựng), `monkeypatch` `ui.JOBS`, so nguyên văn 3 hàng.
- Claude tự kiểm (NT-1, NT-2) · `PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` trong worktree: 51 đạt, 0 hỏng, 0 bỏ qua (50 ca cũ + 1 ca mới). Bỏ thay đổi `ui.py` thì ca mới hỏng (1 hỏng, 10 đạt trong file) → test bắt đúng thay đổi.
- Không chụp ảnh Gradio cổng 7861 (bằng chứng phụ, plan không bắt buộc).
- Thời gian triển khai Claude · ~4 phút từ lúc duyệt tới commit. Token phiên Claude không có số liệu.

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái |
| --- | --- | --- | --- |

## 6. Nghiệm thu

Ghi kết quả từng NT-# tại SHA được review, tổng thời gian/token có số liệu và số lần người dùng phải chuyển báo cáo thủ công.
