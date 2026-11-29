import os
import tempfile

os.environ.setdefault("DB_PATH", os.path.join(tempfile.mkdtemp(), "test.db"))
os.environ["DEMO_SEED"] = "0"
os.environ["WHISPER_PRELOAD"] = "0"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import llm, main  # noqa: E402
from app.extractor import classify_gender, parse_name_age  # noqa: E402

client = TestClient(main.app)


@pytest.mark.parametrize("text,expected", [
    ("Murugan, 62 vayasu", ("Murugan", 62)),
    ("முருகன், அறுபத்தி ரெண்டு வயசு", ("முருகன்", 62)),
    ("my name is Lakshmi, sixty two years", ("Lakshmi", 62)),
    ("Selvi aruvathu vayasu", ("Selvi", 60)),
    ("Ravi age 250", ("Ravi", None)),  # misheard, not an age
    ("Mera naam Ravi hai, chalis saal", ("Ravi", 40)),
    ("मेरा नाम रवि है, चालीस साल", ("रवि", 40)),
    ("Haider, 35", ("Haider", 35)),  # filler words are removed as whole words only
    ("Selvi, naapathi ettu vayasu", ("Selvi", 48)),
])
def test_name_and_spoken_age(text, expected):
    assert parse_name_age(text) == expected


def test_long_reply_is_not_taken_as_a_whole_name():
    name, _ = parse_name_age("I have had fever for three days, body pain, and I vomited last night")
    assert len(name.split()) <= 3


@pytest.mark.parametrize("text,expected", [
    ("ஆம்பள", "male"), ("நான் பெண்", "female"), ("pombala", "female"), ("aan", "male"),
    ("woman", "female"), ("I am a man", "male"), ("महिला", "female"), ("पुरुष", "male"),
    ("hmm", None), ("ஆண்டு", None),  # "year", not "male"
])
def test_gender(text, expected):
    assert classify_gender(text) == expected


def base_state(**kw):
    state = {"lang": "ta", "name": "Lakshmi", "age": 55, "gender_text": "pombala",
             "complaint": ["moonu naala fever"], "transcript": []}
    state.update(kw)
    return state


def test_saved_record_matches_the_documented_schema():
    saved = client.post("/api/sessions", json=base_state()).json()
    summary = client.get(f"/api/sessions/{saved['id']}/summary").json()
    assert list(summary) == main.SPEC_FIELDS
    assert summary["gender"] == "female" and summary["language"] == "ta" and summary["age"] == 55
    assert summary["symptoms"][0] == {"name": "fever", "duration_days": 3, "severity": "unknown"}
    assert client.get("/api/sessions/999999/summary").status_code == 404


def test_gender_in_readback_and_pregnancy_implies_female():
    rec = client.post("/api/compute", json={"state": base_state()}).json()
    assert rec["readback"].startswith("Lakshmi, 55 வயது, பெண்")
    rec = client.post("/api/compute", json={"state": base_state(gender_text=None, complaint=["pregnant, vomiting"])}).json()
    assert rec["gender"] == "female"
    rec = client.post("/api/compute", json={"state": base_state(gender_text=None)}).json()
    assert rec["gender"] == "not stated"


@pytest.mark.parametrize("fix,check", [
    ("illa, fever anju naal aachu", lambda s: s["fever"]["duration_days"] == 5),   # corrected duration wins
    ("vomit illa", lambda s: "vomiting" not in s and "fever" in s),                # a symptom removed
    ("thalai valikkudhu", lambda s: "headache" in s and s["fever"]["duration_days"] == 3),  # one added, rest kept
])
def test_readback_correction_updates_the_summary(fix, check):
    state = base_state(complaint=["moonu naala fever, nethu raathiri vomit aachu", fix])
    rec = client.post("/api/compute", json={"state": state}).json()
    assert check({s["name"]: s for s in rec["symptoms"]})


def test_llm_fills_gaps_and_can_only_raise_urgency(monkeypatch):
    fake = {"name": "Kannan", "age": 70, "gender": "male", "language": "mixed", "chief_complaint": "Fever",
            "symptoms": [{"name": "fever", "detail": "", "duration_days": 3, "severity": "moderate"}],
            "red_flags": ["fainted twice"], "medicines": [], "urgency": "green",
            "english_translation": "Fever for three days, fainted twice."}
    monkeypatch.setattr(llm, "extract", lambda text, lang: fake)
    rec = client.post("/api/compute", json={"state": base_state(name="", age=None, gender_text=None),
                                             "use_llm": True}).json()
    assert (rec["name"], rec["age"], rec["gender"]) == ("Kannan", 70, "male")
    assert "AI noted: fainted twice" in rec["amber_reasons"]
    assert rec["urgency"] == "amber"  # model said green, but its own red flag raises it
    # rules win where they have an answer
    rec = client.post("/api/compute", json={"state": base_state(), "use_llm": True}).json()
    assert (rec["name"], rec["age"], rec["gender"]) == ("Lakshmi", 55, "female")
