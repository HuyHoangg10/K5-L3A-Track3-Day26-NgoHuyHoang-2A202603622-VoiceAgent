# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Ngô Huy Hoàng — 2A202603622 (làm cá nhân)
- Lớp (L3A / L3B): L3A
- Domain đã chọn: TradeUp — hỏi đáp dịch vụ đổi ô tô cũ lấy xe mới VinFast

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: <dán link Google Drive vào đây>

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Anthropic) | Đọc đề; viết `knowledge/faq.md` từ tài liệu dự án TradeUp; viết `eval/questions.json` và chỉnh cách viết FAQ để tăng retrieval; đặt persona trong `.env.example`; chạy lệnh kiểm tra; thêm STT Whisper và TTS Piper chạy trên máy kèm test; soạn tài liệu báo cáo |
| Claude Code (Anthropic) | Viết `scripts/bench_latency.py`, đo latency và chạy đánh giá bằng giọng máy, chấm câu trả lời, sửa các lỗi pipeline tìm được |
| Người nộp (không dùng AI) | Đặt API key, quay video demo, nộp bài |
