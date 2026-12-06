"""OMNIACT — High-Performance Voice Engine (STT & TTS).

Provides fast, local, private voice capabilities:
1. Speech-to-Text (STT) via faster-whisper (tiny/base model with int8 quantization).
   - Supports English, Tamil, and Tanglish (code-switched Tamil-English phrases).
   - Zero cloud API fees; completely on-device.
2. Text-to-Speech (TTS) via macOS native speech synthesis (/usr/bin/say).
   - High-fidelity native voices: Samantha/Daniel (EN), Rishi (EN-IN), Vani (TA-IN).
   - Produces standard PCM 16-bit 22.05kHz WAV audio streams.
"""
from __future__ import annotations

import io
import logging
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# Monkeypatch PyAV 19 compatibility for faster-whisper if needed
try:
    import av
    _orig_av_open = av.open
    def _safe_av_open(*args, **kwargs):
        kwargs.pop("metadata_errors", None)
        return _orig_av_open(*args, **kwargs)
    av.open = _safe_av_open
except Exception:
    pass

logger = logging.getLogger("omniact.voice")

_WHISPER_MODEL = None
DEFAULT_WHISPER_MODEL = os.getenv("OMNIACT_WHISPER_MODEL", "tiny")
DEFAULT_TTS_VOICE = os.getenv("OMNIACT_TTS_VOICE", "Samantha")

# Voice catalog for macOS
VOICE_CATALOG = [
    {"id": "Samantha", "name": "Samantha", "language": "en_US", "gender": "Female", "description": "English (US) - Natural & Clear"},
    {"id": "Rishi", "name": "Rishi", "language": "en_IN", "gender": "Male", "description": "English (India) - Natural Indian Accent"},
    {"id": "Daniel", "name": "Daniel", "language": "en_GB", "gender": "Male", "description": "English (UK) - British Accent"},
    {"id": "Vani", "name": "Vani", "language": "ta_IN", "gender": "Female", "description": "Tamil (India) - Native Tamil Speech"},
]


def get_whisper_model():
    """Lazy-load the faster-whisper model."""
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        try:
            from faster_whisper import WhisperModel
            # On Apple Silicon M-series, cpu with int8 is ultra-fast (~100-200ms per utterance) and stable
            _WHISPER_MODEL = WhisperModel(DEFAULT_WHISPER_MODEL, device="cpu", compute_type="int8")
            logger.info("Loaded faster-whisper model '%s'", DEFAULT_WHISPER_MODEL)
        except Exception as exc:
            logger.error("Failed to load faster-whisper model: %s", exc)
            raise
    return _WHISPER_MODEL


def get_available_voices() -> List[Dict[str, Any]]:
    """Return list of supported macOS speech synthesis voices."""
    installed_voices = []
    try:
        proc = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True)
        lines = proc.stdout.splitlines()
        for v in VOICE_CATALOG:
            # Check if voice is registered in system
            found = any(v["id"].lower() in line.lower() for line in lines)
            installed_voices.append({**v, "installed": found})
    except Exception:
        # Fallback to catalog marked installed
        for v in VOICE_CATALOG:
            installed_voices.append({**v, "installed": True})
    return installed_voices


def transcribe_audio(
    audio_source: Union[str, Path, bytes, io.BytesIO],
    language: Optional[str] = None,
    initial_prompt: Optional[str] = None,
    beam_size: int = 5,
) -> Dict[str, Any]:
    """Transcribe audio into text using local faster-whisper.

    Supports English, Tamil ('ta'), and Tanglish code-switched commands.
    """
    model = get_whisper_model()
    temp_file = None

    try:
        if isinstance(audio_source, (bytes, io.BytesIO)):
            content = audio_source if isinstance(audio_source, bytes) else audio_source.getvalue()
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
                tf.write(content)
                temp_file = tf.name
            audio_path = temp_file
        else:
            audio_path = str(audio_source)

        if not os.path.isfile(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Set default initial prompt for Tanglish / Omniact context if none provided
        prompt = initial_prompt or "Omniact assistant. English, Tamil, Tanglish code-switching."

        # If language is explicitly provided, use it; otherwise auto-detect
        lang_arg = language if language and language != "auto" else None

        segments, info = model.transcribe(
            audio_path,
            beam_size=beam_size,
            language=lang_arg,
            initial_prompt=prompt,
        )

        seg_list = list(segments)
        transcribed_text = " ".join(s.text.strip() for s in seg_list).strip()
        duration = round(info.duration, 2) if hasattr(info, "duration") else 0.0

        detected_lang = info.language
        lang_prob = round(info.language_probability, 3)

        # Detect Tanglish heuristic: if detected as Indic language or contains English words with Tamil morphology
        is_tanglish = False
        lower_txt = transcribed_text.lower()
        tanglish_markers = ["panu", "pannu", "nalaiku", "maniku", "sollu", "anupu", "padikka", "irukku", "vaanga"]
        if any(marker in lower_txt for marker in tanglish_markers):
            is_tanglish = True

        return {
            "ok": True,
            "text": transcribed_text,
            "language": detected_lang,
            "language_probability": lang_prob,
            "is_tanglish": is_tanglish,
            "duration_seconds": duration,
            "segment_count": len(seg_list),
            "segments": [
                {
                    "start": round(s.start, 2),
                    "end": round(s.end, 2),
                    "text": s.text.strip(),
                }
                for s in seg_list
            ],
        }
    except Exception as exc:
        logger.error("Audio transcription failed: %s", exc)
        return {
            "ok": False,
            "text": "",
            "error": f"Transcription error: {str(exc)}",
            "language": "unknown",
            "duration_seconds": 0.0,
        }
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception:
                pass


def synthesize_speech(
    text: str,
    voice: Optional[str] = None,
    rate_wpm: Optional[int] = None,
    output_path: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Synthesize text to speech using macOS native /usr/bin/say into standard WAV audio.

    Args:
        text: Text to speak.
        voice: Voice name ('Samantha', 'Rishi', 'Vani', 'Daniel').
        rate_wpm: Speech rate in words per minute (e.g. 175-200).
        output_path: Optional path to save WAV. If None, uses a temp file.
    """
    clean_text = text.strip()
    if not clean_text:
        return {"ok": False, "error": "Empty text provided for synthesis."}

    # Heuristic: If text contains Tamil characters (Unicode block U+0B80 - U+0BFF), default to Vani
    has_tamil_script = any('\u0b80' <= ch <= '\u0bff' for ch in clean_text)
    selected_voice = voice or ("Vani" if has_tamil_script else DEFAULT_TTS_VOICE)

    temp_file = None
    target_path = output_path
    if not target_path:
        fd, temp_file = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        target_path = temp_file

    target_path = str(target_path)

    cmd = [
        "say",
        "-v", selected_voice,
        "-o", target_path,
        "--file-format=WAVE",
        "--data-format=LEI16@22050",
    ]
    if rate_wpm and 80 <= rate_wpm <= 400:
        cmd.extend(["-r", str(rate_wpm)])

    cmd.append(clean_text)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
        if not os.path.isfile(target_path) or os.path.getsize(target_path) == 0:
            raise RuntimeError(f"say command produced an empty or missing file: {proc.stderr}")

        file_size = os.path.getsize(target_path)
        with open(target_path, "rb") as f:
            audio_bytes = f.read()

        # Approximate duration: 22050 Hz, 16-bit (2 bytes), 1 channel = 44100 bytes/sec
        duration_est = round(file_size / 44100.0, 2)

        return {
            "ok": True,
            "voice": selected_voice,
            "has_tamil_script": has_tamil_script,
            "size_bytes": file_size,
            "duration_seconds": duration_est,
            "file_path": target_path,
            "audio_bytes": audio_bytes,
        }
    except subprocess.CalledProcessError as err:
        logger.error("macOS say failed: %s", err.stderr)
        return {
            "ok": False,
            "error": f"Speech synthesis failed: {err.stderr.strip() or str(err)}",
            "voice": selected_voice,
        }
    except Exception as exc:
        logger.error("Speech synthesis unexpected error: %s", exc)
        return {
            "ok": False,
            "error": f"Speech synthesis error: {str(exc)}",
            "voice": selected_voice,
        }
    finally:
        # Note: if caller passed output_path, we keep it. If it was a temp_file and caller used audio_bytes, we can clean up if desired, or let caller handle.
        pass

