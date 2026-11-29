"""Offline, rule-based extraction from a spoken (transcribed) answer.

Works with no API key. Handles Tamil script, Tanglish, English and Hindi,
including code-mixed sentences such as
"moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu".
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import lexicon as lx

LATIN = re.compile(r"[a-z]")


def normalise(text: str) -> str:
    text = (text or "").lower().replace("’", "'")
    return re.sub(r"\s+", " ", text).strip()


def _find_all(text: str, form: str) -> list[int]:
    """Positions where `form` occurs. Latin forms need word boundaries;
    Tamil/Devanagari forms are matched as substrings (combining marks make
    \\b unreliable there, and Tamil suffixes attach to the stem)."""
    form = form.lower()
    if LATIN.search(form):
        pattern = r"(?<![a-z])" + re.escape(form)
        if len(form) <= 4:
            pattern += r"(?![a-z])"
        return [m.start() for m in re.finditer(pattern, text)]
    out, start = [], 0
    while (i := text.find(form, start)) != -1:
        out.append(i)
        start = i + 1
    return out


def _blank_false_friends(text: str) -> str:
    for ff in lx.FALSE_FRIENDS:
        for pos in _find_all(text, ff):
            text = text[:pos] + " " * len(ff) + text[pos + len(ff):]
    return text


def _is_negated(text: str, start: int, end: int) -> bool:
    after = text[end:end + 18]
    before = text[max(0, start - 10):start]
    if any(neg in after for neg in lx.NEGATIONS_AFTER):
        # "fever illa, but cough irukku" -> negation must come before the next comma
        clause = re.split(r"[,.;!?]| but | ஆனா", after)[0]
        if any(neg in clause for neg in lx.NEGATIONS_AFTER):
            return True
    return any(before.endswith(neg) for neg in lx.NEGATIONS_BEFORE)


def parse_number(token: str) -> int | None:
    token = token.strip().lower()
    if token.isdigit():
        return int(token)
    return lx.NUMBER_WORDS.get(token)


_UNIT_RE = "|".join(sorted(map(re.escape, lx.DAY_UNITS + lx.WEEK_UNITS), key=len, reverse=True))
DURATION_RE = re.compile(r"(\d+|[^\s\d,.]+)\s*(" + _UNIT_RE + r")")


def find_durations(text: str) -> list[tuple[int, int]]:
    """Return (position, days) for each duration phrase in the text."""
    found = []
    for m in DURATION_RE.finditer(text):
        n = parse_number(m.group(1))
        if n is None:
            continue
        days = n * 7 if m.group(2) in lx.WEEK_UNITS else n
        found.append((m.start(), days))
    for word in lx.YESTERDAY:
        for pos in _find_all(text, word):
            found.append((pos, 1))
    return sorted(found)


def find_number(text: str) -> int | None:
    text = normalise(text)
    durations = find_durations(text)
    if durations:
        return durations[0][1]
    m = re.search(r"\d+", text)
    if m:
        return int(m.group())
    for tok in re.split(r"[\s,.]+", text):
        if (n := lx.NUMBER_WORDS.get(tok)) is not None and tok not in ("a", "an", "do"):
            return n
    return None


def _clause_spans(text: str) -> list[tuple[int, int]]:
    spans, start = [], 0
    for m in re.finditer(r"[,.;!?।]| and | aur | but | ஆனா | மற்றும் |और", text):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(text)))
    return spans


@dataclass
class Symptom:
    name: str
    duration_days: int | None = None
    severity: str = "unknown"

    def to_dict(self) -> dict:
        return {"name": self.name, "duration_days": self.duration_days, "severity": self.severity}


@dataclass
class Extraction:
    symptoms: dict[str, Symptom] = field(default_factory=dict)
    negated: set[str] = field(default_factory=set)
    medicines: list[str] = field(default_factory=list)

    def symptom_list(self) -> list[dict]:
        return [s.to_dict() for s in self.symptoms.values()]


def extract_symptoms(text: str) -> Extraction:
    raw = normalise(text)
    text = _blank_false_friends(raw)
    hits: list[tuple[int, str, int]] = []  # (pos, name, end)
    result = Extraction()
    for name, forms in lx.SYMPTOMS.items():
        for form in forms:
            for pos in _find_all(text, form):
                end = pos + len(form)
                if _is_negated(text, pos, end):
                    result.negated.add(name)
                else:
                    hits.append((pos, name, end))
    hits.sort()
    durations = find_durations(text)
    clauses = _clause_spans(text)
    for pos, name, end in hits:
        if name in result.symptoms or name in result.negated:
            continue
        sym = Symptom(name)
        c_start, c_end = next(((a, b) for a, b in clauses if a <= pos < b), (0, len(text)))
        # a duration phrase in the same clause ("moonu naala fever") belongs to this symptom
        near = [(abs(dpos - pos), days) for dpos, days in durations if c_start <= dpos < c_end]
        if near:
            sym.duration_days = min(near)[1]
        if any(w in text[c_start:c_end] for w in lx.SEVERE_WORDS):
            sym.severity = "severe"
        result.symptoms[name] = sym
    # a single duration with no nearby symptom applies to the first symptom
    if durations and result.symptoms:
        first = next(iter(result.symptoms.values()))
        if first.duration_days is None:
            first.duration_days = durations[0][1]
    result.medicines = extract_medicines(raw)
    return result


def extract_medicines(text: str) -> list[str]:
    text = normalise(text)
    found = []
    for name, forms in lx.MEDICINES.items():
        if any(_find_all(text, f) for f in forms):
            found.append(name)
    if len(found) > 1 and "unknown tablet" in found:
        found.remove("unknown tablet")
    return found


def classify_yes_no(text: str) -> str:
    """Return 'yes', 'no', 'unknown' (patient doesn't know) or 'unclear'."""
    t = normalise(text)
    if not t:
        return "unclear"
    if any(_find_all(t, w) for w in lx.DONT_KNOW):
        return "unknown"
    no = any(_find_all(t, w) for w in lx.NO)
    yes = any(_find_all(t, w) for w in lx.YES)
    if no and not yes:
        return "no"
    if yes and not no:
        return "yes"
    if yes and no:
        # "illa, aama" -> last word wins
        last_yes = max(p for w in lx.YES for p in _find_all(t, w))
        last_no = max(p for w in lx.NO for p in _find_all(t, w))
        return "yes" if last_yes > last_no else "no"
    return "unclear"


def _spoken_age(text: str) -> tuple[int | None, str]:
    """Age said in words ("அறுபத்தி ரெண்டு", "sixty two", "aruvathu"). Returns (age, text without those words)."""
    tokens = re.split(r"(\s+|[,.-])", text)
    for i, tok in enumerate(tokens):
        tens = lx.TENS_WORDS.get(tok.strip().lower())
        if tens is None:
            continue
        units, used = 0, [i]
        for j in range(i + 1, min(i + 3, len(tokens))):  # next word, skipping a separator
            w = tokens[j].strip().lower()
            if not w or w in ",.-":
                continue
            if (n := lx.NUMBER_WORDS.get(w)) is not None and 1 <= n <= 9 and w not in ("a", "an"):
                units, used = n, [i, j]
            break
        rest = "".join("" if k in used else t for k, t in enumerate(tokens))
        return tens + units, rest
    return None, text


MAX_NAME_WORDS = 3


def parse_name_age(text: str) -> tuple[str, int | None]:
    t = (text or "").strip()
    age = None
    m = re.search(r"\d{1,3}", t)
    if m:
        age = int(m.group())
        t = t[:m.start()] + t[m.end():]
    else:
        age, t = _spoken_age(t)
    if age is not None and not 0 < age < 120:
        age = None
    stop = ["வயசு", "வயது", "vayasu", "vayadhu", "years old", "years", "year", "age", "saal", "साल", "वर्ष",
            "என் பெயர்", "என் பேரு", "en peru", "en peyar", "my name is", "name", "मेरा नाम", "है", "நான்", "i am",
            "mera naam", "naam", "hai", "hoon", "meri umar", "umar"]
    for w in sorted(stop, key=len, reverse=True):
        pattern = re.escape(w)
        if LATIN.search(w):
            pattern = rf"(?<![a-z]){pattern}(?![a-z])"  # whole words only: "Haider" keeps its "hai"
        t = re.sub(pattern, " ", t, flags=re.IGNORECASE)
    words = re.sub(r"[\s,.]+", " ", t).strip(" ,.").split()
    # A name is a few words; a long reply means the patient said something else (the read-back will catch it).
    name = " ".join(words[:MAX_NAME_WORDS])
    return (name.title() if LATIN.search(name.lower()) else name), age


def classify_gender(text: str) -> str | None:
    """'female', 'male' or None from an answer to "Are you a man or a woman?"."""
    tokens = set(re.split(r"[\s,.!?।]+", normalise(text)))
    female = any(w.lower() in tokens for w in lx.FEMALE)
    male = any(w.lower() in tokens for w in lx.MALE)
    if female != male:
        return "female" if female else "male"
    return None
