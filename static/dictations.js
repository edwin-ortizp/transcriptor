/* Dictados section (CHG-011): list by day → detail with text, audio and data. Dictating happens with the global
   shortcut, not here. The section is shown by manager.js (applyRoute) through window.showDictations(id).
   The dictation fields of Ajustes › Dictado (CHG-013) are handled here too, next to the hotkey capture. */
(() => {
  const panel = document.querySelector('[data-panel="dictados"]'), audioEl = $('dictationAudio');
  let page = 0, items = [], total = 0, query = '', searchTimer, request = 0, hotkeyLabel = 'Ctrl+D', pendingHotkey = null;
  let retentionDays = 30, current = null, wanted = null, loaded = false, busy = false;
  const visible = () => !panel.hidden;
  const LANGUAGES = {es:'Español', en:'Inglés'};

  function firstLine(item) { return (item.text || '').split('\n').find(line => line.trim())?.trim() || 'Dictado sin texto'; }
  function retentionText(days) { return days === 0 ? 'Audio: no se guarda' : days === 365 ? 'Audio: 1 año' : `Audio: ${days} ${days === 1 ? 'día' : 'días'}`; }

  function renderList() {
    const list = $('dictationList'), hadFocus = list.contains(document.activeElement);
    list.replaceChildren();
    if (!items.length) {
      list.append(query ? listEmpty('Ningún dictado coincide', 'Prueba con otra búsqueda')
                        : listEmpty('Aún no hay dictados', `Pulsa ${hotkeyLabel} en cualquier aplicación para dictar`));
    }
    let group = null, label = null;
    items.forEach(item => {
      const day = dayLabel(item.created_at);
      if (day !== label) {
        label = day; group = document.createElement('div'); group.className = 'list-group'; group.setAttribute('role', 'group');
        const heading = document.createElement('div'); heading.className = 'list-group-label'; heading.textContent = day; heading.id = 'dday-' + list.children.length;
        group.setAttribute('aria-labelledby', heading.id); group.append(heading); list.append(group);
      }
      const row = document.createElement('button'); row.type = 'button'; row.className = 'session-row dictation-row'; row.setAttribute('role', 'option');
      row.dataset.dictationId = item.id; row.tabIndex = -1; row.setAttribute('aria-selected', String(item.id === current?.id));
      const line = document.createElement('span'); line.className = 'row-line';
      const title = document.createElement('span'); title.className = 'row-title'; title.textContent = firstLine(item);
      const time = document.createElement('span'); time.className = 'row-time tabular'; time.textContent = hourText(item.created_at); line.append(title, time);
      const meta = document.createElement('span'); meta.className = 'row-meta tabular';
      meta.textContent = [clock(item.duration), item.status === 'untranscribed' ? 'Sin transcribir' : ''].filter(Boolean).join(' · ');
      row.append(line, meta); row.onclick = () => select(item.id, true); group.append(row);
    });
    const options = [...list.querySelectorAll('[role=option]')];
    const focusable = options.find(o => o.dataset.dictationId === current?.id) || options[0];
    if (focusable) { focusable.tabIndex = 0; if (hadFocus) focusable.focus(); }
    $('dictationMore').hidden = items.length >= total;
    $('dictationStatus').textContent = total === 1 ? '1 dictado' : `${total} dictados`;
  }

  function row(term, value) {
    const dt = document.createElement('dt'); dt.textContent = term;
    const dd = document.createElement('dd'); dd.textContent = value || '—'; return [dt, dd];
  }
  function renderDetail() {
    $('dictationEmpty').hidden = !!current; $('dictationView').hidden = !current;
    if (!current) { audioEl.pause(); audioEl.removeAttribute('src'); return; }
    const item = current;
    $('dictationMeta').textContent = [dayLabel(item.created_at), hourText(item.created_at), clock(item.duration)].join(' · ');
    $('dictationBadge').hidden = item.status !== 'untranscribed';
    $('dictationText').textContent = item.text || 'El audio está guardado; usa Volver a transcribir.';
    $('dictationText').classList.toggle('muted', !item.text);
    $('copyDictation').disabled = !item.text || privateView;
    const src = item.audio ? `/dictations/${encodeURIComponent(item.id)}/audio` : '';
    if (audioEl.dataset.id !== item.id) { audioEl.pause(); if (src) audioEl.src = src; else audioEl.removeAttribute('src'); audioEl.dataset.id = item.id; }
    audioEl.hidden = !src;
    $('dictationAudioNote').hidden = !!src;
    $('dictationAudioNote').textContent = item.audio_purged_at ? `Audio borrado tras ${retentionDays} ${retentionDays === 1 ? 'día' : 'días'}` : 'Sin audio';
    $('retranscribeDictation').disabled = !item.audio || busy || privateView;
    $('retranscribeDictation').textContent = busy ? 'Transcribiendo…' : 'Volver a transcribir';
    $('deleteDictation').disabled = privateView;
    $('replaceInDictation').disabled = !item.text || busy || privateView;
    const language = item.language === undefined ? null : item.language === null || item.language === '' ? 'Automático' : LANGUAGES[item.language] || item.language;
    $('dictationData').replaceChildren(...row('Duración', clock(item.duration)), ...row('Micrófono', item.mic), ...row('Modelo', item.model_label || item.model),
      ...row('Idioma', language), ...row('Se pegó en', item.target_app));
  }

  function select(id, user = false) {
    current = items.find(item => item.id === id) || null; renderList(); renderDetail();
    if (user || visible()) route.go(route.format('dictados', current?.id), {replace:true});
  }

  async function load(reset = false) {
    if (reset) page = 0;
    const mine = ++request;
    const data = await api(`/dictations?q=${encodeURIComponent(query)}&page=${page}`);
    if (mine !== request) return;
    items = page === 0 ? data.items : items.concat(data.items);
    total = data.total; loaded = true;
    if (current) current = items.find(item => item.id === current.id) || null;
    renderList(); renderDetail();
  }

  async function loadSettings() {
    const config = await api('/dictation-settings');
    hotkeyLabel = config.hotkey_label; pendingHotkey = null;
    if (document.activeElement !== $('dictationHotkey')) $('dictationHotkey').value = config.hotkey_label;
    document.querySelectorAll('[name=dictationPaste]').forEach(radio => radio.checked = radio.value === config.paste);
    $('dictationSounds').checked = config.sounds; $('dictationLanguage').value = config.language;
    $('dictationEnabled').checked = config.enabled;
    retentionDays = config.retention_days;
    if (document.activeElement !== $('dictationRetention')) $('dictationRetention').value = config.retention_days;
    $('dictationRetentionLabel').textContent = retentionText(retentionDays);
    document.querySelectorAll('#dictationRetentionMenu [data-days]').forEach(option => option.setAttribute('aria-checked', String(+option.dataset.days === retentionDays)));
    // State of the shortcut on this computer; save and validation errors go to #dictationSettingsError.
    $('dictationNotice').textContent = config.hotkey_error || (config.available ? '' : 'Los atajos globales solo funcionan en Windows.');
  }

  // Called by manager.js when the route is #/dictados[/<id>].
  window.showDictations = async (id = null) => {
    wanted = id;
    try {
      await Promise.all([loadSettings(), load(true)]);  // fresh each time the section is shown
      const target = wanted && items.find(item => item.id === wanted);
      if (wanted && !target) notify('Ese dictado ya no existe');
      select(target ? target.id : current?.id || items[0]?.id || null);
    } catch (e) { error(e); }
  };
  document.addEventListener('section-hidden', event => { if (event.detail === 'dictados') audioEl.pause(); });
  document.addEventListener('privacy-changed', () => { if (privateView) audioEl.pause(); renderDetail(); });
  audioEl.onplay = () => { if (privateView) audioEl.pause(); };

  listKeys($('dictationList'));
  $('dictationSearch').oninput = () => { clearTimeout(searchTimer); searchTimer = setTimeout(() => { query = $('dictationSearch').value.trim(); load(true).catch(error); }, 250); };
  $('dictationMore').onclick = () => { page += 1; load().catch(error); };
  $('copyDictation').onclick = () => { if (!privateView && current?.text) navigator.clipboard.writeText(current.text).then(() => notify('Dictado copiado')).catch(error); };
  $('retranscribeDictation').onclick = async () => {
    if (!current || busy || privateView) return;
    const item = current; busy = true; renderDetail();
    try { const updated = await api(`/dictations/${encodeURIComponent(item.id)}/retranscribe`, 'POST');
          Object.assign(item, updated); notify(updated.text ? 'Texto actualizado' : 'No se detectó voz'); }
    catch (e) { notify(e.message); }
    finally { busy = false; renderList(); renderDetail(); }
  };
  // CHG-020: replacements from a dictation, and fixing that same dictation with them.
  window.offerDictationReplacement = async () => {
    if (!current || privateView) return;
    const item = current;
    if (!await ui.confirm({title:'¿Aplicarlo también a este dictado?', message:'Cambia el texto guardado; el audio no cambia', confirmLabel:'Aplicar'})) return;
    try {
      const result = await api(`/dictations/${encodeURIComponent(item.id)}/apply-replacements`, 'POST');
      Object.assign(item, result.record); renderList(); renderDetail();
      notify(result.changed ? 'Dictado actualizado' : 'Este dictado no tenía esa palabra');
    } catch (e) { notify(e.message); }
  };
  $('replaceInDictation').onclick = async () => {
    if (!current?.text || privateView) return;
    const selection = getSelection(), node = selection.rangeCount && selection.getRangeAt(0).commonAncestorContainer;
    const selected = node && $('dictationText').contains(node) ? selection.toString().replace(/\s+/g, ' ').trim() : '';
    const source = await ui.prompt({title:'¿Qué se transcribe mal?', message:'Escribe la palabra o frase tal como aparece',
      label:'Texto que se transcribe mal', value:selected.slice(0, 200), maxLength:200, confirmLabel:'Continuar'});
    if (!source || !await window.quickReplacement?.(source)) return;
    await window.offerDictationReplacement();
  };
  $('deleteDictation').onclick = async () => {
    if (!current || privateView) return;
    const item = current;
    if (!await ui.confirm({title:'¿Borrar este dictado?', message:'Irá a la papelera junto con su audio', confirmLabel:'Borrar', danger:true})) return;
    try {
      await api(`/dictations/${encodeURIComponent(item.id)}`, 'DELETE'); notify('Dictado enviado a la papelera');
      const index = items.findIndex(other => other.id === item.id);
      current = items[index + 1] || items[index - 1] || null;
      await load(true); select(current?.id || null);
    } catch (e) { error(e); }
  };
  document.querySelectorAll('#dictationRetentionMenu [data-days]').forEach(option => option.onclick = async () => {
    try { await api('/dictation-settings', 'POST', {retention_days:+option.dataset.days}); await loadSettings(); renderDetail();
          notify(retentionDays ? `El audio se guardará ${retentionText(retentionDays).slice(7)}` : 'El audio de los dictados nuevos no se guardará'); }
    catch (e) { error(e); }
  });
  // The dictation settings live in Ajustes › Dictado (CHG-013); this link keeps history so Atrás returns here.
  $('openDictationSettings').onclick = () => route.go(route.format('ajustes', 'dictado'));
  ui.menu($('dictationRetentionButton'), $('dictationRetentionMenu'));
  ui.menu($('dictationMenuButton'), $('dictationMenu'));
  ui.menu($('dictationItemMenuButton'), $('dictationItemMenu'));

  const KEY_NAMES = {' ':'space', Enter:'enter', Tab:'tab'};
  $('dictationHotkey').onkeydown = event => {
    if (['Control','Alt','Shift','Meta'].includes(event.key)) return;
    if (event.key === 'Tab' && !event.ctrlKey && !event.altKey && !event.metaKey) return; // keep keyboard navigation
    event.preventDefault();
    let key = KEY_NAMES[event.key] || (/^F\d{1,2}$/.test(event.key) ? event.key.toLowerCase() : null);
    if (!key && /^Key[A-Z]$/.test(event.code)) key = event.code.slice(3).toLowerCase();
    if (!key && /^Digit\d$/.test(event.code)) key = event.code.slice(5);
    const mods = [event.ctrlKey && 'ctrl', event.altKey && 'alt', event.shiftKey && 'shift', event.metaKey && 'win'].filter(Boolean);
    if (!key) { $('dictationSettingsError').textContent = 'Esa tecla no se puede usar en un atajo'; return; }
    if (!mods.length) { $('dictationSettingsError').textContent = 'El atajo debe incluir Ctrl, Alt, Shift o Win'; return; }
    pendingHotkey = [...mods, key].join('+');
    const label = k => ({ctrl:'Ctrl', alt:'Alt', shift:'Shift', win:'Win', space:'Espacio', enter:'Enter', tab:'Tab'}[k] || k.toUpperCase());
    $('dictationHotkey').value = pendingHotkey.split('+').map(label).join('+');
    $('dictationSettingsError').textContent = '';
    saveSettings({hotkey: pendingHotkey});  // saved as soon as the combination is complete
  };

  // Ajustes › Dictado saves each change when it is made (docs/UX-DESIGN.md §5); an error shows under the group
  // and the fields return to what is saved.
  async function saveSettings(body) {
    try { await api('/dictation-settings', 'POST', body); $('dictationSettingsError').textContent = ''; }
    catch (e) { $('dictationSettingsError').textContent = e.message; await loadSettings().catch(() => {}); return; }
    await loadSettings(); if (loaded) { renderList(); renderDetail(); }
  }
  $('dictationSettingsForm').onsubmit = event => event.preventDefault();
  document.querySelectorAll('[name=dictationPaste]').forEach(radio => radio.onchange = () => saveSettings({paste: radio.value}));
  $('dictationSounds').onchange = () => saveSettings({sounds: $('dictationSounds').checked});
  $('dictationEnabled').onchange = () => saveSettings({enabled: $('dictationEnabled').checked});
  $('dictationLanguage').onchange = () => saveSettings({language: $('dictationLanguage').value});
  $('dictationRetention').onchange = () => {
    const days = Number($('dictationRetention').value);
    if ($('dictationRetention').value === '' || !Number.isInteger(days) || days < 0 || days > 3650) {
      $('dictationSettingsError').textContent = 'Escribe un número de días entre 0 y 3650'; return;
    }
    saveSettings({retention_days: days});
  };
  window.loadDictationSettings = loadSettings;


  window.onDictation = data => {
    if (['done', 'retranscribed'].includes(data.state) && loaded) load(true).catch(error);
  };
})();
