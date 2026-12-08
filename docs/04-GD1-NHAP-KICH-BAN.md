# 04 · GĐ1: nhập kịch bản đã duyệt (JSON)

## 0. Trạng thái

- Nhánh / worktree · `codex/gd1-nhap-kich-ban` · `/Users/hbm/Claude/Projects/whiteboard-video-gd1`
- Bước / lượt / người giữ lượt · Lượt 4 Claude kiểm lại + thử M1: **ĐẠT**. R1–R6 đã đóng. Đã merge vào `main` (`5fdd952`), chưa push.
- SHA gốc · `1c50fcfb223f77d0cea1592fc1352a47d0924b88` (`main`, đã merge GĐ0).
- SHA code đã kiểm · `80060e000df42907db3cca099e1641f42c7d2640` (Codex lượt 3 `5af110c` + Claude khôi phục chốt số cảnh trong bảng UI).
- Việc tiếp theo · GĐ2 (VieNeu đọc đúng chữ + chọn engine).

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

### Schema nhập

JSON UTF-8, gốc là object gồm `title` (chuỗi tiêu đề có chữ) và `scenes` (mảng có ít nhất một cảnh). Thứ tự mảng là thứ tự dựng. Mỗi cảnh cần `narration` (chuỗi có chữ, giữ nguyên từng ký tự). Ba khóa tùy chọn gồm `image_subject` (mô tả hình tiếng Anh), `elements` (1–3 object gồm chuỗi `cue` và `object`) và `on_screen_text` (chuỗi, dùng `""` khi muốn bỏ chữ). Cue lấy từ lời cảnh, liệt kê theo thứ tự xuất hiện và cách nhau ít nhất 4 từ tính theo vị trí bắt đầu. Tên object lấy từ mô tả hình. Khóa lạ, sai kiểu hoặc `null` báo lỗi. Chỉ khóa vắng mặt mới được điền.

```json
{
  "title": "Nghỉ mắt khi làm việc",
  "scenes": [
    {
      "narration": "  Sau 20 phút nhìn màn hình, hãy thư giãn và nhìn ra cửa sổ.  ",
      "image_subject": "a computer screen next to a window",
      "elements": [
        {"cue": "màn hình", "object": "computer screen"},
        {"cue": "cửa sổ", "object": "window"}
      ],
      "on_screen_text": "Nghỉ sau 20 phút"
    },
    {
      "narration": "Đặt đồng hồ nhắc nghỉ mắt.",
      "image_subject": "an alarm clock",
      "elements": [{"cue": "đồng hồ", "object": "alarm clock"}],
      "on_screen_text": ""
    }
  ]
}
```

CLI dùng slug tiêu đề nếu không chỉ định `--job`. UI dùng job đang chọn nếu có, hoặc slug tiêu đề nếu chưa chọn. Cả hai thay kịch bản của job theo chỉ số sau khi toàn bộ đầu vào hợp lệ. Ảnh đã có theo chỉ số được dùng lại. Cảnh ngoài mảng hiện tại không được ghép. CLI sinh ảnh thiếu trong lượt dựng, UI dùng nút **Sinh ảnh cho cảnh còn thiếu**. Batch tiếp tục đọc danh sách chủ đề. Hỗ trợ danh sách JSON trong batch cần chốt định dạng và hành vi chạy lại riêng.

| File | Thay đổi |
| --- | --- |
| `pipeline/script_llm.py` | Kiểm schema, Hangul và nội dung. Chỉ hỏi Qwen ở cảnh có khóa thiếu, kiểm lời trả về và chỉ nhận giá trị khóa thiếu. |
| `make_video.py`, `ui.py` | Hai đầu vào gọi chung hàm nhập. Chạy Qwen trong tiến trình con và chỉ ghi script khi hợp lệ. |
| `pipeline/validity.py`, `pipeline/scene.py` | Dấu cảnh nhận biết chế độ phụ đề theo lời gốc. Dùng căn từ hiện có trực tiếp trên lời gốc ở cảnh nhập. GĐ2 phụ trách ánh xạ thời gian chính xác cho từ TTS chuẩn hóa. |
| `README.md`, `tests/` | Prompt mẫu, cách chạy và ca kiểm không nạp model. |

| Mã | Tiêu chí | Cách kiểm |
| --- | --- | --- |
| NT-1 | CLI và UI nhập 12 cảnh đủ khóa, giữ từng ký tự, cảnh trên 45 từ có cảnh báo | Pytest qua hai đầu vào, cấm gọi Qwen |
| NT-2 | Chỉ điền khóa thiếu, kể cả khi trường đã có rỗng; lời Qwen đổi một ký tự làm lần nhập thất bại | Pytest Qwen giả, kiểm cả script cũ sau lỗi. Claude thử Qwen thật trên M1 |
| NT-3 | Hangul báo đúng số cảnh trước Qwen; kiểu JSON sai được chặn | Pytest nhập lỗi |
| NT-4 | Nhập lại đổi lời/cue làm đúng cảnh đó lệch dấu, tăng/giảm cảnh chỉ sinh ảnh thiếu và ghép số cảnh hiện tại | Pytest qua dấu thật và khâu dựng giả. Claude thử nhập lại và xuất trên M1 |
| NT-5 | Phụ đề lấy chữ gốc như `10.000đ`, `8/12/2026` và giữ chữ trên bảng | Pytest căn thời gian/dựng giả. Claude xem video thật trên M1 |
| NT-6 | Luồng chủ đề giữ giới hạn cũ. README có prompt JSON với khoảng cách cue 4 từ | Pytest Qwen giả và đối chiếu prompt |

## 3. Duyệt plan

- Người dùng giao làm luôn không duyệt plan riêng (lời ở mục 1). Claude review plan cùng code.

## 4. Các lượt

### Lượt 1 · Codex lập plan + triển khai

- 2026-12-08 · SHA gốc `1c50fcfb223f77d0cea1592fc1352a47d0924b88`. Kiểm tại HEAD `71f1e38cc7eb7abb3e9a8b5195e9dffd9d9d6f29` cộng diff worktree.
- File sửa gồm `make_video.py`, `ui.py`, `pipeline/script_llm.py`, `pipeline/scene.py`, `pipeline/validity.py`, `tests/test_resume.py`, `README.md`, `PROGRESS.md` và hồ sơ này. File mới là `tests/test_script_import.py`.
- Khi đủ khóa, nhập và lưu nguyên giá trị người dùng đã nhập. Khi thiếu khóa, nạp Qwen một lần trong tiến trình con và hỏi riêng từng cảnh thiếu. So lời gốc trước khi nhận các khóa bổ sung. Ghi `script.json` bằng thay thế nguyên tử sau khi toàn bộ kịch bản hợp lệ.
- Dấu cảnh nhập có thêm chế độ phụ đề lời gốc. Nhập lại cùng chế độ giữ dấu cảnh có đầu vào giống nhau. Lần đầu chuyển từ kịch bản chủ đề sang JSON nhập có thể dựng lại video cảnh để cập nhật phụ đề. Ảnh đã có và WAV còn hợp lệ được dùng lại. Sau khi giảm số cảnh, final cũ còn trên đĩa cho đến khi xuất thành công.
- Cảnh nhập dùng bộ căn thời gian hiện có trực tiếp giữa từ whisper và lời gốc. SRT và karaoke giữ cách viết số/ngày/tiền. Căn trực tiếp có thể nội suy khi từ nghe được khác cách viết. GĐ2 phụ trách ánh xạ từ chuỗi đọc về token gốc. TTS tiếp tục dùng chuẩn hóa GĐ0.
- `PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` · **82 đạt**, baseline 71. `git diff --check` đạt. Ví dụ JSON qua kiểm schema. Khởi tạo được Gradio với danh sách giọng giả. Test dùng thư mục tạm và giả model/encoder. Codex chưa bấm UI thật hoặc dựng video thật.
- Claude thử trên M1 với job thử riêng. NT-1/3 kiểm thao tác dán, cảnh báo dài và lỗi Hangul tại UI. NT-2 dùng ít nhất một cảnh có khóa thiếu và lời có khoảng trắng đầu/cuối. NT-4 dựng rồi nhập lại với một cue/lời đổi, thêm cảnh và giảm cảnh, đối chiếu `timings.json` và final. NT-5 xem SRT và karaoke cho `10.000đ`, `8/12/2026` và cue `8 tiếng`, ghi lại khớp thời gian thực tế.

### Lượt 2 · Claude review + thử trên M1 (2026-12-08)

- Codex lượt 1: 306 giây, 1.246.936 token đầu vào (1.170.560 cache), 13.348 token đầu ra. Claude commit hộ thành `a47b745`.
- Review diff `71f1e38..a47b745`. Plan mục 2 khớp hồ sơ 02 (lời gốc bất biến, Qwen chỉ điền khóa thiếu, bỏ giới hạn 8 cảnh/45 từ, Hangul theo cảnh, nhập lại theo chỉ số). Phụ đề cảnh nhập căn trực tiếp trên lời gốc là cách tạm hợp lý tới GĐ2.
- Pytest tại `a47b745`: `PYTHONDONTWRITEBYTECODE=1 …/.venv/bin/python -m pytest -q -p no:cacheprovider` → **82 đạt**.
- Thử thật trên M1, job `jobs/thu-gd1` trong worktree, `HF_HUB_OFFLINE=1`, `models` symlink về repo gốc, `--seeds 1`:

| Lần | Đầu vào | Kết quả | Thời gian |
|---|---|---|---|
| 1 | 3 cảnh, cảnh 2 chỉ có `narration` (cần Qwen điền) | **Lỗi** `Cảnh 2: Qwen đã đổi lời gốc hoặc thiếu 'narration'.` Không ghi `script.json` | 34,2 giây |
| 1b | Gọi `ScriptWriter.fill` riêng với cảnh 2 | Qwen trả đủ 3 khóa nhưng **không có** `narration` → R1. Cue Qwen chọn `"Từ ngày 8/12/2026,"` và `"hãy ngủ đủ 8 tiếng mỗi đêm"` cách 3 từ → R2 | — |
| 2 | Cùng 3 cảnh, đủ khóa | Final 13,6 giây. `script.json` giữ khoảng trắng đầu/cuối cảnh 1. SRT ghi `10.000đ`, `8/12/2026,`; `words.json` cảnh 2: `8/12/2026,` 0,44–2,36 giây, `8` 3,44 giây, cue `8 tiếng` → 3,24 giây | 213,7 giây (ảnh 141, định vị 42,6, TTS 7,3, render 18,7) |
| 3 | Nhập lại: sửa lời cảnh 2, bỏ cảnh 3 | Chỉ cảnh 2 TTS + render (`timings.json`: cảnh 1 "WAV hợp lệ", "Cảnh hợp lệ"). Final 2 cảnh 10,700 giây, kỳ vọng 4,300 + 6,767 − 0,4 = 10,667 (lệch 0,033) | 16,9 giây |

- Chưa bấm UI thật (ô dán JSON, cảnh báo, lỗi Hangul trên giao diện). Chưa thử tăng số cảnh trên M1 (pytest có).

### Lượt 3 · Codex sửa R1–R6

- 2026-12-08 · HEAD `20076b3` cộng diff worktree. Bằng chứng hồi quy ở `tests/test_script_import.py`.
- **R1 · ĐÃ SỬA.** Qwen giả trả JSON thiếu `narration` vẫn nhập được, giữ nguyên lời và trường đã có. Khi Qwen trả lời đã bỏ khoảng trắng, lần nhập dừng và file cũ giữ nguyên. Phép so lời trước/sau trong `import_script` vẫn chạy.
- **R2 · ĐÃ SỬA.** Kiểm schema và nội dung trên bản ghép thử từng cảnh. Qwen giả trả cue sai rồi đúng được nhận ở lần 2, prompt lần 2 có lỗi validate. Ca cue sai cả 3 lần bị từ chối. Ca sau lần 3 chỉ còn cue sát được nhận.
- **R3 · ĐÃ SỬA.** Test nhập cue sát thành công và nhận cảnh báo theo cảnh. Khi kèm cue không có trong lời, lần nhập bị chặn và file cũ giữ nguyên, kể cả khi nội dung cue sai chứa cụm “cách nhau”.
- **R4 · ĐÃ SỬA.** Test qua `ui.save_script` thêm từ 2 lên 3 cảnh rồi xóa dòng còn 2 cảnh, kiểm lời và `subtitle_source` theo chỉ số. Giao diện tải lại danh sách cảnh sau khi lưu và chọn cảnh đầu nếu bảng còn dòng.
- **R5 · ĐÃ SỬA.** Test Hangul trong `on_screen_text` và `cue` báo đúng trường, đúng cảnh trước khi gọi Qwen.
- **R6 · ĐÃ SỬA.** Test đọc và dán lại chính nội dung `script.json` đã lưu. `topic` ở gốc và `subtitle_source` ở cảnh được bỏ qua khi đọc. Test khóa lạ ở gốc, cảnh và phần tử đều bị chặn.
- `PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` · **93 đạt**. `git diff --check` đạt. Test dùng dữ liệu tạm và Qwen giả. Chờ Claude thử Qwen thật trên M1 và thao tác trên UI.

### Lượt 4 · Claude kiểm lại R1–R6 + thử M1 (2026-12-08)

- Codex lượt 3: 116 giây, 443.106 token đầu vào (406.528 cache), 4.879 token đầu ra. Claude commit hộ thành `5af110c`.
- Review diff `20076b3..5af110c`. R1, R2, R3, R5, R6 đúng hướng ghi ở mục 5.
- **R4 do Claude review sai.** `ui.save_script` vốn có chốt `len(rows) != len(s["scenes"])` → `gr.Error` từ trước GĐ1 (diff lượt 1 không hiện dòng này), nên `zip` không bao giờ lệch. Codex bỏ chốt để cho thêm/xoá dòng, nhưng ảnh nằm theo chỉ số `scene_XX`: xoá một dòng giữa bảng làm cảnh sau dùng ảnh của cảnh trước. Claude khôi phục `ui.py` về `20076b3` và thay test R4 bằng `test_r4_bang_khong_doi_so_canh` (đổi số dòng báo lỗi, không ghi file; số cảnh đổi qua nhập JSON). Commit `80060e0`.
- Pytest tại `80060e0`: **93 đạt**. `git diff --check` đạt.
- Thử thật trên M1:

| Lần | Đầu vào | Kết quả | Thời gian |
|---|---|---|---|
| 4 | Job mới `jobs/thu-gd1-qwen`, cùng JSON lần 1 (cảnh 2 chỉ có `narration`) | Qwen điền `image_subject`, `elements` (cue `Từ ngày 8/12/2026` và `ngủ đủ 8 tiếng mỗi đêm`, cách 4 từ), `on_screen_text` rỗng. Lời 3 cảnh giữ nguyên, kể cả khoảng trắng đầu/cuối cảnh 1. Final dựng xong | 244,7 giây (Qwen điền 29,9, ảnh 140,4, định vị 42,6, TTS 7,5, render 20,3) |
| Cue sát | `import_script` với cue `nước`/`táo` cách 2 từ | Nhập được, trả cảnh báo `cảnh 1: cue 'nước' và 'táo' cách nhau 2 từ…` | — |
| UI | `ui.py` cổng 7861 trong worktree | Dán JSON có Hangul ở cảnh 2 → `Cảnh 2: lời có Hangul, chưa có engine đọc tiếng Hàn.` Dán JSON hợp lệ không chọn job → tạo `thu-ui-gd1`, cảnh báo `Cảnh 2: lời thoại có 65 từ, có thể quá dài.`, bảng và danh sách cảnh tải 2 cảnh | — |

- Chưa thử trên M1: tăng số cảnh khi nhập lại (pytest có). Chưa thấy trên máy thật nhánh Qwen thử lại lần 2–3, vì lần 4 Qwen trả đúng ngay lần đầu (pytest có).

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |
| R1 | CHẶN | `pipeline/script_llm.py` `ScriptWriter.fill`: bắt Qwen chép lại `narration`, Qwen thật trả đủ khóa thiếu nhưng bỏ `narration` → mọi JSON thiếu khóa đều lỗi (lần 1, 1b) | ĐÓNG | Lượt 4: `fill` chỉ lỗi khi Qwen trả `narration` khác. Qwen thật M1 lần 4 điền đủ khóa, lời giữ nguyên |
| R2 | NÊN SỬA | `ScriptWriter.fill` không thử lại: giá trị Qwen điền làm `validate` lỗi (cue cách 3 từ ở lần 1b, object không có trong `image_subject`…) thì cả lần nhập hỏng | ĐÓNG | Lượt 4: thử lại 3 lần, gửi lỗi validate; pytest cue sai rồi đúng |
| R3 | NÊN SỬA | `make_video.import_script`: lỗi `CUE_GAP` chặn cứng. Tái hiện: `"Uống nước và táo mỗi sáng nhé"` với cue `nước`/`táo` → `cue 'nước' và 'táo' cách nhau 2 từ, cần ≥4` | ĐÓNG | Lượt 4: tái hiện lại ra cảnh báo, không chặn |
| R4 | NÊN SỬA | `ui.save_script` dùng `zip(s["scenes"], rows)`: Dataframe cho thêm/xoá dòng, dòng thêm bị bỏ, dòng xoá vẫn giữ cảnh, không báo | ĐÓNG | **Review sai** — chốt số cảnh đã có từ trước GĐ1. Khôi phục chốt ở `80060e0`, test `test_r4_bang_khong_doi_so_canh` |
| R5 | GÓP Ý | `parse_import` chỉ kiểm Hangul trong `narration`; `on_screen_text` có Hangul lọt qua, font Chalkboard SE thiếu glyph | ĐÓNG | Lượt 4: pytest Hangul ở `on_screen_text`, `cue` |
| R6 | GÓP Ý | `script.json` sau nhập có `subtitle_source`, `topic`; dán lại chính file này vào ô nhập bị từ chối vì khóa lạ | ĐÓNG | Lượt 4: pytest dán lại `script.json` đã lưu |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |
| NT-1 | ĐẠT · `80060e0` | Pytest; CLI M1 lần 2, 4 giữ từng ký tự; UI 7861 nhập JSON hợp lệ + cảnh báo 65 từ |
| NT-2 | ĐẠT · `80060e0` | Qwen thật M1 lần 4; pytest thử lại và lời Qwen đổi → lỗi |
| NT-3 | ĐẠT · `80060e0` | Pytest; UI 7861 báo Hangul cảnh 2 |
| NT-4 | ĐẠT · `a47b745` (lượt 3 không đổi phần này) | Pytest + M1 lần 3 (sửa 1 cảnh, giảm cảnh) |
| NT-5 | ĐẠT · `a47b745`, lặp lại ở `80060e0` | M1 lần 2, 4: SRT giữ `10.000đ`, `8/12/2026,` |
| NT-6 | ĐẠT · `80060e0` | Pytest + README |

- Kết luận · **ĐẠT** tại `80060e0`. R1–R6 đã đóng, không còn lỗi mở.
- Quyết định merge/push của người dùng · 2026-12-08 "Merge vào main" → merge `5fdd952`, 93 pytest đạt trên `main`. Chưa push.
