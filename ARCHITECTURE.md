# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## CP1. Baseline (knowledge base mẫu của starter)

Đo bằng `voice-agent ask` (chỉ phần tìm kiếm, offline, chưa qua giọng nói), ngưỡng `KB_MIN_SCORE=0.2`.

| Câu hỏi | Kết quả (điểm cao nhất) |
| --- | --- |
| "Voice agent là gì?" | Đúng mục, 1.00; hai mục khác cũng 1.00 |
| "Làm sao để giảm độ trễ?" | Đúng mục, 1.00 |
| "Giá vàng hôm nay bao nhiêu?" | `found=false`, đúng |
| "bot tra loi cham qua thi phai lam gi" | `found=false`, sai: cần mục "giảm độ trễ" |
| "mình nói chen ngang lúc máy đang đọc được không" | Đúng mục Barge-in nhưng chỉ 0.25, sát ngưỡng |

Vấn đề quan sát được: tìm kiếm theo từ khoá không hiểu từ đồng nghĩa ("trả lời chậm" ≠ "độ trễ"), và
câu nói dài kiểu khẩu ngữ bị kéo điểm xuống. Vì vậy knowledge base của domain mới viết heading theo
cách khách hay nói.

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
```

Domain: **TradeUp** — đổi ô tô cũ lấy xe mới VinFast. Người dùng mục tiêu: chủ xe cũ đang cân nhắc
lên đời. Agent trả lời về quy trình đổi xe, giấy tờ, cách định giá và yếu tố ảnh hưởng giá, cách tính
tiền bù và trả góp nói chung, đặt lịch thẩm định, bảo mật thông tin, mẫu VinFast và tổng đài. Agent
**không** định giá một chiếc xe cụ thể, không báo lãi suất hay mức ưu đãi cụ thể.

Transcript mỗi phiên được ghi ở `logs/transcript-<session>.jsonl` (đã git-ignore).

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Whisper `small` chạy trên máy (faster-whisper, CPU int8) | `STT_PROVIDER=whisper`, `STT_MODEL=small` | Không cần thêm key (DeepSeek không có STT), nhận tiếng Việt; đổi lại xử lý chậm trên CPU |
| LLM | DeepSeek `deepseek-chat` qua API tương thích OpenAI | `LLM_BASE_URL=https://api.deepseek.com`, `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Dùng key sẵn có, rẻ, có function calling |
| TTS | Piper chạy trên máy, giọng `vi_VN-vais1000-medium` | `TTS_PROVIDER=piper`, `TTS_SPEED=1.0` | Miễn phí, có giọng tiếng Việt, chạy được trên CPU |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Giá trị mặc định, xem so sánh ở mục 4 |
| Knowledge base | `knowledge/faq.md`, 20 mục, viết lại từ tài liệu dự án TradeUp và văn bản công khai dự án trích dẫn | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Ngưỡng 0.2: 5/5 câu ngoài phạm vi trong eval trả `found=false` |

STT và TTS chạy trên máy là hai provider thêm vào starter (`services.py`, `config.py`, test ở
`tests/test_local_speech.py`); cài bằng `pip install -e ".[local]"`. `.env.example` vẫn giữ mặc định
OpenAI. Kiểm tra không cần mic: Piper đọc câu "Đi thẩm định xe cũ thì mình cần mang theo giấy tờ gì?"
(2,7 giây âm thanh), Whisper `small` nghe lại đúng từng chữ, mất 3,4 giây ở lần gọi đầu trên CPU.

## 3. Grounding và an toàn

- System prompt (`src/voice_agent/prompts.py`) bắt buộc: trả lời tiếng Việt, tối đa 3 câu ngắn, không
  markdown; mọi câu hỏi kiến thức phải gọi `search_knowledge` trước và chỉ dùng kết quả tool.
- Chào hỏi, cảm ơn, tạm biệt thì không cần gọi tool. Câu mơ hồ hoặc nghe không rõ thì hỏi lại.
- `found=false`: tool không trả dữ liệu nào, prompt yêu cầu nói "Xin lỗi, mình chưa có thông tin này
  trong tài liệu." rồi gợi ý chủ đề khác.
- Knowledge base không chứa mức ưu đãi, lãi suất hay giá xe, nên agent không có số để đọc nhầm.
  Đây là ràng buộc bằng prompt và dữ liệu; chưa có bộ lọc đầu ra bằng code.
- Log: không ghi âm thanh, không ghi API key. Transcript chứa nguyên lời người dùng nói (kể cả thông
  tin cá nhân nếu họ đọc ra), chỉ nằm trên máy và bị git-ignore.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`) | TODO | TODO | TODO | TODO |
| 1 | TODO | TODO | TODO | TODO | TODO |
| 2 | TODO | TODO | TODO | TODO | TODO |
| 3 | TODO | TODO | TODO | TODO | TODO |

Kết luận cấu hình chốt và trade-off: TODO

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | TODO |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | TODO |
| Người dùng ngắt lời | TODO | TODO |
| Provider lỗi 401/429/timeout | TODO | TODO |
| Người dùng im lặng lâu | TODO | TODO |

## 6. Reproducibility

TODO: phiên bản Python, `pipecat-ai`, model, lệnh chạy, phần cứng/mạng khi đo latency.
