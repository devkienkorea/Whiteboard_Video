# 05 · GĐ2: VieNeu đọc đúng chữ + chọn engine

## 0. Trạng thái

- Nhánh / worktree · `codex/gd2-vieneu-engine` · `/Users/hbm/Claude/Projects/whiteboard-video-gd2` (Codex tạo từ `main`).
- Bước / lượt / người giữ lượt · Lượt 1 Codex đã triển khai và tự kiểm (2026-12-08), chờ Claude review.
- SHA gốc · `3a070746560137945993cad61007bed45800a2c6`.
- Việc tiếp theo · Claude review plan và diff tại SHA bàn giao, chạy lại Whisper có Metal. Người dùng nghe kiểm WAV.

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

### Phạm vi và cách làm

- Dùng chung `tts.reading_segments` cho dấu WAV và tổng hợp tiếng. Mỗi lần gửi một câu cho engine có một đoạn tiếng Việt, kể cả câu có từ tiếng Anh. VieNeu nhận chữ gốc với các vá đã tái hiện. Piper và say giữ đường chuẩn hoá hiện có.
- Dùng bộ chia chunk của VieNeu v3 và normalizer tiếng Việt mà VieNeu chạy trước G2P để lấy transcript. Bỏ thẻ tiếng Anh và thẻ âm phi lời khi căn. So chuỗi theo token, dùng cách đọc riêng của token làm gợi ý khi ngữ cảnh làm nở số hoặc đơn vị. Chiếu mốc Whisper về lời gốc cho cả cảnh nhập và cảnh Qwen.
- `pipeline/tts.py`, `validity.py`, `align.py` và `scene.py` giữ logic ở lớp pipeline. `make_video.py`, `batch.py`, `ui.py` truyền lựa chọn engine qua dấu WAV hiện có. Cảnh có dấu kiểu cũ dựng lại một lần.
- `tests/tts_cases.txt` cố định đầu vào. Pytest kiểm bằng normalizer thật và timestamp giả, không nạp model. Trên M1 chạy thử theo job riêng bằng worker của pipeline và ghi báo cáo từng câu. GĐ3/GĐ4 giữ theo hồ sơ 02.

| Mã | Tiêu chí | Cách kiểm |
| --- | --- | --- |
| NT-1 | Chuỗi gửi và transcript VieNeu đúng với bộ câu, chỉ vá ca đã tái hiện | Ghi kết quả trước/sau và so transcript trong pytest |
| NT-2 | Timestamp, phụ đề, karaoke và cue dùng token gốc | Timestamp giả cho số/ngày/tiền, cue `8 tiếng` và ca cảnh nhập |
| NT-3 | CLI/batch/UI chọn engine, dấu WAV cũ hoặc khác engine cần dựng lại | Pytest job giả, kiểm tham số CLI và chọn UI |
| NT-4 | Whisper khớp ≥90% token của tập Việt/Anh | M1 offline, báo khớp/tổng từng câu và tách ba câu rất ngắn |
| NT-5 | Người dùng xác nhận số/ngày/tiền đọc đúng | WAV từng ca và bảng đúng/sai để nghe |

### Tái hiện trước khi vá

VieNeu 3.8.3, sea-g2p 0.10.0. Gọi `normalize_to_chunks_v3_with_gaps`, sau đó `Normalizer.normalize(..., punc_norm=True)` như đường G2P của v3 Turbo. Hai chuỗi chữ giống nhau cho các ca dưới. Log IPA và chữ ở `jobs/gd2-thu/chuan-hoa-truoc.txt`.

| Ca (theo dòng fixture) | Chuỗi trước G2P | Xử lý |
| --- | --- | --- |
| 01 · Lịch hẹn vào ngày 8/12/2026. | `lịch hẹn vào ngày tám tháng mười hai năm hai nghìn không trăm hai mươi sáu.` | Để VieNeu xử lý |
| 02 · Hẹn gặp bạn lúc 08:30 sáng mai. | `hẹn gặp bạn lúc tám giờ ba mươi phút sáng mai.` | Để VieNeu xử lý |
| 03 · Giá chiếc bánh là 10.000đ mỗi cái. | `giá chiếc bánh là mười nghìn đồng mỗi cái.` | Để VieNeu xử lý |
| 04 · Chi phí giao hàng hôm nay là $12. | `chi phí giao hàng hôm nay là mười hai <en>u s d</en>.` | Đọc thành đô la Mỹ |
| 05 · Bình này chứa 1.5 lít nước. | `bình này chứa một chấm năm lít nước.` | Đổi chấm thập phân sang dấu phẩy khi đứng trước lít |
| 06 · Nhiệt độ giảm xuống còn 5 °C. | `nhiệt độ giảm xuống còn năm độ xê.` | Để VieNeu xử lý |
| 07 · Xe chạy với tốc độ 60 km/h. | `xe chạy với tốc độ sáu mươi ki lô mét trên giờ.` | Để VieNeu xử lý |
| 08 · Mẫu iPhone 17 đã có mặt tại cửa hàng. | `mẫu i phone mười bảy đã có mặt tại cửa hàng.` | Giữ IPA tiếng Anh đúng tên, theo dõi khi nghe |
| 09 · Báo cáo Q3/2026 sẽ được công bố. | `báo cáo quý ba hai không hai sáu sẽ được công bố.` | Đọc đủ quý và năm |
| 10 · Bạn nên ngủ đủ 8 tiếng mỗi đêm. | `bạn nên ngủ đủ tám tiếng mỗi đêm.` | Để VieNeu xử lý |
| 11 · Hãy xem video về AI và cách dùng USB. | `hãy xem video về <en>a i</en> và cách dùng <en>u s b</en>.` | Để VieNeu xử lý |
| 12 · Khối lượng là 2 kg và mức tăng là 5%. | `khối lượng là hai ki lô gam và mức tăng là năm phần trăm.` | Để VieNeu xử lý |
| 13 · Chào bạn! | `chào bạn.` | Để VieNeu xử lý |
| 14 · Đi thôi. | `đi thôi.` | Để VieNeu xử lý |
| 15 · Đúng. | `đúng.` | Để VieNeu xử lý |

## 3. Duyệt plan

- Người dùng giao làm luôn (2026-12-08), Claude review plan cùng code ở lượt review.

## 4. Các lượt

### Lượt 1 · Codex · 2026-12-08

- NT-1/NT-2/NT-3 tự kiểm. `HF_HUB_OFFLINE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q` → **107 đạt**. `git diff --check` sạch. `--help` trên `make_video.py`, `batch.py` và `ui.py` đều nhận ba engine. Khởi tạo Blocks với Piper hiển thị đúng giọng mặc định. Chưa thao tác trên trình duyệt.
- Thay đổi đầu vào WAV gồm toàn bộ đoạn, kể cả `text_goc`, nên lần đổi khoảng trắng ở lời gốc cũng làm mới WAV cảnh đó. CLI/batch khi thiếu cả `--tts-engine` và `--voice` dùng cấu hình đã lưu từng cảnh, cảnh mới mặc định VieNeu. Đổi engine khi không chỉ định giọng dùng giọng mặc định của engine được chọn nếu cảnh chưa lưu cấu hình cho engine đó.
- Sau vá, ba cụm trước G2P là `mười hai đô la mỹ`, `một phẩy năm`, `quý ba năm hai nghìn không trăm hai mươi sáu`. Các ca còn lại giữ đường VieNeu quan sát ở mục 2.
- NT-4 chờ ASR. M1 arm64 chạy CPU ONNX qua `isolated(scene.build_voices, ...)`, **15/15 WAV** đọc đủ frame. `isolated(do_align, ...)` dừng ở `import mlx.core` với `ImportError: [metal::load_device] No Metal device available`. Log `jobs/gd2-thu/m1.log`, thời gian từng WAV `jobs/gd2-thu/tts.json`, bảng chờ khớp/tổng `jobs/gd2-thu/asr.md`. Ba câu 13–15 báo riêng. NT-5 chờ người dùng điền `jobs/gd2-thu/nghe.md` (liên kết WAV từng ca số/ngày/tiền và đơn vị).
- Lệnh đã dùng từ worktree, với symlink `models` tạm tới `/Users/hbm/Claude/Projects/whiteboard-video/models` khi sinh WAV. Lệnh thứ hai chỉ chạy ASR trên WAV đã có, cần phiên có Metal.

```bash
HF_HUB_OFFLINE=1 PYTHONPATH=. /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python jobs/gd2-thu/do_asr.py
HF_HUB_OFFLINE=1 PYTHONPATH=. /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python jobs/gd2-thu/do_asr.py --asr-only
```

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |

- Kết luận · …
- Quyết định merge/push của người dùng · …
