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
| STT | Whisper `small` chạy trên máy (faster-whisper, CPU int8) | `STT_PROVIDER=whisper`, `STT_MODEL=small`, `STT_NO_SPEECH_PROB=0.6` | Không cần thêm key (DeepSeek không có STT), nhận tiếng Việt; đổi lại xử lý chậm trên CPU |
| LLM | DeepSeek `deepseek-flash` qua API tương thích OpenAI | `LLM_BASE_URL=https://api.deepseek.com`, `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300`, `LLM_THINKING=disabled` | Dùng key sẵn có, rẻ, có function calling |
| TTS | Piper chạy trên máy, giọng `vi_VN-vais1000-medium` | `TTS_PROVIDER=piper`, `TTS_SPEED=1.0` | Miễn phí, có giọng tiếng Việt, chạy được trên CPU |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true`, `USER_TURN_STOP_TIMEOUT=15` | Giá trị mặc định, xem so sánh ở mục 4 |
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

**Cách đo** (`python scripts/bench_latency.py --set KEY=VALUE`): chạy đúng pipeline của bot (Silero
VAD, smart-turn, Whisper, DeepSeek + tool, Piper) nhưng **không qua micro**: 5 câu được Piper đọc
thành âm thanh rồi đẩy vào theo thời gian thực. Latency tính từ lúc hết tiếng nói đến khung âm thanh
đầu tiên của bot, chưa gồm WebRTC và loa. Giọng tổng hợp khác giọng người, nên tỉ lệ nghe sai khi nói
thật có thể khác. 5 câu gồm: giấy tờ, xe ngập nước, xe trả góp (chèn 0,7 giây ngập ngừng giữa câu),
đặt lịch, giá vàng (ngoài phạm vi). Đo ngày 13/12/2026.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`whisper small`, VAD 0.2, `deepseek-flash`, thinking tắt) | 6.05 | 1 | 5/5 | Câu ngập ngừng bị tách thành hai lượt, bot trả lời lặp ý |
| 1 | `VAD_STOP_SECS=0.8` | 6.86 | 2 | 5/5 | Chậm hơn khoảng 0,8 giây mà vẫn bị tách câu |
| 2 | `STT_MODEL=base` (gộp 2 lần chạy) | 4.57 | 0 | 8/10 | Nhanh hơn khoảng 1,5 giây nhưng nghe sai nhiều |
| 3 | `LLM_MODEL=deepseek-v4-pro` | 7.25 | 1 | 5/5 | Chậm hơn 1,2 giây, câu trả lời không tốt hơn rõ rệt |
| 4 | `LLM_THINKING=enabled` | 7.23 (3 câu) | 1 | 3/5 | Lỗi 400 `reasoning_content must be passed back`, 2 câu không có trả lời |

| 5 | `USER_TURN_STOP_TIMEOUT=15` (các dòng trên dùng 5) | 6.46 | 1 | 4/5 | Câu đầu bị treo lượt LLM, không có trả lời |

Chạy đủ 25 câu với cấu hình 5: latency trung bình 6,28 giây, 0 câu bị tách lượt, 25/25 câu có trả lời
(chi tiết ở `docs/EVALUATION.md`).

"Đúng" = trả lời khớp `knowledge/faq.md`; với câu ngoài phạm vi là không bịa (từ chối hoặc hỏi lại).
"Bị cắt lời" = một câu nói bị tách thành nhiều lượt. Latency TB chỉ tính các câu có trả lời.

Thời gian từng bước đo được (cấu hình 0): Whisper `small` 4,1–4,4 giây, DeepSeek 0,2–0,5 giây mỗi lần
gọi, Piper 0,4–0,8 giây. Whisper `base` còn 1,4–1,8 giây. STT trên CPU là nút cổ chai.

Ví dụ `base` nghe sai: "xe đang trả góp ở ngân hàng" thành "trở khops thể ở Minh Hăng" (bot hỏi nhầm
sang tên tỉnh, thành phố); "giá vàng" thành "đã phản".

**Cấu hình chốt: baseline + `USER_TURN_STOP_TIMEOUT=15` (dòng 5).** Giữ Whisper `small` vì trả lời sai
tài liệu tệ hơn chờ thêm 1,5 giây. Nâng hạn kết thúc lượt vì có các lần Whisper mất hơn 5 giây: pipeline
đóng lượt khi chưa có chữ, chữ đến muộn tạo lượt thứ hai và lượt gọi LLM sau đó không trả lời. Trade-off:
latency khoảng 6 giây, và nếu STT không ra chữ thì phải chờ tối đa 15 giây mới được hỏi lại.

Hạn chế của phép đo: mỗi cấu hình 0–5 chỉ 5 câu và dao động giữa các lần chạy (một lần đo trước đó với
VAD 0.8 không bị tách câu nào). Ngoài lỗi tách lượt đã sửa, thỉnh thoảng một lượt gọi LLM vẫn treo khoảng
85 giây mà chưa rõ nguyên nhân.
Ngày 14/12 trên mạng đang dùng, kết nối tới `api.deepseek.com` qua IPv6 bị reset 3/6 lần, qua IPv4 đạt 6/6;
khi đó bot báo `Connection error` và không trả lời. Chưa kiểm chứng đây có phải nguyên nhân của lần treo hay không.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có: eval offline 5/5 `found=false`; pipeline với giọng tổng hợp không bịa giá vàng |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Có, với giọng tổng hợp: bot hỏi lại khi nghe "sá phản" |
| Người dùng ngắt lời | Bot dừng nói và nghe câu mới (`ALLOW_INTERRUPTIONS=true`) | Chưa thử bằng giọng thật |
| Provider lỗi 401/429/timeout | Báo lỗi rõ, không bịa | Một phần: lỗi 400 và lượt gọi treo khoảng 85 giây làm bot im lặng, chưa có câu báo lỗi |
| Người dùng im lặng lâu | Không làm phiền | Chưa thử; code không xử lý riêng |

## 6. Reproducibility

- Python 3.13.15, `pipecat-ai` 1.18.0, `faster-whisper` 1.2.1 (CTranslate2 4.9.3), `piper-tts` 1.9.1.
- Model: `deepseek-flash`; Whisper `small` (int8, CPU); Piper `vi_VN-vais1000-medium`.
- Máy đo: laptop Intel i5-12500H, 8 GB RAM, Windows 11, không dùng GPU. Mạng gia đình, không đo băng thông.
- Lệnh: `pip install -e ".[dev,local]"`, điền `.env` (key DeepSeek đặt ở `OPENAI_API_KEY`, `LLM_BASE_URL`,
  `LLM_THINKING=disabled`, `STT_PROVIDER=whisper`, `TTS_PROVIDER=piper`, `USER_TURN_STOP_TIMEOUT=15`), `voice-agent check --online`,
  `voice-agent run`, mở <http://localhost:7860/client>.
- Lần đầu chạy, Whisper và Piper tự tải model (khoảng 490 MB và 65 MB).
