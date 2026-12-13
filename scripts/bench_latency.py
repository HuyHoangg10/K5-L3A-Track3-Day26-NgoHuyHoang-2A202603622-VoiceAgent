"""Đo latency trên pipeline thật của bot, không cần micro.

Câu hỏi được Piper đọc thành âm thanh rồi đẩy vào pipeline theo thời gian thực
(VAD + smart-turn -> STT -> LLM + tool -> TTS). Latency = từ mẫu tiếng nói cuối cùng
đến khung âm thanh đầu tiên của bot; chưa gồm WebRTC và phát ra loa.

    python scripts/bench_latency.py                      # cấu hình trong .env
    python scripts/bench_latency.py --set VAD_STOP_SECS=0.8
    python scripts/bench_latency.py --questions eval/questions.json

Dấu "|" trong câu hỏi là chỗ ngập ngừng 0.7 giây (để đếm số lần bị cắt lời).
Kết quả ghi vào logs/ (git-ignore). Không lưu âm thanh.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time

import numpy as np
from dotenv import dotenv_values
from loguru import logger
from pipecat.adapters.llm.schemas.tools_schema import ToolsSchema
from pipecat.frames.frames import InputAudioRawFrame, MetricsFrame, TTSAudioRawFrame
from pipecat.metrics.metrics import ProcessingMetricsData, TTFBMetricsData
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.workers.runner import WorkerRunner

from voice_agent.config import PROJECT_ROOT, load_config
from voice_agent.knowledge import KnowledgeBase
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_llm, build_stt, build_tts, build_user_params
from voice_agent.tools import SEARCH_KNOWLEDGE, knowledge_tool_schema, make_knowledge_handler

RATE = 16000
CHUNK = RATE // 50  # 20 ms
QUESTIONS = [
    "Đi thẩm định xe cũ thì mình cần mang theo giấy tờ gì?",
    "Xe của mình từng bị ngập nước thì có bị trừ tiền không?",
    "Mình đang trả góp xe ở ngân hàng, | vậy có đổi xe được không?",
    "Làm sao để đặt lịch hẹn người tới xem xe?",
    "Giá vàng hôm nay bao nhiêu?",
]


class Sink(FrameProcessor):
    """Ghi thời điểm các khung âm thanh của bot và số đo từng service."""

    def __init__(self):
        super().__init__()
        self.audio_times: list[float] = []
        self.metrics: list[tuple[str, float]] = []

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TTSAudioRawFrame):
            self.audio_times.append(time.perf_counter())
        if isinstance(frame, MetricsFrame):
            for item in frame.data:
                service = next((k for k in ("STT", "LLM", "TTS") if k in item.processor), None)
                if service and getattr(item, "value", None) and (
                    isinstance(item, TTFBMetricsData)
                    or (service == "STT" and isinstance(item, ProcessingMetricsData))
                ):
                    self.metrics.append((service, item.value))
        await self.push_frame(frame, direction)


def speak(voice, text: str) -> np.ndarray:
    """Đọc câu bằng Piper, đổi về 16 kHz, cắt khoảng lặng đầu và cuối."""
    parts = []
    for i, piece in enumerate(text.split("|")):
        chunks = list(voice.synthesize(piece.strip()))
        pcm = np.concatenate([c.audio_int16_array for c in chunks]).astype(np.float32)
        n = int(len(pcm) * RATE / chunks[0].sample_rate)
        pcm = np.interp(np.linspace(0, len(pcm) - 1, n), np.arange(len(pcm)), pcm)
        loud = np.flatnonzero(np.abs(pcm) > 500)
        if i:
            parts.append(np.zeros(int(0.7 * RATE)))
        parts.append(pcm[loud[0] : loud[-1] + 1])
    return np.concatenate(parts).astype(np.int16)


async def run(overrides: dict[str, str], questions: list[str] = QUESTIONS) -> dict:
    env = {**dotenv_values(PROJECT_ROOT / ".env"), **overrides}
    cfg = load_config(env)
    cfg.validate()
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    llm = build_llm(cfg, build_system_prompt(cfg))
    llm.register_function(SEARCH_KNOWLEDGE, make_knowledge_handler(kb, cfg))
    tts = build_tts(cfg)
    stt = build_stt(cfg)
    context = LLMContext(tools=ToolsSchema(standard_tools=[knowledge_tool_schema()]))
    user_agg, bot_agg = LLMContextAggregatorPair(context, user_params=build_user_params(cfg))
    sink = Sink()
    worker = PipelineWorker(
        Pipeline([stt, user_agg, llm, tts, sink, bot_agg]),
        params=PipelineParams(audio_in_sample_rate=RATE, enable_metrics=True),
    )
    heard: list[str] = []
    said: list[str] = []

    @user_agg.event_handler("on_user_turn_stopped")
    async def _user(aggregator, strategy, message):
        heard.append(message.content)

    @bot_agg.event_handler("on_assistant_turn_stopped")
    async def _bot(aggregator, message):
        if message.content:
            said.append(message.content)

    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    task = asyncio.create_task(runner.run())

    silence = np.zeros(CHUNK, dtype=np.int16).tobytes()
    clock = time.perf_counter()

    async def send(data: bytes) -> None:
        nonlocal clock
        await worker.queue_frames([InputAudioRawFrame(data, RATE, 1)])
        clock = max(clock + 0.02, time.perf_counter() - 0.1)
        await asyncio.sleep(max(0.0, clock - time.perf_counter()))

    async def quiet_until(done, timeout: float) -> None:
        start = time.perf_counter()
        while not done() and time.perf_counter() - start < timeout:
            await send(silence)

    await quiet_until(lambda: False, 2)
    rows = []
    for question in questions:
        audio = speak(tts._voice, question)
        n_heard, n_said, n_audio = len(heard), len(said), len(sink.audio_times)
        n_metrics = len(sink.metrics)
        for i in range(0, len(audio), CHUNK):
            await send(audio[i : i + CHUNK].tobytes().ljust(CHUNK * 2, b"\0"))
        ended = time.perf_counter()
        # Chờ bot trả lời xong: đã có âm thanh và im 12 giây (Whisper trên CPU khá chậm).
        await quiet_until(
            lambda n=n_audio: len(sink.audio_times) > n
            and time.perf_counter() - sink.audio_times[-1] > 12,
            90,
        )
        after = [t for t in sink.audio_times[n_audio:] if t >= ended]
        early = len(sink.audio_times[n_audio:]) - len(after)
        rows.append(
            {
                "question": question,
                "heard": " / ".join(heard[n_heard:]).strip(),
                "answer": " ".join(said[n_said:]).strip(),
                "latency_s": round(after[0] - ended, 2) if after else None,
                "cut_off": early > 0 or len(heard) - n_heard > 1,
                **{
                    f"{n.lower()}_s": [round(v, 2) for k, v in sink.metrics[n_metrics:] if k == n]
                    for n in ("STT", "LLM", "TTS")
                },
            }
        )
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)

    await runner.cancel()
    await task
    values = [r["latency_s"] for r in rows if r["latency_s"] is not None]
    return {
        "overrides": overrides,
        "model": cfg.llm_model,
        "vad_stop_secs": cfg.vad_stop_secs,
        "thinking": cfg.llm_thinking or "default",
        "mean_s": round(statistics.mean(values), 2) if values else None,
        "median_s": round(statistics.median(values), 2) if values else None,
        "cut_off": sum(r["cut_off"] for r in rows),
        "rows": rows,
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--questions", help="file JSON như eval/questions.json")
    args = parser.parse_args()
    questions = QUESTIONS
    if args.questions:
        with open(args.questions, encoding="utf-8") as fh:
            questions = [item["question"] for item in json.load(fh)]
    logger.remove()
    logger.add(sys.stderr, level="ERROR")
    overrides = dict(item.split("=", 1) for item in args.set)
    result = asyncio.run(run(overrides, questions))
    path = PROJECT_ROOT / "logs" / f"bench-{int(time.time())}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    summary = {k: v for k, v in result.items() if k != "rows"}
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
