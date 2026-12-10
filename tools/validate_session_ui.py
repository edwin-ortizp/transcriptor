"""Optional Windows UI validation using Playwright and synthetic devices only.

Run: python tools/validate_session_ui.py
Screenshots are written to a temporary folder, never to personal sessions.
"""
import json
import zipfile
import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import uvicorn
from playwright.sync_api import sync_playwright, expect

import app
from transcriptor import container
import corrections


def launch(pw):
    # Edge on Windows (the real WebView2 engine); the bundled Chromium elsewhere.
    return pw.chromium.launch(channel='msedge',headless=True) if os.name=='nt' else pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)


class Recorder:
    def __enter__(self): return self
    def __exit__(self, *_): pass
    def record(self, numframes):
        time.sleep(numframes / container.audio.CAPTURE_RATE)
        t = np.arange(numframes) / container.audio.CAPTURE_RATE
        return (.1 * np.sin(2 * np.pi * 440 * t)).astype(np.float32).reshape(-1, 1)


class Device:
    name = 'Audio sintético'
    def recorder(self, **_): return Recorder()


def validate_native(url, evidence):
    import webview
    from PIL import ImageGrab
    from desktop import Desktop
    failures = []
    def drain():
        if container.session.worker: container.session.worker.join(5)
    shell = Desktop(url, lambda:container.session.stop(), drain, container.analysis_queue.stop, container.probe.stop)
    container.desktop, container.window = shell, shell.widget
    shell.widget.on_top = True
    shell.start_tray()
    def check():
        def js(window, code): return window.evaluate_js(code)
        def wait_for(window, code):
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                try:
                    if js(window,code): return
                except Exception: pass
                time.sleep(.1)
            raise AssertionError('Native condition failed: ' + code)
        def screenshot(window,name):
            ImageGrab.grab(bbox=(window.x,window.y,window.x+window.width,window.y+window.height)).save(evidence/name)
        try:
            widget,manager = shell.widget,shell.manager
            wait_for(widget,"typeof isWindow !== 'undefined' && isWindow && document.getElementById('context').textContent.includes('Motor sintético')")
            js(widget,"document.getElementById('sessions').click()")
            wait_for(manager,"typeof native !== 'undefined' && native && document.querySelector('.session-row') !== null")
            shell.show_manager(); assert len(webview.windows) == 2
            js(manager,"document.getElementById('showDictionary').click()")
            wait_for(manager,"!document.querySelector('[data-panel=diccionario]').hidden && !document.getElementById('dictionaryPersonal').hidden")
            js(manager,"document.querySelector('[data-dictionary-view=system]').click()")
            wait_for(manager,"document.querySelector('#termRows tr') !== null")
            js(manager,"document.getElementById('termSearch').value='Colombia'; document.getElementById('termSearch').dispatchEvent(new Event('input'))")
            wait_for(manager,"document.getElementById('termRows').textContent.includes('Colombia')")
            js(manager,"document.querySelector('[data-dictionary-view=mappings]').click()")
            wait_for(manager,"document.getElementById('mappingRows').textContent.includes('si go')")
            js(manager,"document.getElementById('addMapping').click(); document.getElementById('mappingSource').value='se ge si'; document.getElementById('mappingTarget').value='SGSI'; document.getElementById('mappingForm').requestSubmit()")
            wait_for(manager,"document.getElementById('mappingRows').textContent.includes('se ge si') && document.getElementById('mappingForm').hidden")
            screenshot(manager,'native-dictionary.png')
            # Ajustes (CHG-013): the widget ⋯ › Ajustes… opens the section in the native window.
            js(widget,"document.getElementById('widgetMenuButton').click(); document.getElementById('openSettings').click()")
            wait_for(manager,"!document.querySelector('[data-panel=ajustes]').hidden && location.hash === '#/ajustes' && document.getElementById('model').value === 'fake'")
            # CHG-014: the widget transparency lives in Ajustes › Captura y audio and is saved on release.
            wait_for(manager,"!document.getElementById('opacity').closest('.setting-row').hidden")
            js(manager,"const o=document.getElementById('opacity'); o.value=70; o.dispatchEvent(new Event('input')); o.dispatchEvent(new Event('change'))")
            wait_for(manager,"document.getElementById('opv').textContent === '70 %'")
            deadline=time.time()+5
            while abs(container.settings.load()['opacity']-0.7)>0.001:
                assert time.time()<deadline,'opacity not saved'; time.sleep(0.05)
            js(manager,"const o=document.getElementById('opacity'); o.value=100; o.dispatchEvent(new Event('input')); o.dispatchEvent(new Event('change'))")
            screenshot(manager,'native-settings.png')
            js(manager,"document.getElementById('navMeetings').click()")
            js(manager,"loadDetail('bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb',true)")
            wait_for(manager,"detail && detail.session_id === 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'")
            js(manager,"document.querySelector('[data-tab=suspects]').click()")
            wait_for(manager,"document.getElementById('reviewState').textContent.includes('Pulsa Buscar')")
            js(manager,"document.getElementById('scanWords').click()")
            wait_for(manager,"document.getElementById('reviewState').textContent.includes('3 pendientes')")
            js(manager,"[...document.querySelectorAll('.review-card')].find(c=>c.querySelector('strong').textContent==='zqword').querySelector('.button-row button').click()")
            wait_for(manager,"document.getElementById('reviewState').textContent.includes('2 pendientes')")
            screenshot(manager,'native-review-words.png')
            js(manager,"document.querySelector('[data-tab=transcript]').click()")
            # Exercise finished-session mutations before preparing a new recording.
            path=container.current_corrections().paths[0]
            with path.open('a',encoding='utf-8') as file:file.write('qzthird\tCorrecto\tword\tnocase\n')
            wait_for(manager,"!document.getElementById('renameSession').disabled")
            js(manager,"document.getElementById('renameSession').click()")
            wait_for(manager,"document.getElementById('renameDialog').open")
            js(manager,"document.getElementById('savedTitle').value='Reunión nativa renombrada'; document.getElementById('savedTitle').dispatchEvent(new Event('input')); document.getElementById('renameForm').requestSubmit()")
            wait_for(manager,"document.getElementById('sessionTitle').textContent==='Reunión nativa renombrada' && !document.getElementById('renameDialog').open")
            js(manager,"document.getElementById('reapplyMappings').click()")
            wait_for(manager,"document.getElementById('textEditChanges').textContent.includes('Correcto') && !document.getElementById('confirmTextEdit').disabled")
            screenshot(manager,'native-text-preview.png')
            js(manager,"document.getElementById('confirmTextEdit').click()")
            wait_for(manager,"!document.getElementById('textEditDialog').open && document.getElementById('transcript').textContent.includes('Correcto')")
            js(manager,"document.getElementById('restoreTranscript').click()")
            wait_for(manager,"!document.getElementById('confirmTextEdit').disabled && document.getElementById('textEditHeading').textContent.includes('Restaurar')")
            js(manager,"document.getElementById('confirmTextEdit').click()")
            wait_for(manager,"!document.getElementById('textEditDialog').open && document.getElementById('transcript').textContent.includes('qzthird')")
            js(manager,"document.getElementById('prepare').click()")
            wait_for(manager,"document.getElementById('preparationDialog').open")
            js(manager,"document.getElementById('draftTitle').value = 'Sesión nativa'; document.getElementById('draftContext').value = 'Contexto sintético'; document.getElementById('draftBackup').checked = true; document.getElementById('draftTemplate').value = 'interview'; document.getElementById('probeStart').click()")
            wait_for(manager,"document.getElementById('probeResults').textContent.includes('Señal detectada')")
            js(manager,"document.getElementById('preparationForm').requestSubmit()")
            wait_for(manager,"!document.getElementById('preparationDialog').open")
            js(widget,"document.getElementById('toggle').click()")
            wait_for(widget,"sessionState === 'recording' && document.querySelector('#log .line') !== null")
            sid = container.session.session_id
            js(widget,"document.getElementById('mark').click()")
            shell.widget.resize(440,620)
            wait_for(widget,"Math.abs(innerWidth-440)<4")
            expanded=(shell.widget.width,shell.widget.height)
            js(manager,"document.getElementById('privacy').click()")
            wait_for(widget,"document.body.classList.contains('discreet')")
            wait_for(widget,"Math.abs(innerHeight-64)<4 && Math.abs(innerWidth-320)<4")
            assert abs(shell.widget.width-320)<4 and abs(shell.widget.height-64)<4
            js(widget,"setPrivate(true);setPrivate(true)")
            shell.widget.move(250,120)
            screenshot(widget,'native-widget-private.png')
            js(manager,"document.getElementById('privacy').click()")
            wait_for(widget,"!document.body.classList.contains('discreet') && Math.abs(innerWidth-440)<4")
            assert abs(shell.widget.width-expanded[0])<4 and abs(shell.widget.height-expanded[1])<4
            assert abs(shell.widget.x-250)<4 and abs(shell.widget.y-120)<4
            # Closing the recording widget must finalize capture while the tray survives.
            assert shell.widget.events.closing.set() is True
            wait_for(manager,"document.getElementById('captureState').textContent === 'Finalizada'")
            deadline = time.monotonic() + 15
            while container.repository.analysis(sid).get('state') != 'completed' and time.monotonic() < deadline: time.sleep(.1)
            saved_analysis = container.repository.analysis(sid)
            assert saved_analysis.get('state') == 'completed', {'analysis':saved_analysis,
                'automatic':container.analysis_config()['automatic'], 'capture_failure':container.session.failure_text,
                'archive_error':container.session.archive_error, 'jobs':len(container.analysis_queue.jobs)}
            js(manager,f"loadDetail('{sid}',true)")
            wait_for(manager,"!document.getElementById('playback').hidden")
            js(manager,"document.querySelector('[data-tab=analysis]').click(); document.getElementById('showAnalysisDetails').click()")
            wait_for(manager,"document.querySelector('#analysisDetails .analysis-section') !== null")
            js(manager,"document.querySelector('#analysisDetails summary').click()")
            screenshot(manager,'native-analysis-sections.png')
            from test_analysis import Provider
            Provider.status = 429
            js(manager,"document.getElementById('analyze').click()")
            wait_for(manager,"document.getElementById('analysisState').textContent.includes('HTTP 429') && !document.getElementById('continueAnalysis').hidden")
            Provider.status = 200
            js(manager,"document.getElementById('continueAnalysis').click()")
            wait_for(manager,"document.getElementById('analysisState').textContent.startsWith('Completado')")
            js(manager,"document.querySelector('[data-tab=transcript]').click()")
            screenshot(manager,'native-manager.png')
            assert shell.manager.events.closing.set() is True
            shell.show_manager(); assert len(webview.windows) == 2
            shell.show_widget()
            screenshot(widget,'native-widget.png')
            assert shell.tray is not None
        except Exception as exc:
            try:screenshot(shell.manager,'native-failure.png')
            except Exception:pass
            failures.append(str(exc))
        finally:
            shell.exit()
    # shown is emitted again when restored; protect the test from running twice.
    original_check = check
    def once():
        if getattr(once,'started',False): return
        once.started = True
        original_check()
    shell.widget.events.shown += lambda: threading.Thread(target=once,daemon=True).start()
    webview.start()
    if failures: raise AssertionError(failures)
    print(json.dumps({'result':'OK','surface':'Native Windows WebView2 + tray','screenshots':str(evidence)},ensure_ascii=False))


def confirm_app_dialog(page,label):
    # App dialog from static/ui-dialogs.js: focus starts on Cancelar for destructive actions.
    dialog=page.locator('.ui-dialog')
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role('button',name='Cancelar',exact=True)).to_be_focused()
    dialog.get_by_role('button',name=label,exact=True).click()
    expect(dialog).to_have_count(0)


def validate_routes_browser(manager,widget,evidence):
    # CHG-010: sidebar sections, hash routes, grouped list with keyboard, menus and the compact sidebar.
    sid='b'*32
    expect(manager.locator('#navMeetings')).to_have_attribute('aria-current','page')
    expect(manager.locator('#sessionList .list-group-label').first).to_be_visible()
    manager.locator(f'[data-session-id="{sid}"]').click()
    assert manager.evaluate('location.hash')==f'#/reuniones/{sid}'
    expect(manager.locator('#sessionMeta')).to_contain_text('·')
    manager.locator('[data-tab=markers]').click()
    assert manager.evaluate('location.hash')==f'#/reuniones/{sid}/marcadores'
    manager.locator('[data-tab=transcript]').click()
    # The list is one tab stop: arrows move the focus, Enter opens.
    manager.locator(f'[data-session-id="{sid}"]').focus()
    manager.keyboard.press('End'); manager.keyboard.press('Enter')
    last=manager.locator('#sessionList [role=option]').last
    expect(last).to_have_attribute('aria-selected','true')
    manager.keyboard.press('Home'); manager.keyboard.press('Enter')
    expect(manager.locator('#sessionList [role=option]').first).to_have_attribute('aria-selected','true')
    assert manager.evaluate("[...document.querySelectorAll('#sessionList [role=option]')].filter(o=>o.tabIndex===0).length")==1
    manager.locator(f'[data-session-id="{sid}"]').click()
    manager.screenshot(path=str(evidence/'shell-meetings.png'))
    # Address routes open sections; closing the dialog returns to the meeting.
    manager.evaluate("location.hash='#/dictados'")
    expect(manager.locator('[data-panel=dictados]')).to_be_visible()
    expect(manager.locator('#showDictations')).to_have_attribute('aria-current','page')
    expect(manager.locator('#sectionTitle')).to_have_text('Dictados')
    expect(manager.locator('#prepare')).to_be_hidden()
    manager.go_back()
    expect(manager.locator('[data-panel=reuniones]')).to_be_visible()
    expect(manager.locator('#navMeetings')).to_have_attribute('aria-current','page')
    assert manager.evaluate('location.hash')==f'#/reuniones/{sid}'
    # CHG-016: links from before keep working.
    manager.evaluate("location.hash='#/diccionario/terminos'")
    expect(manager.locator('#dictionaryPersonal')).to_be_visible()
    expect(manager.locator('#showDictionary')).to_have_attribute('aria-current','page')
    expect(manager.locator('[data-dictionary-view=personal]')).to_have_attribute('aria-pressed','true')
    wait_until(lambda:manager.evaluate('location.hash')=='#/diccionario/vocabulario')
    manager.locator('[data-dictionary-view=mappings]').click()
    assert manager.evaluate('location.hash')=='#/diccionario/reemplazos'
    manager.evaluate("location.hash='#/diccionario/mappings'")
    expect(manager.locator('#dictionaryMappings')).to_be_visible()
    wait_until(lambda:manager.evaluate('location.hash')=='#/diccionario/reemplazos')
    manager.evaluate("location.hash='#/diccionario/reglas'")
    expect(manager.locator('[data-panel=ajustes]')).to_be_visible()
    expect(manager.locator('#dictionaryInsights')).to_be_visible()
    wait_until(lambda:manager.evaluate('location.hash')=='#/ajustes/analisis')
    expect(manager.locator('#insightRulesRows tr').first).to_be_visible()
    manager.locator('#dictionaryInsights').scroll_into_view_if_needed()
    manager.evaluate("document.getElementById('dictionaryInsights').scrollIntoView({block:'start'})")
    manager.screenshot(path=str(evidence/'settings-insight-rules.png'))
    manager.locator('#navMeetings').click()
    expect(manager.locator('[data-panel=reuniones]')).to_be_visible()
    manager.locator('#configure').click()
    expect(manager.locator('[data-panel=ajustes]')).to_be_visible()
    assert manager.evaluate('location.hash')=='#/ajustes'
    manager.go_back()
    expect(manager.locator('[data-panel=reuniones]')).to_be_visible()
    manager.evaluate("location.hash='#/reuniones/'+'f'.repeat(32)")
    expect(manager.locator('#notice')).to_have_text('Esa reunión ya no existe')
    manager.evaluate("location.hash='#/desconocida'")
    expect(manager.locator('#navMeetings')).to_have_attribute('aria-current','page')
    assert manager.evaluate('location.hash').startswith('#/reuniones')
    # Menus: ⋯ opens below the button; Esc closes and returns the focus.
    manager.locator('#sessionMenuButton').click()
    expect(manager.locator('#renameSession')).to_be_focused()
    manager.screenshot(path=str(evidence/'shell-session-menu.png'))
    manager.keyboard.press('Escape')
    expect(manager.locator('#sessionMenu')).to_be_hidden()
    expect(manager.locator('#sessionMenuButton')).to_be_focused()
    manager.locator('#search').fill('zzz sin coincidencias')
    expect(manager.locator('#sessionList')).to_contain_text('No hay reuniones que coincidan')
    manager.locator('#search').fill('')
    manager.set_viewport_size({'width':760,'height':500})
    assert manager.evaluate("document.querySelector('.sidebar').getBoundingClientRect().width")<=56
    assert manager.evaluate('document.body.scrollWidth <= innerWidth')
    manager.screenshot(path=str(evidence/'shell-760.png'))
    manager.set_viewport_size({'width':1100,'height':760})
    # Discreet mode covers the content; every section stays reachable (CHG-013).
    toggle_discreet(widget)
    expect(manager.locator('#configure')).to_be_enabled()
    expect(manager.locator('#showDictations')).to_be_enabled()
    expect(manager.locator('#showDictionary')).to_be_enabled()
    expect(manager.locator('#sessionList')).to_be_hidden()
    manager.screenshot(path=str(evidence/'shell-private.png'))
    toggle_discreet(widget)
    expect(manager.locator('#configure')).to_be_enabled()


def validate_dictations_browser(manager,widget,evidence):
    # CHG-011: Dictados as a list → detail section, fed by the real store and /ws.
    from datetime import datetime,timedelta
    import numpy as np
    store=container.dictation_store
    old=store.save('Dictado viejo sin micrófono\nsegunda línea',12.4,model=None,language='es')
    path=store.folder()/f"{old['id']}.json";data=json.loads(path.read_text(encoding='utf-8'));data.pop('mic',None)
    data['created_at']=(datetime.now()-timedelta(days=1)).isoformat(timespec='seconds');path.write_text(json.dumps(data),encoding='utf-8')
    new=store.save('Hola, te escribo para confirmar la reunión del jueves',42,model='fake',language='es',mic='BRIO 4K',target_app='Code.exe')
    store.save_audio(new['id'],np.zeros(16000,dtype=np.float32))
    manager.locator('#showDictations').click()
    expect(manager.locator('[data-panel=dictados]')).to_be_visible()
    expect(manager.locator('#dictationList .list-group-label')).to_have_text(['Hoy','Ayer'])
    expect(manager.locator(f'[data-dictation-id="{new["id"]}"]')).to_have_attribute('aria-selected','true')
    assert manager.evaluate('location.hash')==f'#/dictados/{new["id"]}'
    expect(manager.locator('#dictationText')).to_have_text('Hola, te escribo para confirmar la reunión del jueves')
    expect(manager.locator('#dictationData')).to_contain_text('BRIO 4K')
    expect(manager.locator('#dictationData')).to_contain_text('Code.exe')
    expect(manager.locator('#dictationAudio')).to_be_visible()
    manager.screenshot(path=str(evidence/'dictations.png'))
    # CHG-016: «Siempre escribir como…» from a selection in a dictation creates a replacement.
    manager.evaluate("""() => { const text = document.getElementById('dictationText').firstChild, start = text.data.indexOf('jueves');
      const range = document.createRange(); range.setStart(text, start); range.setEnd(text, start + 6);
      getSelection().removeAllRanges(); getSelection().addRange(range); }""")
    expect(manager.locator('#mappingFromSelection')).to_be_visible()
    expect(manager.locator('#mappingFromSelection')).to_have_text('Siempre escribir como…')
    manager.locator('#mappingFromSelection').click()
    dialog=manager.locator('.ui-dialog')
    expect(dialog).to_contain_text('Cuando se transcriba «jueves», escribir:')
    manager.screenshot(path=str(evidence/'always-write-as.png'))
    dialog.locator('input').fill('Jueves')
    dialog.get_by_role('button',name='Guardar',exact=True).click()
    expect(manager.locator('#notice')).to_have_text('Reemplazo guardado · se aplica a reuniones y dictados nuevos')
    assert container.current_corrections().apply('el jueves')=='el Jueves'
    # CHG-020: the same dictation can be fixed with it; the audio stays.
    offer=manager.locator('.ui-dialog')
    expect(offer).to_contain_text('¿Aplicarlo también a este dictado?')
    offer.get_by_role('button',name='Aplicar',exact=True).click()
    expect(manager.locator('#notice')).to_have_text('Dictado actualizado')
    expect(manager.locator('#dictationText')).to_have_text('Hola, te escribo para confirmar la reunión del Jueves')
    assert store.get(new['id'])['text'].endswith('del Jueves') and store.audio_path(new['id']).is_file()
    # «Crear reemplazo…» from the ⋯ menu, without selecting text.
    typo=store.save('Hablamos de cubernetis y del despliegue',5,model='fake',language='es')
    container.broadcast({'type':'dictation','state':'done','message':'Listo'})
    manager.locator(f'[data-dictation-id="{typo["id"]}"]').click()
    expect(manager.locator('#dictationText')).to_contain_text('cubernetis')
    manager.evaluate('getSelection().removeAllRanges()')
    manager.locator('#dictationItemMenuButton').click()
    manager.screenshot(path=str(evidence/'dictation-replace-menu.png'))
    manager.locator('#replaceInDictation').click()
    ask=manager.locator('.ui-dialog')
    expect(ask).to_contain_text('¿Qué se transcribe mal?')
    ask.locator('input').fill('cubernetis')
    ask.get_by_role('button',name='Continuar',exact=True).click()
    expect(manager.locator('.ui-dialog')).to_contain_text('Cuando se transcriba «cubernetis», escribir:')
    manager.locator('.ui-dialog input').fill('Kubernetes')
    manager.locator('.ui-dialog').get_by_role('button',name='Guardar',exact=True).click()
    expect(manager.locator('#notice')).to_have_text('Reemplazo guardado · se aplica a reuniones y dictados nuevos')
    expect(manager.locator('.ui-dialog')).to_contain_text('¿Aplicarlo también a este dictado?')
    manager.locator('.ui-dialog').get_by_role('button',name='Aplicar',exact=True).click()
    expect(manager.locator('#dictationText')).to_have_text('Hablamos de Kubernetes y del despliegue')
    expect(manager.locator('#dictationList [role=option]').first).to_contain_text('Kubernetes')
    assert container.current_corrections().apply('cubernetis')=='Kubernetes'
    manager.locator(f'[data-dictation-id="{new["id"]}"]').click()
    assert container.settings.load()['dict_paths']==str(container.current_corrections().paths[0])
    # Keyboard: one tab stop, arrows move, Enter opens.
    manager.locator(f'[data-dictation-id="{new["id"]}"]').focus();manager.keyboard.press('ArrowDown');manager.keyboard.press('Enter')
    expect(manager.locator('#dictationText')).to_contain_text('Dictado viejo sin micrófono')
    expect(manager.locator('#dictationData dd').nth(1)).to_have_text('—')
    expect(manager.locator('#dictationAudioNote')).to_have_text('Sin audio')
    manager.context.grant_permissions(['clipboard-read','clipboard-write'])
    manager.locator('#copyDictation').click();expect(manager.locator('#notice')).to_have_text('Dictado copiado')
    # Retention menu and the settings dialog.
    manager.locator('#dictationRetentionButton').click()
    manager.locator('#dictationRetentionMenu [data-days="90"]').click()
    expect(manager.locator('#dictationRetentionLabel')).to_have_text('Audio: 90 días')
    assert container.settings.load()['dictation_retention_days']==90
    # «Ajustes de dictado…» leads to Ajustes › Dictado; Atrás returns to the dictation.
    manager.locator('#dictationMenuButton').click();manager.locator('#openDictationSettings').click()
    expect(manager.locator('[data-panel=ajustes]')).to_be_visible()
    assert manager.evaluate('location.hash')=='#/ajustes/dictado'
    expect(manager.locator('#dictationRetention')).to_have_value('90')
    manager.go_back()
    expect(manager.locator('[data-panel=dictados]')).to_be_visible()
    expect(manager.locator('#showDictations')).to_have_attribute('aria-current','page')
    # A finished dictation appears on top without reloading.
    fresh=store.save('Dictado recién terminado',3,model='fake',mic='BRIO 4K')
    container.broadcast({'type':'dictation','state':'done','message':'Listo'})
    expect(manager.locator('#dictationList [role=option]').first).to_contain_text('Dictado recién terminado')
    # Borrar… confirms and removes it.
    manager.locator(f'[data-dictation-id="{fresh["id"]}"]').click()
    manager.locator('#dictationItemMenuButton').click();manager.locator('#deleteDictation').click()
    with patch('trash.send_to_trash',side_effect=lambda paths:[os.remove(p) for p in paths]):
        confirm_app_dialog(manager,'Borrar')
        expect(manager.locator(f'[data-dictation-id="{fresh["id"]}"]')).to_have_count(0)
    # Discreet mode covers the section and stops the audio.
    manager.locator(f'[data-dictation-id="{new["id"]}"]').click()
    manager.evaluate("document.getElementById('dictationAudio').play().catch(()=>{})")
    toggle_discreet(widget)
    expect(manager.locator('#privacyCover')).to_be_visible()
    expect(manager.locator('#dictationList')).to_be_hidden()
    assert manager.evaluate("document.getElementById('dictationAudio').paused")
    toggle_discreet(widget)
    manager.set_viewport_size({'width':760,'height':500})
    assert manager.evaluate('document.body.scrollWidth <= innerWidth')
    manager.screenshot(path=str(evidence/'dictations-760.png'))
    manager.set_viewport_size({'width':1100,'height':760})
    manager.evaluate("location.hash='#/dictados/'+'0'.repeat(8)")
    expect(manager.locator('#notice')).to_have_text('Ese dictado ya no existe')
    manager.locator('#navMeetings').click()
    expect(manager.locator('[data-panel=reuniones]')).to_be_visible()


def wait_until(check,timeout=5):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if check():return
        time.sleep(.05)
    raise AssertionError('Condition not met in time')


def widget_menu(widget,item):
    # CHG-014: less frequent widget actions live in the header ⋯ menu.
    widget.locator('#widgetMenuButton').click()
    widget.locator(f'#widgetMenu #{item}').click()
    expect(widget.locator('#widgetMenu')).to_be_hidden()


def toggle_discreet(widget):
    # CHG-021: the eye in the header enters and leaves discreet mode with one click.
    widget.locator('#discretion').click()


def validate_widget_browser(manager,widget,evidence):
    # CHG-014: title, sources, ⋯, minimize and close in the header; the rest in the menu, keyboard included.
    widget.bring_to_front()
    header=widget.evaluate("[...document.querySelectorAll('header .tools > button, header .tools > .menu-anchor > button')].filter(b=>getComputedStyle(b).display!=='none').map(b=>b.id)")
    assert header==['discretion','widgetMenuButton'],header  # min and close are window-only (.win)
    expect(widget.locator('#discretion')).to_have_attribute('aria-label','Ocultar contenido')
    expect(widget.locator('#updateNotice')).to_be_hidden()
    widget.locator('#widgetMenuButton').focus();widget.keyboard.press('Enter')
    expect(widget.locator('#widgetMenu')).to_be_visible()
    expect(widget.locator('#sessions')).to_be_focused()
    widget.keyboard.press('ArrowDown');expect(widget.locator('#copy')).to_be_focused()
    widget.keyboard.press('End');expect(widget.locator('#openSettings')).to_be_focused()
    expect(widget.locator('#pin')).to_be_hidden()  # pinning needs the native window
    assert widget.evaluate("document.getElementById('widgetMenu').getBoundingClientRect().left>=0")
    widget.wait_for_timeout(150)
    widget.screenshot(path=str(evidence/'widget-menu.png'))
    widget.keyboard.press('Escape')
    expect(widget.locator('#widgetMenu')).to_be_hidden()
    expect(widget.locator('#widgetMenuButton')).to_be_focused()
    # Footer: only the main button is filled; Terminar is never red.
    styles=widget.evaluate("['toggle','finish'].map(id=>getComputedStyle(document.getElementById(id)).backgroundColor)")
    assert styles[0]!=styles[1],styles
    widget.screenshot(path=str(evidence/'widget.png'))
    widget.set_viewport_size({'width':300,'height':360})
    assert widget.evaluate('document.body.scrollWidth <= innerWidth')
    widget.screenshot(path=str(evidence/'widget-300.png'))
    widget.set_viewport_size({'width':360,'height':540})
    # Discreet (CHG-021): one click on the eye hides; the ⋯ hides too and the same eye brings the content back.
    widget.locator('#discretion').click()
    expect(widget.locator('body')).to_have_class('discreet')
    expect(widget.locator('#widgetMenuButton')).to_be_hidden()
    expect(widget.locator('#discretion')).to_be_visible()
    expect(widget.locator('#discretion')).to_have_attribute('aria-pressed','true')
    expect(widget.locator('#discretion')).to_have_attribute('aria-label','Mostrar contenido')
    widget.screenshot(path=str(evidence/'widget-discreet.png'))
    widget.locator('#discretion').click()
    expect(widget.locator('body')).not_to_have_class('discreet')
    expect(widget.locator('#discretion')).to_have_attribute('aria-pressed','false')
    # The code changed on disk while the app runs (a git pull): both windows say to reopen it.
    real=container.STARTED_VERSION;container.STARTED_VERSION='antes'
    try:
        widget.evaluate("dispatchEvent(new Event('focus'))");manager.evaluate("dispatchEvent(new Event('focus'))")
        expect(widget.locator('#updateNotice')).to_be_visible()
        expect(manager.locator('#updateNotice')).to_have_text('Se actualizó la app · Sal desde la bandeja y vuelve a abrirla')
        widget.screenshot(path=str(evidence/'widget-update-notice.png'))
        manager.screenshot(path=str(evidence/'manager-update-notice.png'))
    finally:
        container.STARTED_VERSION=real
    widget.evaluate("dispatchEvent(new Event('focus'))");manager.evaluate("dispatchEvent(new Event('focus'))")
    expect(widget.locator('#updateNotice')).to_be_hidden();expect(manager.locator('#updateNotice')).to_be_hidden()
    manager.bring_to_front()


def validate_settings_browser(manager,widget,evidence):
    # CHG-013: one page with six groups; each change saves when made, the API key only with Guardar.
    manager.evaluate("document.getElementById('notice').hidden=true")  # an older notice would cover the screenshots
    manager.evaluate("location.hash='#/ajustes/dictado'")
    expect(manager.locator('[data-panel=ajustes]')).to_be_visible()
    expect(manager.locator('#sectionTitle')).to_have_text('Ajustes')
    expect(manager.locator('#configure')).to_have_attribute('aria-current','page')
    expect(manager.locator('#settings-dictado h2')).to_be_in_viewport()
    assert manager.evaluate("document.querySelector('[data-panel=ajustes]').scrollTop")>0
    expect(manager.locator('#dictationRetention')).to_have_value('90')
    manager.screenshot(path=str(evidence/'settings-dictation.png'))
    manager.locator('#dictationHotkey').click();manager.keyboard.press('Control+Shift+K')
    wait_until(lambda:container.settings.load()['dictation_hotkey']=='ctrl+shift+k')
    expect(manager.locator('#dictationHotkey')).to_have_value('Ctrl+Shift+K')
    manager.locator('#dictationLanguage').select_option('en')
    wait_until(lambda:container.settings.load()['dictation_language']=='en')
    manager.locator('#dictationRetention').fill('5000');manager.locator('#dictationRetention').press('Tab')
    expect(manager.locator('#dictationSettingsError')).to_have_text('Escribe un número de días entre 0 y 3650')
    assert container.settings.load()['dictation_retention_days']==90
    manager.locator('#dictationRetention').fill('30');manager.locator('#dictationRetention').press('Tab')
    wait_until(lambda:container.settings.load()['dictation_retention_days']==30)
    expect(manager.locator('#dictationSettingsError')).to_have_text('')
    # Model and language: the widget starts with what is saved here and its line follows it.
    manager.evaluate("location.hash='#/ajustes/modelo'")
    expect(manager.locator('#settings-modelo h2')).to_be_in_viewport()
    expect(manager.locator('#model')).to_have_value('fake')
    manager.locator('#lang').select_option('en')
    wait_until(lambda:container.settings.load()['language']=='en')
    manager.locator('#lang').select_option('es')
    wait_until(lambda:container.settings.load()['language']=='es')
    manager.locator('#model').select_option('alterno')
    wait_until(lambda:container.settings.load()['model']=='alterno')
    expect(widget.locator('#context')).to_contain_text('Motor alterno')
    expect(manager.locator('#lang')).to_be_disabled()
    expect(manager.locator('#langNote')).to_have_text('Parakeet detecta el idioma')
    manager.locator('#model').select_option('fake')
    expect(widget.locator('#context')).to_contain_text('Motor sintético')
    expect(manager.locator('#lang')).to_be_enabled()
    # Captura y audio: a text field saves on confirm; a folder it cannot use shows why and keeps the saved one.
    manager.evaluate("location.hash='#/ajustes/captura'")
    expect(manager.locator('#outputInfo')).to_contain_text('Carpeta:')
    manager.locator('#outputDir').fill(str(container.settings.PATH));manager.locator('#outputDir').press('Enter')
    expect(manager.locator('#outputInfo')).to_have_class('setting-status error')
    assert container.settings.load()['output_dir']==''
    manager.locator('#live').uncheck()
    wait_until(lambda:container.settings.load()['live_partials'] is False)
    manager.locator('#live').check()
    wait_until(lambda:container.settings.load()['live_partials'] is True)
    # Análisis: a key that is typed but not saved never leaves the field.
    manager.evaluate("location.hash='#/ajustes/analisis'")
    manager.locator('#apiKey').fill('typed-not-saved')
    manager.locator('#navMeetings').click();manager.locator('#configure').click()
    expect(manager.locator('#apiKey')).to_have_value('')
    assert 'typed-not-saved' not in container.settings.PATH.read_text(encoding='utf-8')
    # Privacidad: the insights default and the discreet switch.
    manager.evaluate("location.hash='#/ajustes/privacidad'")
    manager.locator('#insightDefault').select_option('local')
    wait_until(lambda:manager.evaluate("fetch('/insights-settings').then(r=>r.json()).then(d=>d.mode)")=='local')
    manager.locator('#insightDefault').select_option('off')
    wait_until(lambda:manager.evaluate("fetch('/insights-settings').then(r=>r.json()).then(d=>d.mode)")=='off')
    manager.locator('#discreetSetting').check()
    expect(widget.locator('body')).to_have_class('discreet')
    expect(manager.locator('#privacyCover')).to_be_visible()
    expect(manager.locator('#settings-privacidad')).to_be_hidden()
    expect(manager.locator('#configure')).to_be_enabled()
    manager.screenshot(path=str(evidence/'settings-private.png'))
    manager.locator('#privacy').click()
    expect(manager.locator('#discreetSetting')).not_to_be_checked()
    expect(widget.locator('body')).not_to_have_class('discreet')
    # Sizes.
    manager.evaluate("document.querySelector('[data-panel=ajustes]').scrollTop=0")
    manager.screenshot(path=str(evidence/'settings.png'))
    manager.set_viewport_size({'width':760,'height':500})
    assert manager.evaluate('document.body.scrollWidth <= innerWidth')
    manager.screenshot(path=str(evidence/'settings-760.png'))
    manager.set_viewport_size({'width':1100,'height':760})
    # CHG-015: the call suggestion can be turned off, and an ignored app removed.
    manager.evaluate("location.hash='#/ajustes/captura'")
    expect(manager.locator('#callSuggest')).to_be_checked()
    expect(manager.locator('#callIgnoreList')).to_contain_text('Zoom')
    manager.locator('#settings-captura').screenshot(path=str(evidence/'settings-call.png'))
    manager.get_by_role('button',name='Quitar Zoom').click()
    wait_until(lambda:container.settings.load()['call_ignore']==[])
    expect(manager.locator('#callIgnoreList')).to_have_text('Ninguna')
    manager.locator('#callSuggest').uncheck()
    wait_until(lambda:container.settings.load()['call_suggest'] is False)
    manager.locator('#callSuggest').check()
    wait_until(lambda:container.settings.load()['call_suggest'] is True)
    # CHG-014: the widget repeats no setting; ⋯ › Ajustes… opens this section. Transparency only exists with
    # the native window, so its rows stay hidden in the browser.
    expect(manager.locator('#opacity')).to_be_hidden()
    expect(manager.locator('#ophover')).to_be_hidden()
    manager.locator('#navMeetings').click()
    assert widget.locator('#model, #lang, #outputDir, #opacity, #settings').count()==0
    widget_menu(widget,'openSettings')
    expect(manager.locator('[data-panel=ajustes]')).to_be_visible()
    assert manager.evaluate('location.hash')=='#/ajustes'
    manager.bring_to_front()
    manager.locator('#navMeetings').click()
    expect(manager.locator('[data-panel=reuniones]')).to_be_visible()


def validate_dictionary_browser(manager,widget,evidence):
    manager.locator('#showDictionary').click()
    # CHG-016: Vocabulario first, with the words the replacements teach the model.
    expect(manager.locator('#dictionaryPersonal')).to_be_visible()
    assert manager.evaluate('location.hash')=='#/diccionario/vocabulario'
    expect(manager.locator('#vocabularyFromReplacements')).to_contain_text('Siigo')
    expect(manager.locator('#vocabularyModelNote')).to_be_hidden()
    manager.locator('#personalTerm').fill('Kubernetes');manager.locator('#personalTerm').press('Enter')
    expect(manager.locator('#personalTermsRows')).to_contain_text('Kubernetes')
    assert container.vocabulary_hotwords(container.current_corrections()).startswith('Kubernetes')
    manager.screenshot(path=str(evidence/'dictionary-vocabulary.png'))
    kubernetes=manager.locator('#personalTermsRows tr').filter(has=manager.get_by_text('Kubernetes',exact=True))
    kubernetes.get_by_role('button',name='Eliminar',exact=True).click();confirm_app_dialog(manager,'Eliminar')
    expect(manager.locator('#personalTermsRows')).not_to_contain_text('Kubernetes')
    manager.locator('[data-dictionary-view=system]').click()
    manager.locator('#termSearch').fill('Colombia')
    expect(manager.locator('#termRows')).to_contain_text('Colombia')
    assert manager.locator('#dictionarySystem button').count()==2  # pagination only
    manager.locator('#termSource').select_option('en');manager.locator('#termSearch').fill('computer')
    expect(manager.locator('#termRows')).to_contain_text('computer')
    manager.locator('#termSource').select_option('own')
    expect(manager.locator('#termRows')).to_contain_text('No hay términos')
    manager.locator('[data-dictionary-view=mappings]').click()
    expect(manager.locator('#mappingRows')).to_contain_text('si go')
    expect(manager.locator('#dictionaryMappings #dict')).to_have_value(str(container.current_corrections().paths[0]))
    expect(manager.locator('#dictInfo')).to_contain_text('3 reemplazos cargados')
    manager.locator('#addMapping').click()
    manager.locator('#mappingSource').fill('se ge si')
    manager.locator('#mappingTarget').fill('SGSI')
    manager.locator('#mappingTarget').press('Enter')
    expect(manager.locator('#mappingForm')).not_to_be_visible()
    row=manager.locator('#mappingRows tr').filter(has=manager.get_by_text('se ge si',exact=True))
    expect(row).to_contain_text('SGSI')
    row.get_by_role('button',name='Editar',exact=True).click()
    manager.locator('#mappingTarget').fill('SGSI nuevo')
    path=container.current_corrections().paths[0]
    with path.open('a',encoding='utf-8') as file:file.write('# Cambio externo sintético\n')
    manager.locator('#saveMapping').click()
    expect(manager.locator('#mappingError')).to_contain_text('cambió')
    expect(manager.locator('#mappingTarget')).to_have_value('SGSI nuevo')
    manager.locator('#reloadMappings').click()
    expect(manager.locator('#mappingError')).to_contain_text('se conserva tu borrador')
    expect(manager.locator('#mappingTarget')).to_have_value('SGSI nuevo')
    manager.locator('#saveMapping').click()
    expect(manager.locator('#mappingForm')).not_to_be_visible()
    expect(row).to_contain_text('SGSI nuevo')
    expect(manager.locator('#dictInfo')).to_contain_text('4 reemplazos cargados')
    manager.locator('#dictionaryMappings .mapping-preview summary').click()
    manager.locator('#mappingTestText').fill('SI GO y se ge si')
    manager.locator('#testMappings').click()
    expect(manager.locator('#mappingTestResult')).to_have_text('Siigo y SGSI nuevo')
    manager.screenshot(path=str(evidence/'dictionary-mappings.png'))
    manager.set_viewport_size({'width':760,'height':500})
    manager.screenshot(path=str(evidence/'dictionary-760.png'))
    box=manager.locator('[data-panel=diccionario]').bounding_box();assert box['y']+box['height']<=500
    assert manager.evaluate('document.body.scrollWidth <= innerWidth')
    manager.set_viewport_size({'width':1100,'height':760})
    row.get_by_role('button',name='Eliminar',exact=True).click()
    confirm_app_dialog(manager,'Eliminar')
    expect(manager.locator('#mappingRows')).not_to_contain_text('se ge si')
    assert list(path.parent.glob(path.name+'.bak-*'))
    toggle_discreet(widget)
    expect(manager.locator('#privacyCover')).to_be_visible()
    expect(manager.locator('#mappingRows')).to_be_hidden()
    expect(manager.locator('body')).to_have_class('private')
    toggle_discreet(widget)
    expect(manager.locator('body')).not_to_have_class('private')
    manager.locator('#navMeetings').click()
    expect(manager.locator('[data-panel=reuniones]')).to_be_visible()


def validate_review_browser(manager,widget,evidence):
    sid='b'*32
    manager.locator(f'[data-session-id="{sid}"]').click()
    manager.locator('[data-tab=suspects]').click()
    expect(manager.locator('#reviewState')).to_contain_text('Pulsa Buscar')
    assert not container.reviews.path(sid).exists()
    manager.locator('#scanWords').click()
    expect(manager.locator('#reviewState')).to_contain_text('3 pendientes',timeout=15000)
    row=lambda word:manager.locator('.review-card').filter(has=manager.get_by_text(word,exact=True))
    expect(row('xqzblorf')).to_contain_text('2 apariciones')
    row('xqzblorf').get_by_role('button',name='Ignorar en esta reunión',exact=True).click()
    expect(manager.locator('#reviewState')).to_contain_text('2 pendientes')
    manager.locator('#reviewStatus').select_option('reviewed')
    row('xqzblorf').get_by_role('button',name='Deshacer ignorar',exact=True).click()
    expect(manager.locator('#reviewState')).to_contain_text('3 pendientes')
    manager.locator('#reviewStatus').select_option('pending')
    row('xqzblorf').get_by_role('button',name='Ignorar en esta reunión',exact=True).click()
    expect(manager.locator('#reviewState')).to_contain_text('2 pendientes')
    row('zqword').get_by_role('button',name='Agregar al vocabulario',exact=True).click()
    expect(manager.locator('#reviewState')).to_contain_text('1 pendientes')
    manager.locator('#reviewStatus').select_option('reviewed')
    row('zqword').get_by_role('button',name='Ver vocabulario',exact=True).click()
    expect(manager.locator('#personalTermsRows')).to_contain_text('zqword')
    manager.locator('#personalTerm').fill('Qzmanual');manager.locator('#personalTerm').press('Enter')
    expect(manager.locator('#personalTermsRows')).to_contain_text('Qzmanual')
    manager.locator('#personalTerm').fill('QZMANUAL');manager.locator('#personalTerm').press('Enter')
    expect(manager.locator('#personalTermsError')).to_contain_text('ya está')
    expect(manager.locator('#personalTerm')).to_have_value('QZMANUAL')
    manager.locator('#personalTerm').fill('')
    manager.screenshot(path=str(evidence/'personal-terms.png'))
    manual=manager.locator('#personalTermsRows tr').filter(has=manager.get_by_text('Qzmanual',exact=True))
    manual.get_by_role('button',name='Eliminar',exact=True).click();confirm_app_dialog(manager,'Eliminar')
    expect(manager.locator('#personalTermsRows')).not_to_contain_text('Qzmanual')
    manager.go_back()  # back to the meeting and its tab
    expect(manager.locator('#tab-suspects')).to_be_visible()
    manager.locator('#reviewStatus').select_option('pending')
    row('qzthird').get_by_role('button',name='Crear reemplazo',exact=True).click()
    expect(manager.locator('#mappingSource')).to_have_value('qzthird')
    manager.locator('#mappingTarget').fill('Correcto');manager.locator('#saveMapping').click()
    expect(manager.locator('#mappingStatus')).to_contain_text('Término atendido',timeout=10000)
    assert manager.evaluate('location.hash')=='#/diccionario/reemplazos'
    manager.screenshot(path=str(evidence/'dictionary-from-review.png'))
    manager.go_back()
    expect(manager.locator('#tab-suspects')).to_be_visible()
    assert manager.evaluate('location.hash')==f'#/reuniones/{sid}/palabras'
    manager.locator('#scanWords').click()
    expect(manager.locator('#reviewState')).to_contain_text('0 pendientes',timeout=10000)
    manager.locator('#reviewStatus').select_option('reviewed')
    expect(manager.locator('.review-card')).to_have_count(3)
    expect(row('xqzblorf')).to_contain_text('Ignorada')
    expect(row('zqword')).to_contain_text('Agregada')
    expect(row('qzthird')).to_contain_text('Reemplazo creado')
    manager.screenshot(path=str(evidence/'review-words.png'))
    manager.set_viewport_size({'width':760,'height':500})
    manager.screenshot(path=str(evidence/'review-words-760.png'))
    assert manager.evaluate('document.body.scrollWidth <= innerWidth')
    manager.set_viewport_size({'width':1100,'height':760})
    row('xqzblorf').locator('.review-context').first.click()
    expect(manager.locator('#tab-transcript')).to_be_visible()
    expect(manager.locator('.review-focus')).to_be_visible()
    assert container.personal_terms.path().is_relative_to(container.settings.PATH.parent)


def validate_session_edits_browser(manager,widget,evidence):
    sid='b'*32
    manager.locator('[data-tab=transcript]').click()
    manager.locator('#sessionMenuButton').click(); manager.locator('#renameSession').click()
    expect(manager.locator('#renameDialog')).to_be_visible()
    manager.locator('#savedTitle').fill('á'*121)
    expect(manager.locator('#saveRename')).to_be_disabled()
    expect(manager.locator('#savedTitle')).to_have_value('á'*121)
    manager.locator('#savedTitle').fill('Reunión revisada ágil')
    manager.locator('#savedTitle').press('Enter')
    expect(manager.locator('#renameDialog')).not_to_be_visible()
    expect(manager.locator('#sessionTitle')).to_have_text('Reunión revisada ágil')
    expect(manager.locator(f'[data-session-id="{sid}"]')).to_contain_text('Reunión revisada ágil')
    manager.locator('#reapplyMappings').click()
    expect(manager.locator('#textEditChanges')).to_contain_text('Correcto')
    manager.screenshot(path=str(evidence/'text-mapping-preview.png'))
    path=container.current_corrections().paths[0]
    with path.open('a',encoding='utf-8') as file:file.write('# Cambio externo tras vista previa\n')
    manager.locator('#confirmTextEdit').click()
    expect(manager.locator('#textEditError')).to_contain_text('cambiaron')
    expect(manager.locator('#textEditChanges')).to_contain_text('Correcto')
    manager.locator('#recalculateEdit').click()
    expect(manager.locator('#confirmTextEdit')).to_be_enabled()
    manager.locator('#confirmTextEdit').click()
    expect(manager.locator('#textEditDialog')).not_to_be_visible()
    expect(manager.locator('#transcript')).to_contain_text('Correcto')
    manager.locator('[data-tab=suspects]').click()
    expect(manager.locator('#reviewStale')).to_be_visible()
    manager.locator('[data-tab=transcript]').click()
    manager.locator('#restoreTranscript').click()
    expect(manager.locator('#textEditHeading')).to_have_text('Restaurar texto anterior')
    expect(manager.locator('#confirmTextEdit')).to_be_enabled()
    manager.locator('#confirmTextEdit').click()
    expect(manager.locator('#textEditDialog')).not_to_be_visible()
    expect(manager.locator('#transcript')).to_contain_text('qzthird')
    expect(manager.locator('#sessionTitle')).to_have_text('Reunión revisada ágil')
    manager.locator('#sessionMenuButton').click(); manager.locator('#renameSession').click()
    expect(manager.locator('#renameDialog')).to_be_visible()
    toggle_discreet(widget)
    expect(manager.locator('#renameDialog')).not_to_be_visible()
    expect(widget.locator('body')).to_have_class('discreet')
    assert widget.evaluate('Math.abs(document.body.getBoundingClientRect().height-64)<1')
    assert widget.evaluate('document.body.getBoundingClientRect().width<=320')
    widget.screenshot(path=str(evidence/'widget-compact-ready.png'))
    toggle_discreet(widget)
    expect(widget.locator('body')).not_to_have_class('discreet')


def validate_search_export_browser(manager,widget,evidence):
    # CHG-018: search inside the text, Guardar como… (a download in the browser), the pencil, and the name at the end.
    sid='b'*32
    manager.locator('#search').fill('QZTHIRD')
    row=manager.locator(f'[data-session-id="{sid}"]')
    expect(row.locator('.row-snippet mark')).to_have_text('qzthird')
    manager.screenshot(path=str(evidence/'meetings-search.png'))
    manager.locator('#search').fill('')
    expect(row.locator('.row-snippet')).to_have_count(0)
    row.click()
    manager.locator('#sessionMenuButton').click(); manager.locator('#exportSession').click()
    dialog=manager.locator('.ui-dialog')
    expect(dialog).to_contain_text('Elige el formato del archivo')
    expect(dialog.get_by_role('button',name='Documento de Word (.docx)',exact=True)).to_be_focused()
    manager.screenshot(path=str(evidence/'export-choose.png'))
    with manager.expect_download() as download:
        dialog.get_by_role('button',name='Documento de Word (.docx)',exact=True).click()
    path=download.value.path()
    with zipfile.ZipFile(path) as archive:
        assert 'qzthird' in archive.read('word/document.xml').decode()
    assert download.value.suggested_filename.endswith('.docx')
    expect(manager.locator('#notice')).to_contain_text('Descargado')
    manager.locator('#renameInline').click()
    expect(manager.locator('#renameDialog')).to_be_visible()
    manager.keyboard.press('Escape')
    expect(manager.locator('#renameDialog')).not_to_be_visible()
    # The widget asks for the name of a meeting that ends with the default title (simulated end of meeting).
    title=container.repository.get(sid)['title']
    widget.evaluate("""sid => { setState({state:'recording', session_id:sid, title:'Reunión'});
      setState({state:'finished', session_id:sid, title:'Reunión', path:'x'}); }""",sid)
    prompt=widget.locator('.ui-dialog')
    expect(prompt).to_contain_text('¿Cómo se llama esta reunión?')
    widget.screenshot(path=str(evidence/'widget-name-meeting.png'))
    prompt.locator('input').fill('Planeación de marzo')
    prompt.get_by_role('button',name='Guardar',exact=True).click()
    expect(widget.locator('#status')).to_have_text('Nombre guardado')
    wait_until(lambda:container.repository.get(sid)['title']=='Planeación de marzo')
    revision=manager.evaluate(f"fetch('/sessions/{sid}/editing').then(r=>r.json()).then(d=>d.revision)")
    manager.evaluate(f"""fetch('/sessions/{sid}/title',{{method:'PATCH',headers:{{'Content-Type':'application/json'}},
      body:JSON.stringify({{title:{json.dumps(title)},revision:{json.dumps(revision)}}})}})""")
    wait_until(lambda:container.repository.get(sid)['title']==title)
    widget.reload()
    expect(widget.locator('#context')).to_contain_text('Motor sintético')


def validate_first_run_browser(browser,url,evidence):
    # CHG-017: a saved model that is not downloaded yet gets a download card in the widget, and the first use
    # shows the welcome once. The download is simulated: it reports progress and ends on the synthetic model.
    extra=container.models.discover()+[{'id':'grande','engine':'whisper','label':'Motor grande','path':'grande','download':'grande'}]
    def fake_download(key,progress=None,log=print,source='auto'):
        for mb in (300,600,900):
            progress(mb,900);time.sleep(.4)
        return Path('fake')
    with patch('transcriptor.container.models.discover',return_value=extra),patch.dict(container.download.SPECS,{'grande':{'dir':'grande','mb':900,'label':'Motor grande'}}),\
         patch('transcriptor.container.download.download',fake_download),patch.object(container,'FIRST_RUN',True):
        container.settings.save({'model':'grande','onboarded':False})
        context=browser.new_context()
        widget=context.new_page();widget.set_viewport_size({'width':360,'height':540});widget.goto(url)
        expect(widget.locator('#modelCard')).to_be_visible()
        expect(widget.locator('#empty')).to_be_hidden()
        expect(widget.locator('#modelCardDetail')).to_have_text('Motor grande · ≈ 900 MB, se descarga una vez')
        widget.screenshot(path=str(evidence/'widget-model-card.png'))
        widget.locator('#toggle').click()
        expect(widget.locator('#status')).to_have_text('Primero descarga el modelo')
        expect(widget.locator('#modelDownload')).to_be_focused()
        widget.locator('#modelDownload').click()
        expect(widget.locator('#modelCardState')).to_contain_text('Descargando Motor grande')
        expect(widget.locator('#modelBar')).to_be_visible()
        widget.screenshot(path=str(evidence/'widget-model-downloading.png'))
        expect(widget.locator('#modelCard')).to_be_hidden(timeout=10000)
        wait_until(lambda:container.settings.load()['model']=='fake')
        expect(widget.locator('#empty')).to_be_visible()
        widget.set_viewport_size({'width':300,'height':360})
        assert widget.evaluate('document.body.scrollWidth <= innerWidth')
        # Welcome: only on first use; «Empezar» saves the choices and it does not come back.
        manager=context.new_page();manager.set_viewport_size({'width':1100,'height':760});manager.goto(url+'/manager')
        expect(manager.locator('#welcomeDialog')).to_be_visible()
        expect(manager.locator('#welcomeModel')).to_be_focused()
        expect(manager.locator('#welcomeModel')).to_have_value('fake')
        expect(manager.locator('#welcomeModelNote')).to_have_text('Ya está en este equipo')
        expect(manager.locator('#welcomeUseMic')).to_be_checked()
        expect(manager.locator('#welcomeHotkey')).to_contain_text('Ajustes › Dictado')
        manager.screenshot(path=str(evidence/'welcome.png'))
        manager.locator('#welcomeUseMic').uncheck()  # the rest of the validation records the meeting audio only
        manager.locator('#welcomeStart').click()
        expect(manager.locator('#welcomeDialog')).to_be_hidden()
        wait_until(lambda:container.settings.load()['onboarded'] is True and container.settings.load()['use_mic'] is False)
        manager.reload();manager.wait_for_load_state('networkidle')
        expect(manager.locator('#welcomeDialog')).to_be_hidden()
        context.close()


def validate_call_browser(browser,url,evidence):
    # CHG-015: a call app holding the microphone (simulated source and clock) shows the suggestion; «Grabar»
    # starts the meeting with the call title; when the call ends it asks before finishing.
    import call_detector
    clock=[0.0];source=SimpleNamespace(keys=[],active=lambda:source.keys,titles=lambda exe:['Meet - abc-defg-hij - Google Chrome'])
    calls=call_detector.CallDetector(source,container.broadcast,enabled=lambda:container.settings.load()['call_suggest'],
                                     ignored=lambda:container.settings.load()['call_ignore'],busy=container.call_busy,
                                     recording=lambda:container.session.state in ('recording','paused'),clock=lambda:clock[0])
    def advance(seconds):
        for _ in range(int(seconds/2.5)):
            clock[0]+=2.5;calls.tick()
    with patch.object(container,'calls',calls):
        context=browser.new_context()
        window=context.new_page();window.set_viewport_size({'width':380,'height':112});window.goto(url+'/static/call.html')
        source.keys=['chrome.exe'];calls.tick();advance(5)
        expect(window.locator('#heading')).to_have_text('Llamada de Meet detectada')
        expect(window.locator('#callIgnore')).to_have_text('No sugerir para Meet')
        assert window.evaluate('document.body.scrollWidth <= innerWidth && document.body.scrollHeight <= innerHeight')
        window.screenshot(path=str(evidence/'call-offer.png'))
        window.locator('#callDismiss').click()
        expect(window.locator('#offerActions')).to_be_hidden()
        advance(10)
        expect(window.locator('#offerActions')).to_be_hidden()  # «Ahora no» while the call goes on
        source.keys=[];advance(62.5)
        source.keys=['ms-teams.exe'];advance(7.5)
        expect(window.locator('#heading')).to_have_text('Llamada de Teams detectada')
        window.locator('#callRecord').click()
        wait_until(lambda:container.session.state=='recording')
        assert container.session.title=='Llamada de Teams'
        source.keys=[];advance(32.5)
        expect(window.locator('#heading')).to_have_text('La llamada terminó')
        expect(window.locator('#detail')).to_have_text('La reunión «Llamada de Teams» sigue grabando')
        window.screenshot(path=str(evidence/'call-ended.png'))
        window.locator('#callFinish').click()
        wait_until(lambda:container.session.state=='finished',timeout=15)
        window.evaluate("fetch('/new-session',{method:'POST'})")
        wait_until(lambda:container.session.state=='ready')
        context.close()
    container.settings.save({'call_ignore':['Zoom']})  # shown in Ajustes, removed there by validate_settings_browser


def validate_browser(url, evidence, provider_url):
    with sync_playwright() as pw:
        browser = launch(pw)
        context = browser.new_context()
        validate_first_run_browser(browser,url,evidence)
        validate_call_browser(browser,url,evidence)
        widget = context.new_page(); widget.set_viewport_size({'width':360,'height':540})
        errors=[]
        context.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
        widget.on('pageerror',lambda e:errors.append(str(e)))
        widget.goto(url)
        expect(widget.locator('#context')).to_contain_text('Motor sintético')
        if widget.evaluate("document.body.classList.contains('discreet')"):toggle_discreet(widget)
        expect(widget.locator('body')).not_to_have_class('discreet')
        assert widget.locator('#playback, #preparation, #loadSession').count() == 0
        with context.expect_page() as opened: widget_menu(widget,'sessions')
        manager=opened.value; manager.set_viewport_size({'width':1100,'height':760})
        expect(manager.locator('.session-row').first).to_be_visible()
        # The named target must reuse the existing manager tab.
        count=len(context.pages); widget_menu(widget,'sessions'); manager.wait_for_timeout(150); assert len(context.pages)==count
        validate_widget_browser(manager,widget,evidence)
        validate_routes_browser(manager,widget,evidence)
        validate_dictations_browser(manager,widget,evidence)
        validate_settings_browser(manager,widget,evidence)
        validate_dictionary_browser(manager,widget,evidence)
        validate_review_browser(manager,widget,evidence)
        validate_session_edits_browser(manager,widget,evidence)
        validate_search_export_browser(manager,widget,evidence)
        manager.locator('#configure').click()
        # CHG-019: a new configuration starts on OpenAI with its limits hidden; Ollama needs no key; Personalizado
        # shows the limits and lets the URL be typed.
        expect(manager.locator('#apiProvider')).to_have_value('openai')
        expect(manager.locator('#baseUrl')).to_have_value('https://api.openai.com/v1')
        expect(manager.locator('#apiModel')).to_have_value('gpt-4o-mini')
        expect(manager.locator('#outputParam')).to_have_value('max_completion_tokens')
        expect(manager.locator('#providerLimits')).to_be_hidden()
        manager.locator('#apiProvider').select_option('ollama')
        expect(manager.locator('#baseUrl')).to_have_value('http://localhost:11434/v1')
        expect(manager.locator('#apiModel')).to_have_value('llama3.1')
        expect(manager.locator('#apiKey')).to_have_value('ollama')
        expect(manager.locator('#providerHint')).to_contain_text('no envía la transcripción fuera')
        manager.evaluate("document.getElementById('settings-analisis').scrollIntoView({block:'start'})")
        manager.screenshot(path=str(evidence/'settings-provider.png'))
        manager.locator('#apiProvider').select_option('custom')
        expect(manager.locator('#providerLimits')).to_be_visible()
        manager.locator('#baseUrl').fill(provider_url)
        manager.locator('#apiModel').fill('fake')
        manager.locator('#apiKey').fill('fake-ui-key')
        manager.locator('#automatic').check()
        manager.locator('#settingsForm button[type=submit]').click()
        expect(manager.locator('#settingsState')).to_have_text('Configuración guardada')
        manager.evaluate("loadAnalysisSettings()")
        expect(manager.locator('#apiProvider')).to_have_value('custom')  # a saved custom URL stays Personalizado
        expect(manager.locator('#apiKey')).to_have_value('')
        manager.locator('#testApi').click()
        expect(manager.locator('#settingsState')).to_have_text('Conexión y respuesta compatibles')
        manager.locator('#navMeetings').click()
        manager.locator('#prepare').click()
        manager.locator('#draftContext').fill('á'*2001)
        expect(manager.locator('#savePreparation')).to_be_disabled()
        expect(manager.locator('#draftContext')).to_have_value('á'*2001)
        manager.locator('#draftTitle').fill('Reunión sintética nueva')
        manager.locator('#draftContext').fill('SGSI · José · contexto privado')
        manager.locator('#draftTemplate').select_option('interview')
        manager.locator('#draftBackup').check()
        manager.locator('#useMic').check()
        manager.locator('#probeStart').click()
        expect(manager.locator('#probeResults')).to_contain_text('Señal detectada')
        manager.screenshot(path=str(evidence/'manager-preparation.png'))
        manager.locator('#savePreparation').click()
        expect(manager.locator('#preparationDialog')).not_to_be_visible()
        expect(widget.locator('#title')).to_have_text('Reunión sintética nueva')
        widget.locator('#toggle').click()
        expect(widget.locator('#tlabel')).to_have_text('Pausar')
        sid=container.session.session_id
        # During the meeting the model, language and processor stay as they started (CHG-013).
        manager.locator('#configure').click()
        expect(manager.locator('#model')).to_be_disabled()
        expect(manager.locator('#lang')).to_be_disabled()
        expect(manager.locator('#settings-modelo .lock-note').first).to_be_visible()
        manager.locator('#navMeetings').click()
        expect(widget.locator('#log .line').first).to_be_visible(timeout=10000)
        widget.locator('#mark').focus(); widget.keyboard.press('Enter')
        # The section header shows the live meeting and controls it from the main window.
        expect(manager.locator('#capture')).to_be_visible()
        expect(manager.locator('#captureState')).to_have_text('Grabando')
        expect(manager.locator('#captureTitle')).to_have_text('Reunión sintética nueva')
        expect(manager.locator('#prepare')).to_be_hidden()
        manager.locator('#capturePause').click()
        expect(widget.locator('#tlabel')).to_have_text('Reanudar')
        expect(manager.locator('#capturePause')).to_have_text('Reanudar')
        manager.locator('#capturePause').click()
        expect(widget.locator('#tlabel')).to_have_text('Pausar')
        manager.locator('#captureStop').click()
        manager.locator('.ui-dialog').get_by_role('button',name='Cancelar',exact=True).click()
        assert container.session.state=='recording'
        manager.screenshot(path=str(evidence/'shell-capture.png'))
        # Consult an older session while the widget keeps recording.
        old='b'*32
        manager.locator(f'[data-session-id="{old}"]').click()
        expect(manager.locator('#audioStatus')).to_contain_text('bloqueada')
        assert container.session.session_id==sid and container.session.state=='recording'
        manager.locator('[data-tab=suspects]').click();manager.locator('#scanWords').click()
        expect(manager.locator('#reviewState')).to_contain_text('0 pendientes',timeout=10000)
        assert container.session.session_id==sid and container.session.state=='recording'
        manager.locator('[data-tab=transcript]').click()

        manager.locator('#privacy').click()
        expect(widget.locator('body')).to_have_class('discreet')
        expect(manager.locator('body')).to_have_class('private')
        expect(manager.locator('#sessionTitle')).to_be_hidden()
        widget.screenshot(path=str(evidence/'widget-private.png'))
        widget.reload(); expect(widget.locator('body')).to_have_class('discreet')
        manager.locator('#privacy').click()
        widget.locator('#toggle').click(); expect(widget.locator('#tlabel')).to_have_text('Reanudar')
        widget.locator('#toggle').click(); expect(widget.locator('#tlabel')).to_have_text('Pausar')
        widget.locator('#finish').click(); expect(widget.locator('#tlabel')).to_have_text('Nueva sesión',timeout=10000)
        manager.locator(f'[data-session-id="{sid}"]').click()
        expect(manager.locator('#playback')).to_be_visible()
        manager.locator('[data-tab=analysis]').click()
        expect(manager.locator('#analysisState')).to_contain_text('Completado',timeout=15000)
        expect(manager.locator('#analysisResult')).to_contain_text('Resultado sintético')
        expect(manager.locator('#analysisTemplate')).to_have_value('interview')
        manager.screenshot(path=str(evidence/'manager-analysis.png'))
        manager.locator('#showAnalysisDetails').click()
        expect(manager.locator('#analysisDetails .analysis-section').first).to_be_visible()
        manager.locator('#analysisDetails summary').first.focus();manager.keyboard.press('Enter')
        expect(manager.locator('#analysisDetails .analysis-section').first).to_have_attribute('open','')
        manager.screenshot(path=str(evidence/'manager-analysis-sections.png'))
        manager.locator('#analysisDetails .reference').first.click()
        expect(manager.locator('#tab-transcript')).to_be_visible()
        manager.locator('[data-tab=analysis]').click()
        from test_analysis import Provider
        Provider.status=429
        manager.locator('#analyze').click()
        expect(manager.locator('#analysisState')).to_contain_text('HTTP 429',timeout=15000)
        expect(manager.locator('#analysisResult')).to_contain_text('Resultado sintético')
        expect(manager.locator('#continueAnalysis')).to_be_visible()
        Provider.status=200
        config=container.analysis_config();config['requests_per_minute']=2
        container.settings.save({'analysis':config})
        with container.analysis_queue.condition:
            for job in container.analysis_queue.jobs:
                for request in job.get('checkpoint',{}).get('requests',[]):request['started_at']=time.time()-57
            container.analysis_queue._persist()
        manager.locator('#continueAnalysis').click()
        expect(manager.locator('#analysisState')).to_contain_text('Esperando cuota',timeout=5000)
        manager.screenshot(path=str(evidence/'manager-analysis-quota.png'))
        expect(manager.locator('#analysisState')).to_contain_text('Completado',timeout=15000)
        config['requests_per_minute']=None;container.settings.save({'analysis':config})
        manager.locator('#showSynthesis').click()
        manager.locator('[data-tab=transcript]').click()
        manager.evaluate("document.getElementById('player').play()")
        manager.wait_for_function("document.getElementById('player').currentTime > 0")
        manager.screenshot(path=str(evidence/'manager-transcript.png'))
        manager.locator('[data-tab=markers]').click()
        expect(manager.locator('#markers')).to_contain_text('Marcador 1')
        manager.locator('#markers').get_by_role('button',name='Renombrar',exact=True).click()
        expect(manager.locator('.ui-dialog-counter')).to_have_text('10/300')
        manager.locator('.ui-dialog-input').fill('');expect(manager.locator('.ui-dialog button.primary')).to_be_disabled()
        manager.locator('.ui-dialog-input').fill('Acuerdo revisado')
        manager.screenshot(path=str(evidence/'app-dialog-prompt.png'))
        manager.locator('.ui-dialog-input').press('Enter')
        expect(manager.locator('.ui-dialog')).to_have_count(0)
        expect(manager.locator('#markers')).to_contain_text('Acuerdo revisado')
        # A new capture must remain independent of manual analysis and selected sessions.
        widget.locator('#toggle').click(); expect(widget.locator('#tlabel')).to_have_text('Iniciar')
        widget.locator('#toggle').click(); expect(widget.locator('#tlabel')).to_have_text('Pausar')
        new_sid=container.session.session_id
        manager.locator(f'[data-session-id="{old}"]').click()
        manager.locator('[data-tab=analysis]').click()
        manager.locator('#analysisTemplate').select_option('class'); manager.locator('#analyze').click()
        expect(manager.locator('#analysisState')).to_contain_text('Completado',timeout=15000)
        assert container.session.session_id==new_sid and container.session.state=='recording'
        widget.locator('#finish').click(); expect(widget.locator('#tlabel')).to_have_text('Nueva sesión',timeout=10000)
        for width,height in [(300,360),(360,540)]:
            widget.set_viewport_size({'width':width,'height':height})
            widget.screenshot(path=str(evidence/f'widget-{width}.png'))
            assert widget.evaluate('document.body.scrollWidth <= innerWidth')
            box=widget.locator('#toggle').bounding_box(); assert box['y']+box['height']<=height
        manager.set_viewport_size({'width':760,'height':500}); manager.screenshot(path=str(evidence/'manager-760.png'))
        assert manager.evaluate('document.body.scrollWidth <= innerWidth')
        assert not errors,errors
        assert 'fake-ui-key' not in container.settings.PATH.read_text(encoding='utf-8')
        browser.close()
    print(json.dumps({'result':'OK','surface':'Windows Edge, widget + manager','screenshots':str(evidence)},ensure_ascii=False))


def validate_document_editors_browser(url,evidence):
    with sync_playwright() as pw:
        browser=launch(pw)
        page=browser.new_page(viewport={'width':1100,'height':760})
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        requests=[]
        def opened(route):
            requests.append(route.request.post_data_json)
            route.fulfill(json={'ok':True,'path':'C:/Pruebas Ágiles/documento.md'})
        page.route('**/document/open',opened)
        page.goto(url+'/manager')
        page.locator('[data-session-id="'+ 'b'*32 +'"]').click()
        if page.locator('#privacyCover').is_visible():page.locator('#privacy').click()
        expect(page.locator('#openObsidian')).to_be_enabled()
        for tab in ('transcript','analysis'):
            page.locator(f'[data-tab={tab}]').click()
            for button,editor in (('openObsidian','obsidian'),('openInsiders','insiders')):
                page.locator('#'+button).click()
                expect(page.locator('#notice')).to_contain_text('Abriendo')
                expect(page.locator('#'+button)).to_be_enabled()
                assert requests[-1]=={'document':tab,'editor':editor}
        for tab in ('markers','insights','suspects'):
            page.locator(f'[data-tab={tab}]').click()
            expect(page.locator('#documentEditors')).to_be_hidden()
        page.locator('[data-tab=analysis]').click()
        page.locator('[data-session-id="'+next(r['session_id'] for r in page.request.get(url+'/sessions').json()['sessions'] if r['legacy'])+'"]').click()
        expect(page.locator('#openObsidian')).to_be_disabled()
        page.locator('[data-tab=transcript]').click()
        expect(page.locator('#openObsidian')).to_be_enabled()
        page.locator('#openObsidian').focus();page.keyboard.press('Tab')
        expect(page.locator('#openInsiders')).to_be_focused()
        page.unroute('**/document/open')
        page.route('**/document/open',lambda route:route.fulfill(status=400,json={'detail':'No se encontró Obsidian'}))
        page.locator('#openObsidian').click()
        expect(page.locator('#notice')).to_contain_text('No se encontró Obsidian')
        for width,height in ((1100,760),(760,500)):
            page.set_viewport_size({'width':width,'height':height})
            page.screenshot(path=str(evidence/f'document-editors-{width}.png'))
            assert page.evaluate('document.body.scrollWidth <= innerWidth')
            for button in ('openObsidian','openInsiders'):
                box=page.locator('#'+button).bounding_box()
                assert box and box['x']>=0 and box['x']+box['width']<=width
        assert not errors,errors
        browser.close()
    print(json.dumps({'result':'OK','surface':'Document editor buttons, Edge','screenshots':str(evidence)}))


def main():
    from http.server import ThreadingHTTPServer
    from test_analysis import Credentials,Provider,make_session
    import analysis
    import recording
    with tempfile.TemporaryDirectory(prefix='transcriptor-ui-data-') as temporary:
        root=Path(temporary); evidence=Path(os.environ.get('TRANSCRIPTOR_UI_EVIDENCE') or tempfile.mkdtemp(prefix='transcriptor-ui-evidence-'));evidence.mkdir(parents=True,exist_ok=True)
        output_folder=root/'sessions'; output_folder.mkdir()
        prefs=patch('transcriptor.container.settings.PATH',root/'settings.json'); prefs.start()
        output=patch('transcriptor.container.OUT_DIR',output_folder); output.start()
        mapping_file=root/'mappings.tsv'
        mapping_file.write_text('# Archivo sintético de validación\nsi go\tSiigo\tword\tnocase\n',encoding='utf-8')
        container.settings.save({'dict_paths':str(mapping_file),'model':'fake'})
        container.fixes=corrections.Corrections(str(mapping_file))
        container.session=container.Session(); device=Device()
        container.session.get_model=lambda _:SimpleNamespace(chunk=(.5,1),name='whisper',device='cpu',live_ok=False,transcribe=lambda *a,**kw:'Prueba sintética de sincronización.')
        container.repository=container.SessionRepository(container.output_dir,container.live_session,root/'index.json')
        historical=make_session(output_folder,'b'*32,text='hablábamos reuniones computers creating xqzblorf zqword qzthird xqzblorf')
        writer=recording.AudioBackup(historical.parent,lambda _:None)
        writer.submit('Otros',0,np.zeros(32000,dtype=np.float32));writer.close(2)
        data=json.loads(historical.read_text(encoding='utf-8'));data.update(parts=writer.manifest(),backup_enabled=True)
        recording.atomic_json(historical,data)
        (output_folder/'Antigua.txt').write_text('# Sesión antigua\n[00:00:01] [Yo] Ejemplo anterior.',encoding='utf-8')
        provider=ThreadingHTTPServer(('127.0.0.1',0),Provider)
        provider_thread=threading.Thread(target=provider.serve_forever,daemon=True);provider_thread.start()
        provider_url=f'http://127.0.0.1:{provider.server_port}/v1'
        container.credentials=Credentials();container.credentials.set(provider_url,'fake-ui-key')
        if '--native' in sys.argv: container.settings.save({'analysis':{**analysis.DEFAULTS,'base_url':provider_url,'model':'fake','automatic':True}})
        container.analysis_queue=analysis.AnalysisQueue(container.repository,root/'queue.json',container.analysis_config,container.credentials,container.broadcast,lambda state:container.desktop.notify(state) if container.desktop else None)
        patches=[patch.dict(os.environ,{'LOCALAPPDATA':str(root/'profile')}),patch('transcriptor.container.audio.system_loopback',return_value=(device,False)),patch('transcriptor.container.audio.mic',return_value=(device,False)),
                 patch('transcriptor.container.audio.list_devices',return_value={'mics':[{'id':'mic','name':device.name}],'speakers':[{'id':'speaker','name':device.name}],'default_mic':'mic','default_speaker':'speaker'}),
                 patch('transcriptor.container.models.discover',return_value=[{'id':'fake','engine':'whisper','label':'Motor sintético','path':'fake'},
                                                           {'id':'alterno','engine':'parakeet','label':'Motor alterno (rápido)','path':'alterno'}])]
        for item in patches:item.start()
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        server=uvicorn.Server(uvicorn.Config(app.app,host='127.0.0.1',port=port,log_level='error'))
        worker=threading.Thread(target=server.run,daemon=True);worker.start()
        try:
            deadline=time.monotonic()+10
            while not server.started and time.monotonic()<deadline:time.sleep(.05)
            url=f'http://127.0.0.1:{port}'
            if '--editors-only' in sys.argv:
                container.repository.register(historical)
                container.repository.save_analysis('b'*32,{'state':'completed','result':{'text':'## Análisis de prueba','created_at':'2026-11-03'}})
                validate_document_editors_browser(url,evidence)
            elif '--native' in sys.argv:validate_native(url,evidence)
            else:validate_browser(url,evidence,provider_url)
        finally:
            container.desktop=None;container.window=None
            container.probe.stop();container.session.stop()
            if container.session.worker:container.session.worker.join(5)
            for review_thread in container.reviews.threads.values():review_thread.join(5)
            container.analysis_queue.stop()
            if container.analysis_queue.thread:container.analysis_queue.thread.join(5)
            server.should_exit=True;worker.join(5)
            provider.shutdown();provider.server_close();provider_thread.join(2)
            for item in reversed(patches):item.stop()
            output.stop();prefs.stop()


if __name__=='__main__':main()
