# 05 · GĐ2: VieNeu đọc đúng chữ + chọn engine

## 0. Trạng thái

- Nhánh / worktree · `codex/gd2-vieneu-engine` · `/Users/hbm/Claude/Projects/whiteboard-video-gd2` (Codex tạo từ `main`).
- Bước / lượt / người giữ lượt · Lượt 1 Codex lập plan + triển khai. Brief do Claude viết.
- SHA gốc · `main` tại commit brief này (Codex ghi đủ 40 ký tự khi tạo worktree).
- Việc tiếp theo · Codex viết mục 2 (plan + bảng NT-#), triển khai, commit local trên nhánh, gửi khối bàn giao cho Claude review.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Giao GĐ2 cho Codex làm tiếp"

- Đổi vai giống GĐ0, GĐ1: **Codex lập plan + triển khai, Claude review và nghiệm thu**, người dùng quyết định merge/push. Giống GĐ1, người dùng giao làm luôn, không duyệt plan riêng; Claude review plan cùng code. Nếu plan cần đổi phạm vi so với hồ sơ 02 thì ghi `CẦN USER` ở mục 2 và dừng trước khi code phần đó.
- Phạm vi và tiêu chí lấy nguyên từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: mục 3.1 lớp 2–3 (chuỗi đọc theo engine, ánh xạ thời gian về token gốc), mục 3.2 (engine trong dấu WAV) và GĐ2 ở mục 4. Không có câu hỏi mở nào của người dùng chặn GĐ2.
- Nền đã có: GĐ0 (`pipeline/validity.py`, TTS mức job, dấu `voice.json`), GĐ1 (lời gốc bất biến, cảnh nhập căn whisper trực tiếp trên lời gốc, `--script`).

Điểm phải có trong plan (từ hồ sơ 02 và ghi chú cuối mục 8 hồ sơ 02):

1. **Chuỗi đọc VieNeu.** Bỏ `tts.normalize` khỏi đường VieNeu; `text_doc` = lời gốc + vá nhỏ, để VieNeu/sea_g2p tự chuẩn hoá. Engine khác (piper, say) vẫn dùng `tts.normalize`. Lưu đoạn `[{lang, engine, text_goc, text_doc}]` ở chỗ Codex chọn (gợi ý: `voice.json`), `text_doc` nằm trong dấu WAV.
2. **Tái hiện trước khi vá.** Ghi chuỗi sea_g2p thực in ra cho bộ câu thử, rồi mới vá các ca đọc sai (`1.5`, `$12`, `iPhone 17`, `Q3/2026` và các ca tìm thêm). Chỉ vá ca đã tái hiện. Ghi trong hồ sơ ca nào vá, ca nào để VieNeu tự xử lý.
3. **Cách lấy chuỗi VieNeu thực đọc.** Xác định cách lấy chuỗi sau chuẩn hoá nội bộ của VieNeu (bỏ thẻ `<en>`), dùng làm transcript cho whisper.
4. **Ánh xạ thời gian về token gốc.** Whisper khớp với token chuỗi đọc, rồi ánh xạ ngược về token lời gốc (một token gốc như `10.000đ` ứng nhiều token đọc). `words.json` lưu theo token gốc; `find_cue` tìm cue trên token gốc. Thay cách căn trực tiếp tạm thời của GĐ1 cho cảnh nhập, và thay đường `tts.normalize` cho cảnh Qwen viết, nếu cùng một cơ chế phục vụ được cả hai. Phụ đề/karaoke giữ chữ gốc.
5. **`--tts-engine`** cho `make_video.py`, `batch.py`, UI. Engine nằm trong dấu WAV (kiểm phần GĐ0 đã có, bổ sung chỗ còn thiếu). Đổi engine → WAV cảnh đó lệch dấu, dựng lại đúng cảnh.
6. **Bộ câu thử cố định** `tests/tts_cases.txt`: ngày, giờ, tiền, đơn vị, từ tiếng Anh, viết tắt, cue chứa số (`"8 tiếng"`), 2–3 câu rất ngắn.
7. Job cũ không có đoạn chuỗi đọc trong dấu → coi như cũ, dựng lại một lần (theo mục 3.2).

Tiêu chí tối thiểu (hồ sơ 02, mục 4 GĐ2):

- Pytest: chuỗi đọc của bộ câu; ánh xạ thời gian về token gốc; `find_cue` tìm được cue chứa số. Pytest không nạp model.
- Báo cáo ASR trên M1: mỗi câu/cảnh ghi `khớp/tổng` token; tổng tập Việt/Anh ≥ 90%. Câu rất ngắn báo riêng, không tính vào ngưỡng. Lưu báo cáo ngoài repo hoặc trong job thử, ghi đường dẫn vào hồ sơ.
- Nghe kiểm: `match_ratio` không phạt token thừa nên không đủ. Chuẩn bị file WAV từng ca số/ngày/tiền và bảng để **người dùng** nghe, ghi đúng/sai từng ca.

Codex viết bảng NT-# đầy đủ ở mục 2. Chạy bước nặng (VieNeu, whisper) ở job thử riêng trong worktree, qua tiến trình con theo `isolated()`.

## 2. Kế hoạch

_(Codex viết)_

## 3. Duyệt plan

- Người dùng giao làm luôn (2026-12-08), Claude review plan cùng code ở lượt review.

## 4. Các lượt

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |

- Kết luận · …
- Quyết định merge/push của người dùng · …
