"""Field test: run real recordings through speech-to-text and extraction, and print a Markdown table.

Record each speaker saying one of the scripts below (a phone voice recorder is fine; m4a, mp3, wav, ogg and
webm all work). Name each file <script>_<speaker>.<ext>, for example murugan_amma.m4a or selvi_madurai1.wav.

    python tools/field_test.py recordings/

Scripts (say them naturally; small changes in wording are fine):
  murugan  "Murugan, 62 vayasu. Moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu."
  selvi    "Selvi, 48. Nenju vali romba irukku, vervai varudhu, moochu vanguthu."
  arun     "My name is Arun, 29. I have a cough and cold for two days and a sore throat."
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DEMO_SEED", "0")

from app import stt, triage  # noqa: E402
from app.extractor import extract_symptoms, parse_name_age  # noqa: E402

EXPECTED = {
    "murugan": {"lang": "ta", "age": 62, "symptoms": {"fever", "body_pain", "vomiting"}, "fever_days": 3,
                "urgency": "amber"},
    "selvi": {"lang": "ta", "age": 48, "symptoms": {"chest_pain", "sweating", "breathlessness"}, "urgency": "red"},
    "arun": {"lang": "en", "age": 29, "symptoms": {"cough", "cold", "sore_throat"}, "urgency": "green"},
}
AUDIO = {".wav", ".m4a", ".mp3", ".ogg", ".webm", ".opus", ".aac", ".flac", ".mp4"}


def main(folder: str) -> None:
    files = sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in AUDIO)
    if not files:
        sys.exit(f"No recordings in {folder}")
    rows, hits = [], {"lang": 0, "age": 0, "symptoms": 0, "urgency": 0}
    scored = 0
    for f in files:
        script = f.stem.split("_")[0].lower()
        exp = EXPECTED.get(script)
        t = time.time()
        out = stt.transcribe(f.read_bytes(), hint=None, step="field_test")
        secs = time.time() - t
        text = out["text"]
        ex = extract_symptoms(text)
        found = {s["name"]: s for s in ex.symptom_list()}
        _, age = parse_name_age(text)
        urgency, _, _ = triage.assess(list(found.values()), age)
        low = [w["w"] for w in out.get("words", []) if w["p"] < stt.LOW_WORD_PROB]
        if exp:
            scored += 1
            ok = {
                "lang": out["language"] == exp["lang"],
                "age": age == exp["age"],
                "symptoms": exp["symptoms"] <= set(found),
                "urgency": urgency == exp["urgency"],
            }
            for k, v in ok.items():
                hits[k] += v
            missing = ", ".join(sorted(exp["symptoms"] - set(found))) or "none"
        else:
            ok, missing = {}, "(unknown script)"
        mark = lambda k: "✅" if ok.get(k) else ("❌" if ok else "")  # noqa: E731
        rows.append(f"| {f.name} | {out['language']} {mark('lang')} | {age} {mark('age')} | {missing} "
                     f"{mark('symptoms')} | {urgency} {mark('urgency')} | {out['confidence']} | "
                     f"{', '.join(low[:5]) or '-'} | {secs:.1f}s | {text} |")
    print(f"Whisper model: {stt.ENGINES['whisper'].model_size}\n")
    print("| File | Language | Age | Missed symptoms | Urgency | Confidence | Unsure words | Time | Transcript |")
    print("|---|---|---|---|---|---|---|---|---|")
    print("\n".join(rows))
    if scored:
        print(f"\nOf {scored} scored recordings: " + ", ".join(
            f"{k} correct {v}/{scored}" for k, v in hits.items()))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "recordings")
