---
name: giong-toi
description: Dùng khi người dùng muốn lồng tiếng bằng giọng clone của chính họ, ví dụ "dùng giọng của tôi", "giọng clone", hoặc edit video tự quay bằng Remotion/HyperFrames có phần lời đọc tạo bằng giọng của họ.
---

# Lồng tiếng bằng giọng clone của người dùng

Người dùng đã nghe so sánh và chọn OmniVoice ngày 09/12/2026 vì giống giọng thật hơn VieNeu. Giọng mẫu nằm ở `assets/voices/giong-toi.wav` + `giong-toi.txt`: 7,5 giây đầu của đoạn 1. Ba bản thu gốc nằm trong `assets/voices/goc/`. Thư mục `assets/voices/` bị git bỏ qua. Không commit, upload hay gửi giọng mẫu ra dịch vụ ngoài.

## 1. Chốt lời đọc
- Lấy lời đọc của người dùng, hoặc viết nháp rồi đưa họ duyệt. Lưu thành `<job>/kich-ban.txt`. Mỗi câu kết thúc bằng `.`, `!` hoặc `?`, vì OmniVoice đọc theo từng câu.
- Giữ số và ký hiệu như `15/12`, `2%`, `quý 1 năm 2027`: bộ chuẩn hoá đã đọc đúng, và phụ đề vẫn hiện chữ gốc.
- Viết tắt, tên tiếng Anh hay tên Hàn mà đọc sai thì viết lại theo cách đọc (`GME` → `Gờ Mờ E`). Cách đọc này sẽ hiện luôn trên phụ đề. Muốn phụ đề hiện chữ gốc thì sửa `captions.json` sau bước 2.

## 2. Đọc
```bash
HF_HUB_OFFLINE=1 .venv/bin/python tools/giong_toi.py <job>/kich-ban.txt --out <job>/giong
```
- Tốc độ: khoảng 2,3 giây chạy cho mỗi giây audio, và 20 giây nạp model lúc đầu. Kịch bản 3 phút mất chừng 7 phút, nên chạy nền.
- Đầu ra: `voice.wav` (48 kHz, -16 LUFS), `words.json`, `subs.srt`, `captions.json`.
- Nếu báo khớp dưới 90% thì nghe lại `voice.wav`, tìm câu đọc sai hoặc bỏ chữ, sửa lời rồi chạy lại.
- `--speed 1.1` làm giọng nhanh hơn. Gửi `voice.wav` cho người dùng nghe trước khi dựng.

## 3. Dựng
- **Remotion:** chép `voice.wav` và `captions.json` vào `public/`. Đọc skill `remotion:remotion-captions` trước khi làm phụ đề. Dùng `<Audio src={staticFile("voice.wav")} />`, gom từ bằng `createTikTokStyleCaptions` từ `@remotion/captions`. Đặt `durationInFrames` theo độ dài `voice.wav`. Footage đặt `muted` ở những đoạn dùng giọng clone.
- **HyperFrames:** dùng skill HyperFrames local, không dùng MCP `compose`. Dùng `voice.wav` làm track audio. Lấy mốc từng từ từ `words.json` (giây) để khớp chữ và hiệu ứng.
- Khi người dùng nói trước camera, giọng clone sẽ không khớp khẩu hình. Ở những đoạn đó, giữ tiếng thật và chỉ lọc ồn, chuẩn âm lượng. Dùng giọng clone cho B-roll, đồ họa, màn hình, câu nói bổ sung, hoặc câu bị vấp mà cảnh không lộ mặt. Báo người dùng khi phải chọn giữa hai cách.
- Chuẩn âm lượng bản cuối về -14 LUFS cho TikTok. Có nhạc nền thì giảm nhạc khi có lời: `sidechaincompress` như trong `jobs/tin-chuyen-tien-2026-11/dung/dung.py`.

## Đổi giọng mẫu
Đặt `assets/voices/<ten>.wav` (≤10 giây, sạch, một người nói) kèm `<ten>.txt` ghi đúng lời trong file, rồi truyền `--voice assets/voices/<ten>.wav`. Thu mẫu mới khi người dùng thấy giọng clone không còn giống.
