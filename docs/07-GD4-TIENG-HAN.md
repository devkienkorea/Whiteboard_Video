# 07 · GĐ4: lời thoại Việt + Anh + Hàn

## 0. Trạng thái

- Nhánh / worktree · `codex/gd4-tieng-han` · `/Users/hbm/Claude/Projects/whiteboard-video-gd4` (Claude tạo từ `main`).
- Bước / lượt / người giữ lượt · Brief của Claude. Lượt tiếp theo: Codex lập plan và triển khai.
- SHA gốc · `0a505ff9199962b3d896e852e8c02a12fbea847d` (merge GĐ3 trên `main`).
- Việc tiếp theo · Codex viết mục 2, triển khai, ghi lượt 1 ở mục 4 cùng các lệnh Claude cần chạy trên M1.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Giao GĐ4 cho Codex làm tiếp theo dõi và review tới khi đạt rồi báo cáo lại cho tôi biết kết quả"

- Vai giống GĐ2 và GĐ3: **Codex lập plan và triển khai. Claude review, đo trên M1 và nghiệm thu.** Người dùng quyết định merge/push. Người dùng giao làm luôn và không duyệt plan riêng; Claude review plan cùng với code. Nếu plan cần đổi phạm vi so với hồ sơ 02, ghi `CẦN USER` ở mục 2 và dừng trước khi code phần đó.
- Phạm vi và tiêu chí lấy từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: GĐ4 ở mục 4 (2 mốc), mục 3.1 (ba lớp lời, đoạn Hàn ước lượng), mục 3.2 (dấu WAV), H4, H7, H10, R7.
- Nền đã có:
  - GĐ1: `script_llm.validate` báo lỗi Hangul theo cảnh, ở cả lời, `on_screen_text` và cue.
  - GĐ2: `tts.reading_segments(text, engine)` trả `[{lang, engine, text_goc, text_doc}]` và `align.align_segments` trả mốc về token gốc.
  - GĐ3: engine `omnivoice` dùng worker một lần cho cả job (`tools/omnivoice_worker.py`), `OMNIVOICE_GENERATION` có `language: "vi"` và `num_step: 16`, `_join_clips` ghép đoạn. Dấu WAV nằm trong `pipeline/validity.py`.

### Hiện trạng Claude đọc từ code (`0a505ff`)

- `reading_segments` gán `lang: "vi"` và một engine cho mọi đoạn, chỉ chia theo dấu câu.
- `align.transcribe` ép `language="vi"`.
- Phụ đề dùng Arial Bold (`subtitles.FONT`), chữ on-screen dùng Chalkboard SE (`render.TEXT_FONT`). Cả hai đều chưa có font dự phòng cho Hangul.
- `OmniVoice.generate(language=...)` nhận một mã ngôn ngữ cho mỗi câu, hoặc `None` (không theo ngôn ngữ nào). Xem `models/omnivoice/.venv/lib/python3.11/site-packages/omnivoice/models/omnivoice.py` quanh dòng 587 và 1472.
- H4 (VieNeu bỏ mất chữ Hàn mà không báo lỗi) chưa được tái hiện. Claude sẽ tái hiện trên M1 nếu plan cần.

### Giả định Claude chốt để không chặn việc (người dùng có thể đổi sau)

- **Giọng đọc tiếng Hàn:** hồ sơ 02 mục 5 còn mở câu hỏi về mẫu giọng Hàn riêng. Hiện chưa có mẫu nào, nên dùng cùng mẫu clone với phần Việt (mẫu tạm `jobs/gd3-thu/ref.wav` kèm `ref.txt`). Giọng Việt đọc tiếng Hàn sẽ lơ lớ; điều này đã ghi trong hồ sơ 02.
- **Đối chứng nghe:** Codex làm cả hạ tầng tách đoạn lẫn cách đọc nguyên câu, chọn bằng một hằng số hoặc cấu hình nhỏ. Claude tạo WAV đối chứng trên M1 rồi đưa người dùng nghe, sau đó mới chốt. Như vậy chỉ cần một lượt triển khai cho cả hai hướng.

### Điểm phải có trong plan

1. **Tách đoạn theo Hangul.** Mở rộng `reading_segments` để gán `lang` cho từng đoạn ("ko" cho phần Hangul, "vi" cho phần còn lại). Phải xử lý được Hangul sát dấu câu, số hoặc tên Latin cạnh Hangul, và khoảng trắng của lời gốc (ghép `text_goc` lại phải ra đúng lời gốc).
2. **Chọn engine theo đoạn.**
   - Engine không đọc được Hangul (VieNeu, Piper, say): đoạn "ko" chuyển sang OmniVoice với `language` tiếng Hàn.
   - Cảnh dùng engine `omnivoice`: hỗ trợ cả hai cách để Claude đối chứng. (a) Đọc nguyên câu trộn, `language` là "vi" hoặc `None`. (b) Tách đoạn, đoạn "ko" dùng `language` tiếng Hàn.
   - Thiếu OmniVoice (venv, trọng số hoặc giọng mẫu) mà lời có Hangul → báo lỗi tiếng Việt theo cảnh trước bước nặng, không im lặng bỏ chữ.
   - Gỡ lỗi Hangul ở lời của `validate` khi có đường đọc được. Giữ lỗi ở `on_screen_text` và cue cho đến khi mốc 2 xong.
3. **Ghép audio nhiều engine** (H10, R7).
   - Đọc sample rate thực từng đoạn, resample về một rate và một kênh trước khi nối.
   - Offset timestamp tính theo **số mẫu đã ghép**, kể cả lặng chèn và phần `_trim` cắt.
   - Worker OmniVoice nhận `language` theo từng đoạn. Đoạn Hàn của cảnh VieNeu vẫn đi chung một lần gọi worker của cả job, không gọi subprocess theo từng cảnh.
4. **Align** theo mục 3.1:
   - Đoạn "vi" qua whisper như GĐ2.
   - Đoạn "ko" không qua whisper: chia đều thời lượng của đoạn theo token gốc, đánh dấu `uoc_luong: true` trong `words.json`.
   - Cách (a) không có ranh giới đoạn trong audio. Plan nêu cách lấy mốc cho token Hàn, ví dụ nội suy giữa hai token Việt kề bên, kèm `uoc_luong`.
   - `find_cue` vẫn chạy trên token gốc.
5. **Dấu WAV.** `voice_inputs` ghi `lang`, engine và `language` của từng đoạn. Đổi cách đọc (a)/(b) hoặc đổi engine của đoạn Hàn phải làm lệch dấu đúng các cảnh liên quan.
6. **Mốc 2 · hiển thị.**
   - Font dự phòng theo ký tự cho phụ đề và chữ on-screen. Ví dụ Apple SD Gothic Neo (`/System/Library/Fonts/AppleSDGothicNeo.ttc`); kiểm đường dẫn thật trên máy.
   - `subtitles.wrap` đo đúng độ rộng của chữ trộn.
   - Sau khi hiển thị được, gỡ lỗi Hangul ở `on_screen_text` và cue.
   - Font render nằm trong dấu cảnh nếu cần, để đổi font thì dựng lại.
7. **Công cụ cho Claude chạy trên M1.**
   - `tools/gd4_doi_chung.py`: tạo WAV cho ≥ 3 câu trộn Việt/Anh/Hàn thật theo các cách (a) `language="vi"`, (a) `None`, (b) tách đoạn với OmniVoice, và VieNeu kèm đoạn Hàn OmniVoice. Ghi bảng `nghe.md` để người dùng nghe ranh giới (âm sắc, âm lượng, nhịp) và kiểm có mất chữ Hàn không.
   - Một fixture JSON nhỏ (2–3 cảnh có Hangul trong lời, cue và `on_screen_text`) để Claude dựng video thử, xuất khung hình kiểm font, và thử đổi engine giữa các cảnh cùng nhánh ghép cắt thẳng.

### Tiêu chí tối thiểu (hồ sơ 02, GĐ4)

- Pytest, không nạp model:
  - Tách đoạn: Hangul sát dấu câu; số hoặc tên Latin cạnh Hangul; ghép `text_goc` ra đúng lời gốc.
  - Offset theo mẫu với 2 sample rate khác nhau.
  - Chia đều thời gian cho đoạn Hàn.
  - Dấu WAV lệch khi đổi cách đọc.
  - Lỗi rõ khi thiếu OmniVoice mà lời có Hangul.
  - Wrap chữ trộn và chọn font theo ký tự.
- Trên M1 (Claude chạy):
  - Người dùng nghe ranh giới đổi engine trên ≥ 3 câu trộn thật và chọn cách đọc. Không mất chữ Hàn.
  - Khung xuất có chữ Hàn hiện đúng, không ô vuông, không tràn lề.
  - Thử đổi engine giữa các cảnh và nhánh ghép cắt thẳng.
  - Không làm hỏng GĐ2/GĐ3: ASR bộ `tests/tts_cases.txt` vẫn ≥ 90% với VieNeu và OmniVoice.

Codex viết bảng NT-# đầy đủ ở mục 2, commit local trên nhánh này, ghi SHA và các lệnh Claude cần chạy trên M1 ở mục 4.

## 2. Kế hoạch

(Codex viết.)

## 3. Duyệt plan

Người dùng giao làm luôn (mục 1). Claude review plan cùng code.

## 4. Các lượt

## 5. Lỗi review

| Mã | Mức | Vị trí | Mô tả và bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
