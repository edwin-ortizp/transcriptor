/* Dictation history and settings. Dictating itself happens with the global shortcut, not here. */
(() => {
  const dialog = $('dictationsDialog');
  let page = 0, items = [], total = 0, query = '', searchTimer, request = 0, hotkeyLabel = 'Ctrl+D', pendingHotkey = null, retentionDays = 30;

  function friendlyDate(value) {
    const date = new Date(value); if (isNaN(date)) return '';
    const today = new Date(), yesterday = new Date(); yesterday.setDate(today.getDate() - 1);
    const time = date.toLocaleTimeString('es-CO', {hour:'2-digit', minute:'2-digit'});
    if (date.toDateString() === today.toDateString()) return `Hoy ${time}`;
    if (date.toDateString() === yesterday.toDateString()) return `Ayer ${time}`;
    return dateText(value);
  }
  const duration = seconds => { const n = Math.round(seconds || 0); return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; };

  function card(item) {
    const article = document.createElement('article'); article.className = 'dictation-card';
    const meta = document.createElement('div'); meta.className = 'dictation-meta';
    const when = document.createElement('span'); when.textContent = `${friendlyDate(item.created_at)} · ${duration(item.duration)}`;
    const copy = document.createElement('button'); copy.type = 'button'; copy.textContent = 'Copiar';
    copy.setAttribute('aria-label', `Copiar dictado de ${friendlyDate(item.created_at)}`);
    copy.onclick = () => navigator.clipboard.writeText(item.text).then(() => notify('Dictado copiado')).catch(error);
    const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'danger'; remove.textContent = 'Borrar';
    remove.setAttribute('aria-label', `Borrar dictado de ${friendlyDate(item.created_at)}`);
    remove.onclick = async () => {
      if (!await ui.confirm({title:'¿Borrar este dictado?', message:'Irá a la papelera', confirmLabel:'Borrar', danger:true})) return;
      try { await api(`/dictations/${encodeURIComponent(item.id)}`, 'DELETE'); notify('Dictado enviado a la papelera'); await load(true); } catch (e) { error(e); }
    };
    const actions = [];
    if (item.status === 'untranscribed') {
      const badge = document.createElement('b'); badge.className = 'dictation-badge'; badge.textContent = 'Sin transcribir';
      actions.push(badge);
    }
    let player = null;
    if (item.audio) {
      const play = document.createElement('button'); play.type = 'button'; play.className = 'icon-button'; play.innerHTML = Icons.svg('play');
      play.setAttribute('aria-label', `Escuchar dictado de ${friendlyDate(item.created_at)}`);
      play.onclick = () => {
        if (!player) {
          player = document.createElement('audio'); player.controls = true; player.preload = 'metadata';
          player.src = `/dictations/${encodeURIComponent(item.id)}/audio`; article.append(player);
          player.play().catch(() => {});
        } else { player.hidden = !player.hidden; if (player.hidden) player.pause(); }
      };
      const again = document.createElement('button'); again.type = 'button'; again.textContent = 'Volver a transcribir';
      if (item.status === 'untranscribed') again.className = 'primary';
      again.onclick = async () => {
        again.disabled = true; again.textContent = 'Transcribiendo…';
        try { const updated = await api(`/dictations/${encodeURIComponent(item.id)}/retranscribe`, 'POST');
              Object.assign(item, updated); article.replaceWith(card(item)); notify(updated.text ? 'Texto actualizado' : 'No se detectó voz'); }
        catch (e) { again.disabled = false; again.textContent = 'Volver a transcribir'; notify(e.message); }
      };
      actions.push(play, again);
    }
    if (!item.text) copy.disabled = true;
    meta.append(when, ...actions, copy, remove);
    const text = document.createElement('p'); text.className = 'dictation-text';
    text.textContent = item.text || 'El audio está guardado; pulsa «Volver a transcribir».';
    if (!item.text) text.classList.add('muted');
    article.append(meta, text);
    if (!item.audio && item.audio_purged_at) {
      const gone = document.createElement('p'); gone.className = 'hint'; gone.textContent = `Audio borrado tras ${retentionDays} días`;
      article.append(gone);
    }
    if ((item.text || '').length > 220 || (item.text || '').split('\n').length > 3) {
      const more = document.createElement('button'); more.type = 'button'; more.className = 'dictation-more'; more.textContent = 'Ver más';
      more.onclick = () => { const open = article.classList.toggle('expanded'); more.textContent = open ? 'Ver menos' : 'Ver más'; };
      article.append(more);
    }
    return article;
  }

  function render() {
    const list = $('dictationList'); list.replaceChildren(...items.map(card));
    if (!items.length) {
      $('dictationStatus').textContent = query ? `Ningún dictado contiene “${query}”` : `Aún no tienes dictados. Pulsa ${hotkeyLabel} en cualquier aplicación para empezar`;
    } else {
      $('dictationStatus').textContent = total === 1 ? '1 dictado' : `${total} dictados`;
    }
    $('dictationMore').hidden = items.length >= total;
  }

  async function load(reset = false) {
    if (reset) { page = 0; items = []; }
    const mine = ++request;
    const data = await api(`/dictations?q=${encodeURIComponent(query)}&page=${page}`);
    if (mine !== request) return;
    items = reset || page === 0 ? data.items : items.concat(data.items);
    total = data.total; render();
  }

  async function loadSettings() {
    const config = await api('/dictation-settings');
    hotkeyLabel = config.hotkey_label; pendingHotkey = null;
    $('dictationHotkey').value = config.hotkey_label;
    document.querySelectorAll('[name=dictationPaste]').forEach(radio => radio.checked = radio.value === config.paste);
    $('dictationSounds').checked = config.sounds; $('dictationLanguage').value = config.language;
    $('dictationEnabled').checked = config.enabled;
    retentionDays = config.retention_days; $('dictationRetention').value = config.retention_days;
    $('dictationSettingsError').textContent = config.hotkey_error || (config.available ? '' : 'Los atajos globales solo funcionan en Windows.');
  }

  window.openDictations = async () => {
    if (privateView) return;
    player.pause(); if (!dialog.open) dialog.showModal();
    try { await Promise.all([loadSettings(), load(true)]); } catch (e) { $('dictationStatus').textContent = e.message; }
  };
  $('showDictations').onclick = () => window.openDictations();
  $('dictationSearch').oninput = () => { clearTimeout(searchTimer); searchTimer = setTimeout(() => { query = $('dictationSearch').value.trim(); load(true).catch(error); }, 250); };
  $('dictationMore').onclick = () => { page += 1; load().catch(error); };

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
  };

  $('dictationSettingsForm').onsubmit = async event => {
    event.preventDefault();
    const body = {paste: document.querySelector('[name=dictationPaste]:checked')?.value || 'cursor',
                  sounds: $('dictationSounds').checked, language: $('dictationLanguage').value, enabled: $('dictationEnabled').checked,
                  retention_days: Number($('dictationRetention').value)};
    if (!Number.isInteger(body.retention_days) || body.retention_days < 0 || body.retention_days > 3650) {
      $('dictationSettingsError').textContent = 'Escribe un número de días entre 0 y 3650'; return;
    }
    if (pendingHotkey) body.hotkey = pendingHotkey;
    try { await api('/dictation-settings', 'POST', body); await loadSettings(); render(); notify('Ajustes de dictado guardados'); }
    catch (e) { $('dictationSettingsError').textContent = e.message; }
  };

  window.onDictation = data => {
    if (data.state === 'done' && dialog.open) load(true).catch(error);
  };
})();
