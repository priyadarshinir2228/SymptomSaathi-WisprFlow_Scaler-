"""Symptom Saathi: voice-first symptom intake for PHC waiting rooms."""
from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

import threading

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, llm, stt, triage
from .extractor import (classify_gender, classify_yes_no, extract_medicines, extract_symptoms, find_number,
                        parse_name_age)

logging.basicConfig(level=logging.INFO)
STATIC = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init()
    if os.environ.get("DEMO_SEED", "1") == "1" and db.count() == 0:
        seed_demo()
    if os.environ.get("WHISPER_PRELOAD", "1") == "1" and "whisper" in stt.status()["engines"]:
        # load (and on first run download) the model in the background so the first patient isn't kept waiting
        threading.Thread(target=_preload_whisper, daemon=True).start()
    yield


def _preload_whisper() -> None:
    try:
        stt.ENGINES["whisper"].model()
    except Exception as exc:
        logging.warning("Whisper preload failed; kiosk will use browser speech recognition: %s", exc)


app = FastAPI(title="Symptom Saathi", lifespan=lifespan)


class Word(BaseModel):
    w: str
    p: float


class Utterance(BaseModel):
    step: str
    text: str
    confidence: float | None = None
    language: str | None = None  # language detected for this answer
    engine: str | None = None    # whisper, indic, or browser
    words: list[Word] | None = None  # per-word probabilities, when the engine gives them


class Answer(BaseModel):
    qid: str
    text: str


class SessionState(BaseModel):
    lang: str = "ta"
    name: str = ""
    age: int | None = None
    gender_text: str | None = None  # the patient's answer to "Are you a man or a woman?"
    complaint: list[str] = Field(default_factory=list)  # main complaint + any corrections
    answers: list[Answer] = Field(default_factory=list)
    medicine_text: str | None = None
    transcript: list[Utterance] = Field(default_factory=list)
    llm_data: dict | None = None  # returned by an earlier /api/compute call with use_llm


class ComputeRequest(BaseModel):
    state: SessionState
    use_llm: bool = False


class TextIn(BaseModel):
    text: str


def compute(state: SessionState, use_llm: bool = False) -> dict:
    lang = state.lang if state.lang in ("ta", "en", "hi") else "en"
    complaint_text = " , ".join(state.complaint)
    ex = extract_symptoms(state.complaint[0] if state.complaint else "")
    symptoms = {s["name"]: s for s in ex.symptom_list()}
    negated = set(ex.negated)
    # complaint[1:] are corrections spoken at the read-back: they override what was said before
    for fix in state.complaint[1:]:
        fx = extract_symptoms(fix)
        for s in fx.symptom_list():
            old = symptoms.get(s["name"], {})
            symptoms[s["name"]] = {
                "name": s["name"],
                "duration_days": s.get("duration_days") or old.get("duration_days"),
                "severity": s["severity"] if s.get("severity") != "unknown" else old.get("severity", "unknown"),
            }
            negated.discard(s["name"])
        for name in fx.negated:  # "vomit illa" -> remove it
            symptoms.pop(name, None)
            negated.add(name)
        ex.medicines.extend(m for m in fx.medicines if m not in ex.medicines)

    llm_data = state.llm_data
    if use_llm and complaint_text.strip():
        # the model sees every answer so far (name, gender, complaint), labelled by step
        spoken = "\n".join(f"[{u.step}] {u.text}" for u in state.transcript) or f"[complaint] {complaint_text}"
        llm_data = llm.extract(spoken, lang)
    if llm_data:
        for s in llm_data.get("symptoms", []):
            if s["name"] != "other" and s["name"] not in symptoms and s["name"] not in negated:
                symptoms[s["name"]] = {k: s.get(k) for k in ("name", "duration_days", "severity")}
            elif s["name"] in symptoms and not symptoms[s["name"]].get("duration_days"):
                symptoms[s["name"]]["duration_days"] = s.get("duration_days")

    followups = triage.choose_followups(list(symptoms.values()), negated)

    # apply follow-up answers
    unclear = []
    for a in state.answers:
        q = triage.QUESTIONS.get(a.qid)
        if not q:
            continue
        if q["kind"] == "number":
            n = find_number(a.text)
            if n is not None and q["target"] in symptoms:
                symptoms[q["target"]]["duration_days"] = n
            elif n is None:
                unclear.append(q["en"])
            continue
        verdict = classify_yes_no(a.text)
        if verdict == "yes" and q.get("adds"):
            symptoms.setdefault(q["adds"], {"name": q["adds"], "duration_days": None, "severity": "unknown"})
        elif verdict == "no" and q.get("on_no"):
            symptoms.setdefault(q["on_no"], {"name": q["on_no"], "duration_days": None, "severity": "unknown"})
        elif verdict in ("unclear", "unknown"):
            unclear.append(q["en"] + (" (patient unsure)" if verdict == "unknown" else " (answer unclear)"))
    answered = {a.qid for a in state.answers}
    followups = [q for q in followups if q not in answered]

    medicines: list[str] = ex.medicines[:]
    if state.medicine_text:
        if classify_yes_no(state.medicine_text) == "no" and not extract_medicines(state.medicine_text):
            pass
        else:
            for m in extract_medicines(state.medicine_text) or ["unspecified (see transcript)"]:
                if m not in medicines:
                    medicines.append(m)

    sym_list = list(symptoms.values())
    name, age = state.name, state.age
    if llm_data:  # the rules come first; the model only fills what they missed
        name = name or llm_data.get("name") or ""
        if age is None and isinstance(llm_data.get("age"), int) and 0 < llm_data["age"] < 120:
            age = llm_data["age"]
    gender = classify_gender(state.gender_text or "")
    if not gender and "pregnancy" in symptoms:
        gender = "female"
    if not gender and llm_data and llm_data.get("gender") in ("male", "female"):
        gender = llm_data["gender"]
    gender = gender or "not stated"

    urgency, red_flags, amber = triage.assess(sym_list, age)
    llm_urgency = (llm_data or {}).get("urgency")
    if llm_urgency:
        urgency = triage.higher(urgency, llm_urgency)
        if llm_urgency == "red" and not red_flags:
            amber.append("AI suggested urgent review")
    if not red_flags:
        # warning signs the model heard but the fixed rules did not: shown to the doctor, raise to at least amber
        amber.extend(f"AI noted: {flag}" for flag in (llm_data or {}).get("red_flags", []) if flag)
    if unclear and urgency == "green":
        urgency = "amber"  # when unsure, choose amber over green
    if any(a.startswith("AI noted") for a in amber) and urgency == "green":
        urgency = "amber"

    english = (llm_data or {}).get("english_translation") or triage.english_summary(
        name, age, sym_list, medicines, gender)
    chief = (llm_data or {}).get("chief_complaint") or (
        triage.label(sym_list[0]["name"], "en").capitalize() if sym_list else "Not captured")
    return {
        "lang": lang,
        "language": lang,
        "name": name,
        "age": age,
        "gender": gender,
        "chief_complaint": chief,
        "symptoms": sym_list,
        "negated": sorted(negated),
        "medicines": medicines,
        "red_flags": red_flags,
        "amber_reasons": amber,
        "unclear": unclear,
        "urgency": urgency,
        "followups": [triage.question_payload(q, lang) for q in followups],
        "readback": triage.readback(name, age, sym_list, medicines, lang, gender),
        "english_translation": english,
        "original_transcript": [u.model_dump() for u in state.transcript],
        "llm_used": bool(llm_data),
        "llm_data": llm_data,
    }


@app.get("/api/status")
def status() -> dict:
    return {
        "ai_extraction": "on" if llm.enabled() else "key not set (using offline rules)",
        "model": llm.MODEL if llm.enabled() else None,
        "stt": stt.status(),
    }


MAX_AUDIO_BYTES = 8 * 1024 * 1024  # about 60 s of opus with plenty of headroom


@app.post("/api/stt")
async def speech_to_text(request: Request, lang: str | None = None, step: str = "") -> dict:
    """Transcribe one push-to-talk recording. The audio is held in memory only."""
    if not stt.status()["server_stt"]:
        raise HTTPException(503, "Server speech-to-text not available")
    data = await request.body()
    if not data:
        raise HTTPException(400, "Empty audio")
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, "Recording too long")
    hint = lang if lang in stt.LANGS else None
    try:
        from starlette.concurrency import run_in_threadpool

        return await run_in_threadpool(stt.transcribe, data, hint, step)
    except stt.SttError as exc:
        raise HTTPException(503, str(exc)) from exc
    finally:
        del data  # never kept


@app.post("/api/name")
def name(body: TextIn) -> dict:
    n, age = parse_name_age(body.text)
    return {"name": n, "age": age}


@app.post("/api/yesno")
def yesno(body: TextIn) -> dict:
    return {"result": classify_yes_no(body.text)}


@app.post("/api/gender")
def gender_route(body: TextIn) -> dict:
    return {"result": classify_gender(body.text)}


SPEC_FIELDS = ["name", "age", "gender", "language", "chief_complaint", "symptoms", "red_flags", "medicines",
               "urgency", "original_transcript", "english_translation"]


def spec_summary(record: dict) -> dict:
    """The record in the documented intake schema."""
    out = {k: record.get(k) for k in SPEC_FIELDS}
    out["symptoms"] = [{k: s.get(k) for k in ("name", "duration_days", "severity")} for s in out["symptoms"] or []]
    out["language"] = out["language"] or record.get("lang")
    return out


@app.get("/api/sessions/{session_id}/summary")
def session_summary(session_id: int) -> dict:
    record = db.get(session_id)
    if not record:
        raise HTTPException(404, "Session not found")
    return spec_summary(record)


@app.post("/api/compute")
def compute_route(req: ComputeRequest) -> dict:
    return compute(req.state, req.use_llm)


@app.post("/api/sessions")
def create_session(state: SessionState) -> dict:
    record = compute(state)
    record.pop("followups", None)
    record.pop("llm_data", None)
    saved = db.save(record)
    return {"token": saved["token"], "urgency": saved["urgency"], "id": saved["id"]}


@app.get("/api/queue")
def queue(include_seen: bool = False) -> list[dict]:
    return db.queue(include_seen)


@app.post("/api/sessions/{session_id}/seen")
def seen(session_id: int) -> dict:
    if not db.mark_seen(session_id):
        raise HTTPException(404, "Session not found")
    return {"ok": True}


DEMO = [
    SessionState(lang="ta", name="முருகன்", age=62, gender_text="ஆம்பள",
                 complaint=["மூணு நாளா காய்ச்சல், உடம்பு வலிக்குது, நேத்து ராத்திரி வாந்தி வந்துச்சு"],
                 answers=[Answer(qid="rash", text="இல்லை"), Answer(qid="bleeding_gums", text="இல்லை"),
                          Answer(qid="urine", text="ஆமா கொஞ்சம் குறைவா"), Answer(qid="dizzy", text="இல்ல")],
                 medicine_text="பாராசிட்டமால் ரெண்டு மாத்திரை"),
    SessionState(lang="ta", name="Selvi", age=48, gender_text="pombala",
                 complaint=["nenju vali romba irukku, vervai varudhu, moochu vanguthu"],
                 answers=[Answer(qid="radiating", text="aama left kai varaikkum")],
                 medicine_text="illa"),
    SessionState(lang="en", name="Arun", age=29, gender_text="male",
                 complaint=["I have a cough and cold for two days and a sore throat"],
                 answers=[Answer(qid="breath", text="no"), Answer(qid="blood_cough", text="no")],
                 medicine_text="cough syrup"),
]


# words Whisper would plausibly be unsure of, so the demo shows the doctor's underlining
DEMO_UNSURE = [{"ராத்திரி", "வந்துச்சு"}, {"vervai"}, set()]


def demo_utterance(st: SessionState, unsure: set[str]) -> Utterance:
    text = st.complaint[0]
    words = [Word(w=w, p=0.42 if w.strip(",.") in unsure else 0.93) for w in text.split()]
    conf = round(sum(w.p for w in words) / len(words), 3)
    return Utterance(step="complaint", text=text, confidence=conf, language=st.lang, engine="whisper", words=words)


def seed_demo() -> list[dict]:
    out = []
    for st, unsure in zip(DEMO, DEMO_UNSURE):
        st.transcript = [demo_utterance(st, unsure)]
        rec = compute(st)
        rec.pop("followups", None)
        rec.pop("llm_data", None)
        rec["demo"] = True
        out.append(db.save(rec))
    return out


@app.post("/api/demo/seed")
def demo_seed() -> dict:
    return {"added": len(seed_demo())}


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/kiosk")
def kiosk() -> FileResponse:
    return FileResponse(STATIC / "kiosk.html")


@app.get("/doctor")
def doctor() -> FileResponse:
    return FileResponse(STATIC / "doctor.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
