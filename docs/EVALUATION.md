# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 100% (25/25)
```

Lần chạy đầu tiên của bộ 25 câu đạt 72% (18/25). Sau đó `knowledge/faq.md` được sửa heading theo các
câu trượt (thêm từ khách hay nói như "bán giùm", "hotline", "bù thêm"). Vì vậy 100% là số trên bộ câu
đã dùng để chỉnh, không phải trên bộ câu độc lập. Cả 5 câu ngoài phạm vi đều trả `found=false`.

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | TODO | TODO | TODO | TODO | TODO |

Thêm dòng cho đủ bộ câu hỏi.

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / TODO |
| Từ chối đúng (ngoài phạm vi) | TODO / TODO |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO |

## 4. Phân tích lỗi

TODO: 3 lỗi đáng chú ý nhất, nguyên nhân (STT / retrieval / prompt / TTS) và cách đã sửa
hoặc đề xuất sửa.
