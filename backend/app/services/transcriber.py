from __future__ import annotations

import json
import logging
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.config import get_settings

logger = logging.getLogger(__name__)

_WHISPER_MODEL_CACHE: dict[str, Any] = {}


@dataclass
class TranscriptionResult:
    text: str
    words: list[dict[str, Any]]
    silences: list[dict[str, float]]
    has_speech: bool
    speech_ratio: float
    whisper_error: str | None = None


def _load_pcm_wav_as_float32(wav_path: Path) -> np.ndarray:
    """
    Reads a 16kHz mono 16-bit PCM WAV directly into a normalized float32 numpy array.
    Passing a numpy array to faster-whisper completely bypasses PyAV's av.open(),
    avoiding PyAV version incompatibilities like `open() got an unexpected keyword argument 'metadata_errors'`.
    """
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    if not raw:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def extract_wav(video_path: Path, wav_path: Path) -> bool:
    """Extracts 16kHz mono PCM WAV for silence detection and faster-whisper."""
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(wav_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode == 0 and wav_path.exists() and wav_path.stat().st_size > 100


FRAN_FASHION_WHISPER_PROMPT = (
    "Fran Calheira, moda feminina, TikTok Shop Brasil, carrinho laranja, provador real, "
    "caimento, modelagem, tecido fluido, alfaiataria, viscose, linho, elastano, poliéster, "
    "algodão, tricô, forro, decote, babado, drapeado, fenda, cintura alta, cós, bolso, "
    "calça Aladim, pantalona, wide leg, Petit, Ballon, kimono, conjunto, vestido midi, "
    "vestido longo, saia, short, cropped, blazer, cardigan, regata, off-white, manteiga, "
    "bege, caramelo, marrom, preto, azul, Silvia Braz."
)


def detect_silences(
    media_path: Path,
    threshold_db: float = -38.0,
    min_duration_sec: float = 0.55,
) -> list[dict[str, float]]:
    """Uses FFmpeg silencedetect to locate genuine dead pauses without cutting soft syllable endings."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(media_path),
        "-af",
        f"silencedetect=noise={threshold_db}dB:d={min_duration_sec}",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    stderr = proc.stderr or ""

    silences: list[dict[str, float]] = []
    current_start: float | None = None
    for line in stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9.]+)", line)
        if m_start:
            current_start = float(m_start.group(1))
            continue
        m_end = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if m_end and current_start is not None:
            silences.append(
                {
                    "start": round(current_start, 3),
                    "end": round(float(m_end.group(1)), 3),
                    "duration": round(float(m_end.group(2)), 3),
                }
            )
            current_start = None
    return silences


def compute_speech_intervals(
    duration_sec: float,
    silences: list[dict[str, float]],
    pad_sec: float = 0.18,
    min_segment_sec: float = 0.30,
) -> list[tuple[float, float]]:
    """Inverts silence intervals into speech/active intervals with generous natural breathing padding."""
    if duration_sec <= 0:
        return []
    if not silences:
        return [(0.0, round(duration_sec, 3))]

    active: list[tuple[float, float]] = []
    cursor = 0.0
    for s in sorted(silences, key=lambda x: x["start"]):
        seg_end = min(duration_sec, s["start"] + pad_sec)
        if seg_end - cursor >= min_segment_sec:
            active.append((round(cursor, 3), round(seg_end, 3)))
        cursor = max(cursor, s["end"] - pad_sec)

    if duration_sec - cursor >= min_segment_sec:
        active.append((round(cursor, 3), round(duration_sec, 3)))

    # Merge overlapping or tiny-gap intervals (<0.24s) so speech never sounds choppy
    merged: list[tuple[float, float]] = []
    for start, end in active:
        if merged and start - merged[-1][1] <= 0.24:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _get_whisper_model():
    settings = get_settings()
    cache_key = f"{settings.whisper_model}:{settings.whisper_device}:{settings.whisper_compute_type}"
    if cache_key not in _WHISPER_MODEL_CACHE:
        from faster_whisper import WhisperModel

        logger.info("Carregando faster-whisper (%s)...", cache_key)
        _WHISPER_MODEL_CACHE[cache_key] = WhisperModel(
            settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
    return _WHISPER_MODEL_CACHE[cache_key]


def unload_whisper_model() -> None:
    """Releases cached Whisper weights from RAM before heavy FFmpeg rendering on low-RAM VPSes."""
    import gc

    if _WHISPER_MODEL_CACHE:
        _WHISPER_MODEL_CACHE.clear()
        gc.collect()


def transcribe_video(
    video_path: Path,
    duration_sec: float,
    has_audio: bool,
    enable_whisper: bool | None = None,
    context_hint: str | None = None,
) -> TranscriptionResult:
    """Extracts audio, detects silences, and runs local faster-whisper word-level transcription."""
    settings = get_settings()
    if not has_audio or duration_sec <= 0:
        return TranscriptionResult(text="", words=[], silences=[], has_speech=False, speech_ratio=0.0)

    wav_path = settings.work_dir / "audio_cache" / f"{video_path.stem}.wav"
    if not extract_wav(video_path, wav_path):
        return TranscriptionResult(text="", words=[], silences=[], has_speech=False, speech_ratio=0.0)

    silences = detect_silences(wav_path)
    use_whisper = settings.whisper_enabled if enable_whisper is None else enable_whisper

    words: list[dict[str, Any]] = []
    text_parts: list[str] = []
    whisper_error: str | None = None

    if use_whisper:
        try:
            model = _get_whisper_model()
            audio_np = _load_pcm_wav_as_float32(wav_path)
            prompt = FRAN_FASHION_WHISPER_PROMPT
            if context_hint and context_hint.strip():
                prompt = f"{prompt} Peça mostrada neste vídeo: {context_hint.strip()}."
            segments, _info = model.transcribe(
                audio_np,
                language=settings.whisper_language,
                initial_prompt=prompt,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 500},
                word_timestamps=True,
                beam_size=3,
                condition_on_previous_text=True,
            )
            for seg in segments:
                seg_text = (seg.text or "").strip()
                if seg_text:
                    text_parts.append(seg_text)
                for w in getattr(seg, "words", None) or []:
                    token = (w.word or "").strip()
                    if token:
                        words.append(
                            {
                                "word": token,
                                "start": round(float(w.start), 3),
                                "end": round(float(w.end), 3),
                            }
                        )
        except Exception as exc:  # noqa: BLE001
            whisper_error = str(exc)
            logger.warning("faster-whisper indisponível (%s) — usando detecção de silêncio.", exc)

    full_text = " ".join(text_parts).strip()
    if words:
        spoken_duration = sum(max(0.0, w["end"] - w["start"]) for w in words)
        speech_ratio = round(min(1.0, spoken_duration / max(duration_sec, 0.1)), 3)
        has_speech = len(words) >= 5 and speech_ratio >= 0.12
    else:
        silence_total = sum(s["duration"] for s in silences)
        active_ratio = max(0.0, (duration_sec - silence_total) / max(duration_sec, 0.1))
        speech_ratio = round(active_ratio, 3)
        has_speech = bool(full_text)

    return TranscriptionResult(
        text=full_text,
        words=words,
        silences=silences,
        has_speech=has_speech,
        speech_ratio=speech_ratio,
        whisper_error=whisper_error,
    )


def serialize_words(words: list[dict[str, Any]]) -> str:
    return json.dumps(words, ensure_ascii=False)


def serialize_silences(silences: list[dict[str, float]]) -> str:
    return json.dumps(silences, ensure_ascii=False)
