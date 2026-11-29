import io
import os
import tempfile
import wave
from pathlib import Path

os.environ.setdefault("DB_PATH", os.path.join(tempfile.mkdtemp(), "test.db"))
os.environ["DEMO_SEED"] = "0"
os.environ["WHISPER_PRELOAD"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import stt  # noqa: E402
from app.main import app  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "en_fever.wav"
MODEL_READY = (Path(os.environ.get("WHISPER_CACHE", stt.MODELS_DIR)) / f"faster-whisper-{stt.ENGINES['whisper'].model_size}" / "model.bin").is_file()
whisper_installed = pytest.mark.skipif(not stt.ENGINES["whisper"].available(), reason="faster-whisper not installed")


def silence(seconds=2.0) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\0\0" * int(16000 * seconds))
    return buf.getvalue()


@whisper_installed
def test_silence_is_too_quiet_without_running_the_model():
    out = stt.transcribe(silence(), hint="ta")
    assert out["status"] == "too_quiet" and out["text"] == ""


@whisper_installed
def test_decode_resamples_to_16k_mono():
    audio = stt.decode(FIXTURE.read_bytes())
    assert 5.0 < len(audio) / stt.SAMPLE_RATE < 6.0
    assert audio.dtype.name == "float32" and abs(audio).max() <= 1.0


def test_stt_endpoint_rejects_bad_input(monkeypatch):
    client = TestClient(app)
    monkeypatch.setenv("STT_ENGINES", "")
    assert client.post("/api/stt", content=b"x").status_code == 503
    assert client.get("/api/status").json()["stt"]["server_stt"] is False
    monkeypatch.setenv("STT_ENGINES", "whisper")
    if stt.ENGINES["whisper"].available():
        assert client.post("/api/stt", content=b"").status_code == 400
        assert client.post("/api/stt", content=b"not audio").status_code == 503


def test_word_scores_are_kept_for_the_doctor():
    client = TestClient(app)
    words = [{"w": "moonu", "p": 0.9}, {"w": "naala", "p": 0.4}, {"w": "fever", "p": 0.95}]
    state = {"lang": "ta", "name": "Test", "age": 40, "complaint": ["moonu naala fever"],
             "transcript": [{"step": "complaint", "text": "moonu naala fever", "confidence": 0.75,
                             "language": "ta", "engine": "whisper", "words": words}]}
    saved = client.post("/api/sessions", json=state).json()
    rec = next(p for p in client.get("/api/queue").json() if p["id"] == saved["id"])
    assert rec["original_transcript"][0]["words"][1] == {"w": "naala", "p": 0.4}
    assert rec["original_transcript"][0]["language"] == "ta"


@pytest.mark.skipif(not MODEL_READY, reason="Whisper model not downloaded")
def test_whisper_detects_english_even_with_a_tamil_session_hint():
    client = TestClient(app)
    out = client.post("/api/stt?lang=ta&step=complaint", content=FIXTURE.read_bytes()).json()
    assert out["status"] == "ok" and out["language"] == "en" and out["engine"] == "whisper"
    assert "fever" in out["text"].lower() and "three days" in out["text"].lower()
    assert out["words"] and all(0 <= w["p"] <= 1 for w in out["words"])
