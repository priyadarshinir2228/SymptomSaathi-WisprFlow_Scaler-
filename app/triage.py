"""Red-flag rules, follow-up question choice and the spoken read-back.

The rules are deliberately fixed and auditable. An LLM (when a key is set)
may only *raise* urgency, never lower what these rules decide.
"""
from __future__ import annotations

from .lexicon import label

LEVELS = {"green": 0, "amber": 1, "red": 2}


def higher(a: str, b: str) -> str:
    return a if LEVELS.get(a, 0) >= LEVELS.get(b, 0) else b


def assess(symptoms: list[dict], age: int | None = None) -> tuple[str, list[str], list[str]]:
    """Return (urgency, red_flags, amber_reasons) from extracted symptoms."""
    s = {x["name"]: x for x in symptoms}
    has = s.__contains__

    def days(name: str) -> int:
        return s.get(name, {}).get("duration_days") or 0

    red: list[str] = []
    amber: list[str] = []
    if has("chest_pain") and (has("sweating") or has("breathlessness") or has("radiating_pain")):
        red.append("Chest pain with sweating, breathlessness or spreading pain")
    if has("breathlessness"):
        red.append("Difficulty breathing")
    if has("bleeding"):
        red.append("Bleeding" + (" in pregnancy" if has("pregnancy") else ""))
    if has("confusion"):
        red.append("Confusion or loss of consciousness")
    if has("seizure"):
        red.append("Seizure")
    if has("unable_to_drink"):
        red.append("Cannot keep fluids down")
    if days("fever") > 7:
        red.append(f"Fever for {days('fever')} days (more than 7)")
    if has("fever") and has("rash") and (has("bleeding") or has("low_urine")):
        red.append("Fever with rash and bleeding or low urine (dengue warning signs)")

    if has("chest_pain") and not red:
        amber.append("Chest pain")
    if has("fever") and 3 <= days("fever") <= 7:
        amber.append(f"Fever for {days('fever')} days")
    if has("fever") and age is not None and age >= 60:
        amber.append("Fever in a patient aged 60 or over")
    if has("fever") and has("rash"):
        amber.append("Fever with rash")
    if has("dizziness"):
        amber.append("Dizziness")
    if has("low_urine"):
        amber.append("Passing less urine")
    if has("vomiting") and has("diarrhea"):
        amber.append("Vomiting with loose motions (dehydration risk)")
    if has("pregnancy"):
        amber.append("Pregnant patient")
    if has("blurred_vision"):
        amber.append("Blurred vision")
    if any(x.get("severity") == "severe" for x in symptoms):
        amber.append("Patient describes severe symptoms")

    urgency = "red" if red else "amber" if amber else "green"
    return urgency, red, amber


# Follow-up questions. kind: yesno -> a "yes" adds `adds`; "no" with `on_no` adds that.
# kind: number -> sets duration of `target`.
QUESTIONS: dict[str, dict] = {
    "fever_days": {"kind": "number", "target": "fever",
                   "ta": "எத்தனை நாளா காய்ச்சல் இருக்கு?", "en": "How many days have you had fever?",
                   "hi": "कितने दिन से बुखार है?"},
    "rash": {"kind": "yesno", "adds": "rash", "ta": "உடம்பில் தடிப்பு அல்லது சிவப்பு புள்ளி இருக்கா?",
             "en": "Is there any rash or red spots on the body?", "hi": "क्या शरीर पर दाने या लाल धब्बे हैं?"},
    "bleeding_gums": {"kind": "yesno", "adds": "bleeding", "ta": "ஈறு அல்லது மூக்கில் இரத்தம் வருதா?",
                      "en": "Any bleeding from the gums or nose?", "hi": "क्या मसूड़ों या नाक से खून आता है?"},
    "dizzy": {"kind": "yesno", "adds": "dizziness", "ta": "தலை சுத்துதா, மயக்கமா இருக்கா?",
              "en": "Do you feel dizzy or faint?", "hi": "क्या चक्कर या कमजोरी से बेहोशी जैसा लगता है?"},
    "urine": {"kind": "yesno", "adds": "low_urine", "ta": "சிறுநீர் வழக்கத்தை விட குறைவா போகுதா?",
              "en": "Are you passing less urine than usual?", "hi": "क्या पेशाब सामान्य से कम हो रहा है?"},
    "radiating": {"kind": "yesno", "adds": "radiating_pain", "ta": "வலி கை அல்லது தாடைக்குப் பரவுதா?",
                  "en": "Does the pain spread to your arm or jaw?", "hi": "क्या दर्द हाथ या जबड़े तक जाता है?"},
    "sweat": {"kind": "yesno", "adds": "sweating", "ta": "வலியோடு வியர்வை வருதா?",
              "en": "Are you sweating with the pain?", "hi": "क्या दर्द के साथ पसीना आ रहा है?"},
    "breath": {"kind": "yesno", "adds": "breathlessness", "ta": "மூச்சு விட சிரமமா இருக்கா?",
               "en": "Is it hard to breathe?", "hi": "क्या सांस लेने में तकलीफ है?"},
    "fluids": {"kind": "yesno", "on_no": "unable_to_drink", "ta": "தண்ணீர் குடிச்சா உள்ளே தங்குதா?",
               "en": "When you drink water, does it stay down?", "hi": "पानी पीने पर क्या वह पेट में रुकता है?"},
    "blood_cough": {"kind": "yesno", "adds": "bleeding", "ta": "இருமும்போது இரத்தம் வருதா?",
                    "en": "Is there blood when you cough?", "hi": "क्या खांसी में खून आता है?"},
    "blood_stool": {"kind": "yesno", "adds": "bleeding", "ta": "மலத்தில் இரத்தம் வருதா?",
                    "en": "Is there blood in your stool?", "hi": "क्या मल में खून आता है?"},
    "vision": {"kind": "yesno", "adds": "blurred_vision", "ta": "கண் பார்வை மங்கலா இருக்கா?",
               "en": "Is your vision blurred?", "hi": "क्या धुंधला दिखता है?"},
    "pregnant_bleed": {"kind": "yesno", "adds": "bleeding", "ta": "இரத்தப்போக்கு இருக்கா?",
                       "en": "Is there any bleeding?", "hi": "क्या खून आ रहा है?"},
}

# symptom -> ordered question ids, most safety-critical first
PLAN = {
    "chest_pain": ["radiating", "sweat", "breath"],
    "fever": ["fever_days", "rash", "bleeding_gums", "urine", "dizzy"],
    "vomiting": ["fluids", "dizzy"],
    "diarrhea": ["fluids", "blood_stool"],
    "cough": ["breath", "blood_cough"],
    "stomach_pain": ["fluids", "blood_stool"],
    "headache": ["vision", "dizzy"],
    "pregnancy": ["pregnant_bleed", "dizzy"],
    "body_pain": ["fever_days"],
}
GENERIC = ["breath", "dizzy"]


def choose_followups(symptoms: list[dict], negated: set[str] | None = None, limit: int = 4) -> list[str]:
    present = {s["name"]: s for s in symptoms}
    negated = negated or set()
    chosen: list[str] = []
    order = [q for name in present for q in PLAN.get(name, [])] or GENERIC
    for qid in order:
        q = QUESTIONS[qid]
        if qid in chosen:
            continue
        if q["kind"] == "number":
            if q["target"] not in present or present[q["target"]].get("duration_days"):
                continue
        elif q.get("adds") in present or q.get("adds") in negated:
            continue  # already told us
        chosen.append(qid)
        if len(chosen) == limit:
            break
    return chosen


def question_payload(qid: str, lang: str) -> dict:
    q = QUESTIONS[qid]
    return {"id": qid, "kind": q["kind"], "text": q.get(lang, q["en"])}


READBACK = {
    "ta": {"took": "சாப்பிட்ட மருந்து", "for": "", "ask": "இது சரியா? ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.",
           "years": "வயது", "nomed": "மருந்து எதுவும் சாப்பிடவில்லை", "male": "ஆண்", "female": "பெண்"},
    "en": {"took": "Medicines taken", "for": "for", "ask": "Is this correct? Say yes or no.",
           "years": "years", "nomed": "No medicines taken", "male": "male", "female": "female"},
    "hi": {"took": "ली गई दवा", "for": "", "ask": "क्या यह सही है? हाँ या नहीं बोलिए।",
           "years": "साल", "nomed": "कोई दवा नहीं ली", "male": "पुरुष", "female": "महिला"},
}


def readback(name: str, age: int | None, symptoms: list[dict], medicines: list[str], lang: str,
             gender: str | None = None) -> str:
    r = READBACK.get(lang, READBACK["en"])
    parts = []
    head = name or ""
    if age:
        head += f", {age} {r['years']}"
    if gender in ("male", "female"):
        head += f", {r[gender]}"
    if head:
        parts.append(head.strip(", "))
    for s in symptoms:
        text = label(s["name"], lang)
        if s.get("duration_days"):
            unit = label("day" if s["duration_days"] == 1 else "days", lang)
            d = f"{s['duration_days']} {unit}"
            text = f"{text} {r['for']} {d}" if lang == "en" else f"{d} {text}"
        parts.append(text)
    meds = ", ".join(label(m, lang) for m in medicines)
    parts.append(f"{r['took']}: {meds}" if medicines else r["nomed"])
    return ". ".join(p.strip() for p in parts if p.strip()) + ". " + r["ask"]


def english_summary(name: str, age: int | None, symptoms: list[dict], medicines: list[str],
                    gender: str | None = None) -> str:
    bits = []
    for s in symptoms:
        t = label(s["name"], "en")
        if s.get("duration_days"):
            t += f" for {s['duration_days']} day" + ("s" if s["duration_days"] != 1 else "")
        if s.get("severity") == "severe":
            t = "severe " + t
        bits.append(t)
    who = f"{name or 'Patient'}" + (f", {age}y" if age else "") + (
        f" {gender[0].upper()}" if gender in ("male", "female") else "")
    meds = ", ".join(medicines) if medicines else "none reported"
    return f"{who}: {'; '.join(bits) or 'no specific symptoms captured'}. Medicines: {meds}."
