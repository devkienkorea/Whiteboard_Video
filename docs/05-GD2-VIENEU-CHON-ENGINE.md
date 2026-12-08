# 05 · GĐ2: VieNeu đọc đúng chữ + chọn engine

## 0. Trạng thái

- Nhánh / worktree · `codex/gd2-vieneu-engine` · `/Users/hbm/Claude/Projects/whiteboard-video-gd2` (Codex tạo từ `main`).
- Bước / lượt / người giữ lượt · Lượt 4 Claude kiểm lại + nghiệm thu: **ĐẠT phần máy kiểm** (NT-1–NT-4), R1–R3 đã đóng. NT-5 chờ người dùng nghe. Chưa merge.
- SHA gốc · `3a070746560137945993cad61007bed45800a2c6`.
- SHA code đã review · `5fda51b7ba20a0f3c773e65ff6a10ad2990ca26d` (Codex lượt 1).
- SHA trước lượt 3 · `ab04a062fbf73650638eb03981d4572715e2e1b7` (review lượt 2).
- SHA code đã kiểm · `681668ed450e4fdba3c9c083c26064d409cf7d97` (Codex lượt 3).
- Việc tiếp theo · Người dùng nghe `jobs/gd2-thu/nghe.md` (worktree gd2), ghi đúng/sai từng ca, rồi quyết định merge/push.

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
| NT-1 | ĐẠT · `681668e` | `test_chuoi_doc_vieneu` (17 ca, transcript normalizer thật), chỉ ca 4, 5, 9, 16 có vá. Bảng tái hiện mục 2 |
| NT-2 | ĐẠT · `681668e` | `test_anh_xa_token_goc` (9 ca), `test_gd1_nt5_phu_de_chu_goc`. Job thật `jobs/gd2-video`: `words.json` theo token gốc, cue `8 tiếng`/`08:30` đặt đúng mốc, karaoke tô `1.5`, `8/12/2026.` trên khung final |
| NT-3 | ĐẠT · `681668e` | `test_gd2_engine_chi_dung_lai_canh_lech_dau`, `test_gd2_dau_wav_cu_thieu_doan_dung_lai_mot_lan`, `test_chi_doi_giong_giu_engine_da_luu`. Thật: `--tts-engine piper` chỉ dựng lại TTS/align/render (17,4 s), chạy lại 0,56 s |
| NT-4 | ĐẠT · `681668e` | 146/150 (97,3%) ≥ 90%, ca 13–15 báo riêng kèm token thừa. `jobs/gd2-thu/asr.md` |
| NT-5 | CHỜ NGƯỜI DÙNG | `jobs/gd2-thu/nghe.md` trong worktree gd2: nghe WAV từng ca số/ngày/tiền/đơn vị + 3 ca ngắn, ghi đúng/sai |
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

### Lượt 2 · Claude review + thử M1 · 2026-12-08

- SHA và diff đã xem · `3a07074..5fda51b` (12 file). Plan mục 2 khớp hồ sơ 02 (lớp 2–3 mục 3.1, engine trong dấu WAV, bộ câu cố định). Chỉ vá ca đã tái hiện. Bỏ nhánh `subtitle_source` trong `scene.run`: cảnh Qwen cũng hiện chữ gốc trên phụ đề, đúng hợp đồng 3.1. Cảnh cũ lệch dấu WAV do đổi `sentences` → `segments` nên dựng lại một lần.
- Pytest · `PYTHONDONTWRITEBYTECODE=1 …/.venv/bin/python -m pytest -q -p no:cacheprovider` → **107 đạt** (3,24 giây). `git diff --check` sạch.
- NT-4 ASR có Metal · `HF_HUB_OFFLINE=1 PYTHONPATH=. …/.venv/bin/python jobs/gd2-thu/do_asr.py --asr-only` (23 giây, dùng lại WAV Codex) → **Việt/Anh 134/137 (97,8%)**. Lệch: ca 01 whisper nghe "khu trăm" (1 token), ca 11 `AI` → "ai" (2 token). Ba ca ngắn ghi 2/2, 2/2, 1/1, nhưng xem R1.
- Job thật 2 cảnh `jobs/gd2-video` (`--script`, `--seeds 1`, JSON có `8 tiếng`, `1.5 lít`, `10.000đ`, `08:30`, `8/12/2026`) · 155 giây, whisper khớp 100% cả 2 cảnh (17/17, 29/29). `words.json` theo token gốc: `8` 0,82 s, `1.5` 2,46 s, `10.000đ,` 1,10 s, `08:30` 2,48 s, `ngày` 3,56 s + `8/12/2026.` 3,76 s (không lặp chữ "ngày"). Cue `8 tiếng` → 0,62 s, `08:30` → 2,28 s (lead 0,2 s). Khung hình final: karaoke tô `1.5` và `8/12/2026.` đúng chữ gốc, chai nước được vẽ khi đọc "1.5 lít".
- Đổi engine thật · cùng job `--tts-engine piper` → chỉ TTS + align + render lại, 17,4 giây, whisper 93%/92%. Chạy lại không đổi → 0,56 giây, không gọi bước nặng.
- Ca biên `align_segments` (timestamp giả, normalizer thật) · `–`, `…`, `(khoảng $5).`, `500ml.`, `GDP`, `2026,` đều ánh xạ đủ token gốc, khớp 1.0. Phát hiện R2.

### Lượt 3 · Codex sửa review · 2026-12-08

- R1 · `tools/gd2_asr.py` chạy từ worktree, đọc fixture đã commit và tái dùng WAV có dấu hợp lệ. Báo cáo giữ tỷ lệ khớp/tổng, thêm số token Whisper và số token thừa (phần chèn và phần dư trong mỗi đoạn thay thế). Ngoại lệ ca ngắn cố định theo mã 13–15 để thêm fixture mà vẫn tính đúng tập Việt/Anh. Thử lại bộ xuất báo cáo trên `words.json` lượt 2: ca 13 có 2 token Whisper, thừa 0; ca 14 có 4, thừa 2; ca 15 có 3, thừa 2. Ca 14 và 15 đều có cảnh báo. Tỷ lệ cũ vẫn là 134/137 (97,8%).
- R2 · Cùng normalizer thật VieNeu/sea-g2p ở mục 2: ca 16 `"Uống" 2 ly — 500ml.` trước vá thành `uống hai ly trừ năm trăm mi li lít.`, sau vá thành `uống hai ly, năm trăm mi li lít.`. Ca 17 `Từ 2–5 ly.` và biến thể `Từ 2 – 5 ly.` vốn đọc `từ hai đến năm ly.`. Giữ dấu `–` để đọc khoảng số. Cả hai fixture giữ nguyên lời gốc trong pytest.
- R3 · Chỉ truyền `--voice` thì dùng engine của cảnh đã lưu, cảnh mới vẫn mặc định VieNeu. Pytest xác nhận chọn giọng mới trên cảnh Piper giữ engine Piper.
- `HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` → **114 đạt** (3,89 giây). `git diff --check` sạch.
- VieNeu CPU với `--tts-only` sinh và kiểm đủ frame cho ca 16 (2,14 giây) và 17 (1,27 giây) trong `jobs/gd2-thu`. Bảng `jobs/gd2-thu/nghe.md` có thêm ca 13–17. Người nghe kiểm ca 13 có lặp/thêm tiếng, ca 14 chỉ đọc “Đi thôi” một lần và ca 15 dừng sau “Đúng”. ASR lượt 3 chờ Claude chạy trên M1 có Metal.

```bash
HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m tools.gd2_asr --asr-only
```

Bỏ `--asr-only` khi cần sinh WAV còn thiếu hoặc cũ trước khi đo. Kết quả ghi ở `jobs/gd2-thu/asr.md`.

### Lượt 4 · Claude kiểm lại + nghiệm thu · 2026-12-08

- SHA và diff đã xem · `ab04a06..681668e` (`tools/gd2_asr.py`, `pipeline/tts.py`, `pipeline/validity.py`, 3 file test, fixture).
- Pytest · `PYTHONDONTWRITEBYTECODE=1 …/.venv/bin/python -m pytest -q -p no:cacheprovider` → **114 đạt** (3,01 giây). `git diff --check` sạch.
- ASR có Metal · `HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 …/.venv/bin/python -m tools.gd2_asr --asr-only` (25 giây) → **Việt/Anh 146/150 (97,3%)**. Ca 14 (4 token nghe, thừa 2) và ca 15 (3, thừa 2) có cảnh báo. Ca 16 nghe `Uống hai ly, năm trăm mi lít.`, không còn "trừ" (thiếu "li" là whisper). Ca 17 `Từ hai đến năm ly.` 5/5.
- Vấn đề còn lại ngoài phạm vi sửa GĐ2: VieNeu đọc lặp câu rất ngắn (ca 14 WAV 1,52 s, ca 15 1,37 s). Ghi vào "Vấn đề đã biết" của PROGRESS. Kịch bản thật hiếm có cảnh một câu 1–2 từ; nếu có, báo cáo ASR giờ đã cảnh báo.
- Đã xoá symlink `models` tạm trong worktree.

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |
| R1 | NÊN SỬA | `jobs/gd2-thu/do_asr.py`, `align_segments` metrics. Ca 14 `Đi thôi.`: WAV 1,52 s, whisper nghe `Đi thôi, đi thôi.`. Ca 15 `Đúng.`: WAV 1,37 s, nghe `Đúng. Đúng ha.`. Báo cáo ghi 2/2 và 1/1 vì chỉ đếm token tham chiếu khớp, không phạt token thừa (đúng điều hồ sơ 02 R4 cảnh báo). VieNeu có thể đọc lặp câu rất ngắn | ĐÓNG | **ĐÃ SỬA**. Script trong repo, pytest tính token thừa và báo lại dữ liệu lượt 2: ca 14 và 15 đều thừa 2 token. Bảng nghe có ca 13–15. Claude lượt 4: đo lại có cảnh báo ca 14, 15. |
| R2 | NÊN SỬA | `tts._patch_vieneu`. `"Uống" 2 ly — 500ml.` → VieNeu trước G2P: `uống hai ly trừ năm trăm mi li lít.` Gạch dài `—` bị đọc là "trừ". Kịch bản ChatGPT (luồng GĐ1) hay dùng `—`. Gạch ngắn `–` đứng tách đã ổn (`ngủ, rồi dậy`) | ĐÓNG | **ĐÃ SỬA**. Ca 16 bỏ được “trừ” trong normalizer thật, ca 17 vẫn đọc “đến”. Fixture và pytest giữ nguyên lời gốc, WAV hai ca đã có. Claude lượt 4: ASR ca 16 không còn "trừ". |
| R3 | GÓP Ý | `validity.scene_config`. Chỉ truyền `--voice` không có `--tts-engine` thì engine bị ép `vieneu`, kể cả khi cảnh đã lưu piper. `--voice vi_VN-vais1000-medium` sẽ gửi tên giọng Piper cho VieNeu | ĐÓNG | **ĐÃ SỬA**. Pytest xác nhận chỉ đổi giọng trên cảnh Piper thì cảnh giữ engine Piper. Claude lượt 4: đọc diff + pytest đạt. |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |

- Kết luận · **ĐẠT phần máy kiểm** tại `681668e`: NT-1–NT-4 đạt, R1–R2 (NÊN SỬA) và R3 (GÓP Ý) đã đóng. GĐ2 đóng hẳn khi người dùng nghe xong NT-5.
- Quyết định merge/push của người dùng · chờ.
