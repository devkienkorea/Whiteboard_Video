# whiteboard-video

Pipeline local (Mac M1 32GB) biến 1 chủ đề → video whiteboard TikTok 9:16 giọng Việt.
Cách chạy và chi tiết từng module: xem `README.md`.

## Đầu mỗi phiên
1. Đọc `PROGRESS.md` để biết đang làm tới đâu, việc tiếp theo là gì.
2. Không đọc lại toàn bộ code nếu `PROGRESS.md` đã đủ thông tin — chỉ mở file liên quan tới việc đang làm.

## Trước khi viết code
- Luôn dùng skill `andrej-karpathy-skills:karpathy-guidelines`: thay đổi tối thiểu, không thêm code/abstraction/tham số khi chưa cần, nêu rõ giả định, có tiêu chí kiểm tra được.
- Khi thiết kế tính năng mới, đổi kiến trúc, hoặc thêm module: dùng `mattpocock-skills:codebase-design` (thiết kế module sâu, giao diện, ranh giới) trước khi code. Nếu ý tưởng còn mơ hồ, dùng `mattpocock-skills:grilling` để chốt yêu cầu.

## Cuối mỗi phiên (hoặc khi xong 1 việc)
Cập nhật `PROGRESS.md`: chuyển việc đã xong sang "Đã xong" (kèm ngày), ghi quyết định quan trọng + lý do,
cập nhật "Việc tiếp theo". Viết ngắn, đủ để phiên mới đọc là làm tiếp được.

Claude đồng bộ [trang tiến độ](https://claude.ai/artifact/Y75QUxinA8UCLqAWrZL1ns) qua các tool `db_*` của `claude-artifacts`, collection `tasks`.
Đọc document và phiên bản trước khi gọi `db_write` vì người dùng có thể vừa đổi trạng thái. Truyền `if_version` khi cập nhật document hiện có, dùng chế độ `set` khi tạo mới.
Giữ schema của trang (`status` todo|doing|done, `done_at` YYYY-MM-DD, `owner` claude|ban, `phase`, `order`, `title`, `detail`).
Codex ghi các mục chờ đồng bộ vào `PROGRESS.md` để Claude xử lý lượt sau. Mã nguồn trang ở `docs/tien-do.html`.

## Làm chung Claude Code + Codex
- Đầu phiên xem `git status --short`, `git worktree list` và `git branch --list 'claude/*' 'codex/*'`. Giữ nguyên thay đổi của agent kia. Mỗi thư mục chỉ có một agent sửa tại một thời điểm.
- Dùng worktree riêng cho việc lớn hoặc chạy song song. Nhánh `claude/<tên>` dành cho Claude, `codex/<tên>` dành cho Codex. Dùng job thử riêng trong từng worktree. UI gốc dùng cổng 7860; UI thử Claude dùng 7861, Codex dùng 7862. Kiểm cổng bằng `lsof -iTCP:<cổng> -sTCP:LISTEN`; đặt `GRADIO_SERVER_PORT=<cổng>` khi chạy `.venv/bin/python ui.py`.
- Khi người dùng giao **Codex lên plan → Claude làm → Codex review/nghiệm thu**, đọc [plan-implement-review](.claude/skills/plan-implement-review/SKILL.md). Skill gốc nằm ở `.claude/skills/`; Codex dùng cùng thư mục qua `.agents/skills`.
- Khi người dùng giao **Claude điều phối**, Claude chuyển lượt Codex bằng script theo mục [Claude điều phối](.claude/skills/plan-implement-review/SKILL.md#claude-điều-phối). Người dùng vẫn duyệt kế hoạch theo SHA và quyết định merge/push.
- Cuối lượt có sửa file, review hoặc kiểm tra, gửi khối bàn giao theo mẫu trong skill để người dùng chuyển cho agent kia. Ghi quyết định, bằng chứng và việc dở trong repo để cả hai phiên có thể tiếp tục.

## Quy ước
- Python 3.11, chạy bằng `.venv/bin/python`. Comment/docstring/log bằng tiếng Việt, giống code hiện có.
- Bước nặng (LLM, sinh ảnh, TTS+whisper) phải chạy trong tiến trình con riêng (`isolated()` trong `make_video.py`) để trả RAM.
- `jobs/` và `models/` là dữ liệu, không commit.
