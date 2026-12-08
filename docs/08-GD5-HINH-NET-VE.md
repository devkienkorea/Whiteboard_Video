# 08 · GĐ5: hình và nét vẽ

## 0. Trạng thái

- Nhánh / worktree · `codex/gd5-hinh-net-ve` · `/Users/hbm/Claude/Projects/whiteboard-video-gd5` (Claude tạo từ `main`). Symlink `models` trỏ về repo gốc, không commit.
- Bước / lượt / người giữ lượt · Lượt 10 Claude nghiệm thu: **ĐẠT**. R1, R2 đóng. Người dùng xem video cuối và chọn "Đạt, ảnh để sau".
- SHA code đã kiểm · `43f23d2fd56be26ff4e7eafaaa9d77b37fdc58f1` (Codex lượt 9).
- SHA gốc · `0189767f965e5dda3067e995b2a364bc6ae88749` (`main` sau GĐ4).
- SHA brief · `8596da61fd46a00e335b8892954745f78009e963`.
- Việc tiếp theo · Người dùng quyết định merge/push. Ảnh cảnh 2, 6 của job mẫu vẫn hơi khó hiểu: để sau.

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

- `pipeline/render.py`: nếu chữ không kịp trước mốc vật đầu, viết sau các vật thể. Ưu tiên thời điểm chạm bằng cách nén phần vẽ và tô trước mốc kế tiếp, kể cả nén tới mức hiện nhanh. Giữ ảnh đầy đủ ở khung cuối và giữ outro. Khởi tạo ngòi tại điểm bắt đầu bước đầu tiên trong ảnh.
- `pipeline/scene.py`, `pipeline/strokes.py`, `pipeline/validity.py`: đối chiếu cue với nhóm nét, báo cảnh và vật trong log và `timings.json` nếu thiếu khung, khung dưới 0,5% diện tích ảnh, nhóm không có đường vẽ hoặc có dưới 100 pixel mực ở canvas chuẩn (bắt 68 px ở cảnh 5). Vẫn dựng ảnh cũ, giữ phần nét có sẵn và gắn cảnh báo vào kết quả đo. Tăng phiên bản lịch trong dấu cảnh.
- `pipeline/image_gen.py`, `make_video.py`, `pipeline/script_llm.py`: thêm danh sách vật thể nhìn rõ vào prompt, yêu cầu tên vật thể cụ thể ở kịch bản AI. Sinh seed và định vị theo hai lượt `isolated()` liên tiếp. Ưu tiên số vật đủ khung và đủ nét, dùng điểm pixel để phá hòa. Giữ seed tốt nhất sẵn có, thiếu vật thì cảnh báo khi dựng và có thể yêu cầu sinh thêm. Ước tính ~50 s sinh + ~6 s định vị mỗi seed mới, cộng nạp model và tách nét. Lưu khung của seed thắng để tái sử dụng khi dựng.
- `tools/gd5_moc_cham.py`, `tests/test_gd5.py`: đo theo lịch dùng chung với render, quy đổi sang khung 30 fps, báo riêng cảnh có cue cách dưới 4 token, xuất PNG tại cue và khung cuối. Dùng lịch baseline từ mã SHA gốc khi đo video cũ. Kiểm logic bằng fixture giả, đo và xem hình thật trên M1.

| Mã | Điều kiện | Cách kiểm |
|---|---|---|
| NT-1 | L1 · sai lệch tuyệt đối ≤ 0,3 s với vật có nét ngoài cảnh CUE_GAP. Báo riêng vật thiếu nét theo NT-3. | Pytest cue sớm và vật dài, bảng trước/sau job giữ ảnh, xem hình đủ ở cuối. |
| NT-2 | L2 · ngòi ở điểm bắt đầu trong khung, chuyển cảnh vẫn mượt. | Pytest lịch và xem khung đầu cùng đoạn chuyển cảnh. |
| NT-3 | L3 · cảnh 5 cũ báo thiếu nét ở vật office, báo cáo chỉ đúng cảnh và cue. | Pytest ngưỡng, đối chiếu log, bảng đo và timings. |
| NT-4 | L4 · ảnh mới cảnh 2, 5, 6 thể hiện đủ vật và dễ hiểu. | Pytest prompt và seed giả, so PNG và điểm định vị M1, người dùng xem video. |
| NT-5 | Dấu cảnh cũ mất hiệu lực một lần, chạy lại job giữ nguyên không render và ≤ 60 giây. | Pytest toàn bộ, log, SHA dấu và mtime trước/sau lần chạy lại. |

## 3. Duyệt plan

Người dùng giao làm luôn, không duyệt plan riêng (mục 1). Claude review plan cùng code ở lượt 2.

## 4. Các lượt

### Lượt 1 · Codex · 2026-12-08

- `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 /Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python -m pytest -q -p no:cacheprovider`: 147 đạt. `git diff --check`: sạch. Bộ thử có render bằng bộ ghi khung giả, kiểm hai mốc chạm và nét đầy đủ ở khung cuối. FFmpeg xuất đủ 3 PNG đầu/cue/cuối trên clip giả 128×128, và khối lệnh M1 qua kiểm cú pháp `bash -n`.
- Công cụ đo chạy đọc dữ liệu lưu của `gd5-mau` với lịch SHA gốc và mô phỏng lịch mới, chưa dựng lại. Cảnh 1: 0,333 → 0,000 s, 1,333 → 0,433 s cho hai vật đầu. Cảnh 1, 2, 6 thuộc CUE_GAP. Vật có đường vẽ lệch tối đa 0,213 s trong mô phỏng. Cảnh 5 vẫn báo office không có bước draw, với 161 px mực theo nhãn cả canvas. Số 68 px ở brief đo trong khung định vị.
- Bằng chứng ảnh thật mới và nghiệm thu NT-1 đến NT-5 chờ Claude trên M1. Các bước FLUX, locate, whisper và VieNeu chưa chạy trong sandbox.

### Lệnh Claude chạy trên M1

Chạy cả khối bằng Bash tại SHA bàn giao. Mỗi lần chạy chọn một thư mục thử mới bên dưới `jobs/` của repo gốc. Đo baseline bằng lịch từ đúng SHA gốc, xuất khung từ video đã lưu. Lần dựng thứ nhất giữ ảnh và khung cũ. Lần dựng L4 lấy bản sao đã dựng ở lượt L1–L3 và chuyển ba ảnh lỗi sang thư mục bằng chứng, để CLI chỉ sinh ảnh thiếu ở ba cảnh này.

```bash
set -euo pipefail
wt=/Users/hbm/Claude/Projects/whiteboard-video-gd5
py=/Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python
src=/Users/hbm/Claude/Projects/whiteboard-video/jobs/gd5-mau
out="$(mktemp -d /Users/hbm/Claude/Projects/whiteboard-video/jobs/gd5-nghiem-thu.XXXXXX)"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
cd "$wt"
git rev-parse HEAD
git diff --check
"$py" -m pytest -q -p no:cacheprovider
git -C "$wt" show 0189767f965e5dda3067e995b2a364bc6ae88749:pipeline/render.py > "$out/render_goc.py"
"$py" "$wt/tools/gd5_moc_cham.py" "$src" --legacy-render "$out/render_goc.py" \
  --frames "$out/khung-goc" | tee "$out/moc-goc.txt"

job_anh_cu="$out/anh-cu"
job_anh_moi="$out/anh-moi"
anh_goc_l4="$out/anh-goc-l4"
khung_anh_cu="$out/khung-anh-cu"
khung_anh_moi="$out/khung-anh-moi"
cli="$wt/make_video.py"
do_moc="$wt/tools/gd5_moc_cham.py"
/bin/cp -Rp "$src" "$job_anh_cu"
"$py" "$cli" "GD5 giữ ảnh cũ" --job "$job_anh_cu" 2>&1 | tee "$out/dung-anh-cu.log"
cp "$job_anh_cu/timings.json" "$out/timings-anh-cu.json"
"$py" "$do_moc" "$job_anh_cu" --frames "$khung_anh_cu" | tee "$out/moc-anh-cu.txt"
for i in 01 02 03 04 05 06; do
  cmp "$src/scene_$i/image.png" "$job_anh_cu/scene_$i/image.png"
  cmp "$src/scene_$i/regions.json" "$job_anh_cu/scene_$i/regions.json"
done
stat -f '%N %m %i %z' "$job_anh_cu"/scene_*/scene.mp4 "$job_anh_cu"/scene_*/build.json \
  "$job_anh_cu/final.mp4" "$job_anh_cu/final.json" > "$out/dau-truoc-chay-lai.txt"
{ time "$py" "$cli" "GD5 giữ ảnh cũ" --job "$job_anh_cu"; } 2>&1 | tee "$out/chay-lai.log"
cp "$job_anh_cu/timings.json" "$out/timings-chay-lai.json"
stat -f '%N %m %i %z' "$job_anh_cu"/scene_*/scene.mp4 "$job_anh_cu"/scene_*/build.json \
  "$job_anh_cu/final.mp4" "$job_anh_cu/final.json" > "$out/dau-sau-chay-lai.txt"
diff -u "$out/dau-truoc-chay-lai.txt" "$out/dau-sau-chay-lai.txt"
/bin/cp -Rp "$job_anh_cu" "$job_anh_moi"
mkdir "$anh_goc_l4"
for i in 02 05 06; do
  mv "$job_anh_moi/scene_$i/image.png" "$anh_goc_l4/scene_$i.png"
done
"$py" "$cli" "GD5 thử ảnh mới" --job "$job_anh_moi" --seeds 2 2>&1 | tee "$out/dung-anh-moi.log"
"$py" "$do_moc" "$job_anh_moi" --frames "$khung_anh_moi" | tee "$out/moc-anh-moi.txt"
for i in 01 03 04; do
  cmp "$job_anh_cu/scene_$i/image.png" "$job_anh_moi/scene_$i/image.png"
  cmp "$job_anh_cu/scene_$i/build.json" "$job_anh_moi/scene_$i/build.json"
done
printf '%s\n' "$out"
```

Ghi kết quả theo NT-# từ log, `timings-*.json`, `moc-*.txt`, ảnh `khung-*` và `anh-moi/scene_{02,05,06}/gen/scores.json`. Xem khung đầu và đoạn chuyển cảnh khi so `gd5-mau/final.mp4` với `anh-cu/final.mp4`. Xem ba cảnh L4 trong `anh-moi/final.mp4` và đưa video này cho người dùng.

### Lượt 3 · Codex sửa R1 · 2026-12-09

- SHA review đầu lượt · `28c30b1283d60bf78df5fdf88602d3d13154e6ce`. Mặc định tắt tay, bỏ travel và outro. Dành thời gian cho chữ viết sau vật thể khi cue đến sớm. Dấu dựng v4 lưu `show_hand`.
- Pytest offline **148 đạt**. `git diff --check` sạch. Đo lịch mới từ dữ liệu đã lưu của `anh-moi`: 13 vật đều có mốc chạm, độ lệch −0,213 đến 0,000 s. Cảnh 1, 2, 6 ghi riêng theo CUE_GAP. Đây là số đo lịch, lần dựng media mới chờ M1.
- NT-2 theo R1: xem cảnh đầu, chuyển cảnh và khung cuối để xác nhận tay đã biến mất và hình đủ nét. Kiểm chữ hiện dần khi phát video. NT-4 vẫn theo kết quả lượt 2.

#### Lệnh M1 lượt 3

<!-- gd5-r1-m1 -->
```bash
set -euo pipefail
root=/Users/hbm/Claude/Projects/whiteboard-video
cd /Users/hbm/Claude/Projects/whiteboard-video-gd5
py="$root/.venv/bin/python"
src="$root/jobs/gd5-nghiem-thu.hPU8te/anh-moi"
out="$(mktemp -d "$root/jobs/gd5-bo-tay.XXXXXX")"
job="$out/anh-moi"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
git rev-parse HEAD
/bin/cp -Rp "$src" "$job"
files=("$job"/scene_*/scene.mp4 "$job"/scene_*/build.json "$job/final.mp4" "$job/final.json")
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-truoc.txt"

"$py" make_video.py "GD5 bỏ tay" --job "$job" 2>&1 | tee "$out/dung.log"
cp "$job/timings.json" "$out/timings-dung.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-dung.txt"
awk 'NR==FNR {old[FNR]=$0; next} $0==old[FNR] {print "Chưa đổi:", $0; bad=1} END {exit bad}' \
  "$out/stat-truoc.txt" "$out/stat-dung.txt"
for d in "$job"/scene_*; do
  cmp "$src/${d##*/}/image.png" "$d/image.png"
done

{ time "$py" make_video.py "GD5 bỏ tay" --job "$job"; } 2>&1 | tee "$out/chay-lai.log"
cp "$job/timings.json" "$out/timings-chay-lai.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-chay-lai.txt"
diff -u "$out/stat-dung.txt" "$out/stat-chay-lai.txt"
"$py" - "$out" "$job" <<'PYM1'
import json
import sys
from pathlib import Path

out, job = map(Path, sys.argv[1:])
first = json.loads((out / "timings-dung.json").read_text())
again = json.loads((out / "timings-chay-lai.json").read_text())
marks = list(job.glob("scene_*/build.json"))
assert len(first["scenes"]) == len(again["scenes"]) == len(marks) == 6
assert first["steps"]["render"] > 0 and again["steps"]["render"] == 0
assert all(row["render"]["reason"] == "Cảnh thiếu hoặc cũ" for row in first["scenes"].values())
assert all(row["render"]["reason"] == "Cảnh hợp lệ" for row in again["scenes"].values())
assert again["final"]["reason"] == "Final hợp lệ" and again["seconds"] <= 60
for mark in marks:
    settings = json.loads(mark.read_text())["inputs"]["render"]
    assert settings["version"] == 4 and settings["show_hand"] is False, mark
PYM1
"$py" tools/gd5_moc_cham.py "$job" --frames "$out/khung" | tee "$out/moc-cham.txt"
if rg -n 'LỖI L[13]' "$out/moc-cham.txt"; then
  exit 1
fi
printf 'Video: %s\nBằng chứng: %s\n' "$job/final.mp4" "$out"
```

### Lượt 4 · Claude kiểm R1 · 2026-12-09

- SHA đã kiểm · `280c7f96b8b062bf20952e883b2069ae6149ba9b`. Khối M1 lượt 3 chạy đạt (`jobs/gd5-bo-tay.L3nzZi/`): dựng lại 6 cảnh một lần (25 s), chạy lại 0,629 s, stat không đổi, dấu render v4 `show_hand: false`, bảng đo không có LỖI. Lệnh `rg` không có trên máy nên bước kiểm `LỖI L[13]` bị bỏ qua; Claude kiểm bằng `grep -c LỖI` = 0.
- Khung cảnh 1 và 3: không tay, nét và chữ hiện dần, khung cuối đủ hình. R1 đóng.
- Người dùng xem video và mở R2 (mục 5).

### Lượt 5 · Codex sửa R2 · 2026-12-09

- SHA đầu lượt · `6068189b8cab47510765d2b21f85e254aada709d`. Khi hơn nửa khung nhỏ nằm trong khung của vật vẽ trước và khung lớn có diện tích ít nhất gấp bốn, phần mực của khung nhỏ nối liền với mực thuộc khung lớn đi theo vật vẽ trước. Giữ cách gán cả polyline skeleton theo đa số điểm và giữ nét rời của vật nhỏ theo cue riêng. Khung cốc ở cảnh 1 chỉ lồng một phần. Ngưỡng diện tích giữ cách tách các khung lớn giao nhau như người và văn phòng ở cảnh 5.
- Nếu sau chuyển nét vật nhỏ hết đường vẽ, gộp phần còn lại của nó vào vật trước, ghi cảnh báo theo cảnh/vật/cue trong log và `timings.json`. Công cụ đo ghi **GỘP**, dùng mốc chạm của nhóm nhận và vẫn in cue gốc để thấy chênh lệch. Cue đã gộp không giới hạn thời gian của nhóm khác. Phiên bản tách nét 1 nằm trong `build.json` và `strokes.json`, làm bản cũ tách nét rồi dựng lại một lần.
- Đo trên ảnh và khung lưu của `jobs/gd5-bo-tay.L3nzZi/anh-moi`. Mỗi mảng là nhóm pixel trong `ink.png` liên thông 8 hướng. Bỏ nhãn 0. Cột cuối tính tổng số nhãn vượt quá một trên từng mảng, để thấy cả trường hợp từ ba vật còn hai. Cảnh 1 vẫn có mảng chung người/giường. Giữ phân chia ở ranh giới vật thể lớn để giường còn cue riêng.

| Cảnh | Mảng mực có ≥ 2 vật thể trước → sau | Nhãn vượt quá một trước → sau |
|---|---:|---:|
| 01 | 1 → 1 | 2 → 1 |
| 02 | 1 → 1 | 1 → 1 |
| 03 | 1 → 1 | 1 → 1 |
| 04 | 1 → 1 | 1 → 1 |
| 05 | 1 → 1 | 1 → 1 |
| 06 | 1 → 1 | 1 → 1 |

- Cảnh 1: cốc chạm 2,667 s → vẽ cùng nhóm người (nhóm bắt đầu 0,000 s, cue cốc 2,860 s). Giường giữ mốc 0,433 s. 12 vật còn lượt vẽ riêng giữ nguyên mốc, lệch −0,213 đến 0,000 s so với cue.
- Bằng chứng tạm tại `/var/folders/ts/hy26t2rj62q9f1ltzjd56dfr0000gn/T/gd5-r2.BUxHxl`. `preview-truoc.png` có khung nhóm 3 quanh tay/cốc với nét vẽ cuối. `preview-sau.png` đưa các đường quanh bàn tay/cốc vào thứ tự vẽ nhóm 1, nhóm 3 rỗng vẫn giữ chỉ số. Ảnh nhãn tách riêng `nhom-1-truoc.png` thiếu bàn tay và cốc, `nhom-1-sau.png` có cả hai. Dựng riêng cảnh 1 bằng libx264 và mốc từ đã lưu, không nạp model. Khung 0,400 s (`khung-01.png`) đã có người cầm cốc, nét giường bắt đầu ở khung 0,433 s (`khung-02.png`). Lần thử dựng trực tiếp bằng VideoToolbox trong sandbox lỗi −12908. Kiểm CLI đầu–cuối và lần chạy lại chờ Claude trên M1.
- Giữ nguyên hai test chia nét cũ. Pytest offline **151 đạt**. `git diff --check` sạch.

#### Lệnh M1 lượt 5

<!-- gd5-r2-m1 -->
```bash
set -euo pipefail
root=/Users/hbm/Claude/Projects/whiteboard-video
cd /Users/hbm/Claude/Projects/whiteboard-video-gd5
py="$root/.venv/bin/python"
src="$root/jobs/gd5-bo-tay.L3nzZi/anh-moi"
out="$(mktemp -d "$root/jobs/gd5-r2.XXXXXX")"
job="$out/anh-moi"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
git rev-parse HEAD
/bin/cp -Rp "$src" "$job"
files=("$job"/scene_*/scene.mp4 "$job"/scene_*/build.json "$job"/scene_*/strokes.json "$job/final.mp4" "$job/final.json")
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-truoc.txt"
"$py" tools/gd5_moc_cham.py "$src" | tee "$out/moc-truoc.txt"

"$py" make_video.py "GD5 R2" --job "$job" 2>&1 | tee "$out/dung.log"
cp "$job/timings.json" "$out/timings-dung.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-dung.txt"
awk 'NR==FNR {old[FNR]=$0; next} $0==old[FNR] {print "Chưa đổi:", $0; bad=1} END {exit bad}' \
  "$out/stat-truoc.txt" "$out/stat-dung.txt"
for d in "$job"/scene_*; do
  cmp "$src/${d##*/}/image.png" "$d/image.png"
  cmp "$src/${d##*/}/regions.json" "$d/regions.json"
done

{ time "$py" make_video.py "GD5 R2" --job "$job"; } 2>&1 | tee "$out/chay-lai.log"
cp "$job/timings.json" "$out/timings-chay-lai.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-chay-lai.txt"
diff -u "$out/stat-dung.txt" "$out/stat-chay-lai.txt"
"$py" - "$out" "$job" <<'PYM1'
import json
import sys
from pathlib import Path
from pipeline.strokes import EXTRACTION_VERSION

out, job = map(Path, sys.argv[1:])
first = json.loads((out / "timings-dung.json").read_text())
again = json.loads((out / "timings-chay-lai.json").read_text())
marks = list(job.glob("scene_*/build.json"))
assert len(first["scenes"]) == len(again["scenes"]) == len(marks) == 6
assert first["steps"]["render"] > 0 and again["steps"]["render"] == 0
assert all(row["render"]["reason"] == "Cảnh thiếu hoặc cũ" for row in first["scenes"].values())
assert all(row["render"]["reason"] == "Cảnh hợp lệ" for row in again["scenes"].values())
assert again["final"]["reason"] == "Final hợp lệ" and again["seconds"] <= 60
assert any("đã gộp" in msg for msg in first["scenes"]["scene_01"]["render"]["warnings"])
for mark in marks:
    inputs = json.loads(mark.read_text())["inputs"]
    meta = json.loads(mark.with_name("strokes.json").read_text())
    assert inputs["strokes_version"] == meta["extraction_version"] == EXTRACTION_VERSION, mark
PYM1

"$py" tools/gd5_moc_cham.py "$job" | tee "$out/moc-sau.txt"
if grep -n 'LỖI L[13]' "$out/moc-sau.txt"; then
  exit 1
fi
grep -n 'coffee cup.*GỘP' "$out/moc-sau.txt"
for which in truoc sau; do
  d="$src/scene_01"
  if [ "$which" = sau ]; then d="$job/scene_01"; fi
  mkdir "$out/khung-$which"
  cp "$d/preview.png" "$out/preview-$which.png"
  ffmpeg -v error -i "$d/scene.mp4" -vf 'select=not(mod(n\,15))' -fps_mode vfr \
    -start_number 0 "$out/khung-$which/%03d.png"
  ffmpeg -v error -i "$d/scene.mp4" -vf 'select=eq(n\,12)+eq(n\,13)' -fps_mode vfr \
    -start_number 12 "$out/khung-$which/sat-moc-%02d.png"
done
printf 'Video: %s\nBằng chứng: %s\n' "$job/final.mp4" "$out"
```

Ảnh `000.png` là 0 s, `001.png` là 0,5 s, tiếp tục mỗi 0,5 s. So thêm hai khung sát mốc bắt đầu vẽ giường (0,400 và 0,433 s), xem cảnh 1 đến cuối và trình video cho người dùng.

### Lượt 6 · Claude kiểm R2 · 2026-12-09

- SHA đã kiểm · `df9ff2b56ab0dc49ef3757550aa35a1e19928993`. Khối M1 lượt 5 chạy đạt kỹ thuật (`jobs/gd5-r2.dcZoih/`): dựng lại 6 cảnh một lần 27 s, chạy lại 0,606 s không render, 12 vật thể có lượt riêng lệch ≤ 0,213 s, cốc cảnh 1 gộp có cảnh báo.
- Claude xem khung thật cảnh 1, 2, 4, 5 trước và sau mốc vật thứ hai: cảnh 1, 2 đạt; cảnh 4, 5 vẫn vẽ dở nhân vật. R2 mở lại (mục 5).
- Yêu cầu lượt 7: quy tắc tổng quát hơn cho khung chồng nhau (không chỉ khung con < 1/4), ưu tiên **nhân vật/vật vẽ trước trọn vẹn tại lúc vật sau bắt đầu**; nếu không tách được thì gộp hai vật thành một lượt vẽ kèm cảnh báo (người dùng ưu tiên hình trọn hơn mốc cue riêng). Ví dụ hướng: gán theo mảng tô màu phẳng (vùng màu thuộc một vật, nét viền kề vùng màu đi theo vùng đó, nét không kề vùng màu nào theo khung nhỏ nhất), hoặc tương đương. Phép đo mới trong `tools/gd5_moc_cham.py` phải bắt được lỗi cảnh 4, 5 hiện tại (ví dụ: vùng màu phẳng hoặc mảng mực có phần thuộc vật A và phần thuộc vật B), và công cụ xuất khung ngay trước mốc chạm của mỗi vật thứ 2 trở đi ở mọi cảnh để Claude xem.

### Lượt 7 · Codex sửa R2 mở lại · 2026-12-09

- SHA nhận lượt · `ee4cf9dd2d5ace4c252198cd6d9d6b5dcc1b113e`. Tách nét v2 dùng phần riêng trong khung chồng để gán cả mảng màu. Nét skeleton kề chủ yếu với mảng bị gán chéo đi theo mảng. Khi khung nhận nhầm mảng đáng kể và thiếu mảng màu riêng để phân biệt, gộp về lượt vẽ sớm hơn và báo L3 mất cue riêng. Giữ xử lý nét liền của lượt 5 cho khung con.
- So ảnh gốc lưu bởi Claude và ảnh do Codex tách, dựng với lịch thật từ `words.json` và độ dài `voice.wav`, bằng libx264 trong TMPDIR. Job nguồn chỉ được đọc, không nạp model. Lưới `doi-chieu.png` trong `gd5-r2b.IU7sDV` gồm khung trước, khung sau và preview, theo hàng 1, 2, 4, 5.
- Cảnh 1 ở 0,400 s vẫn có người đủ tay và cốc, giường bắt đầu ở 0,433 s. Cảnh 2 giữ nguyên khung trước đồng hồ ở 1,000 s. Cảnh 4 ở 3,033 s mất mẩu tay/áo vẽ sớm, giường vẫn có lượt riêng và người bắt đầu ở 3,067 s. Cảnh 5 vẽ một nhóm từ 0,667 s, viền hai chân và văn phòng đã hiện ở khung trước cue cũ của văn phòng (3,100 s), màu quần hoàn tất sau đó.
- Đo bằng `tools/gd5_moc_cham.py`. Mảng sai nhãn là mảng màu liền có đủ pixel nằm riêng trong một khung chồng nhưng có pixel mang nhãn khác với chủ của mảng. Khi đã gộp, so theo nhóm thực tế. Thước đo này kiểm tra tính nhất quán theo khung và bổ sung cho việc xem khung hình. Tất cả 11 vật có lượt riêng sau sửa lệch tuyệt đối ≤ 0,213 s, kể cả các ca ghi riêng CUE_GAP.

| Cảnh | Mảng màu sai nhãn trước → sau | Pixel màu sai nhãn trước → sau | Mảng mực bị chia trước → sau | Mốc chạm vật 2 trước → sau (s) |
| --- | ---: | ---: | ---: | --- |
| 1 | 0 → 0 | 0 → 0 | 1 → 1 | 0,433 → 0,433 |
| 2 | 0 → 0 | 0 → 0 | 1 → 1 | 1,033 → 1,033 |
| 3 | 0 → 0 | 0 → 0 | 1 → 1 | 3,000 → 3,000 |
| 4 | 2 → 0 | 4.021 → 0 | 1 → 1 | 3,067 → 3,067 |
| 5 | 1 → 0 | 51.090 → 0 | 1 → 0 | 2,933 → gộp, chạm theo nhóm 1 ở 0,667 |
| 6 | 0 → 0 | 0 → 0 | 1 → 1 | 1,567 → 1,567 |

- Kiểm dựng lại trong sandbox với bản sao `gd5-r2b-m1.014iJ0` ở TMPDIR. Lệnh M1 nguyên bản dừng khi khởi tạo MLX để căn lời. Bản kiểm dùng `words.json` đã lưu, chạy worker trong cùng tiến trình và dùng libx264. Dựng lại cả 6 cảnh và final trong 15,76 s; lần hai 0,572 s theo `time`, render 0 s, giữ nguyên dấu và video. Claude chạy khối dưới đây với Whisper trên M1.
- Pytest offline 152 đạt (gồm ca hồi quy khung chồng lớn). `git diff --check` sạch.

#### Lệnh M1 lượt 7

<!-- gd5-r2b-m1 -->
```bash
set -euo pipefail
root=/Users/hbm/Claude/Projects/whiteboard-video
cd /Users/hbm/Claude/Projects/whiteboard-video-gd5
py="$root/.venv/bin/python"
src="$root/jobs/gd5-r2.dcZoih/anh-moi"
out="$(mktemp -d "$root/jobs/gd5-r2b.XXXXXX")"
job="$out/anh-moi"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
git rev-parse HEAD
/bin/cp -Rp "$src" "$job"
files=("$job"/scene_*/scene.mp4 "$job"/scene_*/build.json "$job"/scene_*/strokes.json "$job/final.mp4" "$job/final.json")
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-truoc.txt"
"$py" tools/gd5_moc_cham.py "$src" --frames "$out/khung-truoc" | tee "$out/moc-truoc.txt"

"$py" make_video.py "GD5 R2 lượt 7" --job "$job" 2>&1 | tee "$out/dung.log"
cp "$job/timings.json" "$out/timings-dung.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-dung.txt"
awk 'NR==FNR {old[FNR]=$0; next} $0==old[FNR] {print "Chưa đổi:", $0; bad=1} END {exit bad}' \
  "$out/stat-truoc.txt" "$out/stat-dung.txt"
for d in "$job"/scene_*; do
  cmp "$src/${d##*/}/image.png" "$d/image.png"
  cmp "$src/${d##*/}/regions.json" "$d/regions.json"
done

{ time "$py" make_video.py "GD5 R2 lượt 7" --job "$job"; } 2>&1 | tee "$out/chay-lai.log"
cp "$job/timings.json" "$out/timings-chay-lai.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-chay-lai.txt"
diff -u "$out/stat-dung.txt" "$out/stat-chay-lai.txt"
"$py" - "$out" "$job" <<'PYM1'
import json
import sys
from pathlib import Path
from pipeline.strokes import EXTRACTION_VERSION

out, job = map(Path, sys.argv[1:])
first = json.loads((out / "timings-dung.json").read_text())
again = json.loads((out / "timings-chay-lai.json").read_text())
marks = list(job.glob("scene_*/build.json"))
assert len(first["scenes"]) == len(again["scenes"]) == len(marks) == 6
assert first["steps"]["render"] > 0 and again["steps"]["render"] == 0
assert all(row["render"]["reason"] == "Cảnh thiếu hoặc cũ" for row in first["scenes"].values())
assert all(row["render"]["reason"] == "Cảnh hợp lệ" for row in again["scenes"].values())
assert again["final"]["reason"] == "Final hợp lệ" and again["seconds"] <= 60
for name in ("scene_01", "scene_05"):
    assert any("đã gộp" in msg for msg in first["scenes"][name]["render"]["warnings"]), name
for mark in marks:
    inputs = json.loads(mark.read_text())["inputs"]
    meta = json.loads(mark.with_name("strokes.json").read_text())
    assert inputs["strokes_version"] == meta["extraction_version"] == EXTRACTION_VERSION, mark
PYM1

"$py" tools/gd5_moc_cham.py "$job" --frames "$out/khung-sau" | tee "$out/moc-sau.txt"
if grep -n 'LỖI L[13]' "$out/moc-sau.txt"; then
  exit 1
fi
grep -nE 'coffee cup.*GỘP|office.*GỘP' "$out/moc-sau.txt"
for d in "$job"/scene_*; do
  cp "$d/preview.png" "$out/khung-sau/${d##*/}_preview.png"
done
printf 'Video: %s\nBằng chứng: %s\n' "$job/final.mp4" "$out"
```

Mở `scene_*_truoc_cham_*.png` để xem khung ngay trước lượt vẽ riêng của vật thứ hai trở đi. Với vật đã gộp, công cụ ghi rõ lý do và xuất `*_gop_truoc_cue_*.png` để đối chiếu tại cue gốc. Xem thêm preview và khung cuối ở cảnh 5 để thấy màu quần đã tô xong.

### Lượt 8 · Claude kiểm R2 · 2026-12-09

- SHA đã kiểm · `28db7596c4936c35fa8908b07dc2a6fb2880a025`. Khối M1 lượt 7 đạt kỹ thuật (`jobs/gd5-r2b.ZxDm6Y/`): dựng lại 27 s, chạy lại 0,633 s không render, 11 vật có lượt riêng lệch ≤ 0,213 s, cảnh 1 và 5 gộp có cảnh báo, mảng màu sai nhãn 0 ở 6 cảnh.
- Claude xem khung cảnh 1, 3, 4, 5, 6: cảnh 3 còn thiếu viền não khi bóng đèn bắt đầu. R2 mở lại lần 2.
- Yêu cầu lượt 9: nét viền nằm trong vùng chồng giữa hai khung, kề mảng màu của vật A và không kề mảng màu của vật B, phải thuộc A (áp cho mọi nét trong vùng chồng, không chỉ mảng đổi nhãn). Nét kề cả hai thì theo vật vẽ trước. Thêm phép đo: số pixel nét viền thuộc vật B mà chỉ kề mảng màu của vật A (theo cảnh), phải > 0 ở cảnh 3 dữ liệu `gd5-r2b` và = 0 sau sửa. Giữ kết quả cảnh 1, 2, 4, 5, 6.

### Lượt 9 · Codex sửa R2 mở lại lần 2 · 2026-12-09

- SHA nhận lượt · `8d9d4f8a664d38f2c7da7c55061971a93cfa818f`. Tách nét v3 dùng nhãn màu sau khi gộp. Từ mảng màu, xét pixel mực liền theo 8 hướng trong khoảng một bề rộng cọ. Bỏ đốm màu dưới 100 px khỏi căn cứ gán viền, cùng ngưỡng diện tích đang dùng để nhận mảng đáng tin. Nếu viền kề nhiều nhóm, nhóm vẽ trước nhận viền. Các đoạn sát mép chồng được nối tiếp sang phần khung riêng khi cả màu và khung cùng chỉ một chủ. Đường skeleton chia đoạn tại chỗ đổi chủ.
- Đo viền sai nhãn trong phần khung giao nhau, chỉ tính pixel kề màu của một nhóm. Giữ phép đo mảng mực, nhãn vượt quá một, mảng/pixel màu và mốc chạm.

| Cảnh | Pixel viền sai nhãn | Mảng / pixel màu sai nhãn | Mảng mực bị chia / nhãn vượt quá một | Mốc chạm vật 2 (s) |
| --- | ---: | ---: | ---: | --- |
| 1 | 185 → 0 | 0 / 0 → 0 / 0 | 1 / 1 → 1 / 1 | 0,433 → 0,433 |
| 2 | 0 → 0 | 0 / 0 → 0 / 0 | 1 / 1 → 1 / 1 | 1,033 → 1,033 |
| 3 | 2.533 → 0 | 0 / 0 → 0 / 0 | 1 / 1 → 1 / 1 | 3,000 → 3,000 |
| 4 | 1.737 → 0 | 0 / 0 → 0 / 0 | 1 / 1 → 1 / 1 | 3,067 → 3,067 |
| 5 | 0 → 0 | 0 / 0 → 0 / 0 | 0 / 0 → 0 / 0 | Gộp vào nhóm 1 ở 0,667 cả hai lần |
| 6 | 0 → 0 | 0 / 0 → 0 / 0 | 1 / 1 → 1 / 1 | 1,567 → 1,567 |

- Xem trước/sau và preview của từng cảnh tại `/private/var/folders/ts/hy26t2rj62q9f1ltzjd56dfr0000gn/T/gd5-r2c.Lka5PS/doi-chieu.png`. Lưới `s3.png` và bản phóng `brain89.png` cho thấy ở 2,967 s viền chính bên phải của não đã liền, trước khi bóng đèn bắt đầu ở 3,000 s. Viền chung phía bóng đèn hoàn tất theo lượt bóng đèn. Cảnh 1 vẫn đủ tay/cốc, cảnh 4 vẫn vẽ giường trước người và đoạn viền áo sát giường đi cùng người, cảnh 5 giữ cảnh báo gộp văn phòng. Cảnh 2, 5, 6 có ảnh nhãn, mực, màu và preview trùng bản lượt 7. Cả 11 vật có lượt riêng lệch tối đa 0,213 s.
- Bản sao trong TMPDIR dựng cả 6 cảnh và final trong 15,37 s, chạy lần hai 0,038 s, render 0 s và giữ nguyên inode, mtime và kích thước file dựng/dấu. Kiểm sandbox dùng `words.json` đã lưu, worker trong cùng tiến trình và libx264. Bản nguồn giữ nguyên. Claude chạy lệnh M1 bên dưới để xác nhận luồng CLI chuẩn.
- Pytest offline 153 đạt, gồm hồi quy viền kề màu ở khung chồng. `git diff --check` sạch.

#### Lệnh M1 lượt 9

<!-- gd5-r2c-m1 -->
```bash
set -euo pipefail
root=/Users/hbm/Claude/Projects/whiteboard-video
cd /Users/hbm/Claude/Projects/whiteboard-video-gd5
py="$root/.venv/bin/python"
src="$root/jobs/gd5-r2b.ZxDm6Y/anh-moi"
out="$(mktemp -d "$root/jobs/gd5-r2c.XXXXXX")"
job="$out/anh-moi"
export PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
git rev-parse HEAD
/bin/cp -Rp "$src" "$job"
files=("$job"/scene_*/scene.mp4 "$job"/scene_*/build.json "$job"/scene_*/strokes.json "$job/final.mp4" "$job/final.json")
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-truoc.txt"
"$py" tools/gd5_moc_cham.py "$src" --frames "$out/khung-truoc" | tee "$out/moc-truoc.txt"

"$py" make_video.py "GD5 R2 lượt 9" --job "$job" 2>&1 | tee "$out/dung.log"
cp "$job/timings.json" "$out/timings-dung.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-dung.txt"
awk 'NR==FNR {old[FNR]=$0; next} $0==old[FNR] {print "Chưa đổi:", $0; bad=1} END {exit bad}' \
  "$out/stat-truoc.txt" "$out/stat-dung.txt"
for d in "$job"/scene_*; do
  cmp "$src/${d##*/}/image.png" "$d/image.png"
  cmp "$src/${d##*/}/regions.json" "$d/regions.json"
done

{ time "$py" make_video.py "GD5 R2 lượt 9" --job "$job"; } 2>&1 | tee "$out/chay-lai.log"
cp "$job/timings.json" "$out/timings-chay-lai.json"
stat -f '%N %m %i %z' "${files[@]}" > "$out/stat-chay-lai.txt"
diff -u "$out/stat-dung.txt" "$out/stat-chay-lai.txt"
"$py" - "$out" "$job" <<'PYM1'
import json
import sys
from pathlib import Path
from pipeline.strokes import EXTRACTION_VERSION

out, job = map(Path, sys.argv[1:])
first = json.loads((out / "timings-dung.json").read_text())
again = json.loads((out / "timings-chay-lai.json").read_text())
marks = list(job.glob("scene_*/build.json"))
assert len(first["scenes"]) == len(again["scenes"]) == len(marks) == 6
assert first["steps"]["render"] > 0 and again["steps"]["render"] == 0
assert all(row["render"]["reason"] == "Cảnh thiếu hoặc cũ" for row in first["scenes"].values())
assert all(row["render"]["reason"] == "Cảnh hợp lệ" for row in again["scenes"].values())
assert again["final"]["reason"] == "Final hợp lệ" and again["seconds"] <= 60
for name in ("scene_01", "scene_05"):
    assert any("đã gộp" in msg for msg in first["scenes"][name]["render"]["warnings"]), name
for mark in marks:
    inputs = json.loads(mark.read_text())["inputs"]
    meta = json.loads(mark.with_name("strokes.json").read_text())
    assert inputs["strokes_version"] == meta["extraction_version"] == EXTRACTION_VERSION, mark
PYM1

"$py" tools/gd5_moc_cham.py "$job" --frames "$out/khung-sau" | tee "$out/moc-sau.txt"
if grep -n 'LỖI L[13]' "$out/moc-sau.txt"; then
  exit 1
fi
grep -nE 'coffee cup.*GỘP|office.*GỘP' "$out/moc-sau.txt"
for d in "$job"/scene_*; do
  cp "$d/preview.png" "$out/khung-sau/${d##*/}_preview.png"
done
awk -F ' [|] ' '/^Cảnh [|] Pixel viền sai nhãn/ {table=1; next}
  table && $1=="scene_03" && $2>0 {ok=1} END {exit !ok}' "$out/moc-truoc.txt"
awk -F ' [|] ' '/^Cảnh [|] Pixel viền sai nhãn/ {table=1; next}
  table && /^scene_/ {n++; if ($2!=0) bad=1} END {exit (n!=6 || bad)}' "$out/moc-sau.txt"
for n in 87 89 93 96 108; do
  ffmpeg -v error -y -i "$job/scene_03/scene.mp4" -vf "select=eq(n\,$n)" -frames:v 1 \
    "$out/khung-sau/scene_03_khung_$n.png"
done
printf 'Video: %s\nBằng chứng: %s\n' "$job/final.mp4" "$out"
```

Xem preview và khung `*_truoc_cham_2.png` của các cảnh có lượt riêng. Cảnh 5 dùng `*_gop_truoc_cue_2.png`. Năm khung cảnh 3 lần lượt ở 2,900 / 2,967 / 3,100 / 3,200 / 3,600 s.

### Lượt 10 · Claude nghiệm thu · 2026-12-09

- SHA nghiệm thu · `43f23d2fd56be26ff4e7eafaaa9d77b37fdc58f1`. Pytest 153 đạt, `git diff --check` sạch.
- Khối M1 lượt 9 (`jobs/gd5-r2c.xKS52j/`): dựng lại 6 cảnh một lần (dấu tách nét v3), chạy lại 0,643 s không render. Bảng đo: 11 vật có lượt riêng lệch −0,213…0,000 s; cảnh 1 `coffee cup` và cảnh 5 `office` gộp vào lượt trước có cảnh báo trong log và `timings.json`; mảng mực/mảng màu/viền sai nhãn đều 0 ngoài mảng chung người–giường (không ảnh hưởng thứ tự vẽ).
- Claude xem lưới khung `jobs/gd5-r2c.xKS52j/r2c.png` cả 6 cảnh: không tay, vật trước trọn vẹn khi vật sau bắt đầu, chữ on-screen hiện dần, khung cuối đủ hình.

| NT | Kết quả | Bằng chứng |
|---|---|---|
| NT-1 · L1 lệch ≤ 0,3 s | ĐẠT | Cảnh 1 trước/sau: 0,333 → 0,000 s và 0,713 → −0,187 s; lớn nhất 0,213 s. Hai vật gộp ghi riêng. |
| NT-2 · L2 tay | ĐẠT (đổi phạm vi theo người dùng) | R1: bỏ hẳn tay, `SHOW_HAND = False` trong dấu cảnh. |
| NT-3 · L3 thiếu nét | ĐẠT | Ảnh cũ cảnh 5 báo `office` 161 px; cảnh báo gộp cho cảnh 1, 5. |
| NT-4 · L4 ảnh | ĐẠT một phần, người dùng chấp nhận | Seed mới định vị đủ 2/2 vật ở cảnh 2, 5, 6; cảnh 5 có bàn và bảng. Ảnh cảnh 2, 6 vẫn hơi khó hiểu, người dùng để sau. |
| NT-5 · dấu và chạy lại | ĐẠT | Mỗi lần đổi lịch/tách nét job dựng lại đúng một lần; chạy lại 0,600–0,643 s, `stat` không đổi. |

- Người dùng xem `jobs/gd5-r2c.xKS52j/anh-moi/final.mp4` và chọn "Đạt, ảnh để sau". **Kết luận: ĐẠT.** Merge/push do người dùng quyết định.

## 5. Lỗi review

| Mã | Mức | Vị trí | Lỗi và bằng chứng | Trạng thái |
|---|---|---|---|---|
| R1 | CHẶN (người dùng yêu cầu, đổi phạm vi L2) | `pipeline/render.py` | Người dùng xem video sau sửa vẫn thấy bàn tay cầm bút lỗi, yêu cầu bỏ hẳn tay. Cần: mặc định không vẽ tay; nét vẫn hiện dần theo đường vẽ (bút vô hình); bỏ hoặc rút thời gian `travel` vì không còn tay di chuyển, nhưng giữ mốc chạm ≤ 0,3 s; chữ on-screen vẫn hiện dần; không còn bước `outro` đưa tay ra. Giữ khả năng bật lại tay bằng một hằng số (`render.SHOW_HAND` hoặc tương đương), không thêm cờ CLI. Hằng số và bản lịch nằm trong dấu cảnh để job cũ dựng lại đúng một lần. Cập nhật `tools/gd5_moc_cham.py`, test và khối lệnh M1 (dựng lại bản sao của `jobs/gd5-nghiem-thu.hPU8te/anh-moi` để giữ ảnh mới). | ĐÓNG (Claude 2026-12-09: M1 `jobs/gd5-bo-tay.L3nzZi`, không còn tay, nét và chữ hiện dần, 13 vật thể lệch ≤ 0,213 s, chạy lại 0,629 s không render; người dùng không phản đối bỏ tay) |
| R2 | CHẶN (người dùng) | `pipeline/strokes.py` (chia nét theo khung, "khung nhỏ thắng khi chồng"), `pipeline/render.py` | Người dùng xem bản bỏ tay: "vẽ xong 1 nhân vật rồi mới được vẽ nhân vật khác, ngay ở giây thứ 2, đang vẽ dở 1 người cầm ly cafe mà k vẽ hết nên người k có tay và k có cafe, vẽ xong cái giường r mới vẽ lại tới tay người". Claude xem khung cảnh 1 ở 1,0/2,0 s: người thiếu cẳng tay và bàn tay vì các nét đó nằm trong khung `coffee cup` (khung nhỏ nằm trong khung người) nên thuộc vật thể 3, chỉ hiện ở 2,67 s sau khi vẽ giường. Cần: vật thể đang vẽ phải trọn vẹn trước khi sang vật thể khác — phần cơ thể nhân vật (tay, chân, đầu) không bị tách sang vật thể sau. Codex chọn cách (ví dụ: khung lồng trong khung của vật vẽ trước thì nét/mảng mực nối liền với phần ngoài khung thuộc vật lớn, chỉ phần tách rời mới thuộc vật nhỏ; hoặc gộp vật nhỏ vào vật lớn và cảnh báo như L3 khi không tách được). Ghi lý do và tác động lên mốc cue của vật nhỏ. Thêm phép đo khách quan vào `tools/gd5_moc_cham.py`: số mảng mực liền bị chia cho ≥ 2 vật thể (hoặc tương đương) theo cảnh, để Claude đo trước/sau trên 6 cảnh. Lưu ý PROGRESS: nới khung 2% từng làm tệ hơn; chia theo cả nét skeleton là quyết định cũ — nếu đổi phải giữ test cũ hoặc ghi lý do. Phiên bản tách nét phải vào dấu để `strokes.json` tạo lại. | ĐÃ SỬA (lượt 5). Khung 0,400 s có bàn tay và cốc trước giường. Mảng chung cảnh 1 giảm từ 3 xuống 2 nhãn. Có cảnh báo gộp và dấu tách nét v1. Pytest 151 đạt. Chờ Claude nghiệm thu M1. **MỞ LẠI (Claude 2026-12-09, SHA `df9ff2b`)**: M1 `jobs/gd5-r2.dcZoih` — cảnh 1 đạt (0,42 s người đủ tay cầm cốc, cốc gộp vào người). Cảnh 5 vẫn lỗi: khung `office` (bàn + bảng) chồng lên chân người nên chân/quần xanh thuộc vật 2; ở 1,5 s và 2,5 s người thiếu chân, 3,5 s mới đủ; ngược lại khung bảng trắng hiện cùng người từ 1,5 s. Cảnh 4: một mẩu cánh tay/da người hiện cùng giường ở 1,6–3,05 s trước khi vẽ người. Lưới khung `jobs/gd5-r2.dcZoih/khung-claude-r2.png` (hàng: cảnh 1, 2, 4, 5). Quy tắc lượt 5 chỉ bắt khung con nhỏ hơn 1/4 khung cha nên không áp dụng cho cảnh 4, 5. Phép đo "mảng mực bị chia" không phát hiện lỗi này (cả 6 cảnh = 1 trước và sau). **ĐÃ SỬA (lượt 7)**: tách nét v2. Cảnh 4 giữ giường riêng, mảng màu sai nhãn 2 → 0 (4.021 px → 0), khung 3,033 s hết mẩu tay/áo. Cảnh 5 gộp văn phòng về người và báo mất cue riêng, mảng màu sai nhãn 1 → 0 (51.090 px → 0). Cảnh 1 giữ đủ tay và cốc ở 0,400 s. 152 pytest đạt. Chờ Claude kiểm M1 theo mục 4. **MỞ LẠI lần 2 (Claude 2026-12-09, SHA `28db759`)**: M1 `jobs/gd5-r2b.ZxDm6Y` — cảnh 1, 2, 4, 5, 6 đạt (cảnh 5 gộp người + văn phòng, có cảnh báo). Cảnh 3 còn: viền phải của `brain icon` nằm trong khung `light bulb` nên thuộc vật 2; ở 2,95 s và 3,1 s não đã tô màu nhưng thiếu viền phải (vệt trắng), chỉ đủ khi vẽ bóng đèn. Ảnh `jobs/gd5-r2b.ZxDm6Y/s3z.png`, lưới `r2b.png`. Phép đo mảng màu không bắt được vì lỗi nằm ở nét viền, không ở mảng màu. **ĐÃ SỬA (lượt 9)**. Tách nét v3 đưa viền chính về não trước khi bóng đèn bắt đầu. Cảnh 3: 2.533 → 0 px viền sai nhãn, mốc bóng đèn 3,000 s. Xem khung 2,967 s và bảng cả 6 cảnh ở mục 4. Pytest 153 đạt. Chờ Claude nghiệm thu M1. **ĐÓNG (Claude 2026-12-09, SHA `43f23d2`)**: M1 `jobs/gd5-r2c.xKS52j` — xem khung cả 6 cảnh trước/sau mốc vật 2 (`r2c.png`): mọi vật vẽ trước trọn vẹn khi vật sau bắt đầu; viền não cảnh 3 liền trước bóng đèn. Phép đo viền sai nhãn 0 ở 6 cảnh. Người dùng xem video và chọn "Đạt, ảnh để sau". |

### Lượt 2 · Claude review + đo M1 · 2026-12-09

- SHA đã review · `66fa477b0a6c5e168a09ecd09e7931cdc3a81736`. Chạy nguyên khối lệnh mục 4 trên M1, thư mục `/Users/hbm/Claude/Projects/whiteboard-video/jobs/gd5-nghiem-thu.hPU8te/`. Pytest 147 đạt.
- **NT-1 ĐẠT.** Bảng `moc-anh-cu.txt`: mọi vật thể có nét lệch −0,213…0,000 s. Cảnh 1 trước/sau: "Bạn có biết" 0,333 → 0,000 s, "ngủ trưa" 0,713 → −0,187 s. Claude xem khung thật cảnh 1 ở 0,2/0,43/0,8/1,5/2,7/3,6 s: người hiện trong ~0,43 s, chữ on-screen viết cuối cảnh, khung cuối đủ hình.
- **NT-2 ĐẠT về kỹ thuật.** Khung 0 của cả 6 cảnh: ngòi ở nét đầu, không còn tay bay từ ngoài khung.
- **NT-3 ĐẠT.** Log và `timings-anh-cu.json` có `scene_05: office (cue 'thấy sự khác biệt', 161 px mực): thiếu nét …`.
- **NT-4 một phần.** Seed mới cả 3 cảnh định vị đủ 2/2 vật thể. Cảnh 5 có bàn và bảng, `office` chạm 2,933 s (ĐẠT). Cảnh 2 và 6 vẫn hơi khó hiểu theo mắt Claude.
- **NT-5 ĐẠT.** Dựng giữ ảnh cũ rebuild đúng một lần (dấu render v3). Chạy lại không đổi 0,600 s, `stat` của `scene.mp4`/`build.json`/`final.*` không đổi. Cảnh 1, 3, 4 của bản ảnh mới giữ nguyên ảnh và `build.json`.
- Người dùng xem `anh-moi/final.mp4`: "Cái tay cầm bút có vẻ vẫn bị lỗi, hãy nghĩ xem có cách nào bỏ hẳn cái tay đi để có 1 bản tốt hơn". Mở R1.

### Việc giao Codex lượt 3

- Sửa R1. Giữ nguyên các phần còn lại của lượt 1.
