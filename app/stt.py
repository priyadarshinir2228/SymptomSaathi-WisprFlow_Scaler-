"""Server-side speech-to-text.

Engines are tried in order (STT_ENGINES, default "indic,whisper"):

* ``indic``: AI4Bharat IndicConformer. A stub for now; it reports itself unavailable unless
  INDIC_ASR_URL is set, so the chain falls through to Whisper. See IndicEngine below.
* ``whisper``: faster-whisper (CTranslate2, int8 on CPU). It gives the detected language and a
  probability per word, which the doctor screen uses to underline uncertain words.

If no engine is available the kiosk falls back to the browser's Web Speech API.

Audio is decoded in memory and dropped as soon as the text is returned. It is never written to disk.
"""
from __future__ import annotations

import io
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

log = logging.getLogger("saathi.stt")

LANGS = ("ta", "en", "hi")
SAMPLE_RATE = 16000
QUIET_RMS = 0.004          # below this the recording is treated as "too quiet"
SWITCH_PROB = 0.70         # a reply switches language only when detection is this sure
LOW_WORD_PROB = 0.6        # words below this are underlined for the doctor
MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")

# Biases Whisper towards the code-mixed medical words patients actually use.
PROMPTS = {
    "ta": "காய்ச்சல், fever, உடம்பு வலி, வாந்தி, vomit, இருமல், tablet, மாத்திரை, BP, sugar, paracetamol, "
          "நெஞ்சு வலி, மூச்சு, ஆமா, இல்ல, நாள், வயசு.",
    "en": "Fever, body pain, vomiting, cough, chest pain, tablet, paracetamol, BP, sugar, yes, no, days, years.",
    "hi": "बुखार, fever, बदन दर्द, उल्टी, खांसी, गोली, tablet, BP, sugar, हाँ, नहीं, दिन, साल।",
}


class SttError(Exception):
    """Raised when an engine fails on a particular recording."""


class WhisperEngine:
    name = "whisper"

    def __init__(self) -> None:
        self.model_size = os.environ.get("WHISPER_MODEL", "small")
        self._model = None
        self._lock = threading.Lock()
        self._load_error: str | None = None
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="whisper")

    def available(self) -> bool:
        if self._load_error:
            return False
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            self._load_error = "faster-whisper not installed"
            return False
        return True

    def model_path(self) -> str:
        """A local folder of plain files. The HF cache uses symlinks, which fail on Windows without developer mode."""
        if os.path.isdir(self.model_size):
            return self.model_size
        target = os.path.join(os.environ.get("WHISPER_CACHE", MODELS_DIR), f"faster-whisper-{self.model_size}")
        if not os.path.isfile(os.path.join(target, "model.bin")):
            from huggingface_hub import snapshot_download

            log.info("Downloading Whisper %s to %s (one time)", self.model_size, target)
            snapshot_download(f"Systran/faster-whisper-{self.model_size}", local_dir=target)
        return target

    def model(self):
        with self._lock:
            if self._model is None:
                from faster_whisper import WhisperModel

                t = time.time()
                try:
                    self._model = WhisperModel(
                        self.model_path(),
                        device=os.environ.get("WHISPER_DEVICE", "cpu"),
                        compute_type=os.environ.get("WHISPER_COMPUTE", "int8"),
                        num_workers=2,  # language detection and transcription run in parallel
                        cpu_threads=max(1, min(8, (os.cpu_count() or 2) // 2)),
                    )
                except Exception as exc:  # download or load failure
                    self._load_error = str(exc)
                    raise SttError(f"could not load Whisper model: {exc}") from exc
                log.info("Loaded Whisper %s in %.1fs", self.model_size, time.time() - t)
        return self._model

    def _detect(self, audio) -> tuple[str | None, float]:
        """Most likely of Tamil, English and Hindi, with its probability renormalised over those three."""
        _, _, probs = self.model().detect_language(audio)
        allowed = {code: p for code, p in probs if code in LANGS}
        total = sum(allowed.values())
        if not total:
            return None, 0.0
        best = max(allowed, key=allowed.get)
        return best, allowed[best] / total

    def _segments(self, audio, language: str) -> list:
        segments, _info = self.model().transcribe(
            audio,
            language=language,
            beam_size=int(os.environ.get("WHISPER_BEAM", "1")),  # greedy: ~same accuracy here, faster on CPU
            word_timestamps=True,
            vad_filter=True,
            condition_on_previous_text=False,
            initial_prompt=PROMPTS[language],
            # Default fallback retries up to 6 temperatures; decoding in the wrong language then takes 30 s+.
            temperature=(0.0, 0.4),
        )
        return list(segments)  # the generator does the work; run it inside this thread

    def transcribe(self, audio, hint: str | None) -> dict:
        self.model()
        if hint not in LANGS:
            # First answer: no session language yet, so detect first and transcribe once.
            detected, detected_prob = self._detect(audio)
            language = detected or "ta"
            segments = self._segments(audio, language)
        else:
            # Detection is a full extra encoder pass (~2 s on CPU), so run it alongside the
            # transcription in the session language, and only redo the transcription if the
            # patient clearly switched language. Short replies like "aama" are easy to
            # misdetect, so a weak detection keeps the session language.
            detect_job = self._pool.submit(self._detect, audio)
            segs_job = self._pool.submit(self._segments, audio, hint)
            detected, detected_prob = detect_job.result()
            segments = segs_job.result()
            language = hint
            if detected and detected != hint and detected_prob >= SWITCH_PROB:
                language = detected
                segments = self._segments(audio, language)

        words = []
        for seg in segments:
            if seg.no_speech_prob > 0.8 and seg.avg_logprob < -1.0:
                continue  # Whisper hallucinating over silence
            for w in seg.words or []:
                token = w.word.strip()
                if token:
                    words.append({"w": token, "p": round(float(w.probability), 3)})
        text = " ".join(w["w"] for w in words).strip()
        confidence = round(sum(w["p"] for w in words) / len(words), 3) if words else None
        return {
            "text": text,
            "words": words,
            "confidence": confidence,
            "language": language,
            "detected_language": detected,
            "detected_prob": round(detected_prob, 3),
        }


class IndicEngine:
    """AI4Bharat IndicConformer, served separately.

    Running IndicConformer needs NeMo and PyTorch, which are heavy, so it is expected to run as its
    own service. Set INDIC_ASR_URL to use it; until then this engine is skipped.
    """

    name = "indic"

    def available(self) -> bool:
        return bool(os.environ.get("INDIC_ASR_URL"))

    def transcribe(self, audio, hint: str | None) -> dict:
        raise SttError("IndicConformer client not implemented yet")


ENGINES = {"whisper": WhisperEngine(), "indic": IndicEngine()}


def chain() -> list:
    names = [n.strip() for n in os.environ.get("STT_ENGINES", "indic,whisper").split(",") if n.strip()]
    return [ENGINES[n] for n in names if n in ENGINES and ENGINES[n].available()]


def status() -> dict:
    engines = chain()
    return {
        "server_stt": bool(engines),
        "engines": [e.name for e in engines],
        "whisper_model": ENGINES["whisper"].model_size,
    }


def decode(data: bytes):
    """Decode any browser recording (webm/opus, ogg, wav) to 16 kHz mono float32, in memory."""
    # PyAV directly: faster_whisper.decode_audio passes an argument that newer PyAV releases removed.
    import av
    import numpy as np

    try:
        chunks = []
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
        with av.open(io.BytesIO(data), mode="r") as container:
            stream = container.streams.audio[0]
            for frame in container.decode(stream):
                for out in resampler.resample(frame):
                    chunks.append(out.to_ndarray().reshape(-1))
            for out in resampler.resample(None):  # flush
                chunks.append(out.to_ndarray().reshape(-1))
    except Exception as exc:
        raise SttError(f"could not decode audio: {exc}") from exc
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def rms(audio) -> float:
    import numpy as np

    return float(np.sqrt(np.mean(np.square(audio)))) if len(audio) else 0.0


def transcribe(data: bytes, hint: str | None = None, step: str = "") -> dict:
    """Return text, per-word probabilities and language for one recorded answer.

    ``status`` is "ok", "too_quiet" (play the noisy-room prompt) or "empty" (nothing recognised).
    """
    engines = chain()
    if not engines:
        raise SttError("no speech-to-text engine available")
    audio = decode(data)
    duration = len(audio) / SAMPLE_RATE
    level = rms(audio)
    base = {"duration_s": round(duration, 2), "rms": round(level, 4)}
    if duration < 0.3 or level < QUIET_RMS:
        return {**base, "status": "too_quiet", "text": "", "words": [], "confidence": None,
                "language": hint, "engine": None}

    last_error: Exception | None = None
    for engine in engines:
        t = time.time()
        try:
            out = engine.transcribe(audio, hint)
        except Exception as exc:
            last_error = exc
            log.warning("STT engine %s failed: %s", engine.name, exc)
            continue
        out.update(base, engine=engine.name, status="ok" if out["text"] else "empty")
        log.info("stt step=%s engine=%s lang=%s detected=%s(%.2f) conf=%s secs=%.1f/%.1f",
                 step, engine.name, out["language"], out.get("detected_language"),
                 out.get("detected_prob") or 0, out["confidence"], time.time() - t, duration)
        return out
    raise SttError(f"all speech-to-text engines failed: {last_error}")
