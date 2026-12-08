# 03 · GĐ0: chạy lại nhanh và không vỡ

## 0. Trạng thái

- Nhánh / worktree · `codex/gd0-chay-lai` · `/Users/hbm/Claude/Projects/whiteboard-video-gd0`
- Bước / lượt / người giữ lượt · Lượt 2 Claude review + đo M1: **ĐẠT**, không có lỗi CHẶN/NÊN SỬA. Đã merge vào `main` (`42874d8`), chưa push.
- SHA gốc · `53466ae9e961bd105cc9349c5d7f4399f6325ca2` (`main`, có hồ sơ 02 đã đóng R1–R8).
- SHA code đã kiểm · `f608bb6dd96897a85b8463828ddd295d133e935f` (Claude commit hộ phần Codex làm ở lượt 1).
- Việc tiếp theo · GĐ1 (nhập kịch bản đã duyệt). R1, R2 góp ý còn mở.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Hãy giao việc GĐ0 đó cho Codex làm và theo dõi trạng thái sau khi xong rồi review xong rồi báo cáo lại cho tôi biết"

Phạm vi và tiêu chí lấy nguyên từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: mục 3.2 (dấu hợp lệ WAV/cảnh/final), mục 3.3 (TTS mức job, lúc này chỉ VieNeu/Piper/say) và GĐ0 nhóm A + nhóm B ở mục 4. Không làm mục 3.1 (ba lớp lời — thuộc GĐ1/GĐ2): GĐ0 dùng chuỗi đọc như hiện nay (`tts.normalize`) làm đầu vào dấu WAV.

Điểm Codex dặn ở mục 8 hồ sơ 02 phải cụ thể hoá trong plan: phép thử dừng giữa lúc thay sản phẩm và cập nhật dấu (hai lần rename riêng có thể để dấu cũ đi với file mới), kèm thử chạy lại với cấu hình trước lần gián đoạn.

Đổi vai so với skill: người dùng giao Codex triển khai. Claude review và nghiệm thu, người dùng quyết định merge.

## 2. Kế hoạch

Phạm vi là chạy lại CLI/UI/batch, thu thời gian và dự phòng khi ghép lỗi encoder VideoToolbox. Giữ chuỗi đọc `tts.normalize` theo từng câu. Giữ cách sinh ảnh và căn lời hiện tại. CLI và UI tiếp tục dùng VieNeu mặc định, worker xử lý thêm Piper/say theo cấu hình của cảnh. Style CLI là kiểu ảnh đã chọn lúc sinh. Khi chạy lại với style khác, ảnh đã chọn được giữ và cảnh được xét lại theo style mới.

- `pipeline/validity.py` tính đầu vào dự kiến từ kịch bản, giọng, ảnh và thiết lập xuất. CLI, UI và batch dùng chung kiểm tra. `ui.scene_state` gọi module này. Cảnh chưa có ảnh/video là thiếu. Video có sẵn mà thiếu hoặc sai dấu là cũ. UI hiển thị theo giọng/style đã lưu của cảnh và dùng giọng đang chọn khi dựng cảnh còn thiếu/cũ.
- `voice.json`, `build.json` nằm cùng cảnh, `final.json` nằm ở gốc job. Mỗi dấu có `version`, `inputs` và `output_sha256`. Dấu WAV ghi engine, định danh model và phiên bản, tên giọng hoặc SHA-256 nội dung mẫu, từng câu đã chuẩn hóa, speed và pause. Dấu cảnh ghi dấu WAV đã kiểm, SHA-256 ảnh và strokes.json, lời gốc, cues, vật thể, regions, chữ, style và phiên bản dựng. Dấu final ghi danh sách dấu cảnh hợp lệ theo thứ tự, SHA-256 nhạc, âm lượng, hiệu ứng và thời gian chuyển cảnh.
- Ghi WAV/MP4 vào thư mục tạm cạnh file đích, kiểm WAV có dữ liệu, kiểm mã thoát encoder và ffprobe đọc được video cảnh. Final chỉ được công bố sau ghép, chuẩn âm lượng và kiểm đầu ra. Tính hash file tạm rồi thay media bằng rename, tiếp theo thay JSON bằng rename. Nếu dừng giữa hai lần rename, kiểm hash đầu ra sẽ loại cặp dấu và media lệch nhau, kể cả khi chạy lại với cấu hình cũ. Dấu vắng/hỏng và file rỗng đều cũ. Thiết kế kiểm gián đoạn tiến trình, theo giả định một lượt ghi trên mỗi job. Dấu cũ được giữ nếu bước sản xuất file tạm thất bại trước rename.
- `make_video.py` gom WAV cũ theo engine và gọi `isolated()` một lần mỗi nhóm. `pipeline/tts.py` giữ một model VieNeu hoặc một model Piper cho mỗi tên giọng trong worker, trả lỗi theo cảnh. Chờ worker thoát trước định vị và align/render. `pipeline/scene.py` dựng từ WAV đã có, giữ entry point dựng một cảnh. `pipeline/render.py` kiểm mã thoát và dọn tiến trình encoder. Ghép thử `libx264` đúng một lần khi stderr xác nhận lỗi encoder VideoToolbox. `timings.json` ghi giây từng bước và từng cảnh, lý do dựng/bỏ qua và backend ghép.
- Sửa `make_video.py`, `batch.py`, `ui.py`, `pipeline/scene.py`, `pipeline/tts.py`, `pipeline/render.py`, thêm `pipeline/validity.py`, cập nhật `tests/` và hồ sơ này.

| NT-# | Kiểm tra | Điều kiện đạt |
| --- | --- | --- |
| NT-1 | Dấu WAV/cảnh/final | Thiếu, hỏng hoặc lệch dấu bị loại. Đổi nội dung mẫu cùng đường dẫn làm WAV cũ. Batch chỉ bỏ qua khi final hợp lệ với đầu vào hiện tại. |
| NT-2 | Dừng sau rename media, trước rename dấu | Với từng lớp, cả cấu hình mới và cấu hình trước lần dừng đều bị loại nếu media đã đổi. |
| NT-3 | Job giả qua luồng chính | WAV cũ gom vào một worker mỗi engine. Chạy lại gọi 0 TTS/render/ghép. Sửa một cảnh dựng đúng cảnh đó rồi ghép. Đổi nhạc chỉ ghép/chuẩn âm lượng. Timings ghi lý do và thời lượng. |
| NT-4 | Cảnh lỗi | Encoder trả mã khác 0 hoặc ffprobe lỗi thì báo lỗi và không công bố dấu mới. Lỗi TTS nêu tên cảnh. |
| NT-5 | Fallback ghép | Stderr encoder VideoToolbox có -12908 thử lại một lần bằng libx264, ghi backend. Lỗi filter/input truyền ra. |
| NT-6 | Đo CLI trên M1 | Job 60–90 giây, ≥10 cảnh, chạy lại cùng tham số ≤60 giây và 0 TTS/render/ghép. Đo riêng job cũ, sửa một cảnh và đổi nhạc. |
| NT-7 | Media thật | Ghép ≥10 cảnh với chuyển cảnh 0,4 giây, thời lượng bằng tổng cảnh trừ (n−1)×0,4 giây ±0,05 giây, lệch tiếng-hình ≤40 ms. |

## 3. Duyệt plan

- Người dùng giao làm luôn không duyệt plan riêng (lời ở mục 1). Claude review plan cùng code.

## 4. Các lượt

### Lượt 1 · Codex lập plan + triển khai (2026-12-08)

- SHA gốc `53466ae9e961bd105cc9349c5d7f4399f6325ca2`. Kiểm thử trên diff chưa commit tại HEAD `abbd3d4eb3ce4491c234db47e037b9f07cee764e`, commit brief 03 ngay sau SHA gốc.
- File đã sửa: `make_video.py`, `batch.py`, `ui.py`, `pipeline/scene.py`, `pipeline/tts.py`, `pipeline/render.py`, `tests/test_scene_state.py` và hồ sơ 03. File mới: `pipeline/validity.py`, `tests/test_resume.py`.
- Dấu ràng buộc SHA-256 của chính sản phẩm với cấu hình. Định vị và tách nét nhớ hash ảnh để nhận ra ảnh đổi dù mtime giữ nguyên. Sửa thứ tự nét trong `strokes.json` làm cảnh cũ. Định danh model TTS dựa vào tên model và phiên bản gói hoặc macOS. Thay trọng số tại chỗ dưới cùng định danh cần làm cũ WAV thủ công.
- Dựng theo yêu cầu cụ thể hoặc tất cả trong UI vẫn ép dựng cảnh, dùng lại WAV hợp lệ. Chế độ dựng cảnh thiếu/cũ xét cả giọng đang chọn. Batch dùng dấu final với nhạc, giọng và style của lượt chạy. Timings ghi riêng TTS, định vị, tách nét, căn lời, đặt mốc, encode, ghép và chuẩn âm lượng theo bước tương ứng.
- Lệnh test:

  ```bash
  PYTHONDONTWRITEBYTECODE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider
  ```

- Kết quả cuối **71 đạt, 0 hỏng, 0 bỏ qua**. Lượt đầu 48 đạt và 3 hỏng ở fixture UI cũ thiếu dấu. Lượt tiếp theo có 1 lỗi thu thập do literal bytes chứa ký tự tiếng Việt trong fixture. Đã sửa cả hai. `git diff --check` đạt.
- NT-1 đến NT-5 đạt trên job giả trong thư mục tạm pytest. Ca gián đoạn chặn rename dấu sau khi media đã đổi và xác nhận có thể dựng lại bằng cấu hình cũ. Ca `-12908` dùng stderr giả. Không chạy model hay dựng media thật trong lượt này.
- NT-6 và NT-7 chờ Claude đo trên M1, gồm tái hiện lỗi VideoToolbox với media thật, chạy lại job có ít nhất 10 cảnh, đo riêng ba trường hợp thay đổi và đối chiếu thời lượng/lệch tiếng-hình.

### Lượt 2 · Claude review + đo trên M1 (2026-12-08)

- Codex lượt 1: 420 giây, 1.255.926 token đầu vào (1.200.128 cache), 19.074 token đầu ra. Claude commit hộ thành `f608bb6`.
- Review diff `abbd3d4..f608bb6` (`pipeline/validity.py`, `make_video.py`, `pipeline/scene.py`, `pipeline/render.py`, `pipeline/tts.py`, `batch.py`, `ui.py`, test). Khớp mục 3.2–3.3 hồ sơ 02: dấu có `output_sha256` nên gián đoạn giữa 2 lần rename bị loại; render chờ encoder và ffprobe trước khi công bố; TTS gom theo engine trong một `isolated()`; batch dùng `final_valid`; fallback chỉ khi stderr là lỗi `h264_videotoolbox`.
- Pytest tại `f608bb6`: `PYTHONDONTWRITEBYTECODE=1 …/.venv/bin/python -m pytest -q -p no:cacheprovider` → **71 đạt**.
- Đo thật trên M1, job thử `jobs/thu-gd0-12-canh` trong worktree (12 cảnh = 6 cảnh của `vi-sao-nen-ngu-trua-20-phut` lặp 2 lần, final 57,6 giây), VieNeu, `HF_HUB_OFFLINE=1`, `models` symlink về repo gốc:

| Lần | Thay đổi | Thời gian CLI (`time -p real`) | TTS / định vị / render (giây) | Final |
|---|---|---|---|---|
| 1 | Job cũ chưa có dấu, nhạc ACE-Step | 190,7 | 17,6 / 99,0 / 62,0 | ghép lại, `h264_videotoolbox` |
| 2 | Chạy lại cùng tham số | **0,69** | 0 / 0 / 0 | hợp lệ, không ghép |
| 3 | Sửa lời cảnh 5 | 24,4 | 5,3 / 0 / 7,0 (chỉ cảnh 5) | ghép lại |
| 4 | Bỏ nhạc | 11,9 | 0 / 0 / 0 | chỉ ghép + chuẩn âm lượng |
| 5 | Chạy lại không nhạc | 0,67 | 0 / 0 / 0 | hợp lệ |

- Media: tổng video 12 cảnh 62,033 giây → kỳ vọng 62,033 − 11×0,4 = 57,633; final 57,633 (lệch 0,000). Lời cảnh 12 bắt đầu trong final ở 52,951 giây, kỳ vọng theo hình 52,950 → lệch **+1 ms** (silencedetect). Hai luồng bắt đầu 0; audio dài hơn video 67 ms ở đuôi (đệm AAC/loudnorm), không phải trôi tiếng.
- `ui.status('thu-gd0-12-canh')` hiện 12 cảnh **Đã dựng** và có final.
- Không tái hiện được `-12908` trong phiên này: VideoToolbox ghép 12 cảnh bình thường ở lần 1, 3, 4. Nhánh fallback chỉ được kiểm bằng stderr giả trong pytest.

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |
| R1 | GÓP Ý | `validity.regions` cần `image_sha256` trong `regions.json`; job cũ không có → lần chạy đầu định vị lại mọi cảnh (lần 1: 99 trên 190 giây, nạp Qwen vision) và `strokes.json` tách lại, mất thứ tự nét sửa tay nếu có | MỞ | Đúng hợp đồng 02 ("không đoán dấu từ mtime"), chỉ một lần mỗi job. Có thể chuyển đổi một lần: nhận `regions.json`/`strokes.json` cũ khi mtime ≥ ảnh rồi gắn hash. Người dùng quyết định |
| R2 | GÓP Ý | `scene_config` đưa `style` vào dấu cảnh, nhưng `scene.py`/`render.py` không dùng style (grep không có) | MỞ | Chạy CLI với `--style` khác lần trước làm dựng lại mọi cảnh mà hình không đổi. Có thể bỏ `style` khỏi dấu cảnh |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |
| NT-1 | ĐẠT · `f608bb6` | pytest `tests/test_resume.py` (Codex), Claude chạy lại 71 đạt |
| NT-2 | ĐẠT · `f608bb6` | pytest ca gián đoạn giữa rename media và rename dấu |
| NT-3 | ĐẠT · `f608bb6` | pytest + đo thật lần 2–5 ở lượt 2 |
| NT-4 | ĐẠT · `f608bb6` | pytest encoder mã ≠ 0 / ffprobe lỗi / lỗi TTS nêu tên cảnh |
| NT-5 | ĐẠT (giả lập) · `f608bb6` | pytest stderr `-12908`; media thật không tái hiện được lỗi |
| NT-6 | ĐẠT · `f608bb6` | chạy lại 0,69 giây ≤ 60; job cũ 190,7; sửa 1 cảnh 24,4; đổi nhạc 11,9 (job 12 cảnh, 57,6 giây — ngắn hơn mốc 60–90 giây của plan) |
| NT-7 | ĐẠT · `f608bb6` | thời lượng lệch 0,000 giây; lệch tiếng-hình cảnh cuối +1 ms |

- Kết luận · **ĐẠT**. Không có lỗi CHẶN/NÊN SỬA. R1, R2 góp ý chờ người dùng.
- Quyết định merge/push của người dùng · 2026-12-08 "Merge vào main" → merge `42874d8`, 71 pytest đạt trên `main`. Chưa push.
