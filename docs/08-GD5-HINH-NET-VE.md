# 08 · GĐ5: hình và nét vẽ

## 0. Trạng thái

- Nhánh / worktree · `codex/gd5-hinh-net-ve` · `/Users/hbm/Claude/Projects/whiteboard-video-gd5` (Claude tạo từ `main`). Symlink `models` trỏ về repo gốc, không commit.
- Bước / lượt / người giữ lượt · Lượt 1 Codex: lập plan và triển khai.
- SHA gốc · `0189767f965e5dda3067e995b2a364bc6ae88749` (`main` sau GĐ4).
- SHA brief · ghi trong khối bàn giao của Claude.
- Việc tiếp theo · Codex viết mục 2, triển khai, ghi lượt 1 ở mục 4 cùng lệnh Claude cần chạy trên M1.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Giao GĐ5 cho Codex làm tiếp theo dõi và review tới khi đạt rồi báo cáo lại cho tôi biết kết quả"

- Vai giống GĐ2–GĐ4: **Codex lập plan và triển khai. Claude review, đo trên M1 và nghiệm thu.** Người dùng quyết định merge/push. Người dùng giao làm luôn, không duyệt plan riêng; Claude review plan cùng với code. Nếu plan cần đổi phạm vi so với mục này, ghi `CẦN USER` ở mục 2 và không code phần đó.
- Phạm vi lấy từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: GĐ5 ở mục 4, H8, R4. Theo hồ sơ 02, GĐ5 chỉ sửa lỗi người dùng nêu trên video mẫu, không sửa mò.

### Video mẫu và lỗi người dùng chọn (2026-12-08)

Claude dựng lại job "Vì sao nên ngủ trưa 20 phút" bằng pipeline `main` hiện tại, giữ nguyên ảnh và `regions.json` cũ: `jobs/gd5-mau/` ở repo gốc (6 cảnh, VieNeu, dựng 115 giây). Người dùng xem video và chọn cả 4 lỗi sau:

| # | Lỗi | Bằng chứng Claude đo |
|---|---|---|
| L1 | **Vẽ trễ lời ở đầu cảnh.** Chữ on-screen luôn được viết trước (`render.render`: `starts = [0.0] + starts`), nên vật thể đầu bị đẩy lùi. Vật thể to vẽ không kịp cũng đẩy lùi vật sau. | Cảnh 1: "Bạn có biết" cue 0,00 s, chạm 0,33 s (trễ 0,33). "ngủ trưa" cue 0,62 s, chạm 1,33 s (trễ 0,71). Các cảnh 2–6 đạt ≤0,3 s. |
| L2 | **Tay bay vào từ ngoài khung** (H8). `build_timeline` đặt `pen` ban đầu ở `offscreen` (1,1W; 1,05H), nên mỗi cảnh tay bay từ góc dưới phải vào. | Thấy ở khung 0 của mọi cảnh. |
| L3 | **Vật thể có cue nhưng không được vẽ.** Ảnh không có vật thể đó, nhưng `locate` vẫn trả một khung rất nhỏ. Kết quả là vật thể không có nét nào và không gì xuất hiện lúc nhắc tới. | Cảnh 5: "office" (cue "thấy sự khác biệt", 3,14 s) có khung `[0.547, 0.909, 0.674, 0.947]`, 68 px mực, không có bước `draw`. Cảnh 1: cốc cà phê rất nhỏ. |
| L4 | **Ảnh sai hoặc khó hiểu** (prompt ảnh hoặc chọn seed). | Cảnh 2 "a sleeping person with an alarm clock": chỉ thấy khối chăn, không rõ người. Cảnh 6: ngón tay và ghim bản đồ khó hiểu. Cảnh 5: ảnh không có "office". |

Khung hình tham khảo (ngoài repo): `/private/tmp/claude-501/s/121892760827/scratchpad/gd5/end_strip.png` (khung cuối 6 cảnh), `s1_strip.png` (cảnh 1 ở 0/0,5/1,5/3 s).

### Định nghĩa đo (hồ sơ 02, R4)

- **Mốc cue** = `start` của token cue đầu tiên trong `words.json` (tìm bằng `align.find_cue`, như `scene.run`).
- **Mốc chạm** = khung đầu tiên có nét của vật thể đó trên giấy. Claude đo theo lịch render: thời điểm bắt đầu bước `draw` đầu tiên của vật thể sau `render.schedule`. Đo bằng pixel trên video bị nhiễu do phụ đề và bàn tay đè lên vùng vật thể.
- **Ngưỡng:** |chạm − cue| ≤ 0,3 giây cho mọi vật thể có cue tìm thấy. Ngoại lệ: cảnh có hai cue cách nhau < `CUE_GAP` thì ghi riêng.
- Script đo tạm của Claude: `/private/tmp/claude-501/s/121892760827/scratchpad/gd5/do_lich.py`. Codex làm bản chính thức trong `tools/` (xem điểm 5).

### Hiện trạng Claude đọc từ code (`0189767`)

- `scene.run` tính `starts[i] = max(0, cue − RENDER_LEAD)`, với `RENDER_LEAD = 0,2` (nằm trong dấu cảnh). `render.schedule` trừ thêm thời gian tay di chuyển tới nét đầu, nên mực chạm đúng mốc nếu không bị nhóm trước chiếm chỗ.
- `schedule` tăng tốc tối đa 1/`min_factor` (6,7 lần). Vật thể to vẽ không kịp trước mốc kế tiếp thì vật sau bị trễ.
- Chữ on-screen là nhóm đầu, mốc 0,0, dài 0,07 s × số ký tự mỗi dòng, cộng thời gian tay di chuyển.
- Ảnh: `image_gen.generate_best` sinh nhiều seed rồi chọn điểm cao nhất theo `quality.assess`, chỉ dựa trên pixel. Không kiểm vật thể trong `elements` có trong ảnh không. `locate` (Qwen3.6 vision) chạy ở `build_scenes` sau khi đã chọn ảnh; cache `regions.json` theo ảnh và tên vật thể.
- Prompt ảnh: `STYLES[style].format(subject=image_subject)`. Kịch bản do `script_llm` viết `image_subject` và `elements[].object`.

### Điểm phải có trong plan

1. **L1 · nhịp vẽ theo cue.**
   - Chữ on-screen không được làm trễ vật thể có cue sớm. Ví dụ: viết chữ sau vật đầu khi cue đầu < thời gian viết chữ, hoặc viết chữ xen vào khoảng trống, hoặc vẽ chữ nhanh hơn. Plan chọn một cách và nêu lý do.
   - Khi vật thể trước chưa vẽ xong mà tới mốc vật sau: ưu tiên mốc chạm của vật sau ≤ 0,3 s. Ví dụ: cho vật sau bắt đầu đúng mốc và vẽ nốt phần còn lại của vật trước sau đó, hoặc hiện nhanh phần còn lại. Plan nêu cách và giữ hình cuối cảnh đầy đủ như hiện nay.
   - Cue cách nhau < `CUE_GAP` vẫn ghi riêng, không ép ngưỡng.
2. **L2 · tay bắt đầu gần nét đầu.** Khung đầu cảnh không có tay bay từ ngoài khung vào. Tay xuất hiện ở gần nét đầu tiên (hoặc chữ đầu) ngay khi bắt đầu vẽ. Bước đưa tay ra cuối cảnh (`outro`) giữ hoặc bỏ tuỳ plan, miễn chuyển cảnh không bị giật.
3. **L3 · vật thể không có trong ảnh.**
   - Nhận diện vật thể có cue nhưng gần như không có nét: khung `locate` quá nhỏ, hoặc số pixel mực/nét của vật thể dưới ngưỡng. Plan nêu ngưỡng và lý do.
   - Không im lặng bỏ qua. Ít nhất phải in cảnh báo theo cảnh trong log và ghi vào `timings.json` hoặc báo cáo tương đương. Hành vi khi gặp lỗi (bỏ cue, gộp vào vật thể khác, hay coi ảnh hỏng và sinh lại) liên quan tới L4. Plan chọn một cách.
4. **L4 · ảnh đúng nội dung hơn.**
   - Prompt ảnh nhấn đủ các vật thể trong `elements` (tách rời, dễ nhận ra), ví dụ ghép tên vật thể vào prompt. Đổi prompt thì cache seed cũ không còn dùng được (đã có theo `prompt` trong `generate_best`).
   - Chọn seed có tính tới việc định vị được đủ vật thể: ví dụ chạy `locate` cho từng seed rồi phạt seed thiếu vật thể hoặc có khung quá nhỏ, hoặc sinh thêm seed khi cả loạt đều thiếu. Ghi chi phí thời gian dự kiến: FLUX khoảng 50 s/ảnh, locate khoảng 6 s/ảnh. Giữ RAM: bước nặng vẫn chạy trong `isolated()` và không giữ hai model lớn cùng lúc nếu không cần.
   - `script_llm`: dặn chọn vật thể cụ thể, vẽ được (không "office" hay "sự khác biệt"). Có thể thêm cảnh báo mềm, nhưng không chặn kịch bản nhập tay của GĐ1.
   - Không đổi model ảnh.
5. **Công cụ đo và bộ thử cho Claude chạy trên M1.**
   - `tools/gd5_moc_cham.py <job>`: in bảng mốc cue, mốc chạm và độ lệch cho từng vật thể từng cảnh, đánh dấu ĐẠT/LỖI/ghi riêng (CUE_GAP), cùng cảnh báo L3. Có thể xuất khung hình ở mốc cue để xem trước/sau.
   - Lệnh dựng lại `jobs/gd5-mau` theo code mới, giữ nguyên ảnh cũ (để đo L1, L2, L3 trước/sau). Lệnh tạo bản sao job có ảnh sinh lại cho các cảnh lỗi L4 (cảnh 2, 5, 6) để so trước/sau.
   - Dấu cảnh (`validity.scene_inputs`) phải đổi khi đổi thuật toán lịch vẽ, để job cũ dựng lại đúng một lần.
6. **Test** không nạp model: lịch vẽ với chữ on-screen và cue sớm, vật to đè mốc vật sau, CUE_GAP, vị trí tay khung đầu, ngưỡng L3, prompt có vật thể, chọn seed có điểm định vị (giả lập kết quả locate).

### Tiêu chí tối thiểu (hồ sơ 02, GĐ5)

- Mỗi lỗi L1–L4 có ảnh trước/sau (khung hình hoặc bảng số).
- Bảng mốc cue/mốc chạm trên `jobs/gd5-mau` dựng lại: mọi vật thể có cue tìm thấy lệch ≤ 0,3 s, trừ ca CUE_GAP ghi riêng.
- Không hồi quy: pytest toàn bộ đạt; chạy lại job không đổi vẫn nhanh như GĐ0 (không render lại); hình cuối cảnh đầy đủ.
- Người dùng xem video sau sửa và đồng ý các lỗi đã chọn đã hết (Claude đưa video để xem).

## 2. Kế hoạch

_(Codex viết.)_

## 3. Duyệt plan

Người dùng giao làm luôn, không duyệt plan riêng (mục 1). Claude review plan cùng code ở lượt 2.

## 4. Các lượt

## 5. Lỗi review
