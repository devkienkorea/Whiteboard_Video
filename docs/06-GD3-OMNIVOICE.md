# 06 · GĐ3: OmniVoice local

## 0. Trạng thái

- Nhánh / worktree · `codex/gd3-omnivoice` · `/Users/hbm/Claude/Projects/whiteboard-video-gd3` (Claude tạo từ `main`).
- Bước / lượt / người giữ lượt · Lượt 4 Claude kiểm lại + nghiệm thu: **ĐẠT** (NT-1–NT-5), R1–R2 đóng. Người dùng chọn `num_step` 16 và duyệt merge.
- SHA gốc · `ba9e4a1435a2d8710dbb0ec61fbb0ece0ff516ec`, xác nhận bằng `git rev-parse 819f182^`. SHA đầy đủ trong brief (`ba9e4a14a0d6cb87b38fc6b70f7c4cb2d1fa27f4`) không có trong repo.
- SHA code đã review · `5cf9f638fc853004beb45c22c300f36b3b448b0e` (Codex lượt 1, bàn giao `aeb8e8c`). Claude xác nhận SHA gốc đúng là `ba9e4a1435a2…`, brief ghi nhầm.
- SHA code đã kiểm · `3e84f0cad945f5def507b3fae667484baa456b0b` (Codex lượt 3).
- Việc tiếp theo · Người dùng thu giọng mẫu thật cho `assets/voices/` (kèm `.txt`). Push do người dùng quyết định.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Giao GĐ3 cho Codex làm tiếp, theo dõi và review tới khi đạt rồi báo cáo lại cho tôi biết kết quả"

- Vai giống GĐ2: **Codex lập plan + triển khai, Claude review, đo M1 và nghiệm thu**, người dùng quyết định merge/push. Người dùng giao làm luôn, không duyệt plan riêng; Claude review plan cùng code. Plan cần đổi phạm vi so với hồ sơ 02 thì ghi `CẦN USER` ở mục 2 và dừng trước khi code phần đó.
- Phạm vi và tiêu chí lấy từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: GĐ3 ở mục 4, mục 3.2 (dấu WAV), mục 3.3 (vòng đời TTS mức job), H10 (sample rate), R5 và R6 ở mục 6–8.
- Nền đã có: GĐ0 (`pipeline/validity.py`, TTS gom theo engine ở mức job), GĐ2 (`tts.reading_segments(text, engine)`, `align.align_segments`, `--tts-engine` cho CLI/batch/UI).

### Môi trường Claude đã chuẩn bị (2026-12-08)

- Venv riêng `models/omnivoice/.venv` (Python 3.11, `torch==2.8.0`, `torchaudio==2.8.0`, `omnivoice==0.2.1` từ PyPI). Trọng số `k2-fsa/OmniVoice` đặt tại `models/omnivoice/weights`. Lượt 1 thấy hai tệp `model.safetensors` còn tải dở, xem mục 4. `models/` không commit; worktree có symlink tạm `models -> ../whiteboard-video/models`.
- Mã nguồn gói đọc được tại `models/omnivoice/.venv/lib/python3.11/site-packages/omnivoice/`. Xem API clone (`ref_audio`, `ref_text`, prompt giọng tái dùng được), sample rate ra, backend MPS.
- Sandbox Codex không có mạng và không có Metal. Codex không chạy model; pytest không nạp model. Claude chạy mọi bước nặng trên M1 và ghi số đo vào hồ sơ.
- **Chưa có giọng mẫu thật** trong `assets/voices/` (hồ sơ 02 mục 5). Để không chặn việc code và đo, Claude dùng giọng mẫu tạm do engine sẵn có đọc (10 giây, sạch) ở job thử. Kết luận cuối về chất lượng clone chờ người dùng thu giọng; số đo tốc độ/RAM dùng được vì chỉ phụ thuộc độ dài mẫu.

### Điểm phải có trong plan

1. **Worker** `tools/omnivoice_worker.py` chạy bằng `models/omnivoice/.venv/bin/python` (khác `.venv` chính): nhận JSON (danh sách đoạn của cả job + giọng mẫu + tham số sinh), nạp model 1 lần, ghi WAV từng đoạn, lỗi theo đoạn (một đoạn hỏng không làm hỏng cả job). Worker chỉ dùng thư viện của venv OmniVoice, không import `pipeline/`.
2. **Prompt giọng clone** lưu cache, khoá theo hash nội dung giọng mẫu (đổi file cùng tên vẫn làm mới). Nếu cần `ref_text`, ghi rõ lấy từ đâu (file đi kèm, hay ASR) và đưa vào dấu.
3. **Tích hợp `pipeline/tts.py`**: engine `omnivoice` đi qua đường TTS mức job hiện có (một lần gọi worker cho mọi cảnh thiếu WAV), không gọi subprocess theo từng cảnh. `reading_segments(..., "omnivoice")`: chọn `text_doc` (lời gốc hay `normalize`) theo tái hiện thực trên M1, ghi lý do. Align theo `align.align_segments` như GĐ2.
4. **Dấu WAV** (mục 3.2): engine, model/phiên bản, hash giọng mẫu, `text_doc`, tham số sinh có hiệu lực. Đổi engine hoặc giọng mẫu → dựng lại đúng các cảnh lệch dấu.
5. **Sample rate** (H10): đọc rate thực OmniVoice trả (upstream 24 kHz), không giả định.
6. **`--tts-engine omnivoice`** cho `make_video.py`, `batch.py`, UI. Thiếu venv/trọng số/giọng mẫu → báo lỗi rõ bằng tiếng Việt trước khi chạy bước nặng.
7. **Công cụ đo** cho Claude chạy trên M1: load lạnh, synth ấm 10 cảnh ~30 từ, toàn job; backend (MPS/CPU), peak RSS worker, áp lực bộ nhớ và swap (`vm_stat`/`memory_pressure`). Ghi báo cáo ra job thử.

### Tiêu chí tối thiểu (hồ sơ 02, GĐ3)

- Pytest không nạp model: hợp đồng JSON worker (giả lập worker), dấu WAV đổi khi đổi engine/giọng mẫu/tham số, lỗi theo đoạn, báo lỗi thiếu venv/giọng mẫu, `--tts-engine omnivoice` ở CLI/batch/UI.
- Trên M1 (Claude chạy): `--tts-engine omnivoice` dựng trọn 1 video; số đo ghi vào `PROGRESS.md`; quyết định có/không mở hồ sơ Colab kèm số liệu. Ngân sách đề xuất: TTS toàn job 10 cảnh ≤ 5 phút, không swap đáng kể.
- Whisper khớp ≥ 90% token trên bộ câu Việt/Anh của GĐ2 (`tools/gd2_asr.py` mở rộng cho engine omnivoice nếu cần).

Codex viết bảng NT-# đầy đủ ở mục 2, commit local trên nhánh này, ghi SHA và các lệnh Claude cần chạy trên M1 ở mục 4.

## 2. Kế hoạch

- Giữ phạm vi local theo hồ sơ 02. Dùng đường TTS mức job trong `scene.build_voices`. `pipeline/tts.py` gọi một worker qua JSON stdin, trả kết quả JSON qua file riêng và ghép đoạn theo rate từ WAV. Worker xử lý độc lập từng đoạn, dùng một model cho mọi giọng của job. Cảnh lỗi không được đóng dấu, các cảnh thành công vẫn được dựng. Final cần đủ cảnh.
- `tools/omnivoice_worker.py` dùng API 0.2.1 `create_voice_clone_prompt` và `VoiceClonePrompt.save/load`. Giọng mẫu cần file âm thanh và transcript UTF-8 cùng tên đuôi `.txt`. Cache prompt trong `jobs/.omnivoice-prompts/`, khoá theo SHA-256 âm thanh, transcript, model/phiên bản và cấu hình tiền xử lý. Dùng MPS khi có, CPU khi MPS không khả dụng hoặc khi chọn `OMNIVOICE_DEVICE=cpu`. Tokenizer trên CPU khi model chạy MPS theo upstream. Worker lấy `model.sampling_rate`.
- `pipeline/validity.py` lưu nhận diện model/phiên bản, hash mẫu, transcript, chuỗi gửi và cấu hình sinh. `make_video.py` kiểm dependency trước viết kịch bản/sinh ảnh; batch dùng cùng luồng CLI, UI thêm lựa chọn giọng mẫu. Chuỗi thử ban đầu là lời gốc, `normalize_text=False` như mặc định upstream. Claude kiểm chuỗi và WAV trên M1 trước khi chốt cách đọc. Căn và trả mốc về lời gốc qua GĐ2.
- `tools/gd3_bench.py` đo một lô 10 cảnh khoảng 30 từ; `tools/gd2_asr.py` dùng lại fixture để ghi chuỗi gửi và báo cáo Whisper riêng cho OmniVoice. `tests/test_omnivoice.py` giả lập worker và kiểm tích hợp, không nạp model.

| Mã | Tiêu chí | Cách kiểm |
| --- | --- | --- |
| NT-1 | Một worker cho mọi cảnh cần WAV, lỗi theo đoạn, cảnh khác vẫn có WAV và dấu | Pytest giả lập tiến trình, lỗi một đoạn và rate khác 24 kHz |
| NT-2 | Đổi engine, nội dung mẫu, transcript hoặc tham số làm lệch dấu đúng cảnh | Pytest với WAV giả, ghi đè mẫu cùng đường dẫn |
| NT-3 | Chọn engine từ CLI/batch/UI, báo rõ thiếu venv/trọng số/mẫu trước bước nặng | Pytest và kiểm UI trên M1 |
| NT-4 | Whisper khớp ≥90% token Việt/Anh, báo riêng ca 13–15, chốt chuỗi đọc theo WAV thực tế | M1, bộ `tests/tts_cases.txt` và báo cáo từng ca |
| NT-5 | Dựng trọn một video, ghi thời gian load lạnh/synth ấm/toàn job, backend, RSS và áp lực bộ nhớ/swap | M1, đối chiếu ngân sách đề xuất ≤5 phút/10 cảnh và ghi quyết định Colab vào tiến độ |

Không có thay đổi phạm vi cần người dùng quyết định ở lượt triển khai.

## 3. Duyệt plan

Người dùng giao làm luôn (mục 1). Claude review plan cùng code.

## 4. Các lượt

### Lượt 1 · Codex triển khai · 2026-12-08

- SHA plan `01e5ad5c912cb529b409f8824f61c7f70de5b31c`. SHA code đã kiểm `5cf9f638fc853004beb45c22c300f36b3b448b0e`. So từ SHA brief hoặc SHA gốc ở mục 0.
- `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` → 123 đạt trong 3,15 giây. `git diff --check` và `git diff --cached --check` sạch. Khởi tạo Blocks Gradio offline, xác nhận dropdown engine mặc định OmniVoice và ô giọng chấp nhận đường dẫn. Kiểm cú pháp các khối lệnh M1 bằng `bash -n` và chạy `parse_import`/`validate` trên JSON mẫu. NT-1–NT-3 có bằng chứng giả lập. NT-4, NT-5 và UI trong trình duyệt chờ Claude. Sandbox không nạp OmniVoice, Whisper hoặc VieNeu.
- Chọn bản thử đọc lời gốc đã bỏ khoảng trắng hai đầu đoạn. API upstream mặc định tắt chuẩn hoá và không công khai chuỗi phát âm nội bộ. `chuoi-doc.json` ghi đúng đầu vào từng đoạn. Đối chiếu với `asr.md` và nghe WAV các ca số/ngày/tiền trước khi chốt, đặc biệt khi Whisper viết số bằng chữ. Nếu đổi quy tắc đọc, chạy lại cùng fixture và ghi so sánh vào đây.
- Hai file chưa có ở đường dẫn đích trong sandbox là `weights/model.safetensors` và `weights/audio_tokenizer/model.safetensors`. Có tệp tải dở trong `weights/.cache/huggingface/download/`. Claude hoàn tất tải ở bước dưới nếu chúng vẫn thiếu. Worker cần cả `ref.wav` và `ref.txt` khớp lời thực tế. Transcript đi kèm giúp chạy offline mà không nạp thêm ASR trong worker.

#### Lệnh Claude chạy trên M1

Chạy từ đúng worktree. Bước đầu chỉ truy cập mạng nếu trọng số còn thiếu.

```bash
cd /Users/hbm/Claude/Projects/whiteboard-video-gd3
git status --short
git log -3 --oneline
if [ ! -s models/omnivoice/weights/model.safetensors ] ||
   [ ! -s models/omnivoice/weights/audio_tokenizer/model.safetensors ]; then
  env -u HF_HUB_OFFLINE models/omnivoice/.venv/bin/hf download k2-fsa/OmniVoice \
    --local-dir models/omnivoice/weights
fi
test -s models/omnivoice/weights/model.safetensors &&
test -s models/omnivoice/weights/audio_tokenizer/model.safetensors
```

Tạo mẫu Linh tạm khoảng 10 giây. Kiểm tra thời lượng bằng ffprobe và giữ transcript đúng lời. Benchmark chạy trước lần sinh tập câu để đo tiến trình lạnh và ghi riêng thời gian tạo hoặc nạp prompt. Nếu MPS lỗi, xem backend/lỗi rồi lặp với `OMNIVOICE_DEVICE=cpu` và dùng thư mục benchmark riêng `jobs/gd3-thu/bench-cpu`.

```bash
cd /Users/hbm/Claude/Projects/whiteboard-video-gd3
GD3_PY=/Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
mkdir -p jobs/gd3-thu
cat > jobs/gd3-thu/ref.txt <<'EOF'
Buổi sáng, tôi mở cửa sổ để đón ánh nắng. Sau đó, tôi dành một chút thời gian uống nước và chuẩn bị cho một ngày làm việc mới.
EOF
"$GD3_PY" -m pipeline.tts @jobs/gd3-thu/ref.txt --engine say --voice Linh --out jobs/gd3-thu/ref.wav
ffprobe -v error -show_entries format=duration -of csv=p=0 jobs/gd3-thu/ref.wav
"$GD3_PY" -m tools.gd3_bench --voice jobs/gd3-thu/ref.wav --job jobs/gd3-thu/bench
"$GD3_PY" -m tools.gd2_asr --tts-engine omnivoice --voice jobs/gd3-thu/ref.wav --tts-only
cat jobs/gd3-thu/chuoi-doc.json
"$GD3_PY" -m tools.gd2_asr --tts-engine omnivoice --voice jobs/gd3-thu/ref.wav --asr-only
cat jobs/gd3-thu/asr.md
```

Dựng video kịch bản hai cảnh đủ trường, kiểm thông tin video và chạy lại để kiểm dấu.

```bash
cat > jobs/gd3-thu/kich-ban.json <<'EOF'
{
  "title": "Thử OmniVoice",
  "scenes": [
    {
      "narration": "Đặt một ly nước trên bàn. Uống một ngụm nhỏ trước khi bắt đầu làm việc.",
      "image_subject": "a glass of water",
      "elements": [{"cue": "ly nước", "object": "glass of water"}],
      "on_screen_text": "Uống nước"
    },
    {
      "narration": "Mở cửa sổ để đón ánh sáng. Bạn có thể đứng dậy và hít thở nhẹ nhàng.",
      "image_subject": "an open window",
      "elements": [{"cue": "cửa sổ", "object": "open window"}],
      "on_screen_text": "Đón ánh sáng"
    }
  ]
}
EOF
"$GD3_PY" make_video.py --script jobs/gd3-thu/kich-ban.json --job jobs/gd3-video \
  --seeds 1 --tts-engine omnivoice --voice jobs/gd3-thu/ref.wav
ffprobe -v error -show_entries stream=codec_type,width,height,sample_rate:format=duration \
  -of json jobs/gd3-video/final.mp4
cp jobs/gd3-video/timings.json jobs/gd3-video/timings-lan-dau.json
"$GD3_PY" make_video.py --script jobs/gd3-thu/kich-ban.json --job jobs/gd3-video \
  --seeds 1 --tts-engine omnivoice --voice jobs/gd3-thu/ref.wav
```

UI dùng cổng 7862 nếu trống. Chọn job `gd3-video`, tab **Dựng cảnh**, chọn OmniVoice, điền `jobs/gd3-thu/ref.wav` vào ô giọng và bấm **Dựng các cảnh chưa xong / cũ**. Kiểm tra trạng thái có khớp dấu CLI.

```bash
lsof -iTCP:7862 -sTCP:LISTEN
GRADIO_SERVER_PORT=7862 "$GD3_PY" ui.py --tts-engine omnivoice
```

Ghi backend, load/synth/toàn job, peak RSS, chênh swap/áp lực bộ nhớ từ `jobs/gd3-thu/bench/benchmark.json`, tỷ lệ ASR và kết quả video vào hồ sơ. Cập nhật `PROGRESS.md` và quyết định có mở hồ sơ Colab theo baseline. Chất lượng clone giọng người dùng còn chờ mẫu thật.

### Lượt 2 · Claude review + đo M1 · 2026-12-08

- Xét `819f182..aeb8e8c` (code `5cf9f63`). Cấu trúc đạt plan: một worker cho cả lô, lỗi theo đoạn, cảnh lỗi không đóng dấu, prompt cache theo SHA-256 mẫu + transcript, dấu có `model_files`/`release`/`generation`, rate đọc từ `model.sampling_rate` (24000). 123 pytest đạt.
- Trọng số đã tải đủ (3,0 GB). Giọng mẫu tạm `jobs/gd3-thu/ref.wav` do VieNeu "Ngọc Huyền" đọc, 6,5 giây, 48 kHz, kèm `ref.txt`.
- **Đo hiệu năng** (`tools.gd3_bench`, `jobs/gd3-thu/bench/benchmark.json`, giọng mẫu tạm, `num_step=32`): backend `mps:0`, nạp lạnh 20,4 s, tạo prompt 0,7 s, synth 10 cảnh (19–27 từ, 3 câu/cảnh, tổng 66,9 s audio) 291,1 s, toàn lô 312,7 s. Peak RSS worker 5,0 GB, `/usr/bin/time` 0 swaps. Swap máy 10,79 GB trước → 10,61 GB sau (không tăng), `memory_pressure` 86% free. RTF ấm ≈ 4,4 (≈ 29 s/cảnh).
- **Thử tốc độ** (một câu, MPS ấm, script ngoài repo): MPS fp16 step 32 RTF 3,84, step 16 RTF 2,06; gom lô 3 câu một lần `generate` step 32 RTF 3,39, step 16 RTF 1,71. MPS fp32 step 32 RTF 3,60, step 16 1,75. CPU fp32 step 32 RTF 5,58, step 16 2,82. MPS là backend nhanh nhất; gom lô chỉ lợi ~12%.
- **Ước ngân sách**: cảnh 30 từ ≈ 10 s audio → 10 cảnh ≈ 100 s audio. Step 32 ≈ 6 phút + 20 s nạp (vượt ngân sách 5 phút ~25%). Step 16 ≈ 3 phút (trong ngân sách). Chất lượng step 16 chưa nghe so sánh.
- **Đối chứng chuỗi đọc** (bộ `tests/tts_cases.txt`, cùng mẫu, step 32, `tools.gd2_asr --tts-engine omnivoice`; bản lưu `jobs/gd3-thu/goc/`, `jobs/gd3-thu/normalize/`):

| Chuỗi gửi OmniVoice | ASR Việt/Anh | Lỗi thấy được |
| --- | --- | --- |
| Lời gốc (bản lượt 1) | 89/97 (91,8%) | `5 °C` → "resources", `km/h` mất "/h", `USB` mất; ngày/giờ/tiền Whisper ghi số nên không biết đọc đúng không; token thừa ở 5 ca |
| `tts.normalize` | 114/128 (89,1%) | `8/12/2026` → "mùng tám trên mười hai trên hai không hai sáu", `1.5` → "một phòng năm", `Q3/2026` → "Qba trên…", `USB` mất |
| Chuẩn hoá VieNeu `vieneu_transcript(_patch_vieneu(…))` | **146/150 (97,3%)**, 0 token thừa | Ca 1/9 Whisper nghe "hai sáu" thiếu "mươi" (cần nghe), ca 11 "AI" → "ai" |

  Chọn chuỗi chuẩn hoá VieNeu: cùng chuỗi người dùng đã nghe đúng 16/16 ở GĐ2, transcript biết trước, Whisper khớp cao nhất. Ca 13–15 khớp 2/2, 2/2, 1/1, không lặp như VieNeu.

### Lượt 3 · Codex sửa lỗi review · 2026-12-08

- Sửa từ SHA review lượt 2 `149c96cf7e6b4c1194bf5b1513aecce3f1e886b8`, sau bàn giao lượt 1 `aeb8e8cc9f1edd4ea8630e8c7188116f69f8bac5`.
- OmniVoice nhận chuỗi chuẩn hoá VieNeu đã chọn ở lượt 2. Align dùng chuỗi này làm transcript và chuẩn hoá lại cặp từ gốc khi cần ngữ cảnh “ngày”, rồi trả mốc về token gốc.
- `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider` → 133 đạt trong 3,30 giây. `git diff --check` sạch. Bộ test dùng normalizer thật, worker và timestamp giả. Chờ Claude chạy lại OmniVoice và Whisper trên M1 theo NT-4 và NT-5.

### Lượt 4 · Claude kiểm lại + nghiệm thu · 2026-12-08

- Xét `149c96c..3e84f0c`: `reading_segments` omnivoice = chuẩn hoá VieNeu; `align.py` áp ngữ cảnh "ngày" cho omnivoice qua `reading_segments`. Không đổi đường vieneu/piper/say.
- `pytest -q` → 133 đạt (3,13 s).
- ASR `tools.gd2_asr --tts-engine omnivoice` → Việt/Anh 146/150 (97,3%), 0 token thừa, ca 13–15 khớp đủ. `jobs/gd3-thu/asr.md`.
- Video: dùng lại job 2 cảnh GĐ2 (ảnh sẵn, có `1.5`, `10.000đ`, `08:30`, `8/12/2026`, cue `8 tiếng`) ở `jobs/gd3-video`. `make_video.py "Thử GĐ2 số và tiền" --job jobs/gd3-video --tts-engine omnivoice --voice jobs/gd3-thu/ref.wav` → 50,9 s (TTS 33,9 s gồm nạp model, render 13,6 s). Whisper khớp 17/17 và 28/29, cue `ly cà phê` 0,14 s, `08:30` 3,02 s. `final.mp4` 1080×1920, audio 48 kHz, 11,8 s; bản OmniVoice lưu `jobs/gd3-thu/final-omnivoice.mp4`. Chạy lại không đổi 0,59 s. Đổi `--tts-engine vieneu` chỉ dựng lại TTS/align/render, 21,9 s. `ui.status(..., "omnivoice")` báo "cũ, cần dựng lại" sau khi job dựng bằng VieNeu, khớp dấu CLI.
- Nghe so sánh `num_step`: `jobs/gd3-thu/nghe-step/cau{1..3}-step{32,16}.wav` (chuỗi trong `cau.txt`). Step 32 mất 10,9–13,0 s/câu, step 16 mất 5,5–6,4 s/câu.

**Quyết định Colab (đề xuất của Claude): không mở hồ sơ Colab.** MPS chạy ổn: peak RSS 5,0 GB, không tăng swap, áp lực bộ nhớ thấp. Với `num_step=32` (mặc định upstream), 10 cảnh × 30 từ ≈ 6 phút TTS, vượt ngân sách 5 phút khoảng 25%. Với `num_step=16`, ước 3 phút, nằm trong ngân sách. Chọn step sau khi người dùng nghe so sánh. Đổi step chỉ là sửa một hằng số trong `OMNIVOICE_GENERATION`, và giá trị này nằm trong dấu WAV.

Còn mở, không chặn: (1) chất lượng clone giọng thật chờ người dùng thu mẫu; (2) chọn `num_step`; (3) VieNeu normalizer gặp Hangul thế nào là việc của GĐ4.

### Lượt 5 · Người dùng chọn step + Claude chốt · 2026-12-08

- Người dùng nghe `jobs/gd3-thu/nghe-step/` (3 câu, step 32 rồi 16) và chọn **Step 16**, duyệt merge (không push).
- Claude đổi `OMNIVOICE_GENERATION["num_step"]` 32 → 16 (`pipeline/tts.py`), test dấu tham số trong `tests/test_omnivoice.py` đổi giá trị thử sang 32. 133 pytest đạt.
- ASR step 16: Việt/Anh 142/150 (94,7%) ≥ 90%. Ca 1 Whisper nghe "mùng 8 tháng…" (thừa 1 token "mùng"). Bản step 32 lưu `jobs/gd3-thu/step32/asr.md`. Synth 17 ca 90,8 s.

## 5. Lỗi review

| Mã | Mức | Vị trí | Nội dung | Trạng thái |
| --- | --- | --- | --- | --- |
| R1 | CHẶN | `pipeline/tts.py` `reading_segments`, `pipeline/align.py` 119–135 | `text_doc` OmniVoice là lời gốc: °C/km/h/USB đọc sai, ngày/giờ/tiền không kiểm được (bảng đối chứng lượt 2). Đổi `text_doc` OmniVoice = chuỗi chuẩn hoá VieNeu (`vieneu_transcript(_patch_vieneu(part.strip()))`). Align dùng `text_doc` làm transcript (đã có), và áp nhánh ngữ cảnh "ngày" (dòng 133–135) cho cả omnivoice. Cập nhật pytest chuỗi đọc + ánh xạ token gốc cho omnivoice. | ĐÓNG (Claude, `3e84f0c`) · Codex ĐÃ SỬA. Claude kiểm: ASR 146/150, 0 token thừa; job thật `words.json` theo token gốc (`10.000đ,` 1,54 s, `08:30` 3,22 s, `8/12/2026.` 4,34 s). |
| R2 | GÓP Ý | `tools/omnivoice_worker.py` | Mỗi đoạn gọi `generate` riêng. Gom các đoạn cùng prompt thành lô (`generate(list, voice_clone_prompt=[p]*n)`) nhanh hơn ~12% trên M1, lỗi lô thì thử lại từng đoạn để giữ lỗi theo đoạn. Codex chọn làm hoặc không, ghi lý do. | ĐÓNG (Claude) · Codex KHÔNG SỬA. Claude đồng ý: `num_step` ảnh hưởng tốc độ lớn hơn nhiều (×2), gom lô để sau nếu cần. |

## 6. Nghiệm thu

Nghiệm thu tại `3e84f0cad945f5def507b3fae667484baa456b0b` · Claude · 2026-12-08 · 133 pytest đạt.

| Mã | Kết quả | Bằng chứng |
| --- | --- | --- |
| NT-1 | ĐẠT | Pytest giả lập worker, lỗi theo đoạn. M1: một worker cho 10 cảnh (`jobs/gd3-thu/bench/benchmark.json`) |
| NT-2 | ĐẠT | Pytest dấu đổi khi đổi engine/mẫu/transcript/tham số. M1: đổi engine thì chỉ dựng lại TTS/align/render, chạy lại 0,59 s |
| NT-3 | ĐẠT | CLI/batch `--tts-engine omnivoice`, UI có dropdown engine và ô giọng tự nhập, `ui.status` khớp dấu |
| NT-4 | ĐẠT | 146/150 (97,3%) ≥ 90%, ca 13–15 báo riêng; chốt chuỗi chuẩn hoá VieNeu theo đối chứng 3 phương án |
| NT-5 | ĐẠT | Video 2 cảnh dựng trọn; số đo nạp lạnh/synth ấm/toàn lô, MPS, RSS 5,0 GB, swap không tăng; đề xuất không mở Colab |

**Kết luận: ĐẠT.** Merge/push do người dùng quyết định.
