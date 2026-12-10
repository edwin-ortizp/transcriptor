/* Ajustes section (CHG-013): every setting on one page, in titled groups (docs/UX-DESIGN.md §5).
   Captura y audio, Modelo e idioma and Privacidad live here; Dictado is handled by dictations.js and Análisis by
   manager.js (it keeps Guardar because it holds credentials). Each change is saved when it is made; text fields
   are saved when confirmed (Enter or leaving the field). manager.js shows the section through window.showSettings. */
(() => {
  const panel = document.querySelector('[data-panel="ajustes"]');
  const CPU_NAMES = {ligero:'Ligero', equilibrado:'Equilibrado', maximo:'Máximo'};
  let modelInfo = {}, gpu = true, downloading = null, loaded = false, savedModel = null;

  // A field the person is editing is never overwritten by a reload.
  const editing = el => document.activeElement === el;
  function status(id, text, kind = '') { const el = $(id); el.textContent = text; el.className = 'setting-status' + (kind ? ' ' + kind : ''); }
  const locked = () => CAPTURING.includes(captureState);

  async function save(body, statusId) {
    try { const saved = await api('/settings', 'POST', body); show(saved); return saved; }
    catch (e) {  // back to what is saved, then say why
      await loadGeneral().catch(() => {});
      if (statusId) status(statusId, e.message, 'error'); else notify(e.message);
      return null;
    }
  }

  // ── Captura y audio
  function showOutput(s) {
    if (!editing($('outputDir'))) $('outputDir').value = s.output_dir;
    status('outputInfo', 'Carpeta: ' + s.effective_output_dir);
  }
  async function saveOutput(value) { const s = await save({output_dir:value}, 'outputInfo'); if (s) showOutput(s); }
  $('outputDir').onchange = () => saveOutput($('outputDir').value);
  $('outputDir').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); $('outputDir').blur(); } };
  $('outputReset').onclick = () => saveOutput('');
  $('outputBrowse').onclick = async () => {
    try { const r = await api('/browse-output', 'POST'); if (r.path) { $('outputDir').value = r.path; saveOutput(r.path); } }
    catch (e) { status('outputInfo', e.message, 'error'); }
  };
  $('outputOpen').onclick = () => api('/open-output', 'POST').catch(e => status('outputInfo', e.message, 'error'));
  $('live').onchange = () => save({live_partials: $('live').checked});
  $('speechDetection').onchange = () => save({speech_detection: $('speechDetection').checked});
  // Widget transparency (CHG-014): the window follows the slider live; the value is saved on release.
  const showOpacityValue = () => { $('opv').textContent = $('opacity').value + ' %'; };
  $('opacity').oninput = () => { showOpacityValue(); api('/opacity', 'POST', {value: $('opacity').value / 100}).catch(() => {}); };
  $('opacity').onchange = () => save({opacity: $('opacity').value / 100});
  $('ophover').onchange = () => save({opacity_hover: $('ophover').checked});
  // Call suggestion (CHG-015): the switch, and the apps the person asked not to suggest (only removable here).
  $('callSuggest').onchange = () => save({call_suggest: $('callSuggest').checked});
  function showCallIgnore(list) {
    if (!list.length) { $('callIgnoreList').replaceChildren(Object.assign(document.createElement('li'), {className: 'empty', textContent: 'Ninguna'})); return; }
    $('callIgnoreList').replaceChildren(...list.map(name => {
      const item = document.createElement('li'), remove = document.createElement('button');
      remove.type = 'button'; remove.textContent = 'Quitar'; remove.setAttribute('aria-label', `Quitar ${name}`);
      remove.onclick = async () => { const s = await save({call_ignore: list.filter(other => other !== name)}); if (s) showCallIgnore(s.call_ignore); };
      item.append(name, remove);
      return item;
    }));
  }

  // ── Modelo e idioma
  const shortModel = label => String(label || '').replace(/\s+[(—].*$/, '');
  function syncModel() {
    const m = modelInfo[$('model').value] || {};
    $('dlBtn').hidden = !m.download;
    $('dlBtn').disabled = !!downloading;
    let hint = '';
    if (m.download) hint = 'Se descarga una sola vez a la carpeta "modelos". También puedes copiar ahí la carpeta de un modelo desde otro equipo.';
    else if (!gpu && m.turbo) hint = 'Sin GPU usa bloques largos (~15–28 s) y no muestra texto en vivo, para que el procesador alcance.';
    else if (!gpu && m.engine === 'parakeet') hint = 'Rápido incluso sin GPU, un poco menos preciso que Whisper.';
    status('modelHint', hint);
    status('modelSource', m.source ? (m.download ? 'Fuente: ' : '') + m.source : '');
    syncLock();
  }
  function syncLock() {
    const busy = locked(), parakeet = (modelInfo[$('model').value] || {}).engine === 'parakeet';
    for (const id of ['model', 'lang', 'cpumode']) {
      $(id).disabled = busy || (id === 'lang' && parakeet);
      $(id).title = busy ? 'Termina la reunión para cambiarlo' : '';
      $(id).closest('.setting-row').querySelector('.lock-note').hidden = !busy;
    }
    $('langNote').hidden = busy || !parakeet;
    $('importBtn').disabled = busy;
  }
  function fillModels(list, selected) {
    $('model').replaceChildren(...list.map(m => new Option(shortModel(m.label) + (m.download ? ' · sin descargar' : ''), m.id)));
    $('model').value = list.some(m => m.id === selected) ? selected : list[0]?.id || '';
  }
  async function loadModels(select) {
    const data = await api('/models');
    gpu = data.gpu; modelInfo = Object.fromEntries(data.models.map(m => [m.id, m]));
    fillModels(data.models, select || savedModel);
    $('cpuField').hidden = data.gpu;
    if (!$('cpumode').options.length) Object.entries(data.cpu_modes).forEach(([k, v]) => $('cpumode').add(new Option(`${CPU_NAMES[k] || k} — ${v}`, k)));
    if (!$('dlsource').options.length) Object.entries(data.sources).forEach(([k, v]) => $('dlsource').add(new Option(v, k)));
    syncModel();
  }
  // A model that still has to be downloaded is not saved: the widget would not be able to start with it.
  $('model').onchange = () => { syncModel(); const m = modelInfo[$('model').value]; if (m && !m.download) save({model: m.id}); };
  $('dlBtn').onclick = async () => {
    const m = modelInfo[$('model').value]; if (!m?.download || downloading) return;
    downloading = m.download; syncModel(); status('downloadState', 'Preparando descarga…');
    try { await api('/download/' + m.download, 'POST'); } catch (e) { downloading = null; syncModel(); status('downloadState', e.message, 'error'); }
  };
  window.onModelDownload = async message => {
    status('downloadState', message.text || '', message.error ? 'error' : message.done ? 'ok' : '');
    downloading = message.done || message.error ? null : downloading || 'running';
    if (message.done) { await loadModels(message.select); if (message.select) await save({model: message.select}); }
    else syncModel();
  };
  $('importBtn').onclick = async () => {
    try {
      const r = await api('/import-model', 'POST');
      if (r.text) status('downloadState', r.text, r.ok ? 'ok' : 'error');
      if (r.ok) { await loadModels(r.select); if (r.select) await save({model: r.select}); }
    } catch (e) { status('downloadState', e.message, 'error'); }
  };
  $('dlsource').onchange = () => save({download_source: $('dlsource').value});
  $('lang').onchange = () => save({language: $('lang').value});
  $('cpumode').onchange = () => save({cpu_mode: $('cpumode').value});
  $('unloadModels').onchange = () => save({unload_models_when_idle: $('unloadModels').checked});
  function showDict(s) {
    if (!editing($('dict'))) $('dict').value = s.dict_paths;
    if (s.missing && s.missing.length) status('dictInfo', 'No encontrado: ' + s.missing.join(', '), 'error');
    else status('dictInfo', s.rules === 1 ? '1 reemplazo cargado' : `${s.rules} reemplazos cargados`);
  }
  // The files row lives in Diccionario › Reemplazos since CHG-016; dictionary.js calls this when it shows.
  window.loadDictionaryFiles = async () => {
    const [info, s] = await Promise.all([api('/info'), api('/settings')]);
    $('browse').hidden = !info.window;
    showDict(s);
  };
  async function saveDict(value) {
    const s = await save({dict_paths: value}, 'dictInfo');
    if (s) { showDict(s); window.reloadReplacements?.(); }
  }
  $('dict').onchange = () => saveDict($('dict').value);
  $('dict').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); $('dict').blur(); } };
  $('browse').onclick = async () => {
    try { const r = await api('/browse-dict', 'POST'); if (r.path) { $('dict').value = r.path; saveDict(r.path); } }
    catch (e) { status('dictInfo', e.message, 'error'); }
  };
  $('dictOpen').onclick = () => api('/open-dict', 'POST').catch(e => status('dictInfo', e.message, 'error'));

  // ── Privacidad
  $('discreetSetting').onchange = () => { if ($('discreetSetting').checked !== privateView) $('privacy').click(); };
  document.addEventListener('privacy-changed', () => { $('discreetSetting').checked = privateView; });
  $('insightDefault').onchange = () => api('/insights-settings', 'POST', {mode: $('insightDefault').value})
    .catch(async e => { notify(e.message); $('insightDefault').value = (await api('/insights-settings')).mode; });

  function show(s) {
    savedModel = s.model;
    if (modelInfo[s.model] && !editing($('model')) && !locked()) $('model').value = s.model;
    $('lang').value = s.language; $('cpumode').value = s.cpu_mode; $('dlsource').value = s.download_source;
    $('live').checked = s.live_partials; $('speechDetection').checked = s.speech_detection; $('unloadModels').checked = s.unload_models_when_idle;
    if (!editing($('opacity'))) { $('opacity').value = Math.round(s.opacity * 100); showOpacityValue(); }
    $('ophover').checked = s.opacity_hover;
    $('callSuggest').checked = s.call_suggest; showCallIgnore(s.call_ignore || []);
    showOutput(s); syncModel();
  }
  async function loadGeneral() {
    const [info, s, insightSettings] = await Promise.all([api('/info'), api('/settings'), api('/insights-settings')]);
    document.querySelectorAll('[data-panel="ajustes"] .native-only').forEach(el => el.hidden = !info.window);
    savedModel = s.model;
    await loadModels(s.model);
    show(s);
    $('insightDefault').value = insightSettings.mode;
    $('discreetSetting').checked = privateView;
    loaded = true;
  }

  // Called by manager.js when the route is #/ajustes[/<grupo>]: reload everything and scroll to the group.
  window.showSettings = async group => {
    try { await Promise.all([loadGeneral(), loadAnalysisSettings(), window.loadDictationSettings(), window.loadInsightRules?.()]); }
    catch (e) { error(e); }
    const target = group && $('settings-' + group);
    if (target) target.scrollIntoView({block:'start'}); else panel.scrollTop = 0;
  };
  document.addEventListener('capture-changed', () => { if (loaded) syncLock(); });
  // Another window (or this one) saved a setting: refresh what is shown, without touching Análisis.
  document.addEventListener('settings-changed', () => {
    if (!loaded || panel.hidden) return;
    loadGeneral().catch(error); window.loadDictationSettings().catch(error);
  });
})();
