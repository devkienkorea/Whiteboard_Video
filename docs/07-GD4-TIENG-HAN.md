# 07 · GĐ4: lời thoại Việt + Anh + Hàn

## 0. Trạng thái

- Nhánh / worktree · `codex/gd4-tieng-han` · `/Users/hbm/Claude/Projects/whiteboard-video-gd4` (Claude tạo từ `main`).
- Bước / lượt / người giữ lượt · Lượt 4 Claude kiểm lại + nghiệm thu: **ĐẠT** (NT-1–NT-6), R1–R5 đóng. Người dùng nghe chọn `split` (tach-omni) và chấp nhận chỗ nối VieNeu + đoạn Hàn OmniVoice.
- SHA code đã review · `7c02f648b15e8f7a72e5d86f8f648afd0c724c1c` (Codex lượt 1).
- SHA code đã kiểm · `54f38cd0a30eef2db793c19cff1b9679f142f79b` (Codex lượt 3).
- SHA gốc · `0a505ff9199962b3d896e852e8c02a12fbea847d` (merge GĐ3 trên `main`).
- SHA brief · `4cc61d11b1c75709fa553878f1552f98d6a03a7f`. SHA bàn giao ghi trong khối bàn giao của Codex.
- Việc tiếp theo · Người dùng quyết định merge/push. Muốn đọc tiếng Hàn chuẩn hơn thì cần mẫu giọng Hàn `assets/voices/han.wav` kèm `han.txt`.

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

- Mốc 1 · `tts.reading_segments` giữ nguyên lời gốc và tách theo Hangul trong từng câu. Số và chữ Latin đứng ở đoạn Việt/Anh, kể cả khi dính Hangul. `OMNIVOICE_MIXED_MODE` chọn `split` (mặc định tạm), `vi` hoặc `auto` cho cảnh OmniVoice. Hai chế độ nguyên câu gửi nguyên câu trộn để giữ Hangul. `OMNIVOICE_KO_VOICE` chỉ định mẫu cho cảnh engine khác, hoặc dùng WAV clone của cảnh nếu có. Kiểm trước bước nặng và báo theo cảnh.
- `make_video.py`, `scene.py`, `tts.py` gom mọi cảnh cần OmniVoice vào một lần gọi worker, truyền language trên từng yêu cầu. Ghép mono ở rate của cảnh, đọc rate từ WAV, ghi khoảng mẫu sau trim và lặng vào dấu đầu ra. `validity.py` nhận diện cấu hình và nội dung mẫu thực dùng.
- `align.py` giữ đường GĐ2 cho cảnh Việt/Anh. Cảnh tách đoạn chỉ đưa phần Việt/Anh vào Whisper. Phần Hàn chia đều theo thời lượng thật. Với nguyên câu trộn, bỏ token Hàn khỏi gợi ý Whisper và chia khoảng giữa hai mốc Việt lân cận hoặc biên câu. Các mốc Hàn có `uoc_luong`. Khi một từ gốc dính hai hệ chữ, gộp mốc các phần lại để giữ token cho cue và phụ đề.
- Mốc 2 · `subtitles.py` dùng cùng cách đo/vẽ cho cụm ký tự Hangul bằng Apple SD Gothic Neo và chữ còn lại bằng font hiện tại. `render.py` dùng chung cho on-screen. Dấu cảnh có thông tin font cho chữ Hàn. AAC cảnh cố định mono 48 kHz để cắt thẳng giữa các engine, tăng phiên bản dấu render để cảnh cũ được mã hóa lại. `script_llm.py` nhận lời, cue và chữ on-screen có Hangul. UI chuyển lựa chọn engine và giọng vào tiền kiểm khi nhập.
- `tools/gd4_doi_chung.py` và fixture trong `tests/fixtures` phục vụ đo M1. Dùng mẫu GĐ3 cho mọi đoạn OmniVoice. Phạm vi giữ theo hồ sơ 02.

| Mã | Cách kiểm | Điều kiện đạt |
| --- | --- | --- |
| NT-1 | Pytest tách đoạn, nhập và tiền kiểm | Giữ lời gốc, chọn đúng engine/language, lỗi theo cảnh khi thiếu môi trường hoặc mẫu |
| NT-2 | Worker giả, WAV khác rate và dấu | Một worker cho cả job, mono đúng rate và khoảng mẫu qua trim/lặng, đổi chế độ chỉ làm lệch dấu liên quan |
| NT-3 | Pytest align và cue | Hàn tách đoạn chia đều, nguyên câu có nội suy, token gốc và cue dùng được |
| NT-4 | Pytest font và video M1 | Đo/vẽ chữ trộn, khung hình hiện đúng glyph và vừa lề, thử scene đổi engine và cắt thẳng |
| NT-5 | Nghe bốn phương án trên ít nhất ba câu M1 | Kiểm đủ tiếng Hàn, âm sắc/âm lượng/nhịp ở điểm nối và người dùng chọn |
| NT-6 | ASR M1 bộ GĐ2 cho VieNeu và OmniVoice | Mỗi engine đạt ≥90% Việt/Anh, ghi số token và kết quả từng câu |

## 3. Duyệt plan

Người dùng giao làm luôn (mục 1). Claude review plan cùng code.

## 4. Các lượt

### Lượt 1 · Codex · 2026-12-08

- Đã triển khai cả hai mốc. Đọc bản cài OmniVoice 0.2.1 (`OmniVoice.generate`, `_resolve_language`, `lang_map.py`): `ko` hợp lệ, `None` bỏ điều kiện ngôn ngữ. Worker hiện có chuyển tham số sinh của từng đoạn thẳng vào `generate`.
- Ghép giữ rate cảnh Việt nếu dùng engine Việt, còn cảnh chỉ OmniVoice dùng rate worker. Khoảng mẫu tính sau trim, có lặng đầu và nghỉ giữa đoạn. Đổi hệ chữ trong một câu nghỉ tối đa 60 ms. Cắt thẳng dùng AAC mono 48 kHz cho mọi cảnh.
- `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` → **140 đạt, 0 bỏ qua**. `git diff --check` sạch. Font `/System/Library/Fonts/AppleSDGothicNeo.ttc` có trên máy. Smoke test FFmpeg dùng WAV giả mono 24/48 kHz, karaoke chữ trộn và libx264: hai clip cùng AAC 48 kHz mono, nhánh `concat(..., transition=None)` trả `copy` và giải mã toàn bộ đầu ra thành công.
- NT-1 đến NT-3 tự kiểm không model. NT-4 đã kiểm font bằng pytest và ghép clip giả. NT-4 video thật, NT-5, NT-6 chờ M1. Mẫu `ref.wav` và `ref.txt` ở đường dẫn yêu cầu hiện đều vắng. Claude cần khôi phục đúng cặp mẫu GĐ3 tại đó trước khi đo, hoặc xin người dùng cặp mẫu thay nếu không tìm lại được. Không có câu hỏi đổi phạm vi.
- Chờ Claude đồng bộ tiến độ. Trạng thái GĐ4 vẫn đang làm đến khi hoàn thành đo, nghe và review.

### Lệnh Claude chạy trên M1

Chạy từ worktree GĐ4. Hai lệnh `test` xác nhận mẫu và transcript trước khi đo. Giữ hằng số `tts.OMNIVOICE_MIXED_MODE = "split"` khi dựng fixture. Cảnh dùng engine khác OmniVoice ưu tiên `OMNIVOICE_KO_VOICE`, rồi mẫu clone của cảnh, rồi `assets/voices/han.wav` kèm `assets/voices/han.txt`. Với H4, bỏ `--tai-hien-h4` nếu đã có WAV tái hiện trực tiếp từ GĐ cũ.

```bash
cd /Users/hbm/Claude/Projects/whiteboard-video-gd4
GD4_PY=/Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python
GD4_REF=/Users/hbm/Claude/Projects/whiteboard-video/jobs/gd3-thu/ref.wav
test -s "$GD4_REF" && test -s "${GD4_REF%.wav}.txt"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
export OMNIVOICE_KO_VOICE="$GD4_REF"
"$GD4_PY" -m pytest -q -p no:cacheprovider
git diff --check
"$GD4_PY" -m tools.gd4_doi_chung --voice "$GD4_REF" --tai-hien-h4
"$GD4_PY" -m tools.gd2_asr --tts-engine vieneu
"$GD4_PY" -m tools.gd2_asr --tts-engine omnivoice --voice "$GD4_REF"
"$GD4_PY" make_video.py --script tests/fixtures/gd4-tieng-han.json --job jobs/gd4-video --seeds 1 --tts-engine vieneu
```

Xuất khung khi từ Hàn đang hiện, rồi đổi riêng cảnh 2 sang OmniVoice. Kiểm khung chữ ở đầu cảnh và karaoke, mốc cue trong log, cùng dấu hai cảnh còn lại. Lệnh đổi engine dùng `python -c` để tiến trình con `spawn` không phải nạp lại script từ stdin. Lưu video chuyển cảnh trước khi thử nhánh cắt thẳng.

```bash
"$GD4_PY" - <<'PYTHON'
import json
import subprocess
from pathlib import Path

job = Path("jobs/gd4-video")
for scene in sorted(job.glob("scene_*")):
    words = json.loads((scene / "words.json").read_text())["words"]
    word = next(w for w in words if w.get("uoc_luong"))
    t = (word["start"] + word["end"]) / 2
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t),
                    "-i", str(scene / "scene.mp4"), "-frames:v", "1", str(scene / "khung-han.png")], check=True)
PYTHON
"$GD4_PY" -c '
import os
from pathlib import Path

import make_video as mv
from pipeline import validity

job = Path("jobs/gd4-video")
other = [job / f"scene_{i:02}" / "build.json" for i in (1, 3)]
stamps = [path.read_bytes() for path in other]
mv.build_scenes(job, [1], voice=os.environ["OMNIVOICE_KO_VOICE"], tts_engine="omnivoice")
assert all(path.read_bytes() == stamp for path, stamp in zip(other, stamps))
assert validity.read_json(job / "scene_02/scene.json")["tts"]["engine"] == "omnivoice"
mv.finish(job)
(job / "final.mp4").replace(job / "final-slideleft.mp4")
validity.TRANSITION = None
mv.finish(job)
timings = validity.read_json(job / "timings.json")
assert timings["final"]["backend"] == "copy"
'
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels -show_entries format=duration jobs/gd4-video/final.mp4
ffmpeg -v error -i jobs/gd4-video/final.mp4 -f null -
```

Bằng chứng cần ghi: `jobs/gd4-doi-chung/nghe.md`, hai báo cáo `jobs/gd2-thu/asr.md` và `jobs/gd3-thu/asr.md`, các `khung-han.png`, `timings.json`, hai video và kết luận NT-#. Ghi người dùng chọn phương án nào sau khi nghe. Nếu lựa chọn làm đổi phạm vi, ghi `CẦN USER` theo mục 1.

### Lượt 2 · Claude review + đo M1 · 2026-12-08

- So `0a505ff..7c02f64`. Cặp mẫu tạm GĐ3 nằm ở worktree GĐ3, brief ghi nhầm đường dẫn. Claude đã chép `ref.wav` và `ref.txt` sang `/Users/hbm/Claude/Projects/whiteboard-video/jobs/gd3-thu/`.
- Pytest trên M1: 140 đạt.
- **H4 tái hiện.**
  - Chuẩn hoá VieNeu: `vieneu_transcript("Xin chào, 안녕하세요 các bạn.")` trả `'xin chào, các bạn.'`.
  - Audio: Whisper tự nhận ngôn ngữ trên `ca-0N-h4.wav` nghe "hãy nói, đó là lời chào…". Chữ Hàn mất ở cả 3 ca.
- **Đối chứng** (`tools/gd4_doi_chung.py`): 2 phút 49 giây cho 12 WAV, ở `jobs/gd4-doi-chung/` của worktree này. Whisper tự nhận ngôn ngữ nghe được âm Hàn ở cả 4 cách. Ví dụ ca 3:
  - `nguyen-vi`: "Gamsa Midah"
  - `tach-omni`: "cảm xa Mida"
  - `tach-vieneu`: "Kamsa Midah"

  VieNeu ở `tach-vieneu` ca 1 đọc "Seoul" thành "Sôn". Chọn cách đọc chờ người dùng nghe (NT-5).
- **ASR không hồi quy (NT-6):**
  - VieNeu 146/150 (97,3%), bằng GĐ2.
  - OmniVoice 141/150 (94,0%). GĐ3 step 16 đạt 94,7%; chênh lệch nằm trong mức dao động lấy mẫu.
- **Video fixture (NT-4)** dừng ở bước ③ với `NameError: name 'render' is not defined` (`pipeline/validity.py:128`), sau khi đã sinh xong 3 ảnh trong `jobs/gd4-video`. Đó là R1.

### Lượt 3 · Codex sửa lỗi review · 2026-12-08

- Bắt đầu từ SHA review `cafc14aaad79eb954fe6b1fd97beb7715e81b29c`. SHA chốt lượt nằm trong khối bàn giao.
- R1 bỏ khối ghi font trùng trong `scene_config`. `scene_inputs` tiếp tục ghi font Hàn vào dấu dựng. Test cảnh Hangul tái hiện `NameError` trước khi sửa và kiểm cả `scene_mark` lẫn `ui.status` sau khi sửa.
- R2 chuyển chế độ đọc thành hằng số mặc định `split`. Script đối chứng đặt cùng chế độ trong tiến trình cha và con để bước kiểm dấu WAV khớp. Mẫu đọc Hangul bổ sung ưu tiên biến môi trường, mẫu clone của cảnh, rồi cặp `assets/voices/han.wav` và `assets/voices/han.txt`.
- R3 ghi giới hạn đọc số dính Hangul vào `PROGRESS.md`. R4 chờ lựa chọn đọc nguyên câu. R5 chấp nhận dựng lại một lần cho cảnh OmniVoice cũ vì dấu WAV đổi khi chuyển cấu hình ngôn ngữ xuống từng đoạn.
- `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` đạt 142 ca. `git diff --check` sạch. NT-4 và NT-5 chờ lượt Claude trên M1 và lựa chọn của người dùng.

### Lượt 4 · Claude kiểm lại + nghiệm thu · 2026-12-08

- So `cafc14a..54f38cd`. Pytest trên M1: 142 đạt.
- **Người dùng nghe đối chứng** (`jobs/gd4-doi-chung/`, 3 câu × 4 cách) và chọn **tach-omni**, tức `tts.OMNIVOICE_MIXED_MODE = "split"`. Giá trị này đã là mặc định nên không cần đổi code. Người dùng chấp nhận chỗ nối khi cảnh VieNeu có đoạn Hàn do OmniVoice đọc (tach-vieneu).
- **Video fixture** `jobs/gd4-video` (3 cảnh, `--tts-engine vieneu`, `OMNIVOICE_KO_VOICE` là mẫu tạm GĐ3):
  - Dựng lần đầu (ảnh đã có): 111 giây. Chạy lại không đổi: 0,59 giây.
  - Whisper khớp 100% ở cả 3 cảnh. Token Hàn trong `words.json` có `uoc_luong: true`, ví dụ `안녕하세요!` 2,537–3,281 giây.
  - Cue Hàn tìm được: `감사합니다` → 2,23 giây; `서울역 어디예요` → 5,19 giây (sau khi đổi sang OmniVoice).
- **Đổi engine giữa các cảnh:**
  - Chỉ dựng lại cảnh 2 sang OmniVoice mất 37,7 giây.
  - `build.json` của cảnh 1 và 3 giữ nguyên từng byte.
  - Whisper khớp cảnh 2 đạt 85%.
- **Hai kiểu ghép:**
  - Ghép `slideleft`: `final-slideleft.mp4`.
  - Ghép cắt thẳng: backend `copy`, `final.mp4` dài 18,97 giây, AAC 48 kHz mono, giải mã toàn bộ không lỗi.
- **Khung hình:**
  - `scene_02/khung-han.png`: chữ on-screen "Ga Seoul 서울역" và karaoke "biển ghi 2026서울." hiện đủ glyph, không ô vuông, trong lề.
  - `scene_02/khung-omni.png`: karaoke "hãy hỏi 서울역 어디예요?" tô vàng đúng từ đang đọc.

| Mã | Kết quả |
| --- | --- |
| NT-1 | ĐẠT. Pytest tách đoạn và tiền kiểm. Fixture giữ lời gốc. |
| NT-2 | ĐẠT. Pytest dấu và khoảng mẫu. Trên M1, đổi engine cảnh 2 không làm lệch dấu cảnh 1 và 3. |
| NT-3 | ĐẠT. Mốc Hàn ước lượng, cue Hàn tìm được trên token gốc. |
| NT-4 | ĐẠT. Khung hình đúng glyph, ghép `slideleft` và cắt thẳng đều chạy. |
| NT-5 | ĐẠT. Whisper (tự nhận ngôn ngữ) nghe được âm Hàn ở cả 4 cách. Người dùng nghe và chọn `split`. Riêng H4 (VieNeu đọc lời gốc) mất toàn bộ chữ Hàn. |
| NT-6 | ĐẠT. VieNeu 146/150 (97,3%), OmniVoice 141/150 (94,0%). |

Kết luận: **ĐẠT**. Còn mở, không chặn:
- Chưa có mẫu giọng Hàn thật; mẫu clone Việt đọc tiếng Hàn còn lơ lớ.
- Chữ số dính Hangul đọc theo tiếng Việt (R3, đã ghi vào vấn đề đã biết).

## 5. Lỗi review

| Mã | Mức | Vị trí | Mô tả và bằng chứng | Trạng thái |
| --- | --- | --- | --- | --- |
| R1 | CHẶN | `pipeline/validity.py:123-128` | `scene_config` gán `render["hangul_font"]` nhưng hàm không có biến `render`. Mọi cảnh có Hangul trong lời hoặc chữ đều lỗi `NameError` khi dựng (đã tái hiện trên M1, xem lượt 2). `scene_inputs` đã ghi font Hàn, nên chỉ cần bỏ khối này hoặc ghi vào `config`. Thêm pytest gọi `scene_config` và `scene_inputs` với cảnh có Hangul để không lọt lần nữa. | ĐÓNG. Claude kiểm lại: fixture có Hangul dựng trọn trên M1, pytest mới gọi `scene_config`/`scene_inputs`/`scene_mark`/`ui.status`. |
| R2 | NÊN SỬA | `pipeline/tts.py:283,297` | Cách đọc và mẫu giọng Hàn chỉ đặt được qua biến môi trường. (a) `reading_segments` đọc `OMNIVOICE_MIXED_MODE` từ môi trường, nên dấu WAV phụ thuộc môi trường của tiến trình: UI và CLI chạy khác môi trường sẽ thay nhau đánh dấu cảnh là cũ. Đổi thành hằng số module `tts.OMNIVOICE_MIXED_MODE` (tạm để `"split"`; Claude đặt giá trị theo lựa chọn của người dùng). `tools/gd4_doi_chung.py` và test đổi hằng số này thay cho biến môi trường. (b) Cảnh VieNeu có Hangul với giọng mặc định chỉ chạy được khi đặt `OMNIVOICE_KO_VOICE`. Thêm đường dẫn mặc định `assets/voices/han.wav` (cần kèm `.txt`), biến môi trường vẫn được ưu tiên. Lỗi tiếng Việt ghi rõ đặt file ở đâu. | ĐÓNG. Cách đọc là hằng số module, mẫu Hàn ưu tiên biến môi trường → mẫu clone của cảnh → `assets/voices/han.wav`; có test. |
| R3 | GÓP Ý | `pipeline/tts.py` `reading_segments` | Chữ số dính Hangul (`2026서울`) thuộc đoạn Việt nên đọc theo tiếng Việt. Kiểu đếm `3개` cũng sẽ đọc số bằng tiếng Việt. Chấp nhận được ở GĐ4; ghi vào mục vấn đề đã biết. | ĐÓNG. Ghi ở vấn đề đã biết trong `PROGRESS.md`. |
| R4 | GÓP Ý | `pipeline/align.py` `_align_mixed` | Cách đọc nguyên câu gợi ý Whisper bằng token gốc, chưa chuẩn hoá như `text_doc`, nên số và ngày trong câu trộn sẽ khớp kém. Chỉ cần sửa nếu người dùng chọn đọc nguyên câu. | ĐÓNG. Người dùng chọn `split`, nhánh đọc nguyên câu không dùng mặc định. |
| R5 | GÓP Ý | `tts.OMNIVOICE_GENERATION` | Bỏ `language` khỏi cấu hình sinh và chuyển sang từng đoạn, nên dấu của mọi cảnh OmniVoice cũ đổi và các cảnh này dựng lại một lần. Chấp nhận được; ghi vào lượt. | ĐÓNG. Chấp nhận dựng lại một lần. |
