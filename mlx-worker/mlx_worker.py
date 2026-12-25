"""mlx-audio STT worker — stdin/stdout JSON protocol.

A model id ending in ``.gguf`` is served by transcribe.cpp instead of mlx-audio:
either a local file path or ``org/repo/file.gguf`` on Hugging Face (downloaded
on load). Audio is split on silence with Silero VAD first — a ``silero-vad*.gguf``
next to the model, else the one on Hugging Face — because Fun-ASR tends to stop
at the first long pause, so each speech segment is transcribed separately.
"""

import glob
import json
import os
import sys
import tempfile

import numpy as np
import soundfile as sf


_model = None
_model_id = None
_backend = None  # "mlx" | "gguf"
_vad = None

SAMPLE_RATE = 16000
VAD_HF_REPO = "handy-computer/silero-vad-v6.2-gguf"
VAD_HF_FILE = "silero-vad-v6.2-F32.gguf"
# VAD segmentation (gguf backend). Pauses between spoken sentences can be ~200 ms,
# and Fun-ASR drops everything after one, so split on short silences.
VAD_MIN_SILENCE_MS = 200
# The library default (250) drops short replies such as "네" between two pauses.
VAD_MIN_SPEECH_MS = 100
VAD_MAX_SPEECH_MS = 25_000
VAD_PAD_SAMPLES = SAMPLE_RATE // 5  # up to 200 ms context on both sides
# Fun-ASR barely follows the language code on short segments: Korean came out as
# Chinese or Japanese ("물 좀 주세요." -> "水，請帶。"). A Korean hotword keeps it in Korean.
LANGUAGE_HOTWORDS = {"ko": ["한국어"]}


def _respond(data: dict):
    """Write JSON response to stdout."""
    print(json.dumps(data, ensure_ascii=False), flush=True)


def _error(msg: str):
    _respond({"ok": False, "error": msg})


def _resolve_gguf(model_id: str) -> str:
    """Local path as-is; ``org/repo/file.gguf`` → Hugging Face cache path."""
    path = os.path.expanduser(model_id)
    if os.path.isabs(path):
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        return path
    org, repo, filename = model_id.split("/", 2)
    from huggingface_hub import hf_hub_download

    return hf_hub_download(f"{org}/{repo}", filename)


def _find_vad_model(model_path: str) -> str | None:
    matches = sorted(glob.glob(os.path.join(os.path.dirname(model_path), "silero-vad*.gguf")))
    if matches:
        return matches[-1]
    try:
        from huggingface_hub import hf_hub_download

        return hf_hub_download(VAD_HF_REPO, VAD_HF_FILE)
    except Exception:
        return None  # VAD is optional: transcribe the whole clip


def _load_gguf(model_id: str):
    global _model, _vad
    import transcribe_cpp

    path = _resolve_gguf(model_id)
    _model = transcribe_cpp.Model(path)
    vad_path = _find_vad_model(path)
    _vad = transcribe_cpp.Model(vad_path) if vad_path else None


def handle_load(model_id: str):
    """Load an mlx-audio STT model, or a GGUF model via transcribe.cpp."""
    global _model, _model_id, _backend
    try:
        if model_id.lower().endswith(".gguf"):
            _load_gguf(model_id)
            _backend = "gguf"
        else:
            from mlx_audio.stt.utils import load

            _model = load(model_id)
            _backend = "mlx"
        _model_id = model_id
        _respond({"ok": True, "model": model_id})
    except Exception as e:
        _error(f"Failed to load model: {e}")


def _read_pcm(audio_path: str) -> np.ndarray:
    pcm, sr = sf.read(audio_path, dtype="float32", always_2d=True)
    pcm = pcm.mean(axis=1)
    if sr != SAMPLE_RATE:
        from mlx_audio.utils import resample_audio

        pcm = resample_audio(pcm, sr, SAMPLE_RATE)
    return np.ascontiguousarray(pcm, dtype=np.float32)


def _speech_spans(pcm: np.ndarray) -> list[tuple[int, int]]:
    """Speech spans from Silero VAD, padded without overlapping. Whole clip without VAD;
    none when VAD finds no speech, because Fun-ASR invents a sentence for silence."""
    if _vad is None:
        return [(0, len(pcm))]
    with _vad.vad_session() as vad:
        segments = vad.run(
            pcm,
            min_speech_ms=VAD_MIN_SPEECH_MS,
            min_silence_ms=VAD_MIN_SILENCE_MS,
            max_speech_ms=VAD_MAX_SPEECH_MS,
        ).segments
    spans: list[tuple[int, int]] = []
    for i, seg in enumerate(segments):
        prev_end = segments[i - 1].end_sample if i > 0 else 0
        next_start = segments[i + 1].start_sample if i + 1 < len(segments) else len(pcm)
        start = max(seg.start_sample - VAD_PAD_SAMPLES, (prev_end + seg.start_sample) // 2, 0)
        end = min(seg.end_sample + VAD_PAD_SAMPLES, (seg.end_sample + next_start) // 2, len(pcm))
        spans.append((start, end))
    return spans


def _transcribe_gguf(audio_path: str, language: str | None) -> str:
    pcm = _read_pcm(audio_path)
    if language not in _model.capabilities.languages:
        language = None  # auto-detect
    hotwords = LANGUAGE_HOTWORDS.get(language) if _model.supports("vocabulary") else None
    texts = []
    with _model.session() as session:
        for start, end in _speech_spans(pcm):
            text = session.run(pcm[start:end], language=language, vocabulary=hotwords).text.strip()
            if text:
                texts.append(text)
    return " ".join(texts)


def handle_warmup():
    """Run silent audio through model to trigger JIT compilation."""
    if _model is None:
        _error("No model loaded")
        return
    try:
        if _backend == "gguf":
            with _model.session() as session:
                session.run(np.zeros(SAMPLE_RATE, dtype=np.float32))
            _respond({"ok": True})
            return
        fd, path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        sf.write(path, np.zeros(8000, dtype=np.float32), 16000)
        _model.generate(path, max_tokens=1)
        os.unlink(path)
        _respond({"ok": True})
    except Exception as e:
        _error(f"Warmup failed: {e}")


def handle_transcribe(audio_path: str, language: str | None = None):
    """Transcribe audio file."""
    if _model is None:
        _error("No model loaded")
        return
    try:
        if _backend == "gguf":
            _respond({"ok": True, "text": _transcribe_gguf(audio_path, language)})
            return
        kwargs = {}
        if language:
            kwargs["language"] = language
        result = _model.generate(audio_path, **kwargs)
        text = result.text.strip() if hasattr(result, "text") else str(result).strip()
        _respond({"ok": True, "text": text})
    except Exception as e:
        _error(f"Transcription failed: {e}")
    finally:
        try:
            os.unlink(audio_path)
        except OSError:
            pass


def main():
    """Main loop: read JSON commands from stdin, write responses to stdout."""
    # Signal ready
    _respond({"ok": True, "status": "ready"})

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            cmd = json.loads(line)
        except json.JSONDecodeError:
            _error("Invalid JSON")
            continue

        action = cmd.get("cmd")

        if action == "load":
            handle_load(cmd.get("model", ""))
        elif action == "warmup":
            handle_warmup()
        elif action == "transcribe":
            handle_transcribe(
                cmd.get("path", ""),
                cmd.get("language"),
            )
        elif action == "status":
            _respond({
                "ok": True,
                "model": _model_id,
                "loaded": _model is not None,
            })
        elif action == "quit":
            _respond({"ok": True, "status": "bye"})
            break
        else:
            _error(f"Unknown command: {action}")


if __name__ == "__main__":
    main()
