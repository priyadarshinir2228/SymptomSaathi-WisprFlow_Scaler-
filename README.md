# Symptom Saathi

Voice-first symptom intake for patients waiting at government Primary Health Centres (PHCs) in Tamil Nadu.
A patient presses one button and talks in Tamil, English or Hindi (code-mixing is fine). The kiosk asks short
spoken follow-up questions, reads the summary back for the patient to confirm, and flags danger signs. The doctor
gets a one-screen English summary, with the queue sorted by urgency.

Built for the **India Runs on Voice** hackathon (Scaler × Wispr Flow), Healthcare access theme.

> Not a diagnosis. For doctor review only. This is a prototype and has not been clinically validated.

| Kiosk: one button, any language | Spoken read-back for the patient to confirm | Doctor queue, sickest first |
| --- | --- | --- |
| ![Kiosk start screen](docs/kiosk-start.png) | ![Tamil read-back](docs/kiosk-readback.png) | ![Doctor queue](docs/doctor-queue.png) |

## The problem

At government PHCs in rural Tamil Nadu, one doctor often sees 80 or more outpatients a day, with 2 to 3 minutes for
each. Most of that time goes on working out the symptoms: when they started, how bad they are, and what medicines
the patient has already taken. Elderly and less literate patients struggle to explain this quickly, and the paper OP
slip records only a name and age. When a warning sign is missed in a rushed consult, a treatable illness can become
an emergency, especially in fever and dengue season.

## Why voice

These patients can't type, can't read English, and often can't read Tamil script either. A form or a chatbot would
leave them out completely. Speaking is how they already explain illness, to family and to the pharmacist. With
voice, a patient needs no literacy, no smartphone and no app, and the waiting time becomes useful history-taking.
Existing AI scribes listen to the doctor during the consult; Symptom Saathi works with the patient *before* it.

## Impact

Tamil Nadu has **1,804 rural PHCs** ([DES 2022–23](https://www.des.tn.gov.in/sites/default/files/2025-07/14.%20MEDICAL%20AND%20HEALTH.pdf)),
each seeing about **130 to 185 outpatients a day** ([TN DPH](https://tnhealth.tn.gov.in/tngovin/dph/dphpm.php)):
over 2 lakh rural outpatient visits a day. The patients who benefit most are older people, daily-wage workers and
anyone who cannot read or fill in a form. The doctor starts each consult already holding the history and warning
signs, and red-flag patients move to the top of the queue instead of waiting in arrival order.

**How a pilot would be judged** (4 weeks at one PHC, ~150 patients a day, compared with 2 weeks before):
history-taking time per consult down at least 40%; at least 80% of patients complete intake by voice without staff
help; the doctor rates the summary correct in at least 85% of cases; zero missed red flags (every case the doctor
judges urgent was flagged red or amber); median wait for red-flagged patients under 15 minutes.

**Main risk:** speech recognition can mishear older, rural or strongly accented speakers. Four safeguards: fixed
red-flag rules run alongside the AI, every summary is read back aloud for the patient to confirm, the doctor sees the
original words with uncertain ones underlined, and the tool never diagnoses or advises. Before any real use it needs
testing on doctor-written Tamil case scenarios and approval from the PHC's medical officer.

## Run it (one command, no keys)

```bash
docker compose up --build
```

Then open <http://localhost:8000> in **Chrome or Edge**:

- `/kiosk`: the patient kiosk (use a tablet or a laptop with a microphone)
- `/doctor`: the doctor queue (three demo patients are loaded on first start)

No secret keys are needed. On first start the server downloads the Whisper `small` speech model (~480 MB, once)
into a Docker volume. Symptom extraction and red-flag rules run offline in Python.

Without Docker (Python 3.11+):

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # .venv/bin/pip on Linux/macOS
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

### Speech recognition

Each answer is recorded on the kiosk (push-to-talk) and sent to `POST /api/stt`, where
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) transcribes it on the CPU:

- **Language from the reply:** the kiosk greets in Tamil, then English. Whisper detects whether the reply is Tamil,
  English or Hindi, and that becomes the session language. Later answers are checked too, and the language detected
  for each answer is logged and shown to the doctor. Staff can also pick the language on the start screen.
- **Uncertain words:** Whisper scores every word, and the doctor card underlines words scored below 60%.
- **Noisy or quiet audio:** a recording that is too quiet, or a low-confidence answer, triggers the noisy-room prompt once.
- **Latency on CPU:** about 3 to 4 s per answer with the `small` model. Set `WHISPER_MODEL` (`base` is faster;
  `medium` and `large-v3` are more accurate for Tamil but need a GPU).
- **Engine chain:** `STT_ENGINES=indic,whisper`. The `indic` slot is for AI4Bharat IndicConformer, run as a separate
  service (set `INDIC_ASR_URL`); until that is set it is skipped. If no server engine works, the kiosk falls back to
  the browser's Web Speech API.
- Text-to-speech uses the browser's `speechSynthesis`.

### Optional: smarter extraction with Claude

```bash
ANTHROPIC_API_KEY=sk-ant-... docker compose up --build
```

With a key, Claude (`claude-opus-5-5`) also extracts symptoms from the free-text complaint and writes an
English translation. It can only add information and raise urgency, never lower what the fixed rules decide.
If the call fails, the kiosk carries on with the offline rules. Without a key, the home page shows
"AI extraction: key not set".

## The voice flow

1. **Language:** one button; the kiosk greets in Tamil and English, and the language of the first reply is used.
2. **Name and age:** "Murugan, 62 vayasu" → "Murugan, 62 years. Correct? Say yes or no."
   Then "Are you a man or a woman?" (asked once more in simpler words if unclear; otherwise "not stated").
3. **Main complaint:** up to 60 seconds of free speech, e.g. *"moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu"*.
4. **Follow-up questions:** up to 4, chosen for the symptoms heard (fever → rash, bleeding gums, less urine, dizziness; chest pain → spreading to arm or jaw, sweating, breathlessness), skipping anything already said.
5. **Medicines:** "Paracetamol, rendu tablet".
6. **Spoken read-back:** the patient confirms, or says what to change.
7. **Token:** red-flag cases are told to inform the nurse now.

### When things go wrong

| Situation | What the kiosk does |
| --- | --- |
| Noisy room or low recognition confidence | "It's a little noisy. Please hold the button and speak close to the tablet." Retries once; a second low-confidence answer is kept and underlined for the doctor |
| Unclear yes/no | Asks again in simpler words; still unclear → recorded as unclear, urgency raised to at least amber |
| Silence for 8 seconds | "Are you there?" After 2 more silences it saves what it has and moves on |
| "I don't know" | Accepted and shown to the doctor as "patient unsure" |
| Misheard symptom | Caught at the read-back; the correction is spoken, never typed |
| Mixed languages | Tamil, Tanglish, English and Hindi vocabularies, with negation ("fever illa") and false friends ("blood pressure" is not bleeding) |

## Red flags (always on, offline)

Red: chest pain with sweating, breathlessness or spreading pain · difficulty breathing · bleeding (and bleeding in
pregnancy) · confusion or fainting · seizure · cannot keep fluids down · fever more than 7 days · fever with rash
and bleeding or low urine. Amber: fever 3 to 7 days, fever at age 60+, chest pain alone, dizziness, vomiting with
loose motions, pregnancy, blurred vision, severe symptoms, or any unclear answer. Final urgency is the higher of
the rules and the optional AI suggestion.

## Architecture

```
Browser (kiosk)                         FastAPI (app/)                      SQLite
 MediaRecorder push-to-talk ──audio──► /api/stt      stt.py (faster-whisper; audio kept in memory only)
 speechSynthesis: spoken prompts  ──►  /api/compute  extractor.py (rules) ──► sessions (24 h retention,
 (Web Speech API as fallback)          triage.py (red flags, follow-ups)       no audio stored)
                                       llm.py (optional Claude)
Browser (doctor)  ◄── /api/queue (polled every 3 s, red → amber → green → arrival time)
```

### Intake record

`GET /api/sessions/{id}/summary` returns each session in the documented schema:

```json
{"name": "முருகன்", "age": 62, "gender": "male", "language": "ta", "chief_complaint": "Fever",
 "symptoms": [{"name": "fever", "duration_days": 3, "severity": "unknown"}], "red_flags": [],
 "medicines": ["paracetamol"], "urgency": "amber", "original_transcript": [...], "english_translation": "..."}
```

With a Claude key, the model returns the same fields. The fixed rules come first: the model fills only what the rules
missed (for example a name said in an unusual way), and its urgency or red flags can raise the urgency but never lower it.

## Field test

`tools/field_test.py` runs real recordings through speech recognition and extraction and prints a results table
(language, age, symptoms, urgency, unsure words, time). See the script for the three test sentences and how to name
the files. Recordings go in `recordings/`, which is git-ignored.

## Tests

```bash
docker compose run --rm symptom-saathi python -m pytest -q
```

53 tests cover the same complaint in four language forms, negation, yes/no and gender answers in Tamil/Tanglish/
Hindi, spoken ages, read-back corrections, every red-flag rule, follow-up selection, the intake schema, how AI output is merged with the
rules, a full session through the API, audio decoding, and (when the model is downloaded) a
real Whisper transcription that detects English even when the session hint says Tamil.

## Privacy

- Audio is sent to this server only to be transcribed. It is decoded in memory and discarded, and never written
  to disk or the database. (In the Web Speech fallback, Chrome sends audio to the browser vendor's speech service.)
- Records are deleted after 24 hours.
- The patient never sees the raw transcript; only the doctor does.

## Limitations

- Speech recognition quality for older, rural and strongly accented speakers is the main risk; this is why the
  read-back, the rules and the transcript view exist.
- The offline extractor understands a fixed vocabulary; the optional Claude mode handles free phrasing better.
- Tamil text-to-speech needs a Tamil voice on the device; the subtitles always show.
