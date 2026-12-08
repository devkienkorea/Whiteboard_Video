---
name: plan-implement-review
description: Dùng khi người dùng giao Codex lên kế hoạch rồi Claude triển khai, hoặc yêu cầu tiếp tục một lượt bàn giao, review hay nghiệm thu theo hồ sơ docs/NN-*.md của whiteboard-video.
---

# Codex lên kế hoạch → Claude làm → Codex nghiệm thu

Dùng một hồ sơ `docs/NN-<tên>.md` theo [mẫu](MAU.md). Khi người dùng giao Claude điều phối, dùng mục [Claude điều phối](#claude-điều-phối) để chuyển lượt. Với lượt thủ công, dùng khối bàn giao. Agent nhận lượt mở đúng worktree, xem `git status --short`, đối chiếu SHA và đọc mục 0 trước khi sửa. Ghi lại quyết định cần chia sẻ ngay trong hồ sơ.

1. **Codex mở việc và lên plan.** Chọn số `NN` chưa dùng trong `docs/` ở các worktree. Tạo worktree từ `main` trên nhánh `claude/<tên>`, ví dụ `git worktree add -b claude/<tên> ../whiteboard-video-<tên> main`. Ghi SHA gốc và lời giao việc, đối chiếu phần pipeline liên quan, đưa câu hỏi còn mở cho người dùng. Viết phạm vi, test và tiêu chí NT-#. Chốt phiên bản plan bằng commit local trong phạm vi lượt khi được phép, rồi gửi SHA cho người dùng duyệt. Nếu quyền Git đang chặn, ghi rõ plan còn là bản nháp để có thể tiếp tục rà yêu cầu.
2. **Người dùng duyệt plan.** Ghi ngày, lời duyệt và SHA trong mục 3. Claude bắt đầu khi mục kế hoạch hiện tại khớp bản được duyệt. Thay đổi phạm vi cần cập nhật kế hoạch và duyệt phiên bản mới.
3. **Claude làm và test.** Làm theo plan, ghi lệnh, kết quả, job thử và SHA code đã kiểm. Cập nhật `PROGRESS.md` và mục 0 của hồ sơ. Bàn giao SHA chốt lượt trong báo cáo. Dùng dữ liệu thử riêng cho lần chạy có sinh file. Tạo môi trường 3.11 của worktree theo README khi cần và kiểm đường dẫn model trước khi chạy bước nặng.
4. **Codex review.** So diff SHA gốc → SHA bàn giao ở lượt đầu, hoặc SHA đã review → SHA bàn giao ở lượt sau. Lượt sửa kiểm từng R# cũ và xem toàn bộ phần thay đổi tác động tới plan. Chạy lại test cần thiết tại SHA được xét. Codex chỉ sửa hồ sơ `docs/NN-<tên>.md` và ghi tiến độ theo AGENTS.md trong lượt plan/review, Claude giữ phần triển khai. Với mỗi lỗi, ghi mức CHẶN, NÊN SỬA hoặc GÓP Ý, vị trí, bằng chứng và trạng thái. Chỉ định từng R# giao Claude sửa.
5. **Claude sửa và bàn giao lại.** Ghi `ĐÃ SỬA` kèm bằng chứng hoặc `KHÔNG SỬA` kèm lý do, rồi chạy lại test. Chỉ Codex đóng hoặc mở lại R#. Việc cần quyết định phạm vi ghi `CẦN USER`, kèm câu hỏi trong hồ sơ. Người dùng có thể duyệt hoãn lỗi NÊN SỬA.
6. **Codex nghiệm thu.** Ghi SHA nghiệm thu, kết quả từng NT-# và kết quả `.venv/bin/python -m pytest -q`. Với thay đổi UI hoặc video, ghi bước thử và đường dẫn ảnh, log hoặc video theo plan. Kết luận ĐẠT khi các NT-# đạt, lỗi CHẶN đã đóng và lỗi NÊN SỬA đã đóng hoặc có chấp thuận hoãn. Báo người dùng quyết định merge/push.

Một agent giữ lượt tại một thời điểm. Khi người dùng giao việc theo quy trình này, agent đang giữ lượt được commit local cuối lượt trên nhánh `claude/<tên>`. Codex chỉ commit hồ sơ và phần tiến độ của việc đó. Claude commit phần triển khai, test, hồ sơ và tiến độ thuộc plan đã duyệt. Quyền bàn giao áp dụng cho nhánh tính năng. Merge và push do người dùng quyết định. Khi gửi bản chưa commit, ghi SHA HEAD, diff cần xem và danh sách file mới. Mỗi khối bàn giao ghi SHA cuối lượt sau khi commit, vì hồ sơ trong commit chỉ có thể ghi các SHA đã có trước đó.

## Claude điều phối

Claude giữ worktree tính năng và hồ sơ. Sau khi commit brief hoặc bản bàn giao, đứng trong worktree gọi script bằng interpreter của repo gốc. Worktree không có `.venv` vì thư mục này bị gitignore, còn script chỉ dùng thư viện chuẩn.

```bash
/Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python tools/codex_handoff.py plan docs/01-<ten>.md <SHA-goc> <SHA-brief>
/Users/hbm/Claude/Projects/whiteboard-video/.venv/bin/python tools/codex_handoff.py review docs/01-<ten>.md <SHA-goc> <SHA-ban-giao> --approved-plan <SHA-plan-da-duyet>
```

- **Plan.** Chép đề xuất Codex vào mục 2, đưa các câu hỏi còn mở cho người dùng. Commit kế hoạch rồi dừng để người dùng duyệt đúng SHA. Ghi lời duyệt và SHA đủ 40 ký tự vào mục 3, rồi kiểm mục 2 còn khớp bản đã duyệt trước khi triển khai và bàn giao.
- **Review.** Luôn gửi SHA gốc và SHA bàn giao để Codex thấy toàn bộ tính năng. Hồ sơ ghi SHA lượt trước, trạng thái R# và bằng chứng kiểm của Claude để Codex xét lại đúng lỗi. Chép nguyên quyết định review vào hồ sơ, kèm hai SHA, test, số giây, token từ JSON nếu có và số lần người dùng cần can thiệp. Lưu stdout thành JSON **ngoài repo** nếu cần đối chiếu. Claude dựa vào quyết định của Codex để sửa rồi gọi lại, hoặc báo người dùng khi cần quyết định phạm vi hay merge/push.
- **Cô lập.** Script tạo repo tạm ở đúng SHA và chạy Codex CLI với sandbox `workspace-write`: Codex chỉ ghi được vào snapshot tạm và thư mục tạm (để pytest chạy), không có mạng. Snapshot chỉ có dữ liệu đã commit, nên những kiểm tra cần Gradio, model hoặc media chạy ở worktree Claude với job thử riêng. Codex phân biệt kết quả tự kiểm và bằng chứng Claude cung cấp. Nếu còn thiếu bằng chứng nghiệm thu, dùng lượt Codex thủ công với môi trường test riêng. Whiteboard-video lưu trạng thái bằng file trong `jobs/`.
- **Lượt lỗi.** Giữ hồ sơ và trạng thái R# như trước lượt gọi. Ghi lỗi, dùng lại cùng SHA sau khi xử lý nguyên nhân hoặc chuyển sang bàn giao thủ công. Bản JSON là bằng chứng cho hồ sơ, còn hồ sơ trong Git giữ trạng thái chính thức.

## Báo cáo bàn giao

```
[Gửi <Claude|Codex>] <tên việc> · <ngày>
Hồ sơ và lượt: <docs/NN-… hoặc việc lẻ> · <bước/lượt>
Nhánh / worktree: <nhánh> · <đường dẫn đầy đủ>
SHA và diff: <gốc, SHA đã test/review, SHA bàn giao hoặc HEAD + danh sách thay đổi>
Đã làm / kết luận: <file chính, quyết định, R# hoặc NT# liên quan>
Test: <lệnh, số đạt/bỏ qua/hỏng, lý do ca chưa chạy>
Bằng chứng: <job thử, log, ảnh, video hoặc bước thử UI nếu áp dụng>
Còn mở: <câu hỏi, mã lỗi hoặc việc chờ đồng bộ>
Việc tiếp theo: <ai làm, làm gì, điều kiện bắt đầu>
```
