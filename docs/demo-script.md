# 3-minute demo script

**Setup before recording**
- Delete `data/saathi.db`, start the app, and open `/kiosk` (tablet or a browser window) and `/doctor` side by side.
  The three demo patients load on start. Wait for the server log line "Loaded Whisper small".
- Windows: add the Tamil speech voice (Settings → Time & language → Speech) so the questions are spoken in Tamil.
- Use a headset or sit close to the laptop mic. Do one practice run (it also warms up the model).
- Record the screen *with system audio*, so the kiosk's spoken questions can be heard.

| Time | Screen | What to do / say |
| --- | --- | --- |
| 0:00–0:20 | Doctor queue (empty-ish) | "At a rural PHC in Tamil Nadu one doctor sees 80+ patients a day, 2–3 minutes each. Most of it goes on asking when the fever started and what tablets were taken. Many patients can't read or fill a form. Symptom Saathi lets them just talk while they wait." |
| 0:20–0:35 | Kiosk start | Press the one button. The kiosk greets in Tamil, then English. "No language menu: it listens to the reply." |
| 0:35–1:30 | Kiosk | As Murugan, in Tamil-English: "Murugan, aruvathi rendu vayasu" → "aama" → "aambala" → "moonu naala fever, udambu valikkudhu, nethu raathiri vomit aachu". Answer the follow-ups (rash? "illa"; gums bleeding? "illa"; less urine? "aama konjam"; dizzy? "illa"); medicines: "paracetamol rendu tablet". |
| 1:30–1:50 | Kiosk read-back | Say "illa" at the read-back, then correct it by voice: "fever anju naal aachu" (five days, not three). The new read-back says 5 days; say "aama". "Errors are fixed by voice, never by typing." Token appears. |
| 1:50–2:15 | Doctor queue | The new card appears within 3 s. Open "Patient's words": Tamil transcript with uncertain words underlined, detected language, English summary. "The doctor reads this in 15 seconds." |
| 2:15–2:40 | Kiosk + queue | Quick urgent case (English or Tamil): "chest pain, sweating, breathless". Token turns red, "Please tell the nurse now", and the card jumps to the top of the queue. |
| 2:40–3:00 | Queue, then README | Press "Mark seen". "Fixed red-flag rules run alongside the AI, the patient confirms every summary, the doctor sees the original words, and it never diagnoses. Not a diagnosis, for doctor review only." |

**If something goes wrong while recording:** a misheard answer is fine to show; the read-back catching it is part of the
story. If Whisper is slow on the first answer, cut the wait in editing.
