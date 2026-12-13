"""Factory tạo service STT / LLM / TTS / VAD từ AgentConfig.

Muốn thêm provider mới: thêm nhánh trong hàm tương ứng, thêm tên vào
``*_PROVIDERS`` trong config.py, thêm API key vào ``API_KEY_ENV`` và viết test.
Constructor của Pipecat không mở kết nối mạng, nên test được với key giả.
"""

from __future__ import annotations

from typing import Any

from .config import AgentConfig


def _language(code: str):
    from pipecat.transcriptions.language import Language

    return Language(code)


def _drop_empty(**kwargs: Any) -> dict[str, Any]:
    return {k: v for k, v in kwargs.items() if v not in (None, "")}


def build_stt(cfg: AgentConfig):
    model = cfg.model_for("stt")
    if cfg.stt_provider == "openai":
        from pipecat.services.openai.stt import OpenAISTTService

        return OpenAISTTService(
            api_key=cfg.api_key("openai"),
            settings=OpenAISTTService.Settings(
                **_drop_empty(model=model, language=_language(cfg.language))
            ),
        )
    if cfg.stt_provider == "deepgram":
        from pipecat.services.deepgram.stt import DeepgramSTTService

        return DeepgramSTTService(
            api_key=cfg.api_key("deepgram"),
            settings=DeepgramSTTService.Settings(
                **_drop_empty(model=model, language=_language(cfg.language))
            ),
        )
    if cfg.stt_provider == "whisper":
        from pipecat.services.whisper.stt import WhisperSTTService

        # CPU + int8: chạy được trên mọi máy, không cần cài CUDA.
        return WhisperSTTService(
            device="cpu",
            compute_type="int8",
            settings=WhisperSTTService.Settings(
                model=model,
                language=_language(cfg.language),
                # Mặc định 0.4 của Pipecat làm rơi mất câu ngắn tiếng Việt.
                no_speech_prob=cfg.stt_no_speech_prob,
            ),
        )
    raise ValueError(f"STT provider không hỗ trợ: {cfg.stt_provider}")


def _thinking(cfg: AgentConfig) -> dict[str, Any]:
    """Tham số riêng của endpoint (không thuộc chuẩn OpenAI) phải đi qua extra_body."""
    if not cfg.llm_thinking:
        return {}
    return {"extra": {"extra_body": {"thinking": {"type": cfg.llm_thinking}}}}


def build_llm(cfg: AgentConfig, system_instruction: str):
    common = _drop_empty(
        model=cfg.model_for("llm"),
        system_instruction=system_instruction,
        temperature=cfg.llm_temperature,
        max_tokens=cfg.llm_max_tokens,
    )
    if cfg.llm_provider == "openai":
        from pipecat.services.openai.llm import OpenAILLMService

        return OpenAILLMService(
            **_drop_empty(api_key=cfg.api_key("openai"), base_url=cfg.llm_base_url),
            settings=OpenAILLMService.Settings(**common, **_thinking(cfg)),
        )
    if cfg.llm_provider == "anthropic":
        from pipecat.services.anthropic.llm import AnthropicLLMService

        return AnthropicLLMService(
            api_key=cfg.api_key("anthropic"),
            settings=AnthropicLLMService.Settings(**common),
        )
    raise ValueError(f"LLM provider không hỗ trợ: {cfg.llm_provider}")


def build_tts(cfg: AgentConfig):
    model = cfg.model_for("tts")
    if cfg.tts_provider == "openai":
        from pipecat.services.openai.tts import OpenAIRealtimeTTSService

        return OpenAIRealtimeTTSService(
            api_key=cfg.api_key("openai"),
            settings=OpenAIRealtimeTTSService.Settings(
                **_drop_empty(
                    model=model,
                    voice=cfg.tts_voice,
                    language=_language(cfg.language),
                    speed=cfg.tts_speed,
                    instructions=cfg.tts_instructions,
                )
            ),
        )
    if cfg.tts_provider == "cartesia":
        from pipecat.services.cartesia.tts import CartesiaTTSService

        return CartesiaTTSService(
            api_key=cfg.api_key("cartesia"),
            settings=CartesiaTTSService.Settings(
                **_drop_empty(model=model, voice=cfg.tts_voice, language=_language(cfg.language))
            ),
        )
    if cfg.tts_provider == "piper":
        from pipecat.services.piper.tts import PiperTTSService

        # Piper chỉnh tốc độ bằng length_scale (nhỏ hơn = nói nhanh hơn).
        return PiperTTSService(
            settings=PiperTTSService.Settings(voice=cfg.tts_voice, length_scale=1 / cfg.tts_speed)
        )
    raise ValueError(f"TTS provider không hỗ trợ: {cfg.tts_provider}")


def build_vad(cfg: AgentConfig):
    from pipecat.audio.vad.silero import SileroVADAnalyzer
    from pipecat.audio.vad.vad_analyzer import VADParams

    return SileroVADAnalyzer(
        params=VADParams(confidence=cfg.vad_confidence, stop_secs=cfg.vad_stop_secs)
    )


def build_user_params(cfg: AgentConfig):
    """VAD và cách xử lý lượt nói của người dùng."""
    from pipecat.processors.aggregators.llm_response_universal import LLMUserAggregatorParams
    from pipecat.turns.user_mute.always_user_mute_strategy import AlwaysUserMuteStrategy

    return LLMUserAggregatorParams(
        vad_analyzer=build_vad(cfg),
        # STT phải ra chữ trước hạn này, nếu không lượt bị đóng khi còn rỗng.
        user_turn_stop_timeout=cfg.user_turn_stop_timeout,
        # Không cho chen ngang: tắt mic phía agent trong lúc bot đang nói.
        user_mute_strategies=[] if cfg.allow_interruptions else [AlwaysUserMuteStrategy()],
    )
