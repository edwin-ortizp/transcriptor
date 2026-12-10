"""Session regression tests; no microphone, model download or personal settings."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
import app
from transcriptor import container


class Capture(threading.Thread):
    def __init__(self, label, device, queue, t0, *args):
        super().__init__(daemon=True)
        self.label, self.device, self.queue, self.t0 = label, device, queue, t0
        self.done = threading.Event()
        self.ready = threading.Event()
        self.error = None

    def run(self):
        self.ready.set()
        self.done.wait()
        self.queue.put((self.label, time.monotonic() - self.t0, [0] * 1600))

    def stop(self):
        self.done.set()


REAL_ENQUEUE = container.enqueue_compression


class SessionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for target, value in [
            ('settings.PATH', self.root / 'settings.json'),
            ('transcriptor.container.OUT_DIR', self.root / 'default'),
            ('transcriptor.container.audio.SourceCapture', Capture),
            ('transcriptor.container.audio.system_loopback', lambda *_: (SimpleNamespace(name='Fake'), False)),
            ('transcriptor.container.audio.mic', lambda *_: (SimpleNamespace(name='Fake mic'), False)),
        ]:
            p = patch(target, value); p.start(); self.addCleanup(p.stop)
        # Only the meeting audio: these tests count one transcription per block (the mic is on by default since CHG-017).
        container.settings.save({'dict_paths':str(self.root / 'empty.tsv'), 'speech_detection':False, 'use_mic':False})
        p = patch.object(container, 'fixes', container.corrections.Corrections(str(self.root / 'empty.tsv'))); p.start(); self.addCleanup(p.stop)
        self.engine = SimpleNamespace(chunk=(1, 2), name='Fake', device='cpu', live_ok=False,
            transcribe=lambda *a, **k: 'Texto simulado.')
        self.session = container.Session()
        self.session.get_model = lambda _: self.engine
        p = patch.object(container, 'session', self.session); p.start(); self.addCleanup(p.stop)
        repo = container.SessionRepository(container.output_dir, container.live_session, self.root / 'session-index.json')
        p = patch.object(container, 'repository', repo); p.start(); self.addCleanup(p.stop)
        # Compression runs on demand in tests: others read the WAV right after finishing.
        p = patch.object(container, 'enqueue_compression'); self.enqueued = p.start(); self.addCleanup(p.stop)
        self.client = TestClient(app.app)
        self.addCleanup(self.shutdown)

    def shutdown(self):
        self.session.stop()
        if self.session.worker:
            self.session.worker.join(3)

    def wait(self, state):
        deadline = time.monotonic() + 4
        while self.session.state != state and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertEqual(self.session.state, state)

    def start(self):
        self.assertEqual(self.client.post('/start', json={'title':'Prueba'}).status_code, 200)
        self.wait('recording')

    def test_pause_resume_finish_new_session(self):
        self.start()
        path = self.session.path
        self.assertEqual(self.client.post('/start', json={}).status_code, 409)
        self.assertEqual(self.client.post('/new-session').status_code, 409)
        self.client.post('/pause'); self.wait('paused')
        self.assertIsNotNone(self.session.file)
        frozen = self.session.paused_at - self.session.t0
        time.sleep(.15)
        self.client.post('/resume')
        self.assertLess(abs((time.monotonic() - self.session.t0) - frozen), .06)
        self.assertEqual(self.session.path, path)
        self.client.post('/stop'); self.wait('finished')
        self.assertIsNone(self.session.file)
        text = path.read_text(encoding='utf-8')
        self.assertIn('Pausa', text); self.assertIn('Reanudación', text)
        self.assertEqual(text.count('Texto simulado.'), 2)
        self.client.post('/new-session')
        self.assertEqual(self.session.history, [])
        self.start()
        self.assertNotEqual(self.session.path, path)
        self.client.post('/stop'); self.wait('finished')
        self.assertEqual(path.read_text(encoding='utf-8'), text)

    def test_folder_validation_and_next_session(self):
        folder = self.root / 'Carpeta con espacios y ñ'
        response = self.client.post('/settings', json={'output_dir':str(folder)})
        self.assertEqual(response.status_code, 200)
        self.start()
        path = self.session.path
        self.assertEqual(path.parent, folder)
        self.client.post('/settings', json={'output_dir':str(self.root / 'other')})
        self.assertEqual(self.session.path, path)
        blocked = self.root / 'file'; blocked.write_text('x')
        previous = container.settings.load()['output_dir']
        self.assertEqual(self.client.post('/settings', json={'output_dir':str(blocked)}).status_code, 400)
        self.assertEqual(container.settings.load()['output_dir'], previous)
        with patch('transcriptor.container.tempfile.TemporaryFile', side_effect=PermissionError('denied')):
            self.assertEqual(self.client.post('/settings', json={'output_dir':str(folder)}).status_code, 400)
        self.client.post('/pause'); self.wait('paused')
        self.client.post('/stop'); self.wait('finished')
        self.client.post('/settings', json={'output_dir':''})
        self.assertEqual(container.output_dir(), container.OUT_DIR)

    def test_failed_start_and_cancel_loading(self):
        self.session.get_model = lambda _: (_ for _ in ()).throw(RuntimeError('No model'))
        self.client.post('/start', json={}); self.wait('finished')
        self.assertIn('No model', self.session.status_text)
        self.client.post('/new-session')
        gate = threading.Event()
        self.session.get_model = lambda _: (gate.wait(2), self.engine)[1]
        self.client.post('/start', json={})
        self.client.post('/stop'); gate.set(); self.wait('finished')
        self.assertIsNone(self.session.file)

    def test_capture_failure_preserves_other_source_and_drains_on_stop(self):
        self.session.sources['Yo']['enabled'] = True
        with patch('transcriptor.container.audio.mic', side_effect=RuntimeError('Mic unavailable')):
            self.client.post('/start', json={}); self.wait('recording')
            self.assertEqual(self.session.sources_state()['Yo']['health'], 'reconnecting')
            self.assertIn('Otros', self.session.captures)
            self.client.post('/stop'); self.wait('finished')
        self.assertIsNone(self.session.file)
        self.assertIn('Texto simulado.', self.session.path.read_text(encoding='utf-8'))

    def test_resource_settings_apply_detection_to_next_session(self):
        self.start()
        self.assertFalse(self.session.speech_detection)
        response = self.client.post('/settings', json={'speech_detection':True, 'unload_models_when_idle':False})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['speech_detection'])
        self.assertFalse(response.json()['unload_models_when_idle'])
        self.assertFalse(self.session.speech_detection)
        self.client.post('/stop'); self.wait('finished')
        self.client.post('/new-session')
        with patch('transcriptor.container.SpeechDetector.contains_speech', return_value=True):
            self.start()
            self.assertTrue(self.session.speech_detection)
            self.client.post('/stop'); self.wait('finished')

    def test_saved_language_and_model_are_used_at_start(self):
        """CHG-013: the widget starts with what Ajustes saved; no model or language in the request."""
        with patch('transcriptor.container.models.resolve', return_value={'id':'fake'}), patch('transcriptor.container.broadcast') as sent:
            response = self.client.post('/settings', json={'language':'en', 'model':'fake'})
            self.assertEqual(response.status_code, 200)
            self.assertEqual((response.json()['language'], response.json()['model']), ('en', 'fake'))
            sent.assert_any_call({'type':'settings_changed'})
        self.assertEqual(self.client.post('/settings', json={'language':'fr'}).status_code, 422)
        self.assertEqual(container.settings.load()['language'], 'en')
        self.start()
        self.assertEqual((self.session.model_name, self.session.language), ('fake', 'en'))
        self.client.post('/stop'); self.wait('finished')
        self.client.post('/new-session')
        # An older client that still sends both keeps working, and its choice is remembered.
        self.assertEqual(self.client.post('/start', json={'language':'es', 'model':'other'}).status_code, 200)
        self.wait('recording')
        self.assertEqual((self.session.model_name, self.session.language), ('other', 'es'))
        self.assertEqual(container.settings.load()['language'], 'es')

    def test_first_run_defaults(self):
        """CHG-017: your own voice is recorded by default; the welcome has not been seen yet."""
        self.assertIs(container.settings.DEFAULTS['use_mic'], True)
        self.assertIs(container.settings.DEFAULTS['onboarded'], False)
        container.settings.PATH.unlink()
        self.assertIs(container.Session().sources['Yo']['enabled'], True)

    def test_info_onboarding(self):
        """CHG-017: the welcome only shows on first use, and once it is seen it never comes back."""
        with patch.object(container, 'FIRST_RUN', False):
            self.assertIs(self.client.get('/info').json()['onboarding'], False)
        with patch.object(container, 'FIRST_RUN', True):
            self.assertIs(self.client.get('/info').json()['onboarding'], True)
            self.assertEqual(self.client.post('/settings', json={'onboarded':True}).status_code, 200)
            self.assertIs(self.client.get('/info').json()['onboarding'], False)

    def test_close_keeps_recording(self):
        """CHG-017: ✕ during a meeting hides the widget; the meeting goes on."""
        window = SimpleNamespace(hide=lambda: hidden.append(True), destroy=lambda: None)
        hidden = []
        with patch.object(container, 'window', window), patch.object(container, 'desktop', None):
            self.start()
            response = self.client.post('/close').json()
            self.assertEqual(response, {'ok':True, 'recording':True})
            self.assertEqual(self.session.state, 'recording')
            self.assertEqual(hidden, [True])
            self.client.post('/pause'); self.wait('paused')
            self.assertTrue(self.client.post('/close').json()['recording'])
            self.assertEqual(self.session.state, 'paused')

    def test_models_report_download_size(self):
        """CHG-017: the widget says how big a download is before starting it."""
        listed = [{'id':'multi_turbo', 'label':'Whisper', 'engine':'whisper', 'download':'turbo'}]
        with patch('transcriptor.container.models.discover', return_value=listed):
            model = self.client.get('/models').json()['models'][0]
        self.assertEqual(model['mb'], container.download.SPECS['turbo']['mb'])

    def test_search_export_and_open(self):
        """CHG-018: search inside the text, download a .docx in the browser, open the folder or the file."""
        import io, zipfile
        Path(container.output_dir()).mkdir(parents=True, exist_ok=True)
        txt = Path(container.output_dir()) / 'planeacion.txt'
        txt.write_text('# Planeación\n\n[00:00:05] [Yo] Revisamos el presupuesto de marzo\n', encoding='utf-8')
        sid = next(r['session_id'] for r in self.client.get('/sessions').json()['sessions'] if r['title'] == 'Planeación')
        self.assertEqual(self.client.get('/sessions/search', params={'q':'PRESUPUESTO'}).json()['results'],
                         [{'session_id':sid, 'snippet':{'before':'Revisamos el ', 'match':'presupuesto', 'after':' de marzo'}}])
        self.assertEqual(self.client.get('/sessions/search', params={'q':' '}).json(), {'results':[]})
        self.assertEqual(self.client.get('/sessions/search', params={'q':'x' * 201}).status_code, 422)
        response = self.client.get(f'/sessions/{sid}/export', params={'format':'docx'})
        self.assertEqual(response.status_code, 200)
        self.assertIn("filename*=UTF-8''planeacion.docx", response.headers['content-disposition'])
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertIn('Revisamos el presupuesto', archive.read('word/document.xml').decode())
        self.assertEqual(self.client.get(f'/sessions/{sid}/export', params={'format':'pdf'}).status_code, 422)
        self.assertEqual(self.client.post(f'/sessions/{sid}/export', json={'format':'md'}).json(),
                         {'path':None, 'download':f'/sessions/{sid}/export?format=md'})
        self.assertEqual(self.client.get('/sessions/' + 'f' * 32 + '/export').status_code, 404)
        opened = []
        with patch.object(container.os, 'startfile', opened.append, create=True), patch.object(container.sys, 'platform', 'linux'):
            self.assertEqual(self.client.post(f'/sessions/{sid}/open-file').json()['path'], str(txt))
            self.assertTrue(self.client.post(f'/sessions/{sid}/open-folder').json()['ok'])
        self.assertEqual(opened, [txt, txt.parent])

    def test_call_endpoints(self):
        """CHG-015: «Grabar» starts the meeting with the call title; «No sugerir» remembers the app."""
        import call_detector
        clock = [0.0]
        source = SimpleNamespace(keys=['ms-teams.exe'], active=lambda: source.keys, titles=lambda exe: [])
        calls = call_detector.CallDetector(source, container.broadcast, enabled=lambda: container.settings.load()['call_suggest'],
                                           ignored=lambda: container.settings.load()['call_ignore'], busy=container.call_busy,
                                           recording=lambda: self.session.state in ('recording', 'paused'),
                                           clock=lambda: clock[0])
        def advance(seconds):
            for _ in range(int(seconds / 2.5)):
                clock[0] += 2.5; calls.tick()
        with patch.object(container, 'calls', calls), patch('transcriptor.container.broadcast'):
            self.assertEqual(self.client.post('/call/record').status_code, 409)
            calls.tick(); advance(5)
            self.assertEqual(self.client.get('/call').json()['offer']['title'], 'Llamada de Teams')
            self.assertEqual(self.client.post('/call/record').status_code, 200)
            self.wait('recording')
            self.assertEqual(self.session.title, 'Llamada de Teams')
            self.assertIsNone(self.client.get('/call').json()['offer'])
            source.keys = []
            advance(35)
            self.assertEqual(self.client.get('/call').json()['ended']['title'], 'Llamada de Teams')
            self.client.post('/call/finish'); self.wait('finished')
            self.assertIsNone(self.client.get('/call').json()['ended'])
            # «No sugerir para Zoom» saves it; Quitar in Ajustes removes it.
            source.keys = ['zoom.exe']
            advance(7.5)
            self.assertEqual(self.client.get('/call').json()['offer']['app'], 'Zoom')
            self.client.post('/call/ignore')
            self.assertEqual(container.settings.load()['call_ignore'], ['Zoom'])
            self.assertEqual(self.client.post('/settings', json={'call_ignore': []}).json()['call_ignore'], [])
            self.assertEqual(self.client.post('/settings', json={'call_suggest': False}).json()['call_suggest'], False)

    def test_existing_name_never_appended(self):
        from datetime import datetime
        fixed = datetime(2026, 1, 1, 12, 0, 0)
        folder = container.OUT_DIR
        folder.mkdir()
        old = folder / '2026-01-01_120000-Prueba.txt'
        old.write_text('Original', encoding='utf-8')
        with patch('transcriptor.container.datetime') as clock:
            clock.now.return_value = fixed
            self.start()
            self.assertEqual(self.session.path.name, '2026-01-01_120000-Prueba (1).md')
            self.client.post('/stop'); self.wait('finished')
        self.assertEqual(old.read_text(encoding='utf-8'), 'Original')

    def test_new_recording_is_markdown_and_reopens_without_duplicate_analysis(self):
        self.start()
        self.client.post('/stop'); self.wait('finished')
        self.assertEqual(self.session.path.suffix, '.md')
        self.assertFalse(self.session.path.with_suffix('.txt').exists())
        self.session.path.with_suffix('.analysis.md').write_text('# Análisis',encoding='utf-8')
        listing = self.client.get('/sessions').json()
        self.assertEqual(len(listing['sessions']),1)
        detail = self.client.get('/sessions/' + self.session.session_id).json()
        self.assertEqual(Path(detail['txt_path']),self.session.path)
        self.assertTrue(detail['history'])

    def document_session(self):
        folder = self.root/'Documentos Ágiles';folder.mkdir()
        path = folder/'Sesión & revisión 😀.md'
        path.write_text('# Ejemplo\n[00:00:01] [Otros] Texto',encoding='utf-8')
        return path,container.repository.register(path)['session_id']

    def test_document_buttons_open_correct_file_and_application_without_shell(self):
        path,sid = self.document_session()
        analysis = path.with_suffix('.analysis.md')
        analysis.write_text('# Análisis',encoding='utf-8')
        for editor in ('obsidian','insiders'):
            for document,target in (('transcript',path),('analysis',analysis)):
                executable = self.root/(editor+'.exe')
                with self.subTest(editor=editor,document=document), \
                     patch('transcriptor.container.editor_executable',return_value=executable) as resolve, \
                     patch('subprocess.Popen') as launch:
                    response = self.client.post(f'/sessions/{sid}/document/open',json={
                        'document':document,'editor':editor,'path':'C:/ignored.md','command':'ignored'})
                    self.assertEqual(response.status_code,200,response.text)
                    resolve.assert_called_once_with(editor)
                    self.assertEqual(launch.call_args.args[0],[str(executable),str(target.resolve())])
                    self.assertFalse(launch.call_args.kwargs['shell'])
        self.assertEqual(self.client.get(f'/sessions/{sid}').json()['documents'],
                         {'transcript':True,'analysis':True})

    def test_document_open_rejects_unknown_targets_and_reports_absent_documents_and_apps(self):
        path,sid = self.document_session()
        url=f'/sessions/{sid}/document/open'
        with patch('subprocess.Popen') as launch:
            for body in ({'document':'transcript','editor':'stable'},
                         {'document':'C:/file.md','editor':'obsidian'}):
                self.assertEqual(self.client.post(url,json=body).status_code,422)
            self.assertEqual(self.client.post(url,json={'document':'analysis','editor':'obsidian'}).status_code,404)
            with patch('transcriptor.container.editor_executable',side_effect=container.HTTPException(400,'No se encontró Obsidian')):
                response=self.client.post(url,json={'document':'transcript','editor':'obsidian'})
                self.assertEqual(response.status_code,400)
                self.assertIn('No se encontró',response.json()['detail'])
            launch.assert_not_called()
        with patch('transcriptor.container.editor_executable',return_value=Path('editor.exe')), \
             patch('subprocess.Popen',side_effect=OSError('Sin acceso')):
            response=self.client.post(url,json={'document':'transcript','editor':'insiders'})
            self.assertEqual(response.status_code,400)
            self.assertIn('Sin acceso',response.json()['detail'])
        self.assertFalse(self.client.get(f'/sessions/{sid}').json()['documents']['analysis'])

    def test_insiders_resolution_uses_actual_exe_next_to_cli(self):
        folder=self.root/'VS Code Insiders';(folder/'bin').mkdir(parents=True)
        exe=folder/'Code - Insiders.exe';exe.write_bytes(b'fake')
        with patch('transcriptor.container.shutil.which',return_value=str(folder/'bin/code-insiders.cmd')) as lookup:
            self.assertEqual(container.editor_executable('insiders'),exe.resolve())
            lookup.assert_called_once_with('code-insiders',path=str(
                Path(container.os.environ.get('LOCALAPPDATA',''))/'Programs/Microsoft VS Code Insiders/bin'))

    def test_reconnect_snapshot(self):
        self.start(); self.client.post('/pause'); self.wait('paused')
        with self.client.websocket_connect('/ws') as ws:
            snapshot = ws.receive_json()
        self.assertEqual(snapshot['state'], 'paused')
        self.assertEqual(snapshot['session_id'], self.session.session_id)
        self.assertEqual(snapshot['path'], str(self.session.path))
        self.assertTrue(snapshot['history'])

    def test_context_validation_and_prompt(self):
        self.assertEqual(self.client.post('/start', json={'context': 'á' * 2001}).status_code, 422)
        self.assertEqual(self.session.state, 'ready')
        seen = []
        self.engine.transcribe = lambda chunk, language, prompt: (seen.append(prompt), 'Texto.')[1]
        self.client.post('/start', json={'context': 'SGSI · José 😀'})
        self.wait('recording')
        self.client.post('/pause'); self.wait('paused')
        self.assertIn('SGSI · José 😀', seen[0])
        self.client.post('/stop'); self.wait('finished')
        self.client.post('/new-session')
        self.assertEqual(self.session.context, '')

    def test_markers_use_capture_clock_and_reopen(self):
        import json
        self.start()
        self.session.t0 -= 12
        response = self.client.post('/markers', json={'text': 'Acuerdo'}).json()
        self.assertGreaterEqual(response['start'], 12)
        marker_id = response['id']
        self.assertEqual(self.client.patch('/markers/' + marker_id, json={'text':'Decisión'}).status_code, 200)
        self.assertNotIn('Marcador: Acuerdo', self.session.path.read_text(encoding='utf-8'))
        self.client.post('/pause'); self.wait('paused')
        self.assertEqual(self.client.post('/markers', json={}).status_code, 409)
        self.client.post('/stop'); self.wait('finished')
        manifest = self.session.archive_path
        original = json.loads(manifest.read_text(encoding='utf-8'))
        self.assertEqual(original['markers'][0]['text'], 'Decisión')
        self.assertTrue(all('id' in item for item in original['history']))
        self.client.post('/new-session')
        self.assertEqual(self.client.post('/open-session', json={'path':str(manifest)}).status_code, 200)
        self.assertEqual(self.session.state, 'ready')
        reopened = self.client.post('/open-session', json={'path':str(manifest)}).json()
        self.assertEqual(reopened['markers'][0]['id'], marker_id)
        self.assertEqual(self.client.delete('/sessions/' + reopened['session_id'] + '/markers/' + marker_id).status_code, 200)
        self.assertFalse(json.loads(manifest.read_text(encoding='utf-8'))['markers'])

    def test_backup_reopen_missing_and_scoped_audio(self):
        import json
        import numpy as np
        self.client.post('/start', json={'backup_audio':True})
        self.wait('recording')
        self.assertEqual(self.client.post('/settings', json={'backup_audio':False}).status_code, 409)
        self.session.backup.submit('Yo', 0, np.ones(1600, dtype=np.float32) * .25)
        self.assertEqual(self.client.get(f'/session-audio/{self.session.session_id}/0').status_code, 409)
        self.client.post('/stop'); self.wait('finished')
        manifest = self.session.archive_path
        data = self.client.get('/session-data').json()
        self.assertTrue(data['parts'][0]['available'])
        url = data['parts'][0]['url']
        self.assertEqual(self.client.get(url).content[:4], b'RIFF')
        self.assertEqual(self.client.get('/session-audio/old/0').status_code, 409)
        self.assertEqual(self.client.get(f'/session-audio/{self.session.session_id}/99').status_code, 404)
        self.client.post('/new-session')
        self.client.post('/open-session', json={'path':str(manifest)})
        marker_data = json.loads(manifest.read_text(encoding='utf-8'))
        self.assertEqual(json.loads(manifest.read_text(encoding='utf-8'))['parts'], marker_data['parts'])
        (manifest.parent / data['parts'][0]['file']).unlink()
        sid = marker_data['session_id']
        self.assertFalse(self.client.get('/sessions/' + sid).json()['parts'][0]['available'])
        self.assertEqual(self.client.get('/sessions/' + sid + '/audio/0').status_code, 404)
        marker_data['parts'][0]['file'] = '../escape.wav'
        manifest.write_text(json.dumps(marker_data), encoding='utf-8')
        self.assertEqual(self.client.post('/open-session', json={'path':str(manifest)}).status_code, 400)

    def test_mixed_wav_and_opus_session_is_served_with_each_type(self):
        import json
        import shutil
        import numpy as np
        import audio_compress
        self.client.post('/start', json={'backup_audio':True})
        self.wait('recording')
        self.session.backup.submit('Yo', 0, np.ones(16000, dtype=np.float32) * .25)
        self.client.post('/stop'); self.wait('finished')
        manifest = self.session.archive_path
        sid = self.session.session_id
        folder = manifest.parent
        data = json.loads(manifest.read_text(encoding='utf-8'))
        first = data['parts'][0]
        shutil.copy(folder / first['file'], folder / 'audio-0002.wav')
        data['parts'].append({'file':'audio-0002.wav', 'start':first['start'] + first['duration'], 'duration':first['duration']})
        manifest.write_text(json.dumps(data), encoding='utf-8')
        target = audio_compress.compress_file(folder / first['file'])
        data['parts'][0]['file'] = target.name
        manifest.write_text(json.dumps(data), encoding='utf-8')
        self.assertTrue(all(p['available'] for p in self.client.get('/session-data').json()['parts']))
        for url in (f'/sessions/{sid}/audio/0', f'/session-audio/{sid}/0'):
            opus = self.client.get(url)
            self.assertEqual((opus.headers['content-type'], opus.content[:4]), ('audio/ogg', b'OggS'))
            ranged = self.client.get(url, headers={'Range':'bytes=10-19'})
            self.assertEqual((ranged.status_code, len(ranged.content)), (206, 10))
        self.assertEqual(self.client.get(f'/sessions/{sid}/audio/1').headers['content-type'], 'audio/wav')
        for bad in ('../escape.ogg', 'audio.ogg.tmp', 'audio.mp3'):
            data['parts'][0]['file'] = bad
            manifest.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(self.client.post('/open-session', json={'path':str(manifest)}).status_code, 400, bad)

    def finished_with_audio(self):
        import numpy as np
        self.client.post('/start', json={'backup_audio':True})
        self.wait('recording')
        self.session.backup.submit('Yo', 0, np.ones(16000, dtype=np.float32) * .25)
        self.client.post('/stop'); self.wait('finished')
        return self.session.session_id, self.session.archive_path

    def test_finishing_compresses_and_later_saves_keep_the_opus(self):
        import json
        sid, manifest = self.finished_with_audio()
        self.enqueued.assert_called_once_with(sid)
        wav = json.loads(manifest.read_text(encoding='utf-8'))['parts'][0]['file']
        self.assertEqual(container.compress_session_audio(sid)['errors'], [])
        self.session.persist()  # a later save must not bring back the deleted WAV
        part = self.client.get('/session-data').json()['parts'][0]
        self.assertTrue(part['file'].endswith('.ogg'))
        self.assertTrue(part['available'])
        self.assertFalse((manifest.parent / wav).exists())
        self.assertEqual(self.client.get(f'/sessions/{sid}/audio/0').headers['content-type'], 'audio/ogg')

    def test_background_worker_compresses_after_finishing(self):
        import json
        import time
        with patch.object(container, 'enqueue_compression', REAL_ENQUEUE):
            sid, manifest = self.finished_with_audio()
            deadline = time.time() + 15
            while sid in container.compressing and time.time() < deadline:
                time.sleep(.05)
        self.assertNotIn(sid, container.compressing)
        self.assertTrue(json.loads(manifest.read_text(encoding='utf-8'))['parts'][0]['file'].endswith('.ogg'))

    def wait_batch(self):
        import time
        deadline = time.time() + 15
        while container.compression_batch and time.time() < deadline:
            time.sleep(.05)
        self.assertIsNone(container.compression_batch)

    def test_batch_needs_nothing_when_no_wav(self):
        state = self.client.post('/audio-compression').json()
        self.assertEqual((state['sessions'], state['batch']), (0, None))

    def test_batch_compresses_old_sessions_skips_done_and_continues_after_error(self):
        import json
        good, good_manifest = self.finished_with_audio()
        self.client.post('/new-session')
        bad, bad_manifest = self.finished_with_audio()
        self.client.post('/new-session')
        estimate = self.client.get('/audio-compression').json()
        self.assertEqual(estimate['sessions'], 2)
        self.assertGreater(estimate['estimated_free'], 0)
        (bad_manifest.parent / 'audio-0001.wav').write_bytes(b'RIFF' + b'x' * 100)  # unreadable
        sent = []
        with patch.object(container, 'enqueue_compression', REAL_ENQUEUE), patch('transcriptor.container.broadcast', sent.append):
            self.assertEqual(self.client.post('/audio-compression').json()['batch']['total'], 2)
            self.assertEqual(self.client.post('/audio-compression').status_code in (200, 409), True)
            self.wait_batch()
        final = [m for m in sent if m['type'] == 'audio_batch'][-1]
        self.assertEqual((final['state'], final['failed'], final['done']), ('done', 1, 2))
        self.assertGreater(final['freed'], 0)
        self.assertTrue(json.loads(good_manifest.read_text(encoding='utf-8'))['parts'][0]['file'].endswith('.ogg'))
        self.assertTrue((bad_manifest.parent / 'audio-0001.wav').is_file())
        self.assertEqual(self.client.get('/audio-compression').json()['sessions'], 1)  # only the failed one remains

    def test_batch_excludes_a_session_being_recorded(self):
        import numpy as np
        self.client.post('/start', json={'backup_audio':True})
        self.wait('recording')
        self.session.backup.submit('Yo', 0, np.ones(16000, dtype=np.float32) * .25)
        self.assertEqual(self.client.get('/audio-compression').json()['sessions'], 0)

    def test_batch_cleans_leftover_wav_of_a_compressed_session(self):
        import json
        import shutil
        sid, manifest = self.finished_with_audio()
        wav = manifest.parent / 'audio-0001.wav'
        kept = manifest.parent / 'copia'
        shutil.copy(wav, kept)
        container.compress_session_audio(sid)
        kept.rename(wav)
        self.assertEqual(self.client.get('/audio-compression').json()['sessions'], 1)
        with patch.object(container, 'enqueue_compression', REAL_ENQUEUE):
            self.client.post('/audio-compression')
            self.wait_batch()
        self.assertFalse(wav.exists())
        self.assertTrue(json.loads(manifest.read_text(encoding='utf-8'))['parts'][0]['file'].endswith('.ogg'))

    def test_failed_compression_keeps_wav_and_notifies(self):
        import json
        from unittest.mock import patch
        sid, manifest = self.finished_with_audio()
        wav = json.loads(manifest.read_text(encoding='utf-8'))['parts'][0]['file']
        with patch('audio_compress.compress_file', side_effect=OSError('disco')), patch('transcriptor.container.broadcast') as sent:
            report = container.compress_session_audio(sid)
        self.assertEqual(len(report['errors']), 1)
        self.assertEqual(sent.call_args.args[0]['state'], 'error')
        self.assertTrue((manifest.parent / wav).is_file())
        self.assertEqual(json.loads(manifest.read_text(encoding='utf-8'))['parts'][0]['file'], wav)

    def test_delete_and_file_rename_wait_while_compressing(self):
        sid, manifest = self.finished_with_audio()
        container.compressing.add(sid)
        self.addCleanup(container.compressing.discard, sid)
        self.assertEqual(self.client.delete('/sessions/' + sid).status_code, 409)
        revision = self.client.get(f'/sessions/{sid}/editing').json()['revision']
        renamed = self.client.patch(f'/sessions/{sid}/title', json={'title':'Otro título', 'revision':revision}).json()
        self.assertIn('comprimiendo', renamed['files_warning'])
        self.assertTrue(manifest.is_file())

    def test_delete_session_sends_every_file_to_trash(self):
        import shutil
        from unittest.mock import patch
        removed = []
        def fake_trash(paths):
            removed.extend(paths)
            for path in paths:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
        self.client.post('/start', json={'backup_audio':True})
        self.wait('recording')
        sid = self.session.session_id
        self.assertEqual(self.client.delete('/sessions/' + sid).status_code, 409)  # still recording
        self.client.post('/stop'); self.wait('finished')
        folder, txt = self.session.archive_path.parent, self.session.path
        (folder / 'analysis.json').write_text('{}', encoding='utf-8')
        with patch('trash.send_to_trash', side_effect=fake_trash):
            self.assertEqual(self.client.delete('/sessions/' + sid).status_code, 200)
            self.assertEqual(self.client.delete('/sessions/' + sid).status_code, 404)
        self.assertEqual(set(removed), {folder, txt})
        self.assertFalse(folder.exists() or txt.exists())
        self.assertEqual(self.session.state, 'ready')  # the widget no longer shows it
        self.assertNotIn(sid, [r['session_id'] for r in self.client.get('/sessions').json()['sessions']])

    def test_delete_legacy_txt_session_with_its_analysis_and_edits(self):
        import shutil
        from unittest.mock import patch
        Path(container.output_dir()).mkdir(parents=True, exist_ok=True)
        txt = Path(container.output_dir()) / 'vieja.txt'
        txt.write_text('# Vieja\n\n[00:00:01] [Otros] Hola\n', encoding='utf-8')
        sid = next(r['session_id'] for r in self.client.get('/sessions').json()['sessions'] if r['title'] == 'Vieja')
        txt.with_suffix('.analysis.json').write_text('{}', encoding='utf-8')
        txt.with_suffix('.txt.edits').mkdir()
        removed = []
        def fake_trash(paths):
            removed.extend(paths)
            for path in paths: shutil.rmtree(path) if path.is_dir() else path.unlink()
        with patch('trash.send_to_trash', side_effect=fake_trash):
            self.assertEqual(self.client.delete('/sessions/' + sid).status_code, 200)
        self.assertEqual(len(removed), 3)
        self.assertFalse(txt.exists())

    def test_failed_trash_keeps_the_session(self):
        from unittest.mock import patch
        self.client.post('/start', json={}); self.wait('recording')
        self.client.post('/stop'); self.wait('finished')
        sid = self.session.session_id
        with patch('trash.send_to_trash', side_effect=OSError('en uso')):
            response = self.client.delete('/sessions/' + sid)
        self.assertEqual(response.status_code, 500)
        self.assertIn('en uso', response.json()['detail'])
        self.assertIn(sid, [r['session_id'] for r in self.client.get('/sessions').json()['sessions']])

    def test_backup_can_be_switched_during_the_session_without_losing_audio(self):
        import json
        import wave
        import numpy as np
        import settings as prefs
        self.assertTrue(self.client.post('/backup', json={'enabled':False}).json()['backup_next'] is False)
        self.client.post('/start', json={'backup_audio':False})
        self.wait('recording')
        self.assertFalse(self.client.post('/backup', json={'enabled':False}).json()['backup_active'])
        self.assertTrue(self.client.post('/backup', json={'enabled':True}).json()['backup_active'])
        self.session._backup_submit('Yo', 0, np.ones(1600, dtype=np.float32) * .25)
        self.assertFalse(self.client.post('/backup', json={'enabled':False}).json()['backup_active'])
        self.session._backup_submit('Yo', 0.5, np.ones(1600, dtype=np.float32) * .5)  # ignored while off
        self.client.post('/backup', json={'enabled':True})
        self.session._backup_submit('Otros', 1.0, np.ones(1600, dtype=np.float32) * .25)
        self.client.post('/stop'); self.wait('finished')
        data = json.loads(self.session.archive_path.read_text(encoding='utf-8'))
        self.assertTrue(data['backup_enabled'])
        with wave.open(str(self.session.archive_path.parent / data['parts'][0]['file'])) as audio:
            frames = np.frombuffer(audio.readframes(audio.getnframes()), dtype='<i2').reshape(-1, 2)
        self.assertGreater(frames[100, 0], 0)          # first stretch kept after re-enabling
        self.assertEqual(frames[8000 + 100, 0], 0)     # nothing recorded while off
        self.assertGreater(frames[16000 + 100, 1], 0)  # second stretch
        notes = [h['text'] for h in data['history'] if h['type'] == 'note']
        self.assertIn('Respaldo de audio desactivado', notes)
        self.assertIn('Respaldo de audio activado', notes)
        self.assertTrue(self.client.post('/backup', json={'enabled':True}).json()['backup_next'])
        self.assertTrue(prefs.load()['backup_audio'])

    def test_failed_backup_keeps_transcribing_and_records_warning(self):
        import json
        import numpy as np
        self.client.post('/start', json={'backup_audio':True})
        self.wait('recording')
        with patch.object(self.session.backup, '_write', side_effect=OSError('Disco lleno')):
            self.session.backup.submit('Yo', 0, np.zeros(1600, dtype=np.float32))
            deadline = time.monotonic() + 1
            while not self.session.backup.error and time.monotonic() < deadline:
                time.sleep(.01)
            self.client.post('/stop'); self.wait('finished')
        self.assertIn('Texto simulado.', self.session.path.read_text(encoding='utf-8'))
        self.assertIn('Disco lleno', json.loads(self.session.archive_path.read_text(encoding='utf-8'))['backup_error'])

    def test_opening_another_session_does_not_change_capture(self):
        from test_analysis import make_session
        old = make_session(self.root, 'b'*32)
        self.start()
        active_id, active_path = self.session.session_id, self.session.path
        response = self.client.post('/open-session', json={'path':str(old)})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['session_id'],'b'*32)
        self.assertEqual((self.session.session_id,self.session.path),(active_id,active_path))
        self.assertEqual(self.session.state,'recording')
        self.assertEqual(self.client.get('/sessions/'+'b'*32).status_code,200)
        self.assertEqual(self.client.get('/sessions/'+'b'*32+'/audio/0').status_code,409)

    def test_preparation_remembers_template_and_clears_context_after_start(self):
        self.assertEqual(self.client.post('/preparation',json={'title':'Entrevista','context':'José',
                         'template':'interview','backup_audio':False}).status_code,200)
        self.client.post('/start',json={}); self.wait('recording')
        self.assertEqual((self.session.title,self.session.context,self.session.template),('Entrevista','José','interview'))
        self.assertEqual(self.client.post('/preparation',json={}).status_code,409)
        self.assertEqual(self.client.get('/preparation').json()['context'],'')
        self.assertEqual(self.client.get('/preparation').json()['template'],'interview')

    def test_automatic_analysis_only_after_finalization(self):
        calls = []
        queue = SimpleNamespace(enqueue=lambda *args,**kw:calls.append((args,kw)),start=lambda:None)
        with patch('transcriptor.container.analysis_config',return_value={'automatic':True}), patch('transcriptor.container.get_analysis_queue',return_value=queue):
            self.start(); self.client.post('/pause'); self.wait('paused')
            self.assertFalse(calls)
            self.client.post('/resume'); self.wait('recording')
            self.client.post('/stop'); self.wait('finished')
            self.assertEqual(len(calls),1)
            self.assertTrue(calls[0][1]['automatic'])
            path = self.session.archive_path
            self.client.post('/open-session',json={'path':str(path)})
            self.assertEqual(len(calls),1)

    def test_analysis_settings_never_return_or_persist_the_key(self):
        from test_analysis import Credentials
        credentials = Credentials()
        with patch('transcriptor.container.credentials',credentials):
            response = self.client.post('/analysis-settings',json={'base_url':'http://127.0.0.1:9999/v1',
                                        'model':'fake','api_key':'synthetic-secret','automatic':True})
            self.assertEqual(response.status_code,200)
            self.assertTrue(response.json()['has_key'])
            self.assertNotIn('synthetic-secret',response.text)
            self.assertNotIn('synthetic-secret',container.settings.PATH.read_text(encoding='utf-8'))
            self.assertNotIn('synthetic-secret',self.client.get('/settings').text)
            self.assertNotIn('synthetic-secret',self.client.get('/analysis-settings').text)

    def test_saved_mappings_only_affect_the_next_session(self):
        mapping=self.root/'rules.tsv'
        mapping.write_text('si go\tPrimera\tword\tnocase\n',encoding='utf-8')
        container.settings.save({'dict_paths':str(mapping)})
        self.engine.transcribe=lambda *a,**kw:'si go'
        self.start()
        self.assertIn('Primera',self.engine.hotwords)
        info=self.client.get('/dictionary/mappings').json()['files'][0]
        result=self.client.patch('/dictionary/mappings/'+info['id']+'/rules/1',json={
            'revision':info['revision'],'source':'si go','target':'Segunda','mode':'word','case':'nocase'})
        self.assertEqual(result.status_code,200)
        self.assertEqual(self.client.post('/dictionary/mappings/preview',json={'text':'si go'}).json()['text'],'Segunda')
        self.assertIn('Primera',self.engine.hotwords)
        self.client.post('/stop');self.wait('finished')
        first=self.session.path.read_text(encoding='utf-8')
        self.assertIn('Primera',first);self.assertNotIn('Segunda',first)
        self.client.post('/new-session');self.start()
        self.assertIn('Segunda',self.engine.hotwords)
        self.client.post('/stop');self.wait('finished')
        self.assertIn('Segunda',self.session.path.read_text(encoding='utf-8'))

    def test_show_manager_route_validation(self):
        fake = SimpleNamespace(show_manager=Mock())
        with patch.object(container, 'desktop', fake):
            self.assertEqual(self.client.post('/show-manager').json(), {'native':True, 'url':'/manager'})
            fake.show_manager.assert_called_with(None)
            r = self.client.post('/show-manager', json={'route':'#/diccionario/mappings'})
            self.assertEqual(r.json()['url'], '/manager#/diccionario/mappings')
            fake.show_manager.assert_called_with('#/diccionario/mappings')
            fake.show_manager.reset_mock()
            for route in ('#/reuniones";alert(1)//', 'javascript:alert(1)', '#/Dictados', '#/' + 'a' * 121, '/manager'):
                with self.subTest(route=route):
                    self.assertEqual(self.client.post('/show-manager', json={'route':route}).status_code, 422)
            fake.show_manager.assert_not_called()

    def test_discretion_survives_new_session_and_reconnect(self):
        self.client.post('/discretion', json={'enabled':True})
        self.addCleanup(lambda: self.client.post('/discretion', json={'enabled':False}))
        self.start(); self.client.post('/stop'); self.wait('finished')
        self.client.post('/new-session')
        with self.client.websocket_connect('/ws') as ws:
            self.assertTrue(ws.receive_json()['discreet'])

    def test_probe_released_before_start_and_source_changes(self):
        events = []
        with patch.object(container.probe, 'stop', side_effect=lambda: events.append('stop')):
            self.client.post('/source', json={'source':'Yo', 'enabled':True})
            self.client.post('/start', json={})
        self.wait('recording')
        self.assertEqual(events, ['stop','stop'])
        self.assertEqual(self.client.post('/probe/start').status_code, 409)


if __name__ == '__main__':
    unittest.main()
