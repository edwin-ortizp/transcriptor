'use strict';
window.name = 'transcriptor-sessions';
const $ = id => document.getElementById(id);
const stateNames = {none:'Sin análisis', pending:'Pendiente', running:'Analizando', completed:'Completado', error:'Error', interrupted:'Interrumpido'};
const captureNames = {ready:'Listo', starting:'Iniciando', recording:'Grabando', pausing:'Pausando', paused:'En pausa', finishing:'Terminando', finished:'Finalizada'};
let rows = [], selected = null, detail = null, native = false, privateView = true;
let captureRevision = -1;
let captureState = 'ready', captureId = null, outputEnabled = true, refreshTimer, noticeTimer;
let parts = [], partIndex = -1, duration = 0;
let documentTab = 'transcript', openingDocument = false;
function updateDocumentEditors() {
  const supported = ['transcript','analysis'].includes(documentTab);
  $('documentEditors').hidden = !supported;
  const label = documentTab === 'analysis' ? 'análisis' : 'transcripción';
  for (const [id, name] of [['openObsidian','Obsidian'], ['openInsiders','VS Code Insiders']]) {
    const button = $(id);
    button.title = `Abrir ${label} en ${name}`;
    button.setAttribute('aria-label', button.title);
    button.disabled = openingDocument || privateView || !detail?.documents?.[documentTab];
  }
}
async function openDocument(editor) {
  if (privateView || openingDocument || !selected || !detail?.documents?.[documentTab]) return;
  const sid = selected, document = documentTab;
  openingDocument = true; updateDocumentEditors();
  try {
    const result = await api(`/sessions/${encodeURIComponent(sid)}/document/open`, 'POST', {document, editor});
    notify(`Abriendo ${result.path.split(/[\\/]/).pop()} en ${editor === 'obsidian' ? 'Obsidian' : 'VS Code Insiders'}`);
  } catch (e) { error(e); }
  finally { openingDocument = false; updateDocumentEditors(); }
}
$('openObsidian').onclick = () => openDocument('obsidian');
$('openInsiders').onclick = () => openDocument('insiders');
const player = $('player');
async function api(url, method = 'GET', body) {
  const r = await fetch(url, {method, headers:body ? {'Content-Type':'application/json'} : {}, body:body ? JSON.stringify(body) : undefined});
  const data = await r.json();
  if (!r.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Revisa los campos y sus límites');
  return data;
}
function notify(message) { $('notice').textContent = message; $('notice').hidden = false; clearTimeout(noticeTimer); noticeTimer = setTimeout(() => $('notice').hidden = true, 7000); }
function error(e) { notify(e.message); }
function stamp(value) { const n = Math.max(0, Math.floor(value || 0)); return [Math.floor(n/3600), Math.floor(n/60)%60,n%60].map(x => String(x).padStart(2,'0')).join(':'); }
function dateText(value) { if (!value) return ''; const date = new Date(value); return isNaN(date) ? '' : date.toLocaleString('es-CO', {dateStyle:'medium',timeStyle:'short'}); }
// Durations follow docs/UX-WRITING.md: 0:42, 12:40, 1:12:05.
function clock(value) { const n = Math.max(0, Math.floor(value || 0)), h = Math.floor(n/3600), m = Math.floor(n/60)%60, s = String(n%60).padStart(2,'0'); return h ? `${h}:${String(m).padStart(2,'0')}:${s}` : `${m}:${s}`; }
function dayKey(date) { return `${date.getFullYear()}-${date.getMonth()}-${date.getDate()}`; }
function dayLabel(value) {
  const date = new Date(value); if (!value || isNaN(date)) return 'Sin fecha';
  const today = new Date(), yesterday = new Date(); yesterday.setDate(today.getDate() - 1);
  if (dayKey(date) === dayKey(today)) return 'Hoy';
  if (dayKey(date) === dayKey(yesterday)) return 'Ayer';
  return date.toLocaleDateString('es-CO', {weekday:'short', day:'numeric', month:'short', ...(date.getFullYear() !== today.getFullYear() ? {year:'numeric'} : {})}).replace(/[.,]/g, '');
}
function hourText(value) { const date = new Date(value); return !value || isNaN(date) ? '' : date.toLocaleTimeString('es-CO', {hour:'2-digit', minute:'2-digit', hourCycle:'h23'}); }
const isLive = row => row.state && row.state !== 'finished';
const playbackBlocked = () => privateView || (outputEnabled && !['ready','finished'].includes(captureState));

function listEmpty(title, text) {
  const box = document.createElement('div'); box.className = 'list-empty';
  const strong = document.createElement('strong'); strong.textContent = title; box.append(strong, text); return box;
}
function renderList() {
  const list = $('sessionList'), hadFocus = list.contains(document.activeElement);
  list.replaceChildren();
  const query = $('search').value.toLocaleLowerCase();
  // Title matches show at once; text matches arrive from the server after a short pause (CHG-018).
  const visible = rows.filter(r => (r.title || '').toLocaleLowerCase().includes(query) || (query && textHits.has(r.session_id)));
  visible.sort((a, b) => isLive(b) - isLive(a));  // stable: the live meeting goes first, the rest keep the server order
  if (!rows.length) list.append(listEmpty('Aún no hay reuniones', 'Prepara una sesión o inicia una desde el widget'));
  else if (!visible.length) list.append(listEmpty('No hay reuniones que coincidan', 'Prueba con otra búsqueda'));
  let group = null, label = null;
  visible.forEach(row => {
    const day = dayLabel(row.date);
    if (day !== label) {
      label = day; group = document.createElement('div'); group.className = 'list-group'; group.setAttribute('role', 'group');
      const heading = document.createElement('div'); heading.className = 'list-group-label'; heading.textContent = day; heading.id = 'day-' + list.children.length;
      group.setAttribute('aria-labelledby', heading.id); group.append(heading); list.append(group);
    }
    const button = document.createElement('button'); button.type = 'button'; button.className = 'session-row'; button.setAttribute('role', 'option');
    button.setAttribute('aria-selected', String(row.session_id === selected)); button.tabIndex = -1;
    button.dataset.sessionId = row.session_id;
    const line = document.createElement('span'); line.className = 'row-line';
    const title = document.createElement('span'); title.className = 'row-title'; title.textContent = row.title;
    const time = document.createElement('span'); time.className = 'row-time tabular'; time.textContent = hourText(row.date); line.append(title, time);
    const meta = document.createElement('span'); meta.className = 'row-meta tabular' + (isLive(row) ? ' live' : '');
    meta.textContent = isLive(row) ? captureNames[row.state] : `${clock(row.duration)} · ${row.legacy ? 'TXT antiguo · ' : ''}${stateNames[row.analysis_state] || 'Sin análisis'}`;
    button.append(line, meta);
    const hit = query && textHits.get(row.session_id);
    if (hit) {
      const fragment = document.createElement('span'); fragment.className = 'row-snippet';
      const mark = document.createElement('mark'); mark.textContent = hit.match;
      fragment.append(hit.before, mark, hit.after); button.insertBefore(fragment, meta);
    }
    button.onclick = () => selectSession(row.session_id); group.append(button);
  });
  const options = [...list.querySelectorAll('[role=option]')];
  const current = options.find(o => o.dataset.sessionId === selected) || options[0];
  if (current) { current.tabIndex = 0; if (hadFocus) current.focus(); }
}
// The list is one tab stop; arrows, Inicio and Fin move inside it and Enter opens (docs/UX-DESIGN.md §7).
function listKeys(list) {
  list.addEventListener('keydown', event => {
    const options = [...list.querySelectorAll('[role=option]')], index = options.indexOf(document.activeElement);
    const target = {ArrowDown: index + 1, ArrowUp: index - 1, Home: 0, End: options.length - 1}[event.key];
    if (target === undefined || !options.length) return;
    event.preventDefault();
    const next = options[Math.max(0, Math.min(options.length - 1, target))];
    options.forEach(o => o.tabIndex = o === next ? 0 : -1); next.focus(); next.scrollIntoView({block:'nearest'});
  });
}
listKeys($('sessionList'));
function selectSession(sid) { loadDetail(sid, true).catch(error); }
async function refreshList({autoSelect = true} = {}) {
  const data = await api('/sessions'); rows = data.sessions; renderList();
  $('listWarnings').textContent = data.warnings.join('\n');
  if (autoSelect && !selected && rows.length) await loadDetail(rows[0].session_id, true);
}
function forgetSession(sid) {
  rows = rows.filter(r => r.session_id !== sid);
  if (selected === sid) {
    selected = null; detail = null; clearPlayer();
    $('sessionDetail').hidden = true; $('empty').hidden = false; syncRoute();
  }
  renderList();
  refreshList().catch(error);
}
async function loadDetail(sid, changing = false) {
  if (changing || sid !== selected) {
    selected = sid; detail = null; updateDocumentEditors(); clearPlayer(); renderList(); window.resetSuspects?.();
    analysisJob = null; clearInterval(analysisWaitTimer);
    $('analyze').disabled = true; $('continueAnalysis').hidden = true;
    syncRoute();
  }
  const data = await api('/sessions/' + encodeURIComponent(sid));
  if (selected !== sid) return;
  detail = data; $('empty').hidden = true; $('sessionDetail').hidden = false;
  updateDocumentEditors();
  $('sessionTitle').textContent = data.title;
  $('sessionMeta').textContent = [dayLabel(data.date), hourText(data.date), clock(data.duration), captureNames[data.state] || 'Guardada', data.legacy ? 'TXT antiguo, sin audio ni contexto' : ''].filter(Boolean).join(' · ');
  $('sessionWarning').textContent = data.failure_text || data.archive_error || ''; $('sessionWarning').hidden = !$('sessionWarning').textContent;
  $('sessionContext').textContent = data.context || ''; $('sessionContextBox').hidden = !data.context;
  if (changing) $('analysisTemplate').value = data.template || 'meeting';
  renderTranscript(data); renderMarkers(data.markers || []); renderInsights(data.insights || []);
  if (changing || (data.state === 'finished' && !parts.length)) setupPlayer(data);
  updatePlayback();
  document.dispatchEvent(new CustomEvent('session-detail-loaded',{detail:data}));
  await loadAnalysis(sid);
  window.loadSuspects?.();
}
function renderTranscript(data) {
  const scroll = $('tab-transcript').scrollTop;
  $('transcript').replaceChildren();
  data.history.forEach(item => {
    const block = document.createElement('div'); block.className = 'fragment' + (item.type === 'note' ? ' note' : '');
    block.dataset.eventId = item.id; block.dataset.start = item.start; block.dataset.end = item.end ?? item.start + 1;
    block.tabIndex = 0; block.onclick = () => { if (!getSelection().toString().trim()) seek(item.start); };
    block.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); seek(item.start); } };
    const meta = document.createElement('div'); meta.className = 'fragment-meta';
    const source = document.createElement('span'); source.className = 'source' + (item.source === 'Yo' ? ' yo' : ''); source.textContent = item.source || 'Nota';
    const time = document.createElement('span'); time.textContent = item.time; meta.append(source,time);
    const text = document.createElement('div'); text.textContent = item.text; block.append(meta,text); $('transcript').append(block);
  });
  [...$('transcript').children].sort((a,b) => +a.dataset.start - +b.dataset.start).forEach(el => $('transcript').append(el));
  $('tab-transcript').scrollTop = scroll;
}
function renderMarkers(markers) {
  $('markers').replaceChildren(); $('markerCount').textContent = markers.length ? `(${markers.length})` : '';
  if (!markers.length) $('markers').textContent = 'Esta sesión no tiene marcadores.';
  markers.forEach(marker => {
    const row = document.createElement('div'); row.className = 'marker-row';
    const jump = document.createElement('button'); jump.className = 'marker-jump'; jump.textContent = `${stamp(marker.start)} · ${marker.text}`; jump.onclick = () => { showTab('transcript'); seek(marker.start); };
    const edit = document.createElement('button'); edit.textContent = 'Renombrar'; edit.onclick = async () => {
      const text = await ui.prompt({title:'Renombrar marcador', label:'Nombre del marcador', value:marker.text, maxLength:300, confirmLabel:'Guardar'});
      if (text === null) return;
      try { await api(`/sessions/${selected}/markers/${marker.id}`, 'PATCH', {text}); await loadDetail(selected); } catch (e) { error(e); }
    };
    const remove = document.createElement('button'); remove.textContent = 'Eliminar'; remove.onclick = async () => {
      try { await api(`/sessions/${selected}/markers/${marker.id}`, 'DELETE'); await loadDetail(selected); } catch (e) { error(e); }
    };
    row.append(jump,edit,remove); $('markers').append(row);
  });
}
const insightNames = {decision:'Decisión', commitment:'Compromiso', risk:'Riesgo', question:'Pregunta'};
function renderInsights(items) {
  $('insightList').replaceChildren(); $('insightCount').textContent = items.length ? `(${items.length})` : '';
  if (!items.length) $('insightList').textContent = 'Esta sesión no tiene insights. Se generan en vivo durante la grabación cuando los insights están activos en el widget.';
  [...items].sort((a,b) => (a.start ?? 0) - (b.start ?? 0)).forEach(item => {
    const row = document.createElement('button'); row.className = 'insight-row' + (item.dismissed ? ' dismissed' : '');
    const kind = document.createElement('span'); kind.className = 'insight-kind'; kind.textContent = insightNames[item.type] || item.type;
    const extra = document.createElement('span'); extra.className = 'insight-extra';
    extra.textContent = [item.start != null ? stamp(item.start) : '', item.source === 'ai' ? 'IA' : 'local', item.pinned ? 'fijado' : '', item.dismissed ? 'descartado' : ''].filter(Boolean).join(' · ');
    row.append(kind, document.createTextNode(item.text), extra);
    if (item.start != null) row.onclick = () => navigateAnalysis(item.start); else row.disabled = true;
    $('insightList').append(row);
  });
}
const tabSlugs = {transcript:'transcripcion', markers:'marcadores', analysis:'analisis', insights:'insights', suspects:'palabras'};
function showTab(name) {
  documentTab = name; updateDocumentEditors(); syncRoute();
  document.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
  document.querySelectorAll('.tab-panel').forEach(p => p.hidden = p.id !== 'tab-' + name);
}
document.querySelectorAll('[data-tab]').forEach(button => button.onclick = () => showTab(button.dataset.tab));
function clearPlayer() { player.pause(); player.removeAttribute('src'); player.load(); parts = []; partIndex = -1; duration = 0; $('playback').hidden = true; }
function setupPlayer(data) {
  clearPlayer(); parts = data.parts || []; duration = data.duration || 0; $('seek').max = duration; $('seek').value = 0;
  const first = parts.find(p => p.available); $('playback').hidden = !first;
  if (first && !playbackBlocked()) seek(first.start);
}
function updatePlayback() {
  const missing = parts.filter(p => !p.available).length;
  if (playbackBlocked()) { player.pause(); $('audioStatus').textContent = 'Reproducción bloqueada mientras se captura el audio del equipo'; }
  else $('audioStatus').textContent = detail?.backup_error ? `Respaldo incompleto: ${detail.backup_error}` : !detail?.backup_enabled ? 'Sin respaldo de audio' : missing ? `Faltan ${missing} archivos de audio` : 'Audio local · sincronización por bloque';
  if (detail?.state !== 'finished') { player.pause(); $('audioStatus').textContent = 'El audio estará disponible al terminar la sesión'; }
}
function seek(seconds, play = false) {
  if (playbackBlocked() || detail?.state !== 'finished') { updatePlayback(); return; }
  const index = parts.findIndex(p => seconds >= p.start && seconds < p.start + p.duration);
  if (index < 0 || !parts[index].available) {
    const lines = [...$('transcript').children].sort((a,b) => Math.abs(+a.dataset.start-seconds)-Math.abs(+b.dataset.start-seconds));
    lines[0]?.scrollIntoView({block:'center'});
    if (parts.length) notify('No hay audio disponible en ese momento');
    return;
  }
  const resume = play || !player.paused;
  if (partIndex !== index) { partIndex = index; player.src = parts[index].url; }
  player.currentTime = Math.max(0, seconds - parts[index].start); player.playbackRate = +$('rate').value;
  if (resume) player.play().catch(error);
}
player.onplay = () => { if (playbackBlocked() || detail?.state !== 'finished') player.pause(); else if (partIndex < 0 && parts.length) seek(parts.find(p => p.available).start, true); };
player.ontimeupdate = () => {
  if (partIndex < 0) return;
  const time = parts[partIndex].start + player.currentTime; $('seek').value = time; $('playTime').textContent = `${stamp(time)} / ${stamp(duration)}`;
  document.querySelectorAll('.fragment').forEach(el => el.classList.toggle('playing', time >= +el.dataset.start && time < +el.dataset.end));
};
player.onended = () => { if (parts[partIndex + 1]) seek(parts[partIndex + 1].start, true); };
player.onerror = () => { if (player.getAttribute('src')) notify('No se pudo reproducir el archivo de audio'); };
$('seek').oninput = () => seek(+$('seek').value);
$('rate').onchange = () => { player.playbackRate = +$('rate').value; };
$('copyText').onclick = () => { if (!privateView && detail) navigator.clipboard.writeText(detail.history.map(x => `[${x.time}] ${x.source || 'Nota'}: ${x.text}`).join('\n')).catch(error); };

let analysisJob = null, analysisWaitTimer;
const stageNames = {pending:'Preparando', extract:'Extracción de secciones', consolidate:'Consolidando notas', compact:'Compactando notas', final:'Síntesis final', completed:'Completado'};
async function loadAnalysis(sid) {
  const data = await api(`/sessions/${sid}/analysis`); if (sid !== selected) return;
  analysisJob = data; clearInterval(analysisWaitTimer);
  if (detail?.documents) detail.documents.analysis = !!data.document_available;
  updateDocumentEditors();
  const busy = ['pending','running'].includes(data.state);
  $('analyze').disabled = busy || detail.state !== 'finished';
  $('analyze').textContent = busy ? stateNames[data.state] : data.result || data.can_continue ? 'Regenerar' : ['error','interrupted'].includes(data.state) ? 'Reintentar' : 'Analizar';
  $('continueAnalysis').hidden = !data.can_continue;
  $('continueAnalysis').disabled = busy;
  $('analysisTemplate').disabled = busy;
  $('analysisState').classList.toggle('error', ['error','interrupted'].includes(data.state));
  const updateState = () => {
    const p = data.progress;
    const waiting = busy && data.wait;
    $('analysisState').textContent = `${waiting ? 'Esperando cuota' : stateNames[data.state] || 'Sin análisis'}${p ? ` · ${stageNames[p.stage] || ''} · ${p.completed_sections || 0}/${p.total_sections || 0} secciones · ${p.completed_calls} llamadas realizadas · ${p.total_calls} previstas (mínimo) · límite ${p.max_calls ?? '—'}` : ''}${waiting ? `\n${data.wait.reason} · aproximadamente ${Math.max(0,Math.ceil(data.wait.until-Date.now()/1000))} s` : ''}${data.error ? '\n' + data.error : ''}${data.stale ? '\nTranscripción modificada: análisis desactualizado. Regenera para analizar el texto actual.' : ''}`;
  };
  updateState(); if (busy && data.wait) analysisWaitTimer = setInterval(updateState,1000);
  const result = data.result; $('analysisResult').replaceChildren(); $('analysisMeta').textContent = '';
  if (result) {
    $('analysisMeta').textContent = `${data.state !== 'completed' ? 'Último resultado válido · ' : ''}${dateText(result.created_at)} · ${result.model} · prompt v${result.prompt_version} · ${result.calls} llamadas${result.usage?.total_tokens !== undefined ? ' · ' + result.usage.total_tokens + ' tokens reportados' : ''}${result.usage_complete === false ? ' · Consumo incompleto' : ''}${result.estimated_cost_usd !== undefined ? ' · estimado USD ' + result.estimated_cost_usd.toFixed(4) : ''}${result.token_counter ? ' · ' + result.token_counter : ''}`;
    renderAnalysis(result.text);
  }
  $('copyAnalysis').hidden = $('openAnalysis').hidden = !result && !data.questions?.length;
  window.renderQuestions?.(data.questions || []);
  const opened = new Set([...$('analysisDetails').querySelectorAll('details[open]')].map(el => el.dataset.stageId));
  $('analysisDetails').replaceChildren();
  const partials = (data.stages || []).filter(n => n.stage === 'extract' && n.state === 'completed');
  const sections = partials.length ? partials : result?.details || [];
  if (sections.length) {
    const hint = document.createElement('p'); hint.className = 'hint';
    hint.textContent = data.state === 'completed' ? 'Notas por sección; consulta el texto original para todos los detalles.' : partials.length ? 'Avances parciales del trabajo actual. La síntesis anterior, si existe, se conserva por separado.' : 'Detalle del último resultado válido; el nuevo trabajo todavía no tiene secciones completadas.';
    $('analysisDetails').append(hint);
    sections.forEach((section,index) => {
      const box = document.createElement('details'); box.className = 'analysis-section'; box.dataset.stageId = section.id; box.open = opened.has(section.id);
      const title = document.createElement('summary'); title.textContent = `Sección ${index+1} · ${stamp(section.start)} – ${stamp(section.end)}`;
      const jump = document.createElement('button'); jump.textContent = 'Ir al texto / audio'; jump.onclick = () => navigateAnalysis(section.start);
      const body = document.createElement('div'); renderAnalysis(section.text,body); box.append(title,jump,body); $('analysisDetails').append(box);
    });
  } else { $('analysisDetails').textContent = result ? 'Este análisis anterior no conserva detalle por secciones.' : 'Las secciones aparecerán al completar cada extracción.'; }
}
function navigateAnalysis(seconds) {
  if (privateView) return;
  showTab('transcript');
  const lines = [...$('transcript').children].sort((a,b) => Math.abs(+a.dataset.start-seconds)-Math.abs(+b.dataset.start-seconds));
  lines[0]?.scrollIntoView({block:'center'});
  document.querySelectorAll('.fragment.playing').forEach(el => el.classList.remove('playing'));
  lines[0]?.classList.add('playing'); seek(seconds);
}
$('showSynthesis').onclick = () => { $('analysisResult').hidden = false; $('analysisDetails').hidden = true; $('showSynthesis').setAttribute('aria-pressed','true'); $('showAnalysisDetails').setAttribute('aria-pressed','false'); };
$('showAnalysisDetails').onclick = () => { $('analysisResult').hidden = true; $('analysisDetails').hidden = false; $('showSynthesis').setAttribute('aria-pressed','false'); $('showAnalysisDetails').setAttribute('aria-pressed','true'); };
$('continueAnalysis').onclick = async () => {
  if (!analysisJob || privateView || analysisJob.session_id !== selected) return;
  const sid = selected, job = analysisJob;
  if (job.uncertain && !await ui.confirm({title:'¿Continuar el análisis?', message:'Una solicitud no tiene resultado confirmado y podría haber consumido cuota. Si continúas, se repetirá si hace falta', confirmLabel:'Continuar'})) return;
  $('continueAnalysis').disabled = true;
  try { await api(`/analysis-jobs/${job.id}/continue`, 'POST', {acknowledge_uncertain:!!job.uncertain}); await loadAnalysis(sid); refreshList().catch(error); }
  catch (e) { error(e); if (selected === sid) await loadAnalysis(sid); }
};
function renderAnalysis(text, target = $('analysisResult')) {
  text.split('\n').forEach(line => {
    const heading = /^(#{1,4})\s+/.exec(line);
    const block = document.createElement(heading ? 'h' + Math.min(4, heading[1].length + 1) : 'div');
    const value = heading ? line.slice(heading[0].length) : line;
    for (const token of value.split(/(\*\*[^*]+\*\*|\[\d+:\d{2}:\d{2}\])/)) {
      if (/^\[\d+:\d{2}:\d{2}\]$/.test(token)) {
        const ref = document.createElement('button'); ref.className = 'reference'; ref.innerHTML = Icons.svg('play'); ref.title = `Ir a ${token.slice(1,-1)}`; ref.setAttribute('aria-label', ref.title);
        ref.onclick = () => { const [h,m,s] = token.slice(1,-1).split(':').map(Number); navigateAnalysis(h*3600+m*60+s); }; block.append(ref);
      } else if (token.startsWith('**') && token.endsWith('**')) { const strong = document.createElement('strong'); strong.textContent = token.slice(2,-2); block.append(strong); }
      else block.append(document.createTextNode(token));
    }
    if (!value) block.append(document.createElement('br'));
    target.append(block);
  });
}
$('copyAnalysis').onclick = async () => {
  if (privateView || !selected) return;
  try { const doc = await api(`/sessions/${selected}/analysis/markdown`); await navigator.clipboard.writeText(doc.text); notify('Análisis copiado en Markdown'); } catch (e) { error(e); }
};
$('openAnalysis').onclick = async () => {
  if (privateView || !selected) return;
  try { const doc = await api(`/sessions/${selected}/analysis/open`, 'POST'); notify(`Abriendo ${doc.path.split(/[\/]/).pop()}`); } catch (e) { error(e); }
};
// Selecting a phrase in a meeting transcript or a dictation offers «Siempre escribir como…» (CHG-016).
const selectionMapping = document.createElement('button'); selectionMapping.id = 'mappingFromSelection'; selectionMapping.type = 'button'; selectionMapping.textContent = 'Siempre escribir como…'; selectionMapping.hidden = true; document.body.append(selectionMapping);
let selectionPlace = null;
document.addEventListener('selectionchange', () => {
  const sel = getSelection(), text = sel.toString().replace(/\s+/g, ' ').trim();
  const node = sel.rangeCount && sel.getRangeAt(0).commonAncestorContainer;
  selectionPlace = node && $('transcript').contains(node) ? 'meeting' : node && $('dictationText').contains(node) ? 'dictation' : null;
  const inside = !!selectionPlace;
  if (!text || !inside || text.length > 200 || privateView) { selectionMapping.hidden = true; return; }
  const box = sel.getRangeAt(0).getBoundingClientRect();
  selectionMapping.style.left = `${Math.max(8, Math.min(innerWidth - 190, box.left))}px`; selectionMapping.style.top = `${Math.max(8, box.top - 36)}px`;
  selectionMapping.dataset.text = text; selectionMapping.hidden = false;
});
selectionMapping.onmousedown = e => e.preventDefault();
selectionMapping.onclick = async () => {
  selectionMapping.hidden = true;
  const place = selectionPlace, sid = selected;
  if (!await window.quickReplacement?.(selectionMapping.dataset.text)) return;
  if (place === 'dictation') return window.offerDictationReplacement?.();  // CHG-020
  if (place !== 'meeting' || sid !== selected || $('reapplyMappings').disabled) return;
  if (await ui.confirm({title:'¿Aplicarlo también a esta reunión?', message:'Verás los cambios antes de guardarlos', confirmLabel:'Ver cambios'})) $('reapplyMappings').click();
};
$('analyze').onclick = async () => {
  if (privateView || detail?.session_id !== selected) return;
  try { await api(`/sessions/${selected}/analysis`, 'POST', {template:$('analysisTemplate').value}); await loadAnalysis(selected); refreshList().catch(error); }
  catch (e) { error(e); }
};
$('refresh').onclick = () => refreshList().catch(error);
let textHits = new Map(), searchTimer = null, searchTicket = 0;
$('search').oninput = () => {
  renderList(); clearTimeout(searchTimer);
  const query = $('search').value.trim(), ticket = ++searchTicket;
  if (!query) { textHits = new Map(); renderList(); return; }
  searchTimer = setTimeout(async () => {
    try {
      const data = await api('/sessions/search?q=' + encodeURIComponent(query));
      if (ticket !== searchTicket) return;
      textHits = new Map(data.results.map(r => [r.session_id, r.snippet])); renderList();
    } catch (e) { error(e); }
  }, 250);
};
// «Guardar como…», «Abrir carpeta» and «Abrir con la app predeterminada» (CHG-018).
$('exportSession').onclick = async () => {
  if (privateView || !selected) return;
  const sid = selected;
  const format = await ui.choose({title:'Guardar como…', message:'Elige el formato del archivo', choices:[
    {value:'docx', label:'Documento de Word (.docx)'}, {value:'md', label:'Markdown (.md)'}, {value:'txt', label:'Texto (.txt)'}]});
  if (!format) return;
  try {
    const result = await api(`/sessions/${sid}/export`, 'POST', {format});
    if (result.download) {
      const link = document.createElement('a'); link.href = result.download; link.download = ''; document.body.append(link); link.click(); link.remove();
      notify(`Descargado ${(detail?.txt_path || 'reunion').split(/[\\/]/).pop().replace(/\.[^.]+$/, '')}.${format}`);
    } else if (result.path) notify(`Guardado en ${result.path}`);
  } catch (e) { notify(`No se pudo guardar: ${e.message}`); }
};
$('openSessionFolder').onclick = () => { if (!privateView && selected) api(`/sessions/${selected}/open-folder`, 'POST').catch(error); };
$('openSessionFile').onclick = () => { if (!privateView && selected) api(`/sessions/${selected}/open-file`, 'POST').catch(error); };
$('openSession').onclick = async () => {
  try {
    const path = native ? '' : await ui.prompt({title:'Abrir archivo', label:'Ruta completa a session.json o a un TXT', placeholder:'Ruta completa a session.json o a un TXT', confirmLabel:'Abrir'}); if (path === null) return;
    const data = await api('/open-session', 'POST', {path}); await refreshList(); await loadDetail(data.session_id, true);
  } catch (e) { error(e); }
};
$('showWidget').onclick = () => { if (native) api('/show-widget','POST').catch(error); else { const target = window.open('', 'transcriptor-widget'); if (target) { try { if (target.location.href === 'about:blank') target.location.href = '/'; target.focus(); } catch (_) { window.open('/', 'transcriptor-widget'); } } } };
function setPrivate(enabled) {
  if (enabled && !privateView) window.ui?.cancel();
  privateView = enabled; document.dispatchEvent(new Event('privacy-changed')); document.body.classList.toggle('private', enabled); $('privacyCover').hidden = !enabled;
  updateDocumentEditors();
  $('privacy').setAttribute('aria-pressed', String(enabled)); $('privacy').title = enabled ? 'Modo discreto activo: el contenido está oculto' : 'Ocultar el contenido';
  if (enabled) { player.pause(); document.querySelectorAll('dialog[open]').forEach(d => d.close()); document.getSelection()?.removeAllRanges(); document.activeElement?.blur(); }
}
$('privacy').onclick = () => { setPrivate(!privateView); api('/discretion','POST',{enabled:privateView}).catch(error); };
document.addEventListener('copy', e => { if (privateView) e.preventDefault(); });

// Preparation belongs to the manager; the widget can start with this saved draft.
$('prepare').onclick = async () => {
  try {
    const [draft, sources, devices] = await Promise.all([api('/preparation'),api('/sources'),api('/devices')]);
    $('draftTitle').value = draft.title; $('draftContext').value = draft.context; $('draftTemplate').value = draft.template; $('draftBackup').checked = draft.backup_audio;
    for (const [id, list, source] of [['micDevice',devices.mics,sources.Yo],['outputDevice',devices.speakers,sources.Otros]]) {
      $(id).replaceChildren(new Option('Predeterminado','')); list.forEach(d => $(id).add(new Option(d.name,d.id))); $(id).value = source.id;
    }
    $('useMic').checked = sources.Yo.enabled; $('useOutput').checked = sources.Otros.enabled;
    $('preparationError').textContent = ''; $('probeResults').replaceChildren(); validateContext(); $('preparationDialog').showModal();
  } catch (e) { error(e); }
};
function validateContext() {
  const length = Array.from($('draftContext').value).length;
  $('contextHint').textContent = `${length}/2000 caracteres${length > 2000 ? ' · Reduce el contexto para guardar' : ''}`;
  $('contextHint').classList.toggle('error', length > 2000); $('draftContext').setAttribute('aria-invalid', String(length > 2000));
  $('savePreparation').disabled = length > 2000 || !['ready','finished'].includes(captureState);
  return length <= 2000;
}
$('draftContext').oninput = validateContext;
$('preparationForm').onsubmit = async event => {
  event.preventDefault(); if (!validateContext()) return;
  try { await api('/preparation','POST',{title:$('draftTitle').value, context:$('draftContext').value, template:$('draftTemplate').value, backup_audio:$('draftBackup').checked}); $('preparationDialog').close(); notify('Preparación guardada. Inicia desde el widget.'); }
  catch (e) { $('preparationError').textContent = e.message; }
};
async function sourceChange(source, enabled, id) {
  try { await api('/probe/stop','POST'); await api('/source','POST',{source, enabled, device_id:id}); $('probeResults').textContent = 'Fuente actualizada. Repite la prueba.'; }
  catch (e) { $('preparationError').textContent = e.message; }
}
$('useMic').onchange = $('micDevice').onchange = () => sourceChange('Yo',$('useMic').checked,$('micDevice').value);
$('useOutput').onchange = $('outputDevice').onchange = () => sourceChange('Otros',$('useOutput').checked,$('outputDevice').value);
$('probeStart').onclick = () => api('/probe/start','POST').then(showProbe).catch(e => $('preparationError').textContent = e.message);
$('probeStop').onclick = () => api('/probe/stop','POST').then(() => $('probeResults').textContent = 'Prueba detenida').catch(error);
function showProbe(message) {
  if (!$('preparationDialog').open) return;
  $('probeResults').replaceChildren();
  for (const [source, result] of Object.entries(message.results)) {
    const row = document.createElement('div'); row.className = 'hint';
    const names = {opening:'Abriendo…', disabled:'Apagado', signal:'Señal detectada', silence:'Abierto · silencio (no es un error)', error:'Error'};
    row.textContent = `${source} · ${result.name || ''} · ${names[result.state]}${result.error ? ': ' + result.error : ''}${result.fallback ? ' · Predeterminado' : ''}`;
    const meter = document.createElement('meter'); meter.max = 1; meter.value = result.level || 0; meter.setAttribute('aria-label','Nivel de ' + source); row.append(meter); $('probeResults').append(row);
  }
}
$('preparationDialog').addEventListener('close', () => api('/probe/stop','POST').catch(error));
document.querySelectorAll('.close-dialog').forEach(button => button.onclick = () => button.closest('dialog').close());

const configFields = {baseUrl:'base_url',apiModel:'model',outputParam:'output_token_field',chunkChars:'chunk_chars',outputTokens:'max_output_tokens',contextTokens:'context_window_tokens',partialTokens:'partial_output_tokens',consolidationTokens:'consolidation_output_tokens',finalTokens:'final_output_tokens',requestsMinute:'requests_per_minute',tokensMinute:'tokens_per_minute',tokenizerEncoding:'tokenizer_encoding',maxCalls:'max_calls',timeout:'timeout_seconds',inputPrice:'input_price',outputPrice:'output_price'};
// Ajustes › Análisis (CHG-013): the only group with Guardar, because it holds credentials. A reload never
// overwrites what the person is typing: unsaved changes are kept until Guardar or until leaving the section.
let analysisDirty = false;
// CHG-019: known providers fill the URL and the technical limits; only Personalizado shows them.
const PROVIDER_BASE = {partial_output_tokens:384, consolidation_output_tokens:384, final_output_tokens:1200, chunk_chars:12000,
  max_calls:20, timeout_seconds:120, requests_per_minute:null, tokens_per_minute:null, tokenizer_encoding:'conservative',
  input_price:null, output_price:null};
const PROVIDERS = {
  openai: {base_url:'https://api.openai.com/v1', model:'gpt-4o-mini', output_token_field:'max_completion_tokens',
    context_window_tokens:128000, max_output_tokens:16000, hint:'Usa la API de OpenAI. La clave se crea en platform.openai.com'},
  openrouter: {base_url:'https://openrouter.ai/api/v1', model:'openrouter/auto', output_token_field:'max_tokens',
    context_window_tokens:32000, max_output_tokens:4000, hint:'Un solo acceso a modelos de varios proveedores. La clave se crea en openrouter.ai'},
  ollama: {base_url:'http://localhost:11434/v1', model:'llama3.1', output_token_field:'max_tokens',
    context_window_tokens:8192, max_output_tokens:2000, timeout_seconds:300, hint:'Modelos en tu equipo con Ollama; no envía la transcripción fuera ni pide clave'},
};
const CUSTOM_HINT = 'Escribe la URL y los límites reales de tu proveedor';
const providerValues = name => { const {hint, model, ...values} = {...PROVIDER_BASE, ...PROVIDERS[name]}; return values; };
// A saved configuration is a known provider only if its URL and every limit match; anything else is Personalizado.
function providerOf(config) {
  return Object.keys(PROVIDERS).find(name => Object.entries(providerValues(name)).every(([key, value]) =>
    key === 'base_url' ? (config.base_url || '').replace(/\/+$/, '') === value : (config[key] ?? null) === value)) || 'custom';
}
function showProvider(name) {
  const custom = name === 'custom';
  $('apiProvider').value = name; $('providerLimits').hidden = !custom; $('baseUrl').readOnly = !custom;
  $('providerHint').textContent = custom ? CUSTOM_HINT : PROVIDERS[name].hint;
}
function applyProvider(name) {
  if (name !== 'custom') {
    const suggested = Object.values(PROVIDERS).map(p => p.model);
    Object.entries(providerValues(name)).forEach(([key, value]) => {
      const id = Object.keys(configFields).find(field => configFields[field] === key); if (id) $(id).value = value ?? '';
    });
    if (!$('apiModel').value.trim() || suggested.includes($('apiModel').value.trim())) $('apiModel').value = PROVIDERS[name].model;
    if (name === 'ollama' && !$('apiKey').value) { $('apiKey').value = 'ollama'; $('keyState').textContent = 'Ollama no usa clave; se guardará «ollama» como marcador'; }
    else $('keyState').textContent = 'La clave se asocia a la URL exacta que guardes.';
  }
  analysisDirty = true; showProvider(name);
}
$('apiProvider').onchange = () => applyProvider($('apiProvider').value);
$('settingsForm').addEventListener('input', () => { analysisDirty = true; });
async function loadAnalysisSettings() {
  const config = await api('/analysis-settings');
  if (analysisDirty) return; Object.entries(configFields).forEach(([id,key]) => $(id).value = config[key] ?? ''); $('automatic').checked = config.automatic; if (config.model) showProvider(providerOf(config)); else applyProvider('openai'); $('apiKey').value = ''; $('clearKey').checked = false; $('keyState').textContent = config.has_key ? 'Clave guardada en las credenciales de Windows' : 'Sin clave para esta URL'; $('settingsState').textContent = '';
}
$('baseUrl').oninput = () => { $('keyState').textContent = 'La clave se asocia a la URL exacta que guardes.'; };
$('settingsForm').onsubmit = async event => {
  event.preventDefault(); const config = {automatic:$('automatic').checked,clear_key:$('clearKey').checked};
  Object.entries(configFields).forEach(([id,key]) => config[key] = ['baseUrl','apiModel','outputParam','tokenizerEncoding'].includes(id) ? $(id).value.trim() : $(id).value === '' ? null : +$(id).value);
  if ($('apiKey').value) config.api_key = $('apiKey').value;
  try { const saved = await api('/analysis-settings','POST',config); analysisDirty = false; $('apiKey').value = ''; $('clearKey').checked = false; $('keyState').textContent = saved.has_key ? 'Clave guardada en las credenciales de Windows' : 'Sin clave'; $('settingsState').textContent = 'Configuración guardada'; }
  catch (e) { $('settingsState').textContent = e.message; }
};
$('testApi').onclick = async () => {
  $('testApi').disabled = true; $('settingsState').textContent = 'Probando la configuración guardada…';
  try { const result = await api('/analysis-test','POST'); $('settingsState').textContent = result.text; }
  catch (e) { $('settingsState').textContent = e.message; }
  finally { $('testApi').disabled = false; }
};
const megabytes = bytes => `${Math.round(bytes / 1048576)} MB`;
function showCompressionBatch(batch) {
  const running = batch.done < batch.total; $('compressAudio').disabled = running;
  if (running) { $('compressionState').textContent = `Comprimiendo audio… sesión ${batch.done + 1} de ${batch.total}`; return; }
  const summary = `Se liberaron ${megabytes(batch.freed)}.`;
  $('compressionState').textContent = batch.failed ? `${summary} No se pudo comprimir ${batch.failed} sesión(es); su audio original se conserva.` : summary;
}
$('compressAudio').onclick = async () => {
  const button = $('compressAudio'); button.disabled = true; $('compressionState').textContent = 'Revisando sesiones…';
  try {
    const state = await api('/audio-compression');
    if (state.batch) { showCompressionBatch(state.batch); return; }
    if (!state.sessions) { $('compressionState').textContent = 'No hay audio por comprimir'; button.disabled = false; return; }
    if (!await ui.confirm({title:`¿Comprimir el audio de ${state.sessions} sesión(es)?`, message:`Se liberarán unos ${megabytes(state.estimated_free)}. Cada WAV se borra después de comprobar su archivo comprimido`, confirmLabel:'Comprimir'})) { $('compressionState').textContent = ''; button.disabled = false; return; }
    const started = await api('/audio-compression','POST');
    if (started.batch) showCompressionBatch(started.batch); else { $('compressionState').textContent = 'No hay audio por comprimir'; button.disabled = false; }
  } catch (e) { $('compressionState').textContent = e.message; button.disabled = false; }
};
$('runDiagnostics').onclick = async () => {
  const button = $('runDiagnostics'), list = $('diagnosticsList');
  button.disabled = true; list.replaceChildren(); $('diagnosticsState').textContent = 'Comprobando…';
  try {
    const report = await api('/diagnostics');
    const labels = {ok:'Funciona', missing:'Falta', blocked:'Bloqueado', error:'Con errores'};
    report.checks.forEach(check => {
      const row = document.createElement('li'); row.className = check.ok ? 'diagnostic ok' : 'diagnostic problem';
      const title = document.createElement('strong'); title.textContent = `${labels[check.state]}: ${check.label}`;
      const about = document.createElement('div'); about.className = 'hint'; about.textContent = `Afecta a: ${check.affects}${check.detail ? ` · ${check.detail}` : ''}`;
      row.append(title, about);
      if (check.action) { const action = document.createElement('div'); action.textContent = check.action; row.append(action); }
      list.append(row);
    });
    const problems = report.checks.filter(check => !check.ok).length;
    $('diagnosticsState').textContent = problems ? `Hay ${problems} problema(s) en este equipo.` : 'Todo funciona en este equipo.';
    button.textContent = 'Volver a comprobar';
  } catch (e) { $('diagnosticsState').textContent = `No se pudo comprobar: ${e.message}`; }
  finally { button.disabled = false; }
};
document.addEventListener('section-hidden', event => { if (event.detail === 'ajustes') { $('apiKey').value = ''; analysisDirty = false; } });

function scheduleRefresh() {
  clearTimeout(refreshTimer); refreshTimer = setTimeout(() => { refreshList().catch(error); if (selected) loadDetail(selected).catch(error); }, 250);
}
function message(data) {
  if (data.type === 'dictation') { window.onDictation?.(data); return; }
  if (data.type === 'review') { document.dispatchEvent(new CustomEvent('review-updated',{detail:data})); return; }
  if (data.type === 'personal_terms_changed') { document.dispatchEvent(new Event('personal-terms-changed')); return; }
  if (data.type === 'dictionary_changed') { document.dispatchEvent(new Event('dictionary-changed')); return; }
  if (data.type === 'discretion') { setPrivate(data.enabled); return; }
  if (data.type === 'download') { window.onModelDownload?.(data); return; }
  if (data.type === 'settings_changed') { document.dispatchEvent(new Event('settings-changed')); return; }
  if (data.type === 'probe') { showProbe(data); return; }
  if (data.type === 'sources') { outputEnabled = data.Otros.enabled; updatePlayback(); return; }
  if (data.type === 'status' && data.state) {
    if (data.revision !== undefined && data.revision < captureRevision) return;
    if (data.revision !== undefined) captureRevision = data.revision;
    captureState = data.state; captureId = data.session_id;
    if ('discreet' in data) setPrivate(data.discreet);
    renderCapture(data);
    $('prepare').disabled = !['ready','finished'].includes(captureState); validateContext(); updatePlayback();
    if (!['ready','finished'].includes(captureState) && $('preparationDialog').open) $('preparationDialog').close();
    scheduleRefresh(); return;
  }
  if (data.type === 'audio_batch') { showCompressionBatch(data); return; }
  if (data.type === 'audio_compress') { if (data.state === 'error' && !data.batch) notify('No se pudo comprimir el audio de una sesión; su audio original se conserva'); if (data.state !== 'running') scheduleRefresh(); return; }
  if (data.type === 'session_deleted') { forgetSession(data.session_id); return; }
  if (data.type === 'analysis') { refreshList().catch(error); if (selected === data.session_id) loadAnalysis(selected).catch(error); return; }
  if (['session_saved','session_updated'].includes(data.type) || (['text','note','markers'].includes(data.type) && selected === data.session_id)) scheduleRefresh();
}
function connect() {
  const ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
  ws.onopen = () => { captureRevision = -1; };
  ws.onmessage = e => message(JSON.parse(e.data)); ws.onclose = () => { setPrivate(true); setTimeout(connect,1500); };
}
document.addEventListener('visibilitychange', () => { if (document.hidden) player.pause(); });
window.addEventListener('beforeunload', () => { if ($('preparationDialog').open) navigator.sendBeacon('/probe/stop', new Blob(['{}'],{type:'application/json'})); });
Promise.all([api('/info'),api('/sources')]).then(([info,sources]) => { native = info.window; outputEnabled = sources.Otros.enabled; }).catch(error);

// ── Capture header: the meeting in progress stays visible and controllable from every section.
let captureBase = 0, captureSince = 0, captureTimer = null, captureBusy = false;
const CAPTURING = ['starting','recording','pausing','paused','finishing'];
function tickCapture() { $('captureTime').textContent = clock(captureBase + (captureState === 'recording' ? (performance.now() - captureSince) / 1000 : 0)); }
function renderCapture(data) {
  const live = CAPTURING.includes(captureState);
  $('capture').hidden = !live; $('prepare').hidden = live || panel !== 'reuniones'; $('capture').dataset.state = captureState;
  $('captureState').textContent = captureNames[captureState] || 'Listo';
  if (typeof data.duration === 'number') { captureBase = data.duration; captureSince = performance.now(); }
  if ('title' in data) $('captureTitle').textContent = data.title || '';
  clearInterval(captureTimer); captureTimer = null;
  if (live) { tickCapture(); if (captureState === 'recording') captureTimer = setInterval(tickCapture, 1000); }
  const paused = captureState === 'paused';
  $('capturePause').textContent = paused ? 'Reanudar' : 'Pausar';
  $('capturePause').disabled = captureBusy || !['recording','paused'].includes(captureState);
  document.dispatchEvent(new Event('capture-changed'));
  $('captureStop').disabled = captureBusy || !['recording','paused'].includes(captureState);
}
async function captureAction(url) {
  captureBusy = true; renderCapture({});
  try { await api(url, 'POST'); } catch (e) { error(e); } finally { captureBusy = false; renderCapture({}); }
}
$('capturePause').onclick = () => captureAction(captureState === 'paused' ? '/resume' : '/pause');
$('captureStop').onclick = async () => {
  if (await ui.confirm({title:'¿Terminar la reunión?', message:'Se guardará y dejará de grabar', confirmLabel:'Terminar'})) captureAction('/stop');
};
$('captureTitle').onclick = () => { if (!privateView && captureId) route.go(route.format('reuniones', captureId)); };

// ── Sections and routes (docs/UX-DESIGN.md §2). Every section is a panel: Reuniones, Dictados (CHG-011),
// Diccionario (CHG-012) and Ajustes (CHG-013). In discreet mode the cover hides whichever is shown.
let section = 'reuniones', panel = 'reuniones';
const panelTitles = {reuniones:'Reuniones', dictados:'Dictados', diccionario:'Diccionario', ajustes:'Ajustes'};
function showPanel(name) {
  if (panel !== name) document.dispatchEvent(new CustomEvent('section-hidden', {detail:panel}));
  panel = name;
  document.querySelectorAll('.workspace[data-panel]').forEach(w => w.hidden = w.dataset.panel !== name);
  document.querySelectorAll('.section-tools').forEach(t => t.hidden = t.dataset.for !== name);
  $('sectionTitle').textContent = panelTitles[name];
  $('prepare').hidden = name !== 'reuniones' || CAPTURING.includes(captureState);
  if (name !== 'reuniones') player.pause();
}
const dictionaryViews = {vocabulario:'personal', reemplazos:'mappings', sistema:'system'};
const dictionarySlugs = Object.fromEntries(Object.entries(dictionaryViews).map(([slug, view]) => [view, slug]));
// Links from before CHG-016 keep working; the insight rules moved to Ajustes › Análisis.
const dictionaryAliases = {terminos:'personal', mappings:'mappings'};
const settingsGroups = ['captura','modelo','dictado','analisis','privacidad','diagnostico'];
function meetingsPath() { return route.format('reuniones', selected, selected && documentTab !== 'transcript' ? tabSlugs[documentTab] : null); }
function syncRoute() { if (section === 'reuniones') route.go(meetingsPath(), {replace:true}); }
function markSection(name) {
  section = name;
  document.querySelectorAll('.sections [data-section]').forEach(b => b.dataset.section === name ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
}
async function applyRoute(target = route.current()) {
  if (!target.known) { route.go(meetingsPath(), {replace:true}); target = route.current(); }
  if (target.section === 'dictados') { markSection('dictados'); showPanel('dictados'); return window.showDictations(target.id); }
  if (target.section === 'diccionario') {
    if (target.view === 'reglas') { route.go(route.format('ajustes', 'analisis'), {replace:true}); return applyRoute(); }
    markSection('diccionario'); showPanel('diccionario');
    const view = dictionaryViews[target.view] || dictionaryAliases[target.view] || 'personal';
    route.go(route.format('diccionario', dictionarySlugs[view]), {replace:true});
    return window.showDictionary(view);
  }
  if (target.section === 'ajustes') {
    markSection('ajustes'); showPanel('ajustes');
    const group = settingsGroups.includes(target.view) ? target.view : null;
    route.go(route.format('ajustes', group), {replace:true});
    return window.showSettings(group);
  }
  markSection('reuniones'); showPanel('reuniones');
  if (target.id && target.id !== selected) {
    if (rows.some(r => r.session_id === target.id)) await loadDetail(target.id, true);
    else { notify('Esa reunión ya no existe'); if (rows.length && !selected) await loadDetail(rows[0].session_id, true); }
  } else if (!selected && rows.length) await loadDetail(rows[0].session_id, true);
  const tab = Object.keys(tabSlugs).find(name => tabSlugs[name] === target.view);
  if (selected) showTab(tab || documentTab);
  syncRoute();
}
document.addEventListener('route-changed', event => applyRoute(event.detail).catch(error));
$('navMeetings').onclick = () => { markSection('reuniones'); showPanel('reuniones'); route.go(meetingsPath()); };
ui.menu($('listMenuButton'), $('listMenu'));
ui.menu($('sessionMenuButton'), $('sessionMenu'));
// The section scripts (dictations.js, dictionary.js, settings.js) load after this file.
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-dictionary-view]').forEach(button => button.addEventListener('click', () => {
    if (section === 'diccionario') route.go(route.format('diccionario', dictionarySlugs[button.dataset.dictionaryView]), {replace:true});
  }));
  ['showDictations','showDictionary','configure'].forEach(id => $(id).onclick = () => route.go(route.format($(id).dataset.section)));
  refreshList({autoSelect:false}).then(() => applyRoute()).catch(error); connect();
});
