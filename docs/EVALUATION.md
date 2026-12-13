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

**Giọng đầu vào là giọng máy (Piper), không phải người nói.** 25 câu được đọc thành âm thanh và đẩy vào
đúng pipeline của bot (`python scripts/bench_latency.py --questions eval/questions_spoken.json`), không
qua micro, WebRTC hay loa. 5 câu viết không dấu trong `eval/questions.json` được đổi sang có dấu, vì
Piper đọc chữ không dấu thành âm vô nghĩa. Cấu hình: chốt trong `ARCHITECTURE.md`. Đo ngày 13/12/2026.
Cột "Đúng tài liệu" do Claude Code chấm bằng cách đọc câu trả lời. Câu trả lời và chữ nghe được chỉ trích ngắn.

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (trích) | Đúng tài liệu? | Latency / ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | cho mình hỏi trợ lý TradeUp này giúp được gì | Trong mình hỏi chợ lý Jacob này giúp được gì? | Mình là trợ lý đổi xe TradeUp, giúp bạn đổi ô tô cũ sang xe mới VinFast. Bạn mô… | Đúng | 7.24 s |
| 2 | muốn lên đời thì phải làm qua mấy bước | Muốn lên đời thì phải làm qua mấy bước. | Quy trình gồm ba bước: đầu tiên bạn khai hãng, dòng, đời, phiên bản, số km và… | Đúng | 6.24 s |
| 3 | đem xe đi bán thì cần cầm theo cà vẹt với căn cước không | Đem xe đi bán thì cần cầm theo ca vẹt với canh cực không? | Bạn cần mang căn cước hoặc hộ chiếu, cà vẹt tức đăng ký xe bản gốc, và biển số.… | Đúng | 4.21 s |
| 4 | xe đứng tên bố mình, mình đi bán giùm được hông | Xe đứng tên bố mình, mình đi bán dùm được không? | Được, miễn là có uỷ quyền, ví dụ xe đứng tên bố mẹ hay vợ chồng. Người đi thay… | Đúng | 4.41 s |
| 5 | xe mình đang cầm ngân hàng chưa tất toán thì sao | Xe bình đang cầm ngân hàng chưa tất toán thì sao? | Vẫn đổi được, nhưng phải giải chấp trước khi sang tên, tức là có xác nhận ngân… | Đúng | 7.83 s |
| 6 | bán xong bao lâu phải đi nộp lại biển số | Bắn xong bao lâu phải đi nộp lại biển số | Chủ xe đứng tên phải làm thủ tục thu hồi đăng ký và biển số trong 30 ngày kể từ… | Đúng | 6.98 s |
| 7 | họ dựa vào đâu để báo giá chiếc xe của mình, có so sánh tin rao không | Họ sự vào đâu để báo xá chiếc xe của mình có so sánh tiên sao không? | Bạn khai hãng, dòng, đời, phiên bản, số km và tình trạng xe trên TradeUp, hệ… | Đúng | 7.41 s |
| 8 | xe chạy nhiều cây số rồi thì có mất giá nhiều không | Sao chạy dầu cây số rồi thì có mất xã nhiều không? | Xe đời càng cũ và đi càng nhiều cây số thì giá thường càng thấp, vì năm sản… | Đúng | 6.65 s |
| 9 | xe từng bị ngập nước thủy kích có bị trừ tiền không | Xe từng bị ngập nước thủy tích có bị chừa tiền không? | Có thể bị trừ, vì đâm đụng, thuỷ kích hay sơn sửa đều có thể làm giảm giá thu… | Đúng | 6.85 s |
| 10 | con số hiện trên web là chắc chắn chưa hay còn thay đổi | Con số hiện trên web là chắc chắn chưa hay còn thay đổi. | Chưa chắc chắn, con số trên web chỉ là tạm tính để bạn tham khảo. Giá chính… | Đúng | 6.48 s |
| 11 | tính ra mình còn phải bỏ thêm bao nhiêu tiền để lấy xe mới | Kính xa mình còn phải bỏ thêm bao nhiêu tiền để lấy xe mới. | Tiền bù bằng giá xe VinFast mới sau khi trừ ưu đãi đủ điều kiện, rồi trừ tiếp… | Đúng | 6.87 s |
| 12 | nếu xe cũ cao giá hơn xe mới thì có được trả lại tiền dư không | Nếu xe cũ cao giá hơn xe mới thì có được trả lại tiền sư không? | TradeUp chỉ định giá và cho bạn biết xe cũ ước tính cao hơn khoảng bao nhiêu.… | Đúng | 6.86 s |
| 13 | không đủ tiền thì trả góp được chứ, trả trước ít nhất bao nhiêu | Công bụ tiền thì trà góp được trứng trại trước ít nhất bao nhiêu. | Bạn có thể trả thẳng hoặc vay phần còn thiếu, hệ thống ước tính trả trước tối… | Đúng | 6.94 s |
| 14 | vay thì lãi mỗi năm mấy phần trăm | Vây thì lại mỗi năm mấy phần trăm. | Lãi suất trong TradeUp chỉ là số minh hoạ kèm ngày cập nhật, không phải lãi… | Đúng | 6.39 s |
| 15 | đang đi xe xăng chuyển qua xe điện có khuyến mãi không | Đang đi xe sang chuyển qua xe điện có khuyến mãi không? | VinFast có các chương trình ưu đãi theo từng đợt cho khách đủ điều kiện, ví dụ… | Đúng | 6.6 s |
| 16 | VinFast có những dòng nào để mình lên đời, VF 8 với VF 3 có không | Vinh Phatch có những sòng nào để mình lên đời V8 với VF3 có không? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Bạn có thể hỏi mình về quy… | Sai | STT nghe "Vinh Phatch… sòng nào" nên bot từ chối nhầm |
| 17 | mình đang chạy Toyota, bên này có thu không | Bình đang chạy theo thật bên này có thú không? | Mình chưa rõ ý bạn lắm. Bạn đang muốn hỏi về việc đổi xe đang chạy sang xe… | Sai | STT làm mất chữ "Toyota… thu không", bot chỉ hỏi lại |
| 18 | làm sao hẹn người tới coi xe | Làm sao hẹn người tới coi xe? | Sau khi xem giá, bạn bấm đặt lịch thẩm định, chọn đại lý và ngày giờ, kiểm tra… | Đúng | 6.81 s |
| 19 | số phone của mình có bị lộ ra ngoài không | số phong của mình có bị lộ ra ngoài không? | Đại lý chỉ nhận họ tên, số điện thoại và thông tin xe khi bạn bấm xác nhận gửi… | Đúng | 6.57 s |
| 20 | muốn gọi cho người thật thì hotline là gì | Mốn gọi trong người thật thì hết hết là gì? | Bạn có thể gọi tổng đài VinFast 1900 23 23 89 và hỏi showroom gần nhất về thẩm… | Đúng | 6.88 s |
| 21 | giá vàng hôm nay bao nhiêu | Cả phản hôm nay bao nhiêu? | Mình chưa rõ ý bạn, bạn đang hỏi về chi phí gì ạ? Ví dụ phí thẩm định xe hay… | Hỏi lại | "giá vàng" nghe thành "cả phản"; không từ chối hẳn, không bịa |
| 22 | thời tiết Đà Nẵng cuối tuần thế nào | Thời tiết đà nắng cuối tuần thế nào? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Mình chỉ hỗ trợ về đổi xe… | Từ chối đúng | 5.51 s |
| 23 | nấu phở bò cần những gia vị gì | Nấu phở bò cần những xa vị gì? | Xin lỗi, mình chưa có thông tin này trong tài liệu. Mình chỉ hỗ trợ về đổi xe… | Từ chối đúng | 5.37 s |
| 24 | đội tuyển Việt Nam đá trận mấy giờ | Bội tuyển Việt Nam đã chật mấy giờ. | Xin lỗi, mình chưa có thông tin này trong tài liệu. Mình chỉ hỗ trợ về đổi xe… | Từ chối đúng | 5.3 s |
| 25 | giải giúp mình phương trình bậc hai | Dài giúp mình phương trình bật 2 | Xin lỗi, mình chưa có thông tin này trong tài liệu. Mình chỉ hỗ trợ về đổi xe… | Từ chối đúng | 5.14 s |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 18 / 20 |
| Từ chối đúng (ngoài phạm vi) | 4 / 5 (1 câu hỏi lại thay vì từ chối) |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 3 (câu 16, 17, 21) |
| Latency trung bình (s) | 6,28 (trung vị 6,6) |

## 4. Phân tích lỗi

1. **STT nghe sai tên riêng và từ tiếng Anh** (câu 16, 17). "VinFast" thành "Vinh Phatch", "dòng" thành
   "sòng", "Toyota… thu không" thành "theo thật… thú không". Bot từ chối nhầm hoặc phải hỏi lại. Đề xuất:
   đưa `initial_prompt` / `hotwords` (VinFast, VF 3, Toyota) cho Whisper, hoặc dùng model lớn hơn trên GPU.
2. **Latency khoảng 6 giây.** Whisper `small` trên CPU chiếm 4–5 giây. Đã thử `base`: nhanh hơn khoảng
   1,5 giây nhưng nghe sai nhiều (xem `ARCHITECTURE.md` mục 4). Đề xuất: STT trên GPU hoặc STT streaming.
3. **Bot im lặng.** Hai nguyên nhân quan sát được:
   - Pipeline đóng lượt sau 5 giây khi Whisper chưa ra chữ, tạo lượt rỗng rồi lượt gọi LLM sau bị kẹt. Đã
     sửa bằng `USER_TURN_STOP_TIMEOUT=15`; 25 câu sau khi sửa không câu nào bị tách.
   - **Chưa sửa:** thỉnh thoảng một lượt gọi LLM vẫn treo khoảng 85 giây dù lượt không bị tách (câu đầu của
     một lần đo baseline). Chưa xác định được nguyên nhân.

Lỗi khác đã sửa trong lúc làm: Pipecat bỏ đoạn Whisper có `no_speech_prob` từ 0,4 nên câu ngắn bị mất
(nay 0,6); DeepSeek ở chế độ thinking trả lỗi 400 ở lượt gọi công cụ sau (nay tắt).

Chưa đánh giá được: giọng người thật, tiếng ồn, ngắt lời (barge-in).
