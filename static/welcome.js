// CHG-017: first-use welcome. Only when /info says onboarding (no settings.json when the app started).
// One screen: model (downloaded when needed), my microphone and the dictation hotkey. «Empezar» and
// «Ahora no» both mark it as seen, so it never comes back.
(function () {
  const $ = id => document.getElementById(id);
  let models = {};
  const shortModel = label => String(label || '').replace(/\s+[(—].*$/, '');

  function modelNote() {
    const m = models[$('welcomeModel').value];
    $('welcomeModelNote').textContent = !m ? '' : m.download
      ? `≈ ${(m.mb || 0).toLocaleString('es-CO')} MB · se descarga una vez al pulsar Empezar`
      : 'Ya está en este equipo';
  }

  async function seen() { await api('/settings', 'POST', { onboarded: true }); }

  async function start(event) {
    event.preventDefault();
    $('welcomeError').textContent = '';
    $('welcomeStart').disabled = true;
    try {
      const m = models[$('welcomeModel').value];
      await api('/source', 'POST', { source: 'Yo', enabled: $('welcomeUseMic').checked, device_id: $('welcomeMic').value });
      if (m && m.download) await api('/download/' + m.download, 'POST');  // saved when it ends (settings.js, widget)
      else if (m) await api('/settings', 'POST', { model: m.id });
      await seen();
      $('welcomeDialog').close();
      if (m && m.download) notify('Descargando el modelo · sigue el progreso en el widget o en Ajustes');
    } catch (e) {
      $('welcomeError').textContent = e.message;
    } finally {
      $('welcomeStart').disabled = false;
    }
  }

  async function show() {
    const [data, devices, dictation, saved] = await Promise.all([api('/models'), api('/devices').catch(() => null),
      api('/dictation-settings'), api('/settings')]);
    models = Object.fromEntries(data.models.map(m => [m.id, m]));
    $('welcomeModel').replaceChildren(...data.models.map(m => new Option(shortModel(m.label) + (m.download ? ' · sin descargar' : ''), m.id)));
    if (models[saved.model]) $('welcomeModel').value = saved.model;
    modelNote();
    const mics = devices ? devices.mics : [];
    $('welcomeMic').replaceChildren(new Option('Predeterminado de Windows', ''), ...mics.map(d => new Option(d.name, d.id)));
    $('welcomeMic').value = mics.some(d => d.id === saved.mic_id) ? saved.mic_id : '';
    $('welcomeUseMic').checked = saved.use_mic;
    $('welcomeHotkey').textContent = dictation.available
      ? `${dictation.hotkey_label} en cualquier app · Cámbialo en Ajustes › Dictado`
      : 'Cámbialo en Ajustes › Dictado';
    $('welcomeDialog').showModal();
    $('welcomeModel').focus();
  }

  $('welcomeModel').onchange = modelNote;
  $('welcomeForm').onsubmit = start;
  $('welcomeLater').onclick = async () => { $('welcomeDialog').close(); await seen().catch(() => {}); };
  $('welcomeDialog').addEventListener('cancel', () => { seen().catch(() => {}); });  // Esc = «Ahora no»

  document.addEventListener('DOMContentLoaded', async () => {
    try { if ((await api('/info')).onboarding) await show(); } catch (e) { /* the welcome is optional */ }
  });
})();
