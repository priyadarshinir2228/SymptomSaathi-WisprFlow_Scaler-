import os
import tempfile

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["DEMO_SEED"] = "0"
os.environ["WHISPER_PRELOAD"] = "0"
os.environ.pop("ANTHROPIC_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import triage  # noqa: E402
from app.extractor import classify_yes_no, extract_symptoms, find_number, parse_name_age  # noqa: E402
from app.main import app  # noqa: E402


def names(text):
    return {s["name"]: s for s in extract_symptoms(text).symptom_list()}


@pytest.mark.parametrize("text", [
    "moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu",
    "மூணு நாளா காய்ச்சல், உடம்பு வலிக்குது, நேத்து ராத்திரி வாந்தி வந்துச்சு",
    "I have had fever for 3 days, body pain and I vomited last night",
    "तीन दिन से बुखार है, बदन दर्द और कल रात उल्टी हुई",
])
def test_same_story_in_four_languages(text):
    s = names(text)
    assert {"fever", "body_pain", "vomiting"} <= set(s)
    assert s["fever"]["duration_days"] == 3


def test_negation_and_false_friends():
    s = names("fever illa, aana cough irukku rendu vaaram. BP high, blood sugar normal")
    assert "fever" not in s and "bleeding" not in s
    assert s["cough"]["duration_days"] == 14


@pytest.mark.parametrize("text,expected", [
    ("ஆமா", "yes"), ("இல்லை", "no"), ("aama", "yes"), ("illa", "no"), ("हाँ", "yes"),
    ("नहीं", "no"), ("theriyala", "unknown"), ("hmm", "unclear"),
])
def test_yes_no(text, expected):
    assert classify_yes_no(text) == expected


def test_numbers_and_names():
    assert find_number("anju naal") == 5
    assert find_number("ஒரு வாரம்") == 7
    assert parse_name_age("என் பேரு முருகன் 62 வயசு") == ("முருகன்", 62)


@pytest.mark.parametrize("text,flag", [
    ("nenju vali, vervai varudhu", "Chest pain"),
    ("மூச்சு விட முடியல", "Difficulty breathing"),
    ("பத்து நாளா ஜுரம்", "Fever for 10 days"),
    ("pregnant, bleeding since morning", "Bleeding in pregnancy"),
    ("வலிப்பு வந்துச்சு", "Seizure"),
])
def test_red_flags(text, flag):
    urgency, red, _ = triage.assess(extract_symptoms(text).symptom_list())
    assert urgency == "red"
    assert any(r.startswith(flag) for r in red)


def test_llm_can_only_raise_urgency():
    assert triage.higher("red", "green") == "red"
    assert triage.higher("green", "amber") == "amber"


def test_followups_skip_what_was_already_said():
    s = extract_symptoms("moonu naala fever, rash irukku").symptom_list()
    qs = triage.choose_followups(s)
    assert "fever_days" not in qs and "rash" not in qs and len(qs) <= 4


def test_full_session_via_api():
    client = TestClient(app)
    with client:
        assert "key not set" in client.get("/api/status").json()["ai_extraction"]
        state = {
            "lang": "ta", "name": "முருகன்", "age": 62,
            "complaint": ["மூணு நாளா காய்ச்சல், உடம்பு வலிக்குது"],
            "answers": [{"qid": "rash", "text": "ஆமா"}, {"qid": "bleeding_gums", "text": "ஆமா"}],
            "medicine_text": "dolo rendu tablet",
            "transcript": [{"step": "complaint", "text": "மூணு நாளா காய்ச்சல்", "confidence": 0.4}],
        }
        rec = client.post("/api/compute", json={"state": state}).json()
        assert rec["urgency"] == "red"  # fever + rash + bleeding gums
        assert "paracetamol" in rec["medicines"]
        assert rec["readback"].endswith("சொல்லுங்கள்.")
        saved = client.post("/api/sessions", json=state).json()
        assert saved["urgency"] == "red" and saved["token"] >= 1
        queue = client.get("/api/queue").json()
        assert queue[0]["id"] == saved["id"]
        assert client.post(f"/api/sessions/{saved['id']}/seen").json()["ok"]
        assert all(p["id"] != saved["id"] for p in client.get("/api/queue").json())
