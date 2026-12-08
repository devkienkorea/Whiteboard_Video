# 03 · GĐ0: chạy lại nhanh và không vỡ

## 0. Trạng thái

- Nhánh / worktree · `codex/gd0-chay-lai` · `/Users/hbm/Claude/Projects/whiteboard-video-gd0`
- Bước / lượt / người giữ lượt · Lượt 1 đã triển khai và chạy pytest. Chờ Claude nhận lượt review.
- SHA gốc · `53466ae9e961bd105cc9349c5d7f4399f6325ca2` (`main`, có hồ sơ 02 đã đóng R1–R8).
- Việc tiếp theo · Claude review diff, commit phần GĐ0 và kiểm NT-6/NT-7 trên job thử riêng.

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

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |
