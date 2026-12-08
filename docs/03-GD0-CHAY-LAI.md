# 03 · GĐ0: chạy lại nhanh và không vỡ

## 0. Trạng thái

- Nhánh / worktree · `codex/gd0-chay-lai` · `/Users/hbm/Claude/Projects/whiteboard-video-gd0`
- Bước / lượt / người giữ lượt · Lượt 1 · **Codex lập plan (mục 2) và triển khai**. Claude review sau.
- SHA gốc · `53466ae9e961bd105cc9349c5d7f4399f6325ca2` (`main`, có hồ sơ 02 đã đóng R1–R8).
- Việc tiếp theo · Codex viết mục 2, triển khai, chạy pytest, ghi lượt vào mục 4. Claude commit phần Codex làm, review, chạy đo trên job thật.

## 1. Yêu cầu

> 2026-12-08 · Người dùng: "Hãy giao việc GĐ0 đó cho Codex làm và theo dõi trạng thái sau khi xong rồi review xong rồi báo cáo lại cho tôi biết"

Phạm vi và tiêu chí lấy nguyên từ `docs/02-KE-HOACH-VIDEO-DUNG-DUOC.md`: mục 3.2 (dấu hợp lệ WAV/cảnh/final), mục 3.3 (TTS mức job, lúc này chỉ VieNeu/Piper/say) và GĐ0 nhóm A + nhóm B ở mục 4. Không làm mục 3.1 (ba lớp lời — thuộc GĐ1/GĐ2): GĐ0 dùng chuỗi đọc như hiện nay (`tts.normalize`) làm đầu vào dấu WAV.

Điểm Codex dặn ở mục 8 hồ sơ 02 phải cụ thể hoá trong plan: phép thử dừng giữa lúc thay sản phẩm và cập nhật dấu (hai lần rename riêng có thể để dấu cũ đi với file mới), kèm thử chạy lại với cấu hình trước lần gián đoạn.

Đổi vai so với skill: người dùng giao Codex triển khai. Claude review và nghiệm thu, người dùng quyết định merge.

## 2. Kế hoạch

_(Codex viết)_

## 3. Duyệt plan

- Người dùng giao làm luôn không duyệt plan riêng (lời ở mục 1). Claude review plan cùng code.

## 4. Các lượt

## 5. Lỗi review

| Mã | Mức | Vị trí và bằng chứng | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |

## 6. Nghiệm thu

| NT-# | Kết quả tại SHA | Bằng chứng |
| --- | --- | --- |
