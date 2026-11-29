// Symptom Saathi patient kiosk: push-to-talk voice flow.
//
// Speech input: the kiosk records each answer (MediaRecorder) and sends it to the server, where
// faster-whisper transcribes it, detects the language and scores every word. The audio is never
// stored. If server speech-to-text is unavailable, the browser's Web Speech API is used instead.
// Speech output: the browser's speechSynthesis.
'use strict';

const LOCALES = { ta: 'ta-IN', en: 'en-IN', hi: 'hi-IN' };

const T = {
  ta: {
    welcome: 'வணக்கம். மருத்துவருக்காக சில கேள்விகள் கேட்கிறேன். பொத்தானை அழுத்தி, உங்கள் பெயரையும் வயதையும் சொல்லுங்கள்.',
    name: 'பொத்தானை அழுத்தி, உங்கள் பெயரையும் வயதையும் சொல்லுங்கள்.',
    nameAgain: 'மன்னிக்கவும், மீண்டும் உங்கள் பெயரையும் வயதையும் சொல்லுங்கள்.',
    ageOnly: 'உங்கள் வயது என்ன?',
    gender: 'நீங்கள் ஆணா, பெண்ணா?',
    genderAgain: 'ஆண் அல்லது பெண் என்று சொல்லுங்கள்.',
    confirm: 'சரியா? ஆம் அல்லது இல்லை என்று சொல்லுங்கள்.',
    years: 'வயது',
    complaint: 'உங்களுக்கு என்ன பிரச்சனை? விரிவாகச் சொல்லுங்கள். முடிந்ததும் பொத்தானை மீண்டும் அழுத்துங்கள்.',
    medicines: 'இதற்காக ஏதாவது மாத்திரை அல்லது மருந்து சாப்பிட்டீர்களா?',
    whatChange: 'எதை மாற்ற வேண்டும்? சொல்லுங்கள்.',
    noisy: 'சத்தம் அதிகமாக உள்ளது. பொத்தானை அழுத்தி, டேப்லெட்டின் அருகில் வந்து பேசுங்கள்.',
    areYouThere: 'நீங்கள் இருக்கிறீர்களா? பொத்தானை அழுத்திப் பேசுங்கள்.',
    simpler: 'மீண்டும் கேட்கிறேன். ஆம் அல்லது இல்லை என்று மட்டும் சொல்லுங்கள்.',
    done: 'நன்றி. உங்கள் டோக்கன் எண் {n}. காத்திருங்கள், மருத்துவர் அழைப்பார்.',
    urgent: 'உடனே செவிலியரிடம் சொல்லுங்கள்.',
    press: 'பொத்தானை அழுத்திப் பேசுங்கள்', listening: 'கேட்கிறேன்…', thinking: 'ஒரு நிமிடம்…',
    pressStop: 'பேசி முடித்ததும் மீண்டும் அழுத்துங்கள்',
  },
  en: {
    welcome: 'Hello. I will ask a few questions for the doctor. Press the button and say your name and age.',
    name: 'Press the button and say your name and age.',
    nameAgain: 'Sorry, please say your name and age again.',
    ageOnly: 'How old are you?',
    gender: 'Are you a man or a woman?',
    genderAgain: 'Please say man or woman.',
    confirm: 'Is that correct? Say yes or no.',
    years: 'years',
    complaint: 'Tell me what is troubling you. Press the button again when you have finished.',
    medicines: 'Have you taken any tablets or medicine for this?',
    whatChange: 'What should I change? Please tell me.',
    noisy: "It's a little noisy. Please hold the button and speak close to the tablet.",
    areYouThere: 'Are you there? Press the button and speak.',
    simpler: 'Let me ask again. Please just say yes or no.',
    done: 'Thank you. Your token is {n}. Please wait, the doctor will call you.',
    urgent: 'Please tell the nurse now.',
    press: 'Press the button and speak', listening: 'Listening…', thinking: 'One moment…',
    pressStop: 'Press again when you finish',
  },
  hi: {
    welcome: 'नमस्ते। मैं डॉक्टर के लिए कुछ सवाल पूछूँगा। बटन दबाइए और अपना नाम और उम्र बताइए।',
    name: 'बटन दबाइए और अपना नाम और उम्र बताइए।',
    nameAgain: 'माफ़ कीजिए, कृपया अपना नाम और उम्र फिर से बताइए।',
    ageOnly: 'आपकी उम्र क्या है?',
    gender: 'आप पुरुष हैं या महिला?',
    genderAgain: 'कृपया पुरुष या महिला बोलिए।',
    confirm: 'क्या यह सही है? हाँ या नहीं बोलिए।',
    years: 'साल',
    complaint: 'बताइए आपको क्या तकलीफ है। बोलने के बाद बटन फिर से दबाइए।',
    medicines: 'क्या आपने इसके लिए कोई गोली या दवा ली है?',
    whatChange: 'क्या बदलना है? बताइए।',
    noisy: 'यहाँ थोड़ा शोर है। बटन दबाइए और टैबलेट के पास आकर बोलिए।',
    areYouThere: 'क्या आप वहाँ हैं? बटन दबाकर बोलिए।',
    simpler: 'मैं फिर से पूछता हूँ। बस हाँ या नहीं बोलिए।',
    done: 'धन्यवाद। आपका टोकन नंबर {n} है। कृपया इंतज़ार कीजिए, डॉक्टर आपको बुलाएँगे।',
    urgent: 'कृपया अभी नर्स को बताइए।',
    press: 'बटन दबाकर बोलिए', listening: 'सुन रहा हूँ…', thinking: 'एक पल…',
    pressStop: 'बोलने के बाद फिर से दबाइए',
  },
};

const PICTURES = { name: '🙂', gender: '👨 👩', complaint: '🤒', followup: '❓', medicines: '💊', readback: '📝', correction: '✏️' };
const SILENCE_MS = 8000;        // no press, or no speech after a press, for this long = silence
const LOW_CONFIDENCE = 0.45;    // below this the answer is retried once with the noisy-room prompt
const MAX_COMPLAINT_MS = 60000;
const MAX_SHORT_MS = 15000;
const END_SILENCE_MS = { short: 1200, long: 2500 }; // pause that ends an answer
const HOLD_MS = 700;            // holding the button this long = hold-to-talk; releasing ends the answer

const $ = (id) => document.getElementById(id);
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let state = null;
let lang = 'ta';
let langKnown = false;          // false until the first reply sets the session language
let engine = 'browser';         // 'server' (Whisper) or 'browser' (Web Speech); decided at start
let pressResolver = null;
let releaseResolver = null;
let typedResolver = null;
let typing = false;
let mic = null;                 // { stream, ctx, analyser }

function freshState(l) {
  return { lang: l, name: '', age: null, gender_text: null, complaint: [], answers: [], medicine_text: null, transcript: [], llm_data: null };
}

async function api(path, body) {
  const res = await fetch(path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(path + ' failed: ' + res.status);
  return res.json();
}

// ---------- speech output ----------
function pickVoice(l) {
  const voices = speechSynthesis.getVoices();
  return voices.find((v) => v.lang === LOCALES[l]) || voices.find((v) => v.lang.startsWith(l)) || null;
}

function say(text, picture, l = lang) {
  $('subtitle').textContent = text;
  if (picture) $('picture').textContent = picture;
  return new Promise((resolve) => {
    if (!('speechSynthesis' in window)) return resolve();
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LOCALES[l];
    const voice = pickVoice(l);
    if (voice) u.voice = voice;
    u.rate = 0.9; // slower for older listeners
    u.onend = resolve;
    u.onerror = resolve;
    speechSynthesis.speak(u);
    setTimeout(resolve, 20000); // never hang if the engine stalls
  });
}

// Speak a fixed prompt in the session language; before the language is known, in Tamil then English.
async function prompt(key, picture) {
  if (langKnown) return say(T[lang][key], picture);
  await say(T.ta[key], picture, 'ta');
  await say(T.en[key], null, 'en');
  $('subtitle').textContent = T.ta[key] + '\n' + T.en[key];
}

// ---------- speech input ----------
function waitForPress(timeoutMs) {
  const btn = $('mic');
  btn.disabled = false;
  btn.classList.add('waiting');
  $('hint').textContent = langKnown ? T[lang].press : `${T.ta.press} · ${T.en.press}`;
  return new Promise((resolve) => {
    const timer = setTimeout(() => { pressResolver = null; typedResolver = null; resolve('timeout'); }, timeoutMs);
    pressResolver = () => { clearTimeout(timer); resolve('pressed'); };
    typedResolver = (text) => { clearTimeout(timer); resolve({ typed: text }); };
  }).finally(() => btn.classList.remove('waiting'));
}

async function openMic() {
  if (mic) return mic;
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
  });
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 1024;
  ctx.createMediaStreamSource(stream).connect(analyser);
  mic = { stream, ctx, analyser };
  return mic;
}

function recorderType() {
  const types = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm'];
  return types.find((t) => window.MediaRecorder && MediaRecorder.isTypeSupported(t)) || '';
}

// Record one answer. Ends on a pause after speech, a second tap, releasing a held button, or the
// time limit. Resolves with the audio blob, or null if the patient never spoke.
function record(long) {
  const btn = $('mic');
  return new Promise((resolve) => {
    const { stream, ctx, analyser } = mic;
    if (ctx.state === 'suspended') ctx.resume();
    const type = recorderType();
    const rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const chunks = [];
    const buf = new Float32Array(analyser.fftSize);
    const started = performance.now();
    let floor = null;        // ambient level, learned in the first 300 ms
    let heard = false;
    let lastVoice = started;
    let peak = 0;
    let stopped = false;

    const stop = () => {
      if (stopped) return;
      stopped = true;
      clearInterval(poll);
      pressResolver = null;
      releaseResolver = null;
      btn.classList.remove('listening');
      btn.style.removeProperty('--level');
      if (rec.state !== 'inactive') rec.stop();
    };
    rec.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    rec.onstop = () => resolve(heard || peak > 0.02 ? new Blob(chunks, { type: rec.mimeType }) : null);

    const poll = setInterval(() => {
      analyser.getFloatTimeDomainData(buf);
      let sum = 0;
      for (const v of buf) sum += v * v;
      const level = Math.sqrt(sum / buf.length);
      const now = performance.now();
      peak = Math.max(peak, level);
      btn.style.setProperty('--level', Math.min(1, level * 12).toFixed(2));
      if (now - started < 300) { floor = floor === null ? level : Math.min(floor, level); return; }
      const threshold = Math.max(0.015, (floor || 0) * 3);
      if (level > threshold) { heard = true; lastVoice = now; }
      const pause = END_SILENCE_MS[long ? 'long' : 'short'];
      if (heard && now - lastVoice > pause) stop();
      else if (!heard && now - started > SILENCE_MS) stop();
      else if (now - started > (long ? MAX_COMPLAINT_MS : MAX_SHORT_MS)) stop();
    }, 100);

    btn.classList.add('listening');
    $('hint').textContent = long ? T[lang].pressStop : T[lang].listening;
    pressResolver = stop;      // a second tap ends the answer
    releaseResolver = stop;    // releasing a held button ends it too
    rec.start(250);
  });
}

async function listenServer(long, step) {
  const blob = await record(long);
  if (!blob) return null;
  $('hint').textContent = (langKnown ? T[lang] : T.en).thinking;
  const params = new URLSearchParams({ step });
  if (langKnown) params.set('lang', lang);
  const res = await fetch('/api/stt?' + params, {
    method: 'POST', headers: { 'Content-Type': blob.type || 'application/octet-stream' }, body: blob,
  });
  if (!res.ok) throw new Error('stt ' + res.status);
  const out = await res.json();
  if (out.status !== 'ok') return null; // too quiet or nothing recognised -> noisy-room prompt
  return { text: out.text, confidence: out.confidence, language: out.language, engine: out.engine, words: out.words };
}

function listenBrowser(long) {
  const btn = $('mic');
  return new Promise((resolve) => {
    const rec = new Recognition();
    rec.lang = LOCALES[lang];
    rec.continuous = !!long;
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    const parts = [];
    const confs = [];
    let finished = false;
    const finish = () => {
      if (finished) return;
      finished = true;
      btn.classList.remove('listening');
      pressResolver = null;
      releaseResolver = null;
      const text = parts.join(' ').trim();
      const scored = confs.filter((c) => c > 0);
      const confidence = scored.length ? scored.reduce((a, b) => a + b, 0) / scored.length : null;
      resolve(text ? { text, confidence, language: lang, engine: 'browser', words: null } : null);
    };
    rec.onresult = (e) => {
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) {
          parts.push(e.results[i][0].transcript);
          confs.push(e.results[i][0].confidence);
        }
      }
    };
    rec.onerror = finish;
    rec.onend = finish;
    btn.classList.add('listening');
    $('hint').textContent = long ? T[lang].pressStop : T[lang].listening;
    pressResolver = () => rec.stop(); // second press ends a long answer
    releaseResolver = () => rec.stop();
    if (long) setTimeout(() => rec.stop(), MAX_COMPLAINT_MS);
    rec.start();
  });
}

async function listen(long, step) {
  if (engine === 'server') {
    try {
      return await listenServer(long, step);
    } catch (err) {
      console.warn('Server speech-to-text failed, switching to browser recognition', err);
      if (!Recognition) throw err;
      engine = 'browser';
      if (!langKnown) setLang(lang); // Web Speech cannot detect language; keep the default
    }
  }
  return listenBrowser(long);
}

// Ask nothing, just capture one answer with the noise and silence rules.
async function capture(step, long = false) {
  let silences = 0;
  let noisyRetried = false;
  for (;;) {
    const press = await waitForPress(SILENCE_MS);
    if (press === 'timeout') {
      silences += 1;
      if (silences >= 3) return null; // give up on this question, keep what we have
      await prompt('areYouThere');
      continue;
    }
    let result;
    if (press.typed !== undefined) {
      result = { text: press.typed, confidence: null, language: null, engine: 'typed', words: null };
    } else {
      $('mic').disabled = false;
      result = await listen(long, step);
    }
    if (!result) { // pressed but nothing usable was heard
      if (noisyRetried && ++silences >= 3) return null;
      noisyRetried = true;
      await prompt('noisy');
      continue;
    }
    if (result.confidence !== null && result.confidence < LOW_CONFIDENCE && !noisyRetried) {
      noisyRetried = true; // retry once; a second low-confidence answer is kept and flagged for the doctor
      await prompt('noisy');
      continue;
    }
    $('mic').disabled = true;
    $('hint').textContent = (langKnown ? T[lang] : T.en).thinking;
    if (!langKnown && result.language && T[result.language]) setLang(result.language);
    state.transcript.push({
      step, text: result.text, confidence: result.confidence,
      language: result.language, engine: result.engine, words: result.words,
    });
    return result.text;
  }
}

async function askYesNo(question, step, picture) {
  for (let attempt = 0; attempt < 2; attempt++) {
    await say(attempt === 0 ? question : T[lang].simpler + ' ' + question, picture);
    const text = await capture(step);
    if (text === null) return { text: '', result: 'unclear' };
    const { result } = await api('/api/yesno', { text });
    if (result !== 'unclear' || attempt === 1) return { text, result };
  }
}

// ---------- the flow ----------
function setLang(l) {
  lang = l;
  langKnown = true;
  state.lang = l;
  document.documentElement.lang = l;
}

async function stepName() {
  for (let attempt = 0; attempt < 3; attempt++) {
    // Before the first reply this greets in Tamil, then English; the reply's language becomes the session language.
    await prompt(attempt === 0 ? 'welcome' : 'nameAgain', PICTURES.name);
    const text = await capture('name');
    if (!text) continue;
    const parsed = await api('/api/name', { text });
    state.name = parsed.name;
    state.age = parsed.age;
    if (!state.age) {
      await say(T[lang].ageOnly, PICTURES.name);
      const ageText = await capture('age');
      if (ageText) state.age = (await api('/api/name', { text: ageText })).age;
    }
    const who = `${state.name || ''}${state.age ? ', ' + state.age + ' ' + T[lang].years : ''}.`;
    const { result } = await askYesNo(`${who} ${T[lang].confirm}`, 'name_confirm', PICTURES.name);
    if (result !== 'no') return;
  }
}

// One question, asked again once in simpler words; if still unclear the doctor sees "not stated".
async function stepGender() {
  for (let attempt = 0; attempt < 2; attempt++) {
    await say(T[lang][attempt === 0 ? 'gender' : 'genderAgain'], PICTURES.gender);
    const text = await capture('gender');
    if (!text) continue;
    state.gender_text = text;
    if ((await api('/api/gender', { text })).result) return;
  }
}

async function compute(useLlm = false) {
  const out = await api('/api/compute', { state, use_llm: useLlm });
  if (useLlm) state.llm_data = out.llm_data;
  return out;
}

async function stepComplaint() {
  await say(T[lang].complaint, PICTURES.complaint);
  const text = await capture('complaint', true);
  if (text) state.complaint.push(text);
  return compute(true);
}

async function stepFollowups(record) {
  for (const q of record.followups.slice(0, 4)) {
    if (q.kind === 'number') {
      await say(q.text, PICTURES.followup);
      const text = await capture('followup:' + q.id);
      state.answers.push({ qid: q.id, text: text || '' });
    } else {
      const { text } = await askYesNo(q.text, 'followup:' + q.id, PICTURES.followup);
      state.answers.push({ qid: q.id, text });
    }
  }
}

async function stepMedicines() {
  await say(T[lang].medicines, PICTURES.medicines);
  state.medicine_text = (await capture('medicines')) || '';
}

async function stepReadback() {
  for (let round = 0; round < 2; round++) {
    const record = await compute();
    const { result } = await askYesNo(record.readback, 'readback', PICTURES.readback);
    if (result !== 'no') return;
    await say(T[lang].whatChange, PICTURES.correction);
    const fix = await capture('correction', true);
    if (fix) state.complaint.push(fix);
  }
}

async function finish() {
  const saved = await api('/api/sessions', state);
  $('talkStage').hidden = true;
  $('doneStage').hidden = false;
  $('doneToken').textContent = saved.token;
  const red = saved.urgency === 'red';
  $('doneToken').classList.toggle('red', red);
  $('donePicture').textContent = red ? '🚨' : '✅';
  let text = T[lang].done.replace('{n}', saved.token);
  if (red) text += ' ' + T[lang].urgent;
  $('doneText').textContent = text;
  await say(text);
}

// chosen: a language picked by staff, or null to detect it from the patient's first reply.
async function run(chosen) {
  state = freshState(chosen || 'ta');
  lang = chosen || 'ta';
  langKnown = false;
  if (chosen) setLang(chosen);
  $('startStage').hidden = true;
  $('doneStage').hidden = true;
  $('talkStage').hidden = false;
  $('typebox').classList.toggle('on', typing);
  try {
    if (engine === 'server') {
      try {
        await openMic();
      } catch (err) {
        console.warn('Microphone not available for recording; using browser recognition', err);
        engine = Recognition ? 'browser' : 'typed';
      }
    }
    if (engine !== 'server' && !langKnown) setLang(lang); // only Whisper can detect the language
    $('engine').textContent = engine === 'server' ? 'Whisper' : engine === 'browser' ? 'Browser speech' : 'Typed';
    await stepName();
    await stepGender();
    const record = await stepComplaint();
    await stepFollowups(record);
    await stepMedicines();
    await stepReadback();
    await finish();
  } catch (err) {
    console.error(err);
    $('subtitle').textContent = 'Something went wrong. Please call the nurse. (' + err.message + ')';
  }
}

// ---------- wiring ----------
let pressedAt = 0;
$('start').addEventListener('click', () => run(null));
document.querySelectorAll('.langs button').forEach((b) => b.addEventListener('click', () => run(b.dataset.lang)));
$('mic').addEventListener('pointerdown', (e) => {
  e.preventDefault();
  pressedAt = performance.now();
  if (pressResolver) pressResolver();
});
const release = () => {
  if (releaseResolver && performance.now() - pressedAt > HOLD_MS) releaseResolver();
};
$('mic').addEventListener('click', (e) => { if (e.detail === 0 && pressResolver) pressResolver(); }); // keyboard
$('mic').addEventListener('pointerup', release);
$('mic').addEventListener('pointerleave', release);
$('typeToggle').addEventListener('click', () => {
  typing = !typing;
  $('typebox').classList.toggle('on', typing);
});
const sendTyped = () => {
  const v = $('typed').value.trim();
  if (v && typedResolver) { typedResolver(v); $('typed').value = ''; }
};
$('typedSend').addEventListener('click', sendTyped);
$('typed').addEventListener('keydown', (e) => { if (e.key === 'Enter') sendTyped(); });
$('restart').addEventListener('click', () => {
  $('doneStage').hidden = true;
  $('startStage').hidden = false;
});
if ('speechSynthesis' in window) speechSynthesis.getVoices();

fetch('/api/status').then((r) => r.json()).then((s) => {
  const server = s.stt && s.stt.server_stt && window.MediaRecorder && navigator.mediaDevices;
  engine = server ? 'server' : Recognition ? 'browser' : 'typed';
  typing = engine === 'typed';
}).catch(() => { engine = Recognition ? 'browser' : 'typed'; });
