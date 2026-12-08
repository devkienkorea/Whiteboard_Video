# 04 · GĐ1: nhập kịch bản đã duyệt (JSON)

## 0. Trạng thái

- Nhánh / worktree · `codex/gd1-nhap-kich-ban` · `/Users/hbm/Claude/Projects/whiteboard-video-gd1`
- Bước / lượt / người giữ lượt · Lượt 1 · **Codex** lập plan + triển khai.
- SHA gốc · `1c50fcfb223f77d0cea1592fc1352a47d0924b88` (`main`, đã merge GĐ0).
- Việc tiếp theo · Codex chốt schema JSON ở mục 2, triển khai, test, ghi lượt 1. Claude review + thử thật trên M1 ở lượt 2.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Giao GĐ1 cho Codex làm tiếp, định dạng JSON"

- Trả lời câu hỏi mở GĐ1 ở mục 5 hồ sơ 02: định dạng nhập là **JSON**.
- Phạm vi và tiêu chí lấy nguyên từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: mục 3.1 lớp 1 (lời gốc bất biến) và GĐ1 ở mục 4. Lớp 2–3 (chuỗi đọc theo engine, ánh xạ thời gian về token gốc) thuộc GĐ2, GĐ1 không làm. GĐ1 vẫn dùng chuỗi đọc `tts.normalize` như GĐ0.
- Đổi vai giống GĐ0: **Codex lập plan + triển khai, Claude review và nghiệm thu**, người dùng quyết định merge/push. Người dùng giao làm luôn, không duyệt plan riêng; Claude review plan cùng code.

Điểm phải có trong plan (từ hồ sơ 02):

1. Schema JSON: `narration` bắt buộc; `on_screen_text`, `image_subject`, `elements [{cue, object}]` tuỳ chọn. Codex chốt dạng gốc (mảng cảnh hay object có `title` + `scenes`) và ghi ví dụ đầy đủ.
2. `make_video.py --script <file.json>` và ô dán JSON trong UI. CLI và UI cùng hành vi. Cân nhắc `batch.py` nếu chi phí nhỏ, nếu không thì ghi ngoài phạm vi.
3. Lời gốc giữ đúng từng ký tự, kể cả khoảng trắng đầu/cuối. `validate` không `strip` lời tại chỗ. Phụ đề và chữ hiển thị lấy từ lớp này.
4. Qwen chỉ điền trường thiếu. Sau đó so lời gốc trước/sau từng ký tự, khác thì báo lỗi.
5. Kịch bản nhập bỏ giới hạn 8 cảnh / 45 từ, chỉ cảnh báo cảnh quá dài. Luồng Qwen viết từ chủ đề giữ nguyên giới hạn cũ.
6. Nhập lại vào job có sẵn: cảnh khớp theo chỉ số. Cảnh đổi lời/cue thì dấu cảnh đó lệch (dùng `pipeline/validity.py` của GĐ0). Số cảnh giảm thì cảnh thừa bị bỏ khỏi final; số cảnh tăng thì sinh ảnh cho cảnh mới.
7. Lời có Hangul khi chưa có engine đọc được (trước GĐ4) → lỗi lúc nhập, nêu đúng số cảnh, không im lặng.
8. Prompt mẫu cho ChatGPT viết đúng schema (cue cách nhau ≥ 4 từ, `CUE_GAP`), đặt trong README hoặc file mẫu.

Tiêu chí tối thiểu (hồ sơ 02): pytest kịch bản 12 cảnh → `script.json` 12 cảnh, lời trùng 100% bản dán; nhập lại thay lời 1 cảnh → chỉ cảnh đó lệch dấu; Hangul → lỗi đúng số cảnh. Codex viết bảng NT-# đầy đủ ở mục 2.

## 2. Kế hoạch

_Codex điền: schema JSON + ví dụ, file ảnh hưởng, bảng NT-#._

## 3. Duyệt plan

- Người dùng giao làm luôn không duyệt plan riêng (lời ở mục 1). Claude review plan cùng code.

## 4. Các lượt

### Lượt 1 · Codex lập plan + triển khai

- _Codex ghi: SHA, file sửa/mới, lệnh test, kết quả, NT chờ Claude đo._

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |

- Kết luận · …
- Quyết định merge/push của người dùng · …
