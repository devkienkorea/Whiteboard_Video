# 02 · Kế hoạch: chạy mượt và ra video dùng được

## 0. Trạng thái

- Bước hiện tại · Codex đã đóng R1–R8 (mục 8). 2026-12-08 người dùng giao tiếp: "Hãy giao việc GĐ0 đó cho Codex làm và theo dõi trạng thái sau khi xong rồi review xong rồi báo cáo lại cho tôi biết". Claude coi đây là duyệt kế hoạch tổng cho GĐ0; GĐ0 đổi vai: **Codex lập plan + triển khai, Claude review**, hồ sơ `docs/03-GD0-CHAY-LAI.md`.
- Mỗi giai đoạn bên dưới sẽ thành một hồ sơ `docs/NN-*.md` riêng theo skill `plan-implement-review` (Codex lập plan chi tiết → Claude làm → Codex nghiệm thu). File này chỉ chốt phạm vi, thứ tự, hợp đồng dữ liệu và tiêu chí đạt.

## 1. Yêu cầu (người dùng chốt 2026-12-08)

- Mục đích: đăng TikTok + Facebook, **không thương mại hoá**. Vì vậy trọng số OmniVoice (CC-BY-NC) dùng được.
- Nguồn kịch bản chính: **người dùng tự dán kịch bản đã duyệt** (viết bằng ChatGPT/tay). Pipeline giữ nguyên lời và thứ tự cảnh, không cho Qwen viết lại.
- Ngôn ngữ lời thoại: **Việt + Anh + Hàn** trong cùng video, có thể trong cùng đoạn.
- OmniVoice: **chạy local trước**, Colab chỉ là dự phòng khi đo thấy local không đạt.
- Cả 4 nhóm lỗi đều cần sửa: giọng đọc, nội dung lệch ý, chậm/hay lỗi, hình/vẽ.

## 2. Hiện trạng

Cột "Nguồn" tách điều đọc được từ code ở HEAD `f78c9ad` với điều chỉ là quan sát phiên trước (chưa tái hiện; hồ sơ giai đoạn phải tái hiện lại trước khi sửa).

| # | Vấn đề | Chỗ trong code | Nguồn |
|---|---|---|---|
| H1 | CLI dựng lại **mọi** cảnh mỗi lần chạy; `scene.run` luôn gọi TTS. Batch bỏ qua chủ đề chỉ vì có `final.mp4`, không xét final còn hợp lệ | `make()` → `build_scenes(job, range(n))`; `batch.run` dòng 32 | code |
| H1b | `build_scenes` ghi `scene.json` **trước** render; `render` bỏ qua mã thoát encoder (`writer.wait()` không kiểm) → dựng hỏng vẫn có thể trông như xong | `make_video.build_scenes`, `render.py:361` | code |
| H2 | Engine TTS ghi cứng `"vieneu"` | `build_scenes` | code |
| H3 | `tts.normalize` chạy trên từng câu trước VieNeu; align chuẩn hoá cả cảnh; cue và phụ đề dùng token đã chuẩn hoá | `tts.synthesize`, `scene.py` | code. Danh sách ca đọc sai (`8/12/2026`, `14:30`, `10.000đ`…) là chuỗi sea_g2p in ra ở phiên trước, chưa có audio |
| H4 | VieNeu bỏ mất chữ Hàn, không báo lỗi; HEAD không kiểm Hangul | `vieneu`/`sea_g2p` | phiên trước, chưa tái hiện |
| H5 | `ScriptWriter.write` đặt 5–8 cảnh; `validate` áp 8–45 từ/cảnh, tổng từ theo thời lượng, và `strip` lời tại chỗ | `script_llm.py` | code. 7 cảnh/132 từ/47 giây/sai won là job trước |
| H6 | `concat` ép `h264_videotoolbox` ở nhánh có chuyển cảnh | `concat()` | code. Lỗi `-12908` là phiên trước |
| H7 | Whisper ép `language="vi"`; phụ đề Arial Bold, chữ on-screen Chalkboard SE | `align.transcribe`, `subtitles.FONT`, `render.TEXT_FONT` | code. Thiếu glyph Hangul phải kiểm bằng khung xuất |
| H8 | Tay bay vào từ ngoài khung; chia nét theo vùng | `render.py`, `strokes.py` | code. Mức trễ 0,4–0,7 giây là quan sát video cũ |
| H9 | Chỉ có đồng hồ tổng CLI và log từng bước cảnh; không có báo cáo có cấu trúc | — | code |
| H10 | VieNeu trả 48 kHz, Piper/say 22,05 kHz, OmniVoice 24 kHz (upstream) | `tts.SAMPLE_RATE` + comment | code + upstream |

## 3. Hợp đồng dữ liệu chung (R2, R6) — mọi giai đoạn tuân theo

### 3.1 Ba lớp lời thoại
1. **Lời gốc** (`narration` trong `script.json`): bất biến, đúng từng ký tự bản người dùng dán. Không `strip`/chuẩn hoá tại chỗ; `validate` chỉ đọc. Phụ đề và chữ hiển thị lấy từ lớp này.
2. **Chuỗi đọc** theo engine: đoạn (segment) `[{lang, engine, text_goc, text_doc}]`. `text_doc` là chuỗi thực gửi TTS (VieNeu: lời gốc + vá nhỏ, để VieNeu tự chuẩn hoá; engine khác: `tts.normalize`).
3. **Ánh xạ thời gian**: whisper chạy trên audio, khớp với token của chuỗi đọc, rồi **ánh xạ ngược về token lời gốc** (một token gốc như `10.000đ` có thể ứng nhiều token đọc). `words.json` lưu theo token gốc; `find_cue` tìm cue trên token gốc. Đoạn Hàn không qua whisper: chia đều thời lượng đoạn theo token gốc, đánh dấu `uoc_luong: true`.

Ca thử bắt buộc cho hợp đồng này: số/ngày/tiền (`10.000đ`, `8/12/2026`), cue chứa số (`"8 tiếng"`), câu trộn Hangul sát dấu câu.

### 3.2 Dấu hợp lệ (fingerprint) theo lớp
Một module ở lớp pipeline (không phụ thuộc Gradio) tính và kiểm dấu; `ui.scene_state` thành wrapper gọi module này.

| Sản phẩm | Dấu gồm | Ghi khi |
|---|---|---|
| `voice.wav` (+ `voice.json`) | engine, model/phiên bản, **hash nội dung** file giọng mẫu (không chỉ đường dẫn), `text_doc` từng đoạn, speed và tham số sinh có hiệu lực | sau khi ghi WAV thành công |
| `scene.mp4` (+ `build.json`) | dấu WAV, hash `image.png`, lời gốc, cues, `regions`, chữ on-screen, style render | **sau** khi encoder thoát mã 0 và file đọc được bằng ffprobe |
| `final.mp4` (+ `final.json`) | danh sách dấu cảnh theo thứ tự, file nhạc + âm lượng, transition | sau khi ghép + chuẩn âm lượng thành công |

- `scene.json` vẫn là đầu vào dựng; trạng thái "đã dựng" chỉ dựa vào `build.json`. Ghi file đích qua tên tạm rồi `rename`, để gián đoạn không để lại file nửa vời mang tên thật.
- Job cũ (trước nâng cấp) không có dấu: lần chạy đầu coi như **cũ**, dựng lại một lần rồi có dấu. Không đoán dấu từ mtime.
- Đổi nhạc → chỉ xuất lại final. Đổi một cảnh → dựng cảnh đó + xuất lại final. `batch.run` dùng cùng kiểm tra final hợp lệ thay cho "có `final.mp4`".

### 3.3 Vòng đời TTS ở mức job
`build_scenes` tách 2 pha: **(a)** gom mọi cảnh thiếu/cũ WAV → một tiến trình con mỗi engine cho cả job (nạp model 1 lần), trả lỗi theo cảnh, thoát hẳn trước bước nặng tiếp theo; **(b)** align + render các cảnh cần dựng. `scene.run` nhận WAV có sẵn, không tự gọi TTS khi dấu WAV khớp.

## 4. Các giai đoạn

Thứ tự: GĐ0 → GĐ1 → GĐ2 → GĐ3 → GĐ4 → GĐ6. GĐ2 chuẩn bị bộ câu thử sớm được. GĐ5 thu mẫu lỗi sớm, nhưng tích hợp với GĐ4 ở chỗ chung (cue/render) trước GĐ6.

### GĐ0 · Chạy lại nhanh và không vỡ (H1, H1b, H6, H9) — 1 hồ sơ, 2 nhóm nghiệm thu
**Nhóm A · chạy lại / dấu / timings**
- Module dấu hợp lệ + ghi file nguyên tử theo mục 3.2; vòng đời TTS mức job theo mục 3.3 (lúc này mới có VieNeu).
- `render` kiểm mã thoát encoder; lỗi → raise, không ghi `build.json`.
- `jobs/<slug>/timings.json`: giây từng bước, từng cảnh, backend ghép, và cảnh nào dựng/bỏ qua vì sao.
- **Đạt khi (đo trên M1, cùng tham số, từ lúc gọi CLI tới khi thoát):**
  - Job 60–90 giây, ≥ 10 cảnh đã có final hợp lệ, chạy lại → ≤ 60 giây; log/timings xác nhận **không** gọi TTS, render, ghép.
  - Ghi riêng số đo của: lần đầu với job cũ thiếu dấu; sửa đúng một cảnh (chỉ cảnh đó + final); chỉ đổi nhạc (chỉ final).
  - Pytest với job giả: dấu thiếu/khớp/lệch cho WAV, cảnh, final; đổi hash giọng mẫu giữ nguyên đường dẫn → WAV cũ; encoder giả thoát mã ≠ 0 → không có `build.json`; batch bỏ qua chỉ khi final hợp lệ.

**Nhóm B · fallback ghép**
- Tái hiện `-12908` trước. Chỉ fallback `libx264` khi lỗi đến từ encoder VideoToolbox (nhận theo stderr/mã), không nuốt lỗi filter hay input.
- **Đạt khi:** ép lỗi encoder (vd. tên encoder sai qua biến cấu hình trong test) → thử lại `libx264` và ghi backend vào timings; lỗi filter giả → vẫn báo lỗi; xuất thật 10+ cảnh có chuyển cảnh: thời lượng = tổng − (n−1)×0,4 giây ± 0,05, lệch tiếng-hình ≤ 40 ms.

### GĐ1 · Nhập kịch bản đã duyệt (H5) — 1 hồ sơ
- Định dạng nhập (chờ người dùng chọn, mục 5): `narration` bắt buộc; `on_screen_text`, `image_subject`, `elements [{cue, object}]` tuỳ chọn.
- `make_video.py --script <file>` và ô dán trong UI. Lời gốc theo mục 3.1.
- Qwen chỉ điền trường thiếu; sau đó so lời gốc trước/sau từng ký tự, khác → lỗi.
- Bỏ giới hạn 8 cảnh / 45 từ cho kịch bản nhập; chỉ cảnh báo cảnh quá dài.
- Nhập lại vào job có sẵn: cảnh khớp theo chỉ số; lời/cue cảnh nào đổi thì dấu cảnh đó lệch (GĐ0 lo phần dựng lại); số cảnh đổi → cảnh thừa bị bỏ khỏi final, ảnh cảnh mới sinh thêm. CLI và UI cùng hành vi.
- Lời có Hangul mà chưa có engine đọc được (trước GĐ4) → lỗi theo cảnh lúc nhập, không im lặng.
- Kèm prompt mẫu cho ChatGPT viết đúng định dạng (cue cách nhau ≥ 4 từ).
- **Đạt khi:** pytest: kịch bản 12 cảnh → `script.json` 12 cảnh, lời trùng 100% bản dán (kể cả khoảng trắng đầu/cuối); nhập lại thay lời 1 cảnh → chỉ cảnh đó lệch dấu; Hangul → lỗi đúng số cảnh.

### GĐ2 · VieNeu đọc đúng chữ + chọn engine (H2, H3) — 1 hồ sơ
- Hiện thực lớp 2 và 3 của mục 3.1 cho VieNeu: không chạy `tts.normalize`; vá nhỏ những ca VieNeu đọc sai (`1.5`, `$12`, `iPhone 17`, `Q3/2026`) sau khi tái hiện. Whisper khớp với chuỗi VieNeu thực đọc (bỏ thẻ `<en>`), rồi ánh xạ về token gốc.
- `--tts-engine` cho CLI, batch, UI; engine nằm trong dấu WAV.
- Bộ câu thử cố định `tests/tts_cases.txt` (ngày, giờ, tiền, đơn vị, từ tiếng Anh, viết tắt, cue chứa số, 2–3 câu rất ngắn).
- **Đạt khi:**
  - Pytest: chuỗi đọc của bộ câu; ánh xạ thời gian về token gốc; `find_cue` tìm được cue chứa số.
  - Báo cáo ASR: mỗi câu/cảnh ghi `khớp/tổng` token; tổng tập Việt/Anh ≥ 90%. Câu rất ngắn báo riêng, không tính vào ngưỡng.
  - `match_ratio` không phạt token thừa nên **không đủ**: người dùng nghe toàn bộ ca số/ngày/tiền, ghi đúng/sai từng ca.

### GĐ3 · OmniVoice local (Colab là hồ sơ riêng nếu cần) — 1 hồ sơ
- Venv riêng `models/omnivoice` (upstream ghim `torch==2.8.0`, `.venv` là 2.14.1), như ACE-Step.
- Worker `tools/omnivoice_worker.py` theo mục 3.3: JSON vào (danh sách đoạn của cả job + giọng mẫu), nạp model 1 lần, WAV ra, lỗi theo đoạn. Lưu prompt giọng clone, khoá theo hash giọng mẫu.
- **Khảo sát trước khi chốt ngưỡng** (cảnh ~30 từ, giọng mẫu thật): đo riêng load lạnh, synth ấm cho 10 cảnh, và toàn job; ghi backend (MPS/CPU), peak RSS của worker, áp lực bộ nhớ và swap của máy (`vm_stat`/`memory_pressure`) khi chạy.
- **Ngân sách quyết định Colab** (chốt sau khi có baseline, đề xuất ban đầu): TTS toàn job 10 cảnh ≤ 5 phút và không swap đáng kể khi chạy cùng pipeline. 60 giây/cảnh và 8 GB chỉ là ngưỡng khảo sát.
- **Đạt khi:** `--tts-engine omnivoice` dựng trọn 1 video; số đo ghi vào `PROGRESS.md`; quyết định có/không mở hồ sơ Colab kèm số liệu.

### GĐ4 · Lời thoại Việt + Anh + Hàn (H4, H7, H10) — 1 hồ sơ, 2 mốc
**Mốc 1 · audio + align**
- **Đối chứng trước khi chốt cách làm:** OmniVoice đọc nguyên câu trộn Việt/Anh/Hàn so với tách đoạn (Hangul → OmniVoice, còn lại → VieNeu). Người dùng nghe; chọn cách. Nếu chọn OmniVoice đọc nguyên câu, mốc 1 rút gọn còn chọn engine theo cảnh.
- Nếu tách đoạn: đọc sample rate thực của từng đoạn, resample về một rate/kênh trước khi nối; offset timestamp tính theo **số mẫu đã ghép** (kể cả lặng chèn và phần `_trim` cắt).
- Align theo mục 3.1 (đoạn Hàn ước lượng).
- **Đạt khi:** pytest: tách đoạn (Hangul sát dấu câu, số/tên Latin cạnh Hangul); offset theo mẫu với 2 sample rate khác nhau; chia đều thời gian. Nghe: ranh giới đổi engine (âm sắc, âm lượng, nhịp) trên ≥ 3 câu trộn thật; không mất chữ Hàn.

**Mốc 2 · hiển thị**
- Font dự phòng theo ký tự có Hangul (vd. Apple SD Gothic Neo) cho phụ đề và chữ on-screen; `wrap` đo đúng độ rộng chữ trộn.
- **Đạt khi:** khung xuất có chữ Hàn hiện đúng, không ô vuông, không tràn lề; thử cả đổi engine giữa các cảnh và nhánh ghép cắt thẳng.
- Giọng Việt đọc tiếng Hàn sẽ lơ lớ; muốn chuẩn cần mẫu giọng Hàn của người đã đồng ý (mục 5). Nếu đối chứng đổi cách chọn engine hoặc cần căn Hàn chính xác hơn → tách hồ sơ.

### GĐ5 · Hình và nét vẽ (H8) — phạm vi chốt theo video mẫu
- Bước đầu: dựng 1 video thử, người dùng nêu 3–5 lỗi cụ thể (cảnh, giây, mô tả). Không sửa mò.
- Định nghĩa đo: **mốc cue** = thời điểm bắt đầu token cue đầu tiên trong `words.json`; **mốc chạm** = khung đầu tiên có nét của vật thể đó trên giấy. Áp ≤ 0,3 giây cho mọi vật thể có cue tìm thấy, trừ cảnh có cue cách nhau < `CUE_GAP` (ghi riêng).
- Ứng viên đã biết: tay bắt đầu gần nét đầu thay vì bay từ ngoài khung; vật thể ôm/chồng nhau; prompt ảnh/chọn seed.
- **Đạt khi:** mỗi lỗi người dùng nêu có ảnh trước/sau; bảng mốc cue/mốc chạm đạt định nghĩa trên.

### GĐ6 · Nghiệm thu đầu–cuối — 1 hồ sơ
- Fixture chốt: kịch bản dán thật 60–90 giây, ≥ 10 cảnh, có Việt + Anh + Hàn, số/ngày/tiền, nhạc nền. Nếu nhạc ACE-Step bị hụt ở đoạn fade + lặng cuối trên fixture này thì sửa trước khi chạy chốt.
- **Đạt khi:** CLI một lệnh không lỗi; `timings.json` đủ; chạy lại không đổi ≤ 60 giây (theo GĐ0); báo cáo ASR từng cảnh theo GĐ2; nghe kiểm số/ngày/tiền và phần Hàn; mốc cue theo GĐ5; người dùng xem trên điện thoại và đồng ý đăng được.

## 5. Còn mở (cần người dùng trả lời trước giai đoạn tương ứng)

- ~~GĐ1: chọn định dạng nhập (JSON hay khối text dễ viết tay hơn).~~ Đã chốt 2026-12-08: **JSON** (hồ sơ `docs/04-GD1-NHAP-KICH-BAN.md`).
- GĐ3: file giọng mẫu dùng để clone (5–15 giây, sạch) — hiện chưa có trong `assets/voices/`.
- GĐ4: có mẫu giọng tiếng Hàn riêng không, hay chấp nhận giọng Việt đọc tiếng Hàn.
- GĐ6: thời lượng mục tiêu mỗi video.

### Ngoài phạm vi

- Luồng dựng tin tức bằng footage/ảnh nguồn thật.
- ElevenLabs/API trả phí.
- Config YAML.

## 6. Codex review kế hoạch · 2026-12-08

Đối chiếu bản nháp với HEAD `f78c9ad`. **Chờ Claude sửa trước khi trình duyệt**, R1–R8 đều mở và giao Claude xử lý. Baseline: `.venv/bin/python -B -m pytest -q -p no:cacheprovider` → 51 đạt. Chưa chạy TTS, dựng media hay đo hiệu năng.

### (1) Hiện trạng H1–H9

| Mục | Đối chiếu HEAD |
|---|---|
| H1 | Đúng với CLI và batch khi batch gọi `make()`. Batch bỏ qua job có `final.mp4` ngay trong `batch.run`. |
| H2 | Đúng tại `make_video.build_scenes`; `pipeline.tts` đã hỗ trợ VieNeu/Piper/say. |
| H3 | Đúng thứ tự gọi. TTS chuẩn hóa từng câu sau khi tách; align chuẩn hóa cả cảnh. Nguyên nhân và kết quả đọc sai từng mẫu cần log trước/sau hoặc audio từ phiên thử; code không chứng minh các ca đó. |
| H4 | Bằng chứng từ phiên Claude trên dependency, chưa tái hiện tại lượt này. HEAD cho lời chạy qua VieNeu và thiếu kiểm tra mất Hangul. |
| H5 | `ScriptWriter.write` đặt 5–8 cảnh; `validate` áp 8–45 từ/cảnh và tổng từ theo thời lượng. 7 cảnh/132 từ, 47 giây và sai đơn vị là bằng chứng job trước. |
| H6 | `concat` ép VideoToolbox ở nhánh chuyển cảnh. Mã -12908 và lần thử 2 clip là bằng chứng phiên trước. |
| H7 | Whisper ép vi; đúng hai tên font. Thiếu glyph Hangul cần kiểm bằng font thực tế và khung xuất. |
| H8 | Có mã di chuyển tay và chia nét theo vùng. Mức trễ và chất lượng phân nét là quan sát video trước. |
| H9 | Có đồng hồ tổng trong CLI và mốc từng bước cảnh trong log; thiếu báo cáo có cấu trúc qua các bước/job và benchmark mới. |

### (2) Thứ tự và phụ thuộc

- **R1 · CHẶN · GĐ0/GĐ6.** Dùng chung kiểm tra ở lớp pipeline hoặc `make_video`, giữ `ui.scene_state` làm wrapper nếu cần cho caller hiện có. CLI không phụ thuộc Gradio. Tách tính hợp lệ của cảnh/WAV/final. `batch.run` cần cùng quyết định final còn hợp lệ trước khi bỏ qua. `finish` hiện luôn ghép và chuẩn âm lượng; đổi nhạc chỉ cần xuất lại, cảnh đổi thì xuất lại final. Dấu cảnh phải ghi sau khi dựng thành công; `build_scenes` hiện ghi `scene.json` trước render và `render` bỏ qua mã thoát của encoder. Chốt cách xử lý job cũ thiếu dấu, file lỗi, gián đoạn và một lần chạy lại sau nâng cấp.
- **R2 · CHẶN · GĐ1/GĐ2/GĐ4.** Chốt ba dữ liệu: lời gốc bất biến, chuỗi đọc theo engine và ánh xạ timestamp về lời gốc. `validate` hiện strip lời tại chỗ, còn `scene.run` dùng token đã chuẩn hóa cho cue và phụ đề. Thử ít nhất một số/ngày/tiền, cue chứa số và câu trộn Hangul. GĐ1 cần kiểm CLI/UI khi nhập lại vào job sẵn có (ảnh/cảnh theo chỉ số, script cũ được tái dùng), báo lỗi Hangul theo cảnh cho đến khi có engine phù hợp. GĐ0 → GĐ1 → GĐ2 → GĐ3 → GĐ4 hợp lý theo hợp đồng này; GĐ2 có thể chuẩn bị bộ câu sớm. GĐ5 thu mẫu sớm; tích hợp với GĐ4 tại kiểm tra cue/render chung trước GĐ6.

### (3) Tiêu chí đạt và ngưỡng

- **R3 · NÊN SỬA · GĐ0/GĐ6.** Giữ ≤60 giây như mục tiêu chạy lại job 60–90 giây/≥10 cảnh đã có final hợp lệ trên M1, cùng tham số, tính từ gọi CLI đến thoát và kiểm log không gọi TTS/render/ghép. Đo riêng lần đầu với job cũ thiếu dấu, ca sửa đúng một cảnh và ca chỉ xuất lại, ghi backend ghép. Với fallback, vừa ép lỗi encoder để kiểm retry, vừa xuất media 10+ cảnh và kiểm thời lượng/A-V, tránh coi mọi lỗi filter/input là lỗi VideoToolbox.
- **R4 · NÊN SỬA · GĐ2/GĐ4/GĐ6.** Dùng ≥90% làm chỉ báo ASR trên tập Việt/Anh cố định, công bố số token khớp/tổng và kết quả từng cảnh. Đo riêng ca rất ngắn (một token lệch có thể đánh rớt cả cụm). `match_ratio` đếm token tham chiếu khớp, có prompt và không phạt token thừa, nên bổ sung nghe kiểm toàn bộ số/ngày/tiền và phần Hàn; kiểm mốc cue trên video. GĐ5 cần định nghĩa mốc bắt đầu âm của cue, khung nét chạm giấy và cảnh nào áp ≤0,3 giây.
- **R5 · NÊN SỬA · GĐ3.** 60 giây/cảnh 30 từ và 8 GB chỉ là ngưỡng khảo sát cho tới khi có baseline. Với 10 cảnh, 60 giây/cảnh đã là 10 phút riêng TTS. Đo riêng load lạnh, synth ấm nhiều cảnh và toàn job; ghi backend, peak bộ nhớ toàn worker và áp lực bộ nhớ/swap của máy. Chốt ngân sách theo tổng thời gian và khả năng chạy ổn định trên M1 trước khi kích hoạt Colab.

### (4) Rủi ro còn thiếu

- **R6 · CHẶN · GĐ0/GĐ3/GĐ4.** Cache WAV cần nhận diện engine/model, nội dung file mẫu kể cả khi giữ nguyên đường dẫn, chuỗi thực gửi TTS và cấu hình sinh có hiệu lực. Đổi engine phải làm mới WAV, alignment và cảnh liên quan. Gọi subprocess từ mỗi `scene.run` sẽ nạp model theo cảnh nếu thiếu vòng đời worker ở mức job. Chốt gom cảnh thiếu WAV ở mức job, trả lỗi theo cảnh và thoát worker trước bước nặng tiếp theo.
- **R7 · NÊN SỬA · GĐ4/GĐ6.** VieNeu hiện giữ 48 kHz theo repo, OmniVoice trả 24 kHz theo upstream. Đọc sample rate thực, đưa về cùng rate/kênh trước nối, bù timestamp theo số mẫu đã ghép (kể cả lặng và cắt), và kiểm ranh giới giọng/âm lượng/nhịp trên câu trộn thật. Cùng mẫu clone vẫn có thể lệch âm sắc. Thử OmniVoice đọc nguyên câu trộn làm đối chứng trước khi chốt tách theo Hangul. Bộ thử gồm Hangul sát dấu câu, chữ số/tên Latin kèm Hangul, đổi engine giữa các cảnh và nhánh ghép cắt thẳng. Phụ đề cần kiểm cả wrap/font khi trộn chữ; chia đều từ Hàn chỉ cho timestamp ước lượng. [OmniVoice upstream](https://github.com/k2-fsa/OmniVoice)

### (5) Phạm vi hồ sơ

- **R8 · GÓP Ý.** GĐ0 có thể giữ một hồ sơ với hai nhóm nghiệm thu độc lập: chạy lại/cache/timings và fallback ghép. GĐ1–GĐ2 mỗi giai đoạn một hồ sơ. GĐ3 giới hạn ở local; Colab chỉ mở hồ sơ riêng khi có số đo và quyết định. GĐ4 chia mốc audio/align và hiển thị trong cùng hồ sơ, tách thêm nếu đối chứng làm đổi cách chọn engine hoặc cần phương án căn Hàn chính xác hơn. GĐ5 chốt phạm vi theo lỗi trên video mẫu. GĐ6 tập trung nghiệm thu; xử lý đoạn lặng nhạc trước khi chạy fixture chốt nếu lỗi xuất hiện trên fixture đó.

## 7. Claude xử lý review · 2026-12-08

Nhận cả 8 mục. Đã kiểm lại trên HEAD `f78c9ad` các điểm code Codex nêu: `build_scenes` ghi `scene.json` trước render; `render.py:361` gọi `writer.wait()` mà không kiểm mã thoát; `validate` `strip` lời; `batch.run` bỏ qua theo sự tồn tại của `final.mp4`; VieNeu giữ 48 kHz (`tts.SAMPLE_RATE` comment).

| R# | Quyết định | Sửa ở đâu |
|---|---|---|
| R1 · CHẶN | Nhận. Module dấu hợp lệ ở lớp pipeline, `ui.scene_state` thành wrapper; tách dấu WAV/cảnh/final; ghi dấu sau khi thành công, ghi file nguyên tử; render kiểm mã thoát; job cũ thiếu dấu dựng lại 1 lần; batch dùng kiểm final hợp lệ; đổi nhạc chỉ xuất final | Mục 3.2, GĐ0 nhóm A, H1b |
| R2 · CHẶN | Nhận. Ba lớp lời gốc / chuỗi đọc / ánh xạ thời gian về token gốc; `validate` không sửa lời; ca thử số/ngày/tiền, cue chứa số, Hangul; GĐ1 thêm nhập lại vào job có sẵn và lỗi Hangul theo cảnh | Mục 3.1, GĐ1, GĐ2 |
| R3 · NÊN SỬA | Nhận. ≤ 60 giây cho job 60–90 giây/≥ 10 cảnh trên M1, đo từ gọi CLI tới thoát, kiểm log không gọi TTS/render/ghép; đo riêng 3 ca; fallback chỉ cho lỗi encoder, có ép lỗi và kiểm thời lượng/A-V | GĐ0 nhóm A, B |
| R4 · NÊN SỬA | Nhận. Công bố khớp/tổng từng cảnh, câu rất ngắn báo riêng; nghe kiểm số/ngày/tiền và phần Hàn; định nghĩa mốc cue/mốc chạm cho GĐ5 | GĐ2, GĐ5, GĐ6 |
| R5 · NÊN SỬA | Nhận. 60 giây/8 GB chỉ là ngưỡng khảo sát; đo load lạnh / synth ấm / toàn job, peak RSS, áp lực bộ nhớ/swap; ngân sách Colab theo tổng thời gian job (đề xuất ≤ 5 phút TTS cho 10 cảnh), chốt sau baseline | GĐ3 |
| R6 · CHẶN | Nhận. Dấu WAV gồm engine/model, hash nội dung giọng mẫu, chuỗi thực gửi TTS, tham số sinh; worker TTS mức job, lỗi theo cảnh, thoát trước bước nặng sau | Mục 3.2, 3.3, GĐ3 |
| R7 · NÊN SỬA | Nhận. Đối chứng OmniVoice đọc nguyên câu trộn trước khi chốt tách đoạn; resample về một rate; offset theo số mẫu đã ghép; bộ thử Hangul sát dấu câu, Latin cạnh Hangul, đổi engine giữa cảnh, nhánh cắt thẳng; wrap/font chữ trộn | GĐ4 mốc 1, 2; H10 |
| R8 · GÓP Ý | Nhận. GĐ0 một hồ sơ 2 nhóm nghiệm thu; GĐ3 chỉ local, Colab hồ sơ riêng khi có số đo; GĐ4 hai mốc, tách thêm khi đối chứng đổi hướng; GĐ5 chốt theo video mẫu; GĐ6 sửa nhạc trước fixture nếu lỗi xuất hiện | Mục 4 |

Bảng hiện trạng (mục 2) thêm cột "Nguồn" tách bằng chứng từ code với quan sát phiên trước; H3–H8 phần chưa tái hiện phải tái hiện ở hồ sơ giai đoạn trước khi sửa.

## 8. Codex kiểm lại R1–R8 · 2026-12-08

Bản nháp trên HEAD `f78c9ad` đủ điều kiện trình người dùng duyệt. Đóng các mục ở cấp kế hoạch tổng. Kiểm lại tài liệu và các điểm liên quan ở HEAD, dùng baseline 51 pytest của lượt trước. Lượt này chưa đo TTS hoặc dựng video.

| Mục | Trạng thái | Căn cứ |
|---|---|---|
| R1 | ĐÓNG | Mục 3.2 và GĐ0 A dùng chung kiểm tra WAV/cảnh/final cho CLI/UI/batch, xử lý job cũ và đợi encoder thành công mới ghi dấu dựng. |
| R2 | ĐÓNG | Mục 3.1 và GĐ1–GĐ2 giữ lời gốc, tách chuỗi đọc, trả timestamp về token gốc và có ca nhập lại, cue số, Hangul. |
| R3 | ĐÓNG | GĐ0 A/B định nghĩa lần chạy ≤60 giây, các ca đo riêng, điều kiện retry và kiểm media 10+ cảnh. |
| R4 | ĐÓNG | GĐ2/GĐ5/GĐ6 quy định số token khớp/tổng, nghe kiểm, mốc cue/mốc chạm và phạm vi áp ngưỡng. |
| R5 | ĐÓNG | GĐ3 dùng 60 giây/8 GB để khảo sát, chốt ngân sách sau khi đo toàn job và áp lực bộ nhớ. |
| R6 | ĐÓNG | Mục 3.2–3.3 nhận diện thay đổi engine, model, nội dung giọng mẫu và đầu vào TTS; worker chạy theo job, thoát trước bước nặng tiếp theo. |
| R7 | ĐÓNG | GĐ4 có đối chứng nguyên câu, quy tắc resample/offset, kiểm giọng tại chỗ nối, font và cả nhánh ghép cắt thẳng. |
| R8 | ĐÓNG | Phạm vi từng hồ sơ rõ; Colab tách riêng nếu số đo cho thấy cần; GĐ6 dùng fixture chốt để nghiệm thu. |

Khi lập hồ sơ 03, cụ thể hóa phép thử dừng giữa lúc thay sản phẩm và cập nhật dấu. Hai lần rename riêng vẫn có thể để dấu cũ đi cùng file mới; cần thử chạy lại với cấu hình trước lần gián đoạn. Khi lập GĐ2, xác định cách lấy chuỗi sau chuẩn hóa nội bộ của VieNeu và ánh xạ về lời gốc. Hai điểm này thuộc thiết kế chi tiết.
