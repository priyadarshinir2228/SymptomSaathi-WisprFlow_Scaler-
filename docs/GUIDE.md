# Symptom Saathi: complete guide (run, test, record, submit)

Work through the parts in order. Each one has a ✅ check, so you know it worked before moving on.

---

## Part 1. One-time setup (about 15 minutes)

### 1.1 Get a Tamil voice for the kiosk's spoken questions
The kiosk uses the browser's own text-to-speech. Without a Tamil voice, Tamil questions are read in an English voice.

- **Easiest: use Microsoft Edge** for the kiosk. Edge includes online natural voices such as Tamil "Pallavi" or
  "Valluvar" and Hindi, so nothing needs installing.
- If you want Chrome: Windows **Settings → Time & language → Speech → Manage voices → Add voices → Tamil (India)**,
  then restart Chrome.

✅ Check: in Edge, open any page, press F12 → Console, and paste:
`speechSynthesis.getVoices().filter(v => v.lang.startsWith('ta')).map(v => v.name)`
You should see at least one Tamil voice name. If the list is empty, run it once more (the voice list loads late).

### 1.2 Microphone
- Use a **headset with a mic** or sit close to the laptop. A headset also stops the kiosk's own voice leaking into
  your answers.
- Windows **Settings → System → Sound → Input**: pick the right mic and check the level bar moves when you speak.

### 1.3 Reset the demo data
Delete `D:\symtom-saathi\symptom-saathi\data\saathi.db` (if it exists). The three demo patients are re-created
on the next start, now with gender.

---

## Part 2. Start the app (every time)

Open **PowerShell** and run:

```powershell
cd D:\symtom-saathi\symptom-saathi
.\.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Leave this window open; it is the server. Wait for these lines:
- `Application startup complete.`
- `Loaded Whisper small in ...s` (a few seconds later; speech recognition is ready)

To stop the server: click the window and press **Ctrl+C**.

Open in **Edge** (or Chrome):
- <http://localhost:8000/kiosk>: the patient kiosk
- <http://localhost:8000/doctor>: the doctor queue

Put them side by side: press **Win + ←** on one window and **Win + →** on the other.

The first time you press the mic, the browser asks for microphone permission: click **Allow**. (If you clicked
Block by mistake: click the lock/settings icon left of the address bar → Microphone → Allow → reload.)

> Use `localhost`, not your PC's IP address. Browsers only allow the microphone on `localhost` or HTTPS, so a
> tablet opening `http://192.168.x.x:8000` cannot record. For the demo, use the laptop.

---

## Part 3. How the kiosk works (what you see)

| You see | Meaning |
| --- | --- |
| Green mic button, **pulsing** | Waiting for you. **Tap it**, then speak. |
| Mic turns **red** with a ring that grows when you talk | Recording. The ring shows it hears you. |
| You stop talking | Short answers end by themselves after about **1 second** of silence. The main complaint waits **2.5 seconds**, or **tap the mic again** when you finish. You can also **hold** the button while talking and let go. |
| "ஒரு நிமிடம்… / One moment…" | Whisper is transcribing (about 3–4 seconds). |
| Top right says **Whisper** | Server speech recognition is working. **Browser speech** means it fell back to the browser's speech recognition. Check the server window for errors. |
| "Can't use the microphone? Type instead" (small link) | Testing only. Lets you type answers. Don't show it in the video. |

**Rules built in (good to know while testing):**
- If you don't tap for 8 seconds, it asks "Are you there?". After 3 silences it moves on.
- If it hears nothing usable, or isn't sure, it says "It's a little noisy… speak close to the tablet" and lets you try once more.
- An unclear yes/no is asked again in simpler words.
- The first answer decides the language (Tamil, English or Hindi). The small **Staff: தமிழ் / English / हिंदी**
  buttons on the start screen force a language instead.

**The order of questions:**
1. Greeting (Tamil, then English) → **name and age**
2. "Murugan, 62 years. Correct?" → **yes / no**
3. "Are you a man or a woman?"
4. "Tell me what is troubling you" → **main complaint** (long answer)
5. Up to **4 follow-up questions**, chosen for your symptoms → **yes / no**
6. "Have you taken any tablets?" → **medicines**
7. **Read-back** of everything → yes / no. If no: "What should I change?" → say the correction → read-back again
8. **Token number**. If urgent: red token and "Please tell the nurse now"

---

## Part 4. Practice run: exactly what to say

Speak naturally, at normal speed, about 20–30 cm from the mic. Wait for the pulsing mic before each answer.

### Patient 1: Murugan (Tamil–English mix, expected result **AMBER**)

| Kiosk asks (Tamil) | Tap and say | Meaning |
| --- | --- | --- |
| Start button | (tap the big mic on the start screen) | |
| வணக்கம்… பெயரையும் வயதையும் சொல்லுங்கள் | **"Murugan, aruvathi rendu vayasu"** (or "Murugan, 62 vayasu") | Murugan, 62 years |
| முருகன், 62 வயது. சரியா? | **"Aama"** | Yes |
| நீங்கள் ஆணா, பெண்ணா? | **"Aambala"** | Man |
| உங்களுக்கு என்ன பிரச்சனை? | **"Moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu"**, then tap the mic | 3 days fever, body pain, vomited last night |
| உடம்பில் தடிப்பு… இருக்கா? (rash?) | **"Illa"** | No |
| ஈறு அல்லது மூக்கில் இரத்தம் வருதா? (bleeding gums?) | **"Illa"** | No |
| சிறுநீர் வழக்கத்தை விட குறைவா போகுதா? (less urine?) | **"Aama, konjam kammi"** | Yes, a bit less |
| தலை சுத்துதா? (dizzy?) | **"Illa"** | No |
| மாத்திரை சாப்பிட்டீர்களா? (tablets?) | **"Paracetamol rendu tablet"** | Two paracetamol |
| Read-back: "…3 நாட்கள் காய்ச்சல்… இது சரியா?" | **"Illa"** | No (to show a correction) |
| எதை மாற்ற வேண்டும்? (what to change?) | **"Fever anju naal aachu"**, then tap the mic | Fever is 5 days |
| New read-back says **5 நாட்கள்** | **"Aama"** | Yes |
| Token appears (green ✅) | Done | |

✅ Check on the doctor screen (within 3 seconds): a new **amber** card "Murugan, 62 · M" with *Fever 5 days, Body pain,
Vomiting 1 day, Passing less urine*, amber reasons, and *Medicines taken: paracetamol*. Click **Patient's words and
English summary**: each answer shows the language detected and a confidence %, and uncertain words have a wavy red underline.

### Patient 2: Selvi (urgent, expected result **RED**)
Press **Next patient** on the kiosk, then the start mic.

| Kiosk asks | Say |
| --- | --- |
| Name and age | **"Selvi, naapathi ettu vayasu"** (48) |
| Correct? | **"Aama"** |
| Man or woman? | **"Pombala"** |
| What is troubling you? | **"Nenju vali romba irukku, vervai varudhu, moochu vanguthu"** (bad chest pain, sweating, breathless), then tap |
| Does the pain spread to the arm or jaw? | **"Aama, left kai"** |
| Tablets? | **"Illa"** |
| Read-back | **"Aama"** |

✅ Check: the token is **red**, the kiosk says **"உடனே செவிலியரிடம் சொல்லுங்கள்"** (tell the nurse now), and on the doctor
screen the card jumps to the **top** with red flags in bold.

### Patient 3: English (expected result **GREEN**)
Name: **"My name is Arun, 29"** → **"Yes"** → **"Man"** → **"I have a cough and cold for two days and a sore throat"**
→ breathing difficulty? **"No"** → blood in cough? **"No"** → tablets? **"Cough syrup"** → read-back **"Yes"**.
✅ The whole session runs in English, and the card is green.

### The doctor screen
- Cards are sorted **red → amber → green**, then by arrival time. It refreshes every 3 seconds.
- **Mark seen** removes a card. Tick **Show seen** to see those again.
- **Load demo patients** adds the 3 sample patients again.

---

## Part 5. Testing

### 5.1 Automated tests (1 minute)
In a second PowerShell window (the server can keep running):
```powershell
cd D:\symtom-saathi\symptom-saathi
.\.venv\Scripts\python -m pytest -q
```
✅ Expect `53 passed`.

### 5.2 Field test with real voices (the most valuable thing you can do)
1. Ask 4–6 people (an older relative, someone with a Madurai or Kongu accent, someone who mixes English) to read
   **one** of these into a phone voice recorder:
   - murugan: *"Murugan, 62 vayasu. Moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu."*
   - selvi: *"Selvi, 48. Nenju vali romba irukku, vervai varudhu, moochu vanguthu."*
   - arun: *"My name is Arun, 29. I have a cough and cold for two days and a sore throat."*
   Ask their permission, and tell them the recording stays on your laptop and is deleted after the test.
2. Copy the files to `D:\symtom-saathi\symptom-saathi\recordings\` and name them `script_person`, for example
   `murugan_paati.m4a`, `selvi_madurai.m4a`, `arun_friend.m4a`.
3. Run:
   ```powershell
   .\.venv\Scripts\python tools\field_test.py recordings
   ```
4. The table shows, for each recording, the language, age, missed symptoms, urgency, unsure words and transcript.
   Send it to Claude: misheard words get added to the vocabulary, and the summary line goes in the README.
5. Delete the recordings afterwards. (The folder is never committed to git.)

### 5.3 Things to try on purpose (shows the safety features)
| Try | Expected |
| --- | --- |
| Don't tap the mic for 8 s | "Are you there? Press the button and speak." |
| Tap and say nothing | "It's a little noisy…" then a second chance |
| Answer a yes/no question with "hmm" | It asks again, simpler. Still unclear: the doctor sees "(answer unclear)" and the case is at least amber |
| Say "theriyala" (don't know) | Accepted. The doctor sees "patient unsure" |
| "Fever illa, cough irukku" | Fever is NOT recorded (negation understood) |
| Say "BP irukku, sugar irukku" | Not taken as bleeding (BP is not blood) |
| Hindi from the first answer: "Mera naam Ravi hai, chalis saal" … then "teen din se bukhar hai" | Session runs in Hindi |

---

## Part 6. Record the 3-minute video

### 6.1 Recorder
- **OBS Studio** (free, obsproject.com): add a **Display Capture** source. Keep **Desktop Audio** (so the kiosk's voice
  is recorded) **and Mic/Aux** (your voice) both on. Settings → Output → recording format **mp4**. Click **Start Recording**.
- Quicker option: **Snipping Tool** (Win + Shift + R) → select the screen area. Turn on both **system audio** and **mic** in its toolbar.
- Do a 10-second test recording first and play it back. You should hear both the kiosk and yourself.

### 6.2 Before you press record
1. Delete `data\saathi.db`, start the server, and wait for "Loaded Whisper".
2. Do one full practice patient (this warms up the model), then click **Mark seen** on it.
3. Kiosk on the left, doctor queue on the right, browser zoom about 90% so everything fits.
4. Close notifications (Windows Focus / Do not disturb on).

### 6.3 What to say: script (read your parts in English, about 150 words per minute)

**0:00–0:20 (doctor screen):**
"At a government Primary Health Centre in rural Tamil Nadu, one doctor sees 80 or more patients a day, two to three
minutes each. Most of that time goes on asking when the fever started and which tablets were taken. Many patients
can't read or fill a form. Symptom Saathi lets them just talk while they wait."

**0:20–1:30 (kiosk):** press the button. "One button. It greets in Tamil and English, and the language of the reply
decides the session." Then do **Murugan** as in Part 4 (you can skip the narration while answering; the kiosk's
voice carries it). After the main complaint: "It picked follow-up questions for fever: rash, bleeding, urine, dizziness. These are the dengue warning signs."

**1:30–1:50 (read-back):** say "Illa", then the correction. "The patient confirms everything by voice. Mistakes are
corrected by speaking, never by typing."

**1:50–2:15 (doctor screen):** open Murugan's card. "Within seconds the doctor has a one-screen English summary:
symptoms with duration, medicines, and why it is amber. Here is the patient's original Tamil, with words the speech
model was unsure of underlined, so the doctor knows what to double-check."

**2:15–2:40 (urgent case):** do Selvi quickly, or just the complaint. "Chest pain with sweating and breathlessness.
Fixed rules, not the AI, mark it red. The patient is told to see the nurse now, and the card jumps to the top of the queue."

**2:40–3:00:** click Mark seen. "Speech is transcribed by open-source Whisper on the PHC's own computer. Audio is never
stored, and records are deleted after 24 hours. It never diagnoses or names medicines; it's a summary for the
doctor. One button, any language, no reading needed. That's Symptom Saathi."

### 6.4 After recording
- Trim the start and end. Cut long "One moment…" waits if needed (any free editor, or Clipchamp, which comes with Windows).
- Keep it **3:00 or less**.
- Upload to **YouTube as Unlisted** (or Google Drive with "Anyone with the link can view") and copy the link. Open the
  link in a private window to confirm it plays.

---

## Part 7. Put the code on GitHub

1. Go to <https://github.com/new>. Repository name: `symptom-saathi`, **Public**. **Do not** tick "Add a README",
   .gitignore or license. Click **Create repository**.
2. Copy the URL it shows (like `https://github.com/<your-username>/symptom-saathi.git`).
3. In PowerShell:
   ```powershell
   cd D:\symtom-saathi\symptom-saathi
   git remote add origin https://github.com/<your-username>/symptom-saathi.git
   git push -u origin main
   ```
   A browser window opens to sign in to GitHub the first time. Approve it.
4. ✅ Open the repo page: the README shows the screenshots at the top.
5. Later changes: `git add -A`, then `git commit -m "message"`, then `git push`.

---

## Part 8. Wispr Flow note

Wispr Flow is a voice-dictation app: you hold a key, speak, and it types into any app. The judges want to know how
*you* used it to build. Write only what really happened. If you haven't used it much yet, use it now for the
remaining writing (this note, your video narration script, messages to Claude, commit messages) and describe that.

Answer in 4–6 sentences:
1. What did you dictate? (prompts to Claude Code, the spec, Tamil/Tanglish example sentences, README, commit messages)
2. How much? (roughly how many words or how many prompts)
3. Tamil, English or mixed, and how well did it handle Tanglish and medical words?
4. One concrete moment where speaking instead of typing helped (for example, saying a symptom the way a patient would
   gave you a better test sentence).

The draft and questions are in `docs/submission-draft.md`.

---

## Part 9. Submit (Round 2 card on your dashboard)

| Field | What to paste |
| --- | --- |
| Pain point | "The pain point being solved" from `docs/submission-draft.md` |
| Impact in India | "Your solution's impact in India" from the same file |
| Screen recording | Your YouTube or Drive link (check it opens in a private window) |
| GitHub link | `https://github.com/<your-username>/symptom-saathi` |
| Wispr Flow note | Your 4–6 sentences |

Also check that every team member completed R1 by the cutoff.

---

## Part 10. If something goes wrong

| Problem | Fix |
| --- | --- |
| `python` or `.venv` not found | You're not in the project folder. Run `cd D:\symtom-saathi\symptom-saathi` first |
| Port already in use | Another server is running. Close that window, or use `--port 8001` and open `localhost:8001` |
| Kiosk says "Something went wrong. Please call the nurse." | Look at the server window for the red error, reload the page, and press Next patient / Start again |
| Top-right says **Browser speech**, not Whisper | Mic permission was blocked (allow it and reload), or the Whisper model failed to load (check the server window) |
| It never stops recording | Room too noisy. Tap the mic again to stop, use a headset, or hold the button while talking and release |
| Every answer gets the "noisy" prompt | Mic too quiet or wrong mic selected (Part 1.2). Speak closer |
| Tamil questions sound English or robotic | No Tamil voice. Use Edge (Part 1.1) |
| It picked English when you spoke Tamil | The first reply was too short or mostly English. Press Next patient and use the **Staff: தமிழ்** button |
| Name or symptom misheard | That's what the read-back is for: say "Illa" and correct it. Note the word for the field test |
| Doctor card doesn't appear | The patient must finish the read-back and reach the token. The doctor page refreshes every 3 s |
| First answer very slow (10 s+) | The model was still loading. Wait for "Loaded Whisper" before starting |
