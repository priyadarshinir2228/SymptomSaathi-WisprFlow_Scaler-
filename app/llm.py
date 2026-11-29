"""Optional Claude-based extraction.

Used only when ANTHROPIC_API_KEY is set. The model extracts fields and an
English translation; it never talks to the patient and never decides the
final urgency on its own (see triage.higher). Any failure falls back to the
offline rules, so the kiosk keeps working.
"""
from __future__ import annotations

import json
import logging
import os

from .lexicon import SYMPTOMS

log = logging.getLogger("saathi.llm")
MODEL = "claude-opus-5-5"
CANONICAL = sorted(SYMPTOMS) + ["unable_to_drink", "low_urine", "radiating_pain", "other"]

SYSTEM = (
    "You extract structured intake information for a doctor at a rural Primary Health Centre in "
    "Tamil Nadu, India. The input is a speech-recognition transcript of a patient's spoken answers, "
    "one line per answer, labelled with the question step ([name], [gender], [complaint], ...). It may "
    "be in Tamil script, Tamil written in English letters, English, Hindi, or a mix, and may contain "
    "recognition errors. Extract only what the patient actually said; never guess. Do not diagnose and "
    "do not give advice. name is the patient's name or '' if not said; age is in years or -1 if not "
    "said; gender is male, female or unknown (only from what was said, never from the name). language "
    "is the main language spoken: ta, en, hi, or mixed. Use the canonical symptom names given in the "
    "schema; use 'other' with a detail for anything else. duration_days is -1 when not stated. "
    "red_flags lists, in short English phrases, any emergency warning signs the patient mentioned "
    "(for example chest pain with sweating, difficulty breathing, bleeding, unable to keep fluids "
    "down, confusion, seizure, bleeding in pregnancy, fever over 7 days); empty if none. urgency is "
    "red for emergency warning signs, amber for needs prompt attention, green otherwise; when unsure "
    "choose the more urgent. english_translation is a faithful English rendering of what the patient said."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "gender": {"type": "string", "enum": ["male", "female", "unknown"]},
        "language": {"type": "string", "enum": ["ta", "en", "hi", "mixed"]},
        "chief_complaint": {"type": "string"},
        "symptoms": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "enum": CANONICAL},
                    "detail": {"type": "string"},
                    "duration_days": {"type": "integer"},
                    "severity": {"type": "string", "enum": ["mild", "moderate", "severe", "unknown"]},
                },
                "required": ["name", "detail", "duration_days", "severity"],
                "additionalProperties": False,
            },
        },
        "red_flags": {"type": "array", "items": {"type": "string"}},
        "medicines": {"type": "array", "items": {"type": "string"}},
        "urgency": {"type": "string", "enum": ["red", "amber", "green"]},
        "english_translation": {"type": "string"},
    },
    "required": ["name", "age", "gender", "language", "chief_complaint", "symptoms", "red_flags", "medicines",
                 "urgency", "english_translation"],
    "additionalProperties": False,
}


def enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


def extract(transcript: str, language: str) -> dict | None:
    if not enabled() or not transcript.strip():
        return None
    try:
        import anthropic

        client = anthropic.Anthropic(timeout=30.0, max_retries=1)
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=4000,
            system=SYSTEM,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": f"Session language: {language}\nTranscript:\n{transcript}"}],
        )
        if response.stop_reason != "end_turn":
            log.warning("LLM stopped with %s; using rules only", response.stop_reason)
            return None
        text = next(b.text for b in response.content if b.type == "text")
        data = json.loads(text)
        for s in data.get("symptoms", []):
            if s.get("duration_days", -1) < 0:
                s["duration_days"] = None
        if data.get("age", -1) < 0:
            data["age"] = None
        return data
    except Exception as exc:  # network, auth, refusal, parsing: never block the kiosk
        log.warning("LLM extraction failed, using rules only: %s", exc)
        return None
