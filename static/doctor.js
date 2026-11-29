// Doctor queue: polls the server and shows patients sorted by urgency, then arrival time.
'use strict';

const $ = (id) => document.getElementById(id);
const LABEL = {
  fever: 'Fever', cough: 'Cough', headache: 'Headache', body_pain: 'Body pain', vomiting: 'Vomiting',
  diarrhea: 'Loose motions', stomach_pain: 'Stomach pain', chest_pain: 'Chest pain',
  breathlessness: 'Breathlessness', dizziness: 'Dizziness', bleeding: 'Bleeding', rash: 'Rash',
  sweating: 'Sweating', confusion: 'Confusion', seizure: 'Seizure', weakness: 'Weakness', cold: 'Cold',
  sore_throat: 'Sore throat', burning_urine: 'Burning urine', pregnancy: 'Pregnant', joint_pain: 'Joint pain',
  blurred_vision: 'Blurred vision', unable_to_drink: 'Cannot keep fluids down', low_urine: 'Passing less urine',
  radiating_pain: 'Pain spreading to arm or jaw',
};
const LANG = { ta: 'Tamil', en: 'English', hi: 'Hindi' };
const LOW_CONFIDENCE = 0.6;

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
}

function ago(ts) {
  const mins = Math.max(0, Math.round((Date.now() / 1000 - ts) / 60));
  return mins < 1 ? 'just now' : mins < 60 ? `${mins} min ago` : `${Math.floor(mins / 60)} h ${mins % 60} min ago`;
}

function symptomLine(s) {
  let t = LABEL[s.name] || s.name;
  if (s.duration_days) t += ` · ${s.duration_days} day${s.duration_days === 1 ? '' : 's'}`;
  if (s.severity === 'severe') t += ' · <strong>severe</strong>';
  return `<li>${t}</li>`;
}

function card(p) {
  const flags = (p.red_flags || []).map((f) => `<li>${esc(f)}</li>`).join('');
  const ambers = (p.amber_reasons || []).map((f) => `<li>${esc(f)}</li>`).join('');
  const unclear = (p.unclear || []).map((f) => `<li>${esc(f)}</li>`).join('');
  const lines = (p.original_transcript || []).map((u) => {
    const conf = u.confidence === null || u.confidence === undefined ? '' : ` ${Math.round(u.confidence * 100)}%`;
    const meta = `<span class="meta">${esc(LANG[u.language] || u.language || '')}${conf}</span>`;
    let said;
    if (u.words && u.words.length) {
      // per-word scores from Whisper: underline only the words it was unsure of
      said = u.words.map((w) => (w.p < LOW_CONFIDENCE
        ? `<span class="lowconf" title="Unsure (${Math.round(w.p * 100)}%)">${esc(w.w)}</span>`
        : esc(w.w))).join(' ');
    } else {
      const low = u.confidence !== null && u.confidence !== undefined && u.confidence < LOW_CONFIDENCE;
      said = `<span class="${low ? 'lowconf' : ''}" title="${low ? 'Low recognition confidence' : ''}">${esc(u.text)}</span>`;
    }
    return `<p><em>${esc(u.step)}:</em> ${said} ${meta}</p>`;
  }).join('');
  return `
  <article class="card ${esc(p.urgency)} ${p.seen ? 'seen' : ''}">
    <div class="top"><span class="tok">#${p.token}</span><span class="when">${ago(p.created)} · ${LANG[p.lang] || p.lang}${p.demo ? ' · demo' : ''}</span></div>
    <div class="who">${esc(p.name || 'Name not captured')}${p.age ? ', ' + p.age : ''}${
      p.gender === 'male' ? ' · M' : p.gender === 'female' ? ' · F' : ' · gender not stated'}</div>
    <div class="chief">${esc(p.chief_complaint)}</div>
    ${flags ? `<ul class="flags">${flags}</ul>` : ''}
    ${ambers ? `<ul class="ambers">${ambers}</ul>` : ''}
    <ul>${(p.symptoms || []).map(symptomLine).join('') || '<li>No specific symptoms captured</li>'}</ul>
    <div><strong>Medicines taken:</strong> ${esc((p.medicines || []).join(', ') || 'none reported')}</div>
    ${unclear ? `<ul class="unclear">${unclear}</ul>` : ''}
    <details>
      <summary>Patient's words and English summary</summary>
      <p><strong>English:</strong> ${esc(p.english_translation)}</p>
      ${lines || '<p>No transcript</p>'}
    </details>
    ${p.seen ? '' : `<div class="actions"><button data-seen="${p.id}">Mark seen</button></div>`}
  </article>`;
}

async function refresh() {
  try {
    const res = await fetch('/api/queue' + ($('showSeen').checked ? '?include_seen=true' : ''));
    const items = await res.json();
    const waiting = items.filter((p) => !p.seen);
    const n = (u) => waiting.filter((p) => p.urgency === u).length;
    $('counts').innerHTML = `<span class="pill red">${n('red')} red</span><span class="pill amber">${n('amber')} amber</span><span class="pill green">${n('green')} green</span>`;
    $('cards').innerHTML = items.length ? items.map(card).join('') : '<div class="empty">No patients waiting.</div>';
    $('status').textContent = 'Updated ' + new Date().toLocaleTimeString();
  } catch (e) {
    $('status').textContent = 'Cannot reach server';
  }
}

$('cards').addEventListener('click', async (e) => {
  const id = e.target.dataset.seen;
  if (!id) return;
  await fetch(`/api/sessions/${id}/seen`, { method: 'POST' });
  refresh();
});
$('showSeen').addEventListener('change', refresh);
$('seed').addEventListener('click', async () => {
  await fetch('/api/demo/seed', { method: 'POST' });
  refresh();
});
refresh();
setInterval(refresh, 3000);
