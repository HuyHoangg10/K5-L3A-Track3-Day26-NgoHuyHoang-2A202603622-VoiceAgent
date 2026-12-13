"""STT/TTS chạy trên máy (Whisper, Piper): không cần API key ngoài key của LLM."""

from __future__ import annotations

import sys
import types

import pytest

from voice_agent.config import ConfigError, load_config
from voice_agent.services import build_llm, build_stt, build_tts, build_user_params


def local_env(base_env, **extra):
    return {
        **base_env,
        "STT_PROVIDER": "whisper",
        "STT_MODEL": "",
        "TTS_PROVIDER": "piper",
        "TTS_MODEL": "",
        "TTS_VOICE": "vi_VN-vais1000-medium",
        **extra,
    }


def test_local_speech_needs_only_the_llm_key(base_env):
    cfg = load_config(local_env(base_env))
    cfg.validate()
    assert cfg.required_providers() == {"openai", "whisper", "piper"}
    assert cfg.model_for("stt") == "small"
    assert "OPENAI_API_KEY" in cfg.summary()


def test_piper_rejects_an_openai_voice_name(base_env):
    with pytest.raises(ConfigError, match="TTS_VOICE"):
        load_config(local_env(base_env, TTS_VOICE="marin")).validate()


def test_online_check_pings_only_providers_with_a_key(base_env, monkeypatch, capsys):
    from voice_agent import cli

    pinged = []
    monkeypatch.setattr(cli, "load_config", lambda: load_config(local_env(base_env)))
    monkeypatch.setattr(cli, "ping_provider", lambda cfg, p: pinged.append(p) or (True, "ok"))
    assert cli.main(["check", "--online"]) == 0
    assert pinged == ["openai"]


class _Record:
    """Thay cho service thật: constructor thật sẽ tải model."""

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    class Settings(dict):
        def __init__(self, **kwargs):
            super().__init__(kwargs)


@pytest.fixture
def fake_local_services(monkeypatch):
    for module, name in [
        ("pipecat.services.whisper.stt", "WhisperSTTService"),
        ("pipecat.services.piper.tts", "PiperTTSService"),
    ]:
        fake = types.ModuleType(module)
        setattr(fake, name, type(name, (_Record,), {}))
        monkeypatch.setitem(sys.modules, module, fake)


def test_whisper_factory_runs_on_cpu_with_configured_model(base_env, fake_local_services):
    stt = build_stt(load_config(local_env(base_env, STT_MODEL="base")))
    assert type(stt).__name__ == "WhisperSTTService"
    assert stt.kwargs["device"] == "cpu" and stt.kwargs["compute_type"] == "int8"
    assert stt.kwargs["settings"]["model"] == "base"
    assert stt.kwargs["settings"]["language"] == "vi"


def test_piper_factory_maps_speed_to_length_scale(base_env, fake_local_services):
    tts = build_tts(load_config(local_env(base_env, TTS_SPEED="1.25")))
    assert type(tts).__name__ == "PiperTTSService"
    assert tts.kwargs["settings"]["voice"] == "vi_VN-vais1000-medium"
    assert tts.kwargs["settings"]["length_scale"] == pytest.approx(0.8)


@pytest.mark.parametrize("value", ["disabled", "enabled"])
def test_llm_thinking_is_sent_as_extra_body(base_env, value):
    llm = build_llm(load_config({**base_env, "LLM_THINKING": value}), "x")
    assert llm._settings.extra == {"extra_body": {"thinking": {"type": value}}}


def test_llm_thinking_empty_keeps_provider_default(base_env):
    assert not build_llm(load_config(base_env), "x")._settings.extra


def test_llm_thinking_rejects_unknown_value(base_env):
    with pytest.raises(ConfigError, match="LLM_THINKING"):
        load_config({**base_env, "LLM_THINKING": "maybe"}).validate()


def test_whisper_no_speech_threshold_defaults_to_whispers_own(base_env, fake_local_services):
    stt = build_stt(load_config(local_env(base_env)))
    assert stt.kwargs["settings"]["no_speech_prob"] == pytest.approx(0.6)


def test_whisper_no_speech_threshold_is_configurable_and_bounded(base_env, fake_local_services):
    stt = build_stt(load_config(local_env(base_env, STT_NO_SPEECH_PROB="0.8")))
    assert stt.kwargs["settings"]["no_speech_prob"] == pytest.approx(0.8)
    with pytest.raises(ConfigError, match="STT_NO_SPEECH_PROB"):
        load_config(local_env(base_env, STT_NO_SPEECH_PROB="2")).validate()


def test_user_turn_stop_timeout_reaches_the_aggregator(base_env):
    """Whisper trên CPU có thể mất hơn 5 giây (mặc định Pipecat) mới ra chữ."""
    assert build_user_params(load_config(base_env)).user_turn_stop_timeout == 5.0
    params = build_user_params(load_config(local_env(base_env, USER_TURN_STOP_TIMEOUT="15")))
    assert params.user_turn_stop_timeout == 15.0
    with pytest.raises(ConfigError, match="USER_TURN_STOP_TIMEOUT"):
        load_config(local_env(base_env, USER_TURN_STOP_TIMEOUT="0")).validate()
