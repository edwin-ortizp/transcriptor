"""Dictation cycle, history and paste decisions, with doubles for microphone, engine and Win32."""
import json
import os
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

import audio
import dictation
import paste
from dictation_store import DictationStore


class FakeRecorder:
    def __init__(self, mic):
        self.mic = mic

    def __enter__(self):
        if self.mic.fail:
            raise RuntimeError('dispositivo ocupado')
        return self

    def __exit__(self, *exc):
        return False

    def record(self, numframes):
        self.mic.reads += 1
        if self.mic.limit is not None and self.mic.reads > self.mic.limit:
            time.sleep(0.005)
            return np.zeros((0, 1), dtype=np.float32)
        time.sleep(0.001)
        return np.full((numframes, 1), self.mic.amplitude, dtype=np.float32)


class FakeMic:
    def __init__(self, fail=False, limit=None, name='Logitech BRIO', amplitude=0.1):
        self.fail, self.limit, self.reads, self.name, self.amplitude = fail, limit, 0, name, amplitude

    def recorder(self, samplerate):
        return FakeRecorder(self)


class FakeEngine:
    def __init__(self, text='hola mundo', chunk=(3.0, 12.0), fail=None):
        self.chunk, self.text, self.fail = chunk, text, fail
        self.vad_filter, self.hotwords = False, 'previo'
        self.live_ok = True
        self.calls, self.fast_calls = [], []

    def transcribe(self, block, language=None, prompt=None, fast=False):
        if fast:
            self.fast_calls.append(len(block))
            return 'vista previa'
        self.calls.append((len(block), language, self.vad_filter, self.hotwords))
        if self.fail:
            raise self.fail
        return self.text


class FakeFixes:
    def apply(self, text):
        return text.replace('si go', 'Siigo')

    def hotwords(self, extra=()):
        return 'Siigo'


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class Harness:
    def __init__(self, engine=None, mic=None, settings=None, deliver_result='cursor', deliver_error=None,
                 max_seconds=dictation.MAX_SECONDS, clock=None, model_label=None, speech=None):
        self.folder = tempfile.TemporaryDirectory()
        self.store = DictationStore(lambda: self.folder.name)
        self.engine = engine or FakeEngine()
        self.mic = mic or FakeMic()
        self.events, self.recording_flags, self.sounds = [], [], []
        self.config = {'dictation_enabled': True, 'dictation_paste': 'cursor', 'language': 'es', 'live_partials': True,
                       'dictation_language': '', 'model': 'multi_turbo', 'mic_id': ''}
        self.config.update(settings or {})
        self.deliver = Mock(return_value=deliver_result, side_effect=deliver_error)
        self.controller = dictation.DictationController(
            open_mic=lambda mic_id: self.mic, get_engine=lambda: self.engine, gpu_lock=threading.Lock(),
            corrections=FakeFixes, store=self.store, deliver=self.deliver, emit=self.events.append,
            settings_load=lambda: dict(self.config), foreground_app=lambda: 'OUTLOOK.EXE',
            on_recording=self.recording_flags.append, sound=self.sounds.append,
            clock=clock or time.monotonic, max_seconds=max_seconds,
            **({'model_label': model_label} if model_label else {}), **({'speech': speech} if speech else {}))

    def close(self):
        self.folder.cleanup()

    def wait_idle(self, timeout=3):
        deadline = time.monotonic() + timeout
        while self.controller.busy() and time.monotonic() < deadline:
            time.sleep(0.01)
        if self.controller.worker:
            self.controller.worker.join(timeout)
        return not self.controller.busy()

    def states(self):
        return [e['state'] for e in self.events]

    def wait_reads(self, count=5):
        deadline = time.monotonic() + 2
        while self.mic.reads < count and time.monotonic() < deadline:
            time.sleep(0.005)


class SplitTest(unittest.TestCase):
    def test_blocks_respect_limit_and_keep_every_sample(self):
        rng = np.random.default_rng(1)
        samples = rng.normal(0, 0.1, audio.TARGET_RATE * 31).astype(np.float32)
        blocks = dictation.split(samples, 12)
        self.assertTrue(all(len(b) <= 12 * audio.TARGET_RATE for b in blocks))
        self.assertEqual(sum(len(b) for b in blocks), len(samples))
        np.testing.assert_array_equal(np.concatenate(blocks), samples)

    def test_short_and_empty_audio(self):
        self.assertEqual(len(dictation.split(np.zeros(100, dtype=np.float32), 12)), 1)
        self.assertEqual(dictation.split(np.zeros(0, dtype=np.float32), 12), [])


class ControllerTest(unittest.TestCase):
    def setUp(self):
        self.h = Harness()
        self.addCleanup(self.h.close)

    def test_toggle_records_transcribes_saves_and_pastes(self):
        self.h.engine.text = 'reunión con si go'
        self.assertEqual(self.h.controller.toggle(), 'recording')
        self.h.wait_reads()
        self.assertEqual(self.h.controller.toggle(), 'transcribing')
        self.assertTrue(self.h.wait_idle())
        self.h.deliver.assert_called_once_with('reunión con Siigo', 'cursor')
        self.assertEqual(self.h.events[-1]['state'], 'done')
        self.assertEqual(self.h.events[-1]['message'], 'Listo')
        saved = self.h.store.list()['items']
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]['text'], 'reunión con Siigo')
        self.assertEqual(saved[0]['pasted'], 'cursor')
        self.assertEqual(saved[0]['target_app'], 'OUTLOOK.EXE')
        self.assertEqual(saved[0]['language'], 'es')
        self.assertEqual(saved[0]['mic'], 'Logitech BRIO')  # shown in Dictados (CHG-011)
        self.assertEqual(self.h.recording_flags[0], True)
        self.assertFalse(self.h.recording_flags[-1])
        self.assertEqual(self.h.sounds, ['start', 'stop'])

    def test_engine_state_is_restored_and_hotwords_used(self):
        self.h.controller.toggle(); self.h.wait_reads(); self.h.controller.toggle(); self.h.wait_idle()
        _, language, vad, hotwords = self.h.engine.calls[0]
        self.assertTrue(vad)
        self.assertEqual(hotwords, 'Siigo')
        self.assertFalse(self.h.engine.vad_filter)
        self.assertEqual(self.h.engine.hotwords, 'previo')

    def test_cancel_discards_without_transcribing(self):
        self.h.controller.toggle(); self.h.wait_reads()
        self.assertEqual(self.h.controller.cancel(), 'idle')
        self.assertFalse(self.h.controller.busy())
        self.assertEqual(self.h.engine.calls, [])
        self.h.deliver.assert_not_called()
        self.assertEqual(self.h.store.list()['total'], 0)
        self.assertEqual(self.h.events[-1]['state'], 'cancelled')
        self.assertFalse(self.h.recording_flags[-1])

    def test_cancel_only_while_recording(self):
        self.assertEqual(self.h.controller.cancel(), 'idle')
        self.assertEqual(self.h.events, [])

    def test_empty_result_does_not_paste_or_save(self):
        self.h.engine.text = '   '
        self.h.controller.toggle(); self.h.wait_reads(); self.h.controller.toggle(); self.h.wait_idle()
        self.h.deliver.assert_not_called()
        self.assertEqual(self.h.store.list()['total'], 0)
        self.assertEqual(self.h.events[-1]['message'], 'No se detectó voz')

    def test_microphone_failure_returns_to_idle(self):
        self.h.mic.fail = True
        self.assertEqual(self.h.controller.toggle(), 'idle')
        self.assertFalse(self.h.controller.busy())
        self.assertIn('No se pudo abrir el micrófono', self.h.events[-1]['message'])

    def test_engine_failure_reports_and_returns_to_idle(self):
        self.h.engine.fail = RuntimeError('sin memoria')
        self.h.controller.toggle(); self.h.wait_reads(); self.h.controller.toggle(); self.h.wait_idle()
        self.assertEqual(self.h.events[-1]['state'], 'error')
        self.assertIn('sin memoria', self.h.events[-1]['message'])
        self.h.deliver.assert_not_called()

    def test_toggle_while_transcribing_does_not_start_again(self):
        gate = threading.Event()
        original = self.h.engine.transcribe
        def slow(*args, **kwargs):
            gate.wait(2)
            return original(*args, **kwargs)
        self.h.engine.transcribe = slow
        self.h.controller.toggle(); self.h.wait_reads(); self.h.controller.toggle()
        self.assertEqual(self.h.controller.toggle(), 'transcribing')
        self.assertEqual(self.h.events[-1]['message'], 'Transcribiendo…')
        gate.set(); self.h.wait_idle()
        self.assertEqual(self.h.mic.reads > 0, True)

    def test_copied_when_paste_not_possible(self):
        h = Harness(deliver_result='copied'); self.addCleanup(h.close)
        h.controller.toggle(); h.wait_reads(); h.controller.toggle(); h.wait_idle()
        self.assertEqual(h.events[-1]['message'], 'Copiado; pega con Ctrl+V')
        self.assertEqual(h.store.list()['items'][0]['pasted'], 'copied')

    def test_clipboard_mode_is_passed_through(self):
        h = Harness(settings={'dictation_paste': 'clipboard'}, deliver_result='clipboard'); self.addCleanup(h.close)
        h.controller.toggle(); h.wait_reads(); h.controller.toggle(); h.wait_idle()
        h.deliver.assert_called_once_with('hola mundo', 'clipboard')

    def test_disabled_does_nothing(self):
        h = Harness(settings={'dictation_enabled': False}); self.addCleanup(h.close)
        self.assertEqual(h.controller.toggle(), 'idle')
        self.assertEqual(h.mic.reads, 0)

    def test_limit_finishes_automatically(self):
        clock = Clock()
        h = Harness(clock=clock, max_seconds=5); self.addCleanup(h.close)
        h.controller.toggle(); h.wait_reads(3)
        clock.now = 6
        self.assertTrue(h.wait_idle())
        self.assertIn('Se alcanzó el límite de 10 minutos', [e['message'] for e in h.events])
        self.assertEqual(h.events[-1]['state'], 'done')

    def test_language_rules(self):
        c = self.h.controller
        self.assertEqual(c.language({'dictation_language': 'en', 'language': 'es'}, 'multi_turbo'), 'en')
        self.assertEqual(c.language({'dictation_language': '', 'language': 'es'}, 'multi_turbo'), 'es')
        self.assertEqual(c.language({'dictation_language': 'es', 'language': 'es'}, 'base.en'), 'en')

    def test_repaste_last(self):
        self.assertIsNone(self.h.controller.repaste_last())
        self.assertIn('Aún no hay', self.h.events[-1]['message'])
        self.h.store.save('texto anterior', 2.0)
        self.assertEqual(self.h.controller.repaste_last(), 'cursor')
        self.h.deliver.assert_called_with('texto anterior', 'cursor')

    def test_transcribe_splits_long_audio_by_engine_chunk(self):
        samples = np.random.default_rng(2).normal(0, .1, audio.TARGET_RATE * 30).astype(np.float32)
        self.h.engine.text = 'parte'
        self.assertEqual(self.h.controller.transcribe(samples, 'es'), 'parte parte parte')
        self.assertTrue(all(n <= 12 * audio.TARGET_RATE for n, *_ in self.h.engine.calls))


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.now = datetime(2026, 12, 9, 10, 0, 0)
        self.store = DictationStore(lambda: self.folder.name, now=lambda: self.now)

    def add(self, text, minutes):
        self.now = datetime(2026, 12, 9, 10, 0, 0) + timedelta(minutes=minutes)
        return self.store.save(text, 1.5)

    def test_mic_is_saved_and_old_records_still_list(self):
        record = self.store.save('Con micrófono', 2, model='multi_turbo', mic='BRIO 4K')
        self.assertEqual(self.store.get(record['id'])['mic'], 'BRIO 4K')
        old = self.add('Dictado viejo', 3)
        path = Path(self.folder.name) / 'dictados' / f"{old['id']}.json"
        data = json.loads(path.read_text(encoding='utf-8')); data.pop('mic'); path.write_text(json.dumps(data), encoding='utf-8')
        items = {r['text']: r for r in self.store.list()['items']}
        self.assertNotIn('mic', items['Dictado viejo'])
        self.assertEqual(items['Con micrófono']['mic'], 'BRIO 4K')

    def test_save_list_search_and_page(self):
        self.add('Reunión del jueves', 0)
        self.add('Revisar el informe', 1)
        self.add('reunion con el cliente', 2)
        listing = self.store.list()
        self.assertEqual([r['text'] for r in listing['items']],
                         ['reunion con el cliente', 'Revisar el informe', 'Reunión del jueves'])
        self.assertEqual(self.store.list('REUNIÓN')['total'], 2)
        self.assertEqual(self.store.list('reunion')['total'], 2)
        self.assertEqual(self.store.list('nada')['items'], [])
        paged = self.store.list(size=2, page=1)
        self.assertEqual([r['text'] for r in paged['items']], ['Reunión del jueves'])

    def test_ids_are_unique_within_the_same_millisecond(self):
        first, second = self.store.save('a', 1), self.store.save('b', 1)
        self.assertNotEqual(first['id'], second['id'])

    def test_update_and_last_text(self):
        record = self.add('uno', 0)
        self.store.update(record['id'], pasted='copied')
        self.assertEqual(self.store.get(record['id'])['pasted'], 'copied')
        fresh = DictationStore(lambda: self.folder.name)
        self.assertEqual(fresh.last_text, 'uno')

    def test_delete_uses_remover_and_rejects_foreign_ids(self):
        record = self.add('borrar', 0)
        removed = []
        def remover(paths):
            removed.extend(paths)
            for p in paths:
                os.remove(p)
        self.store.delete(record['id'], remover)
        self.assertEqual(Path(removed[0]).name, record['id'] + '.json')
        self.assertEqual(self.store.list()['total'], 0)
        for bad in ('../settings', '2026-12-09_100000-000/../x', 'otra cosa', record['id']):
            with self.subTest(bad=bad), self.assertRaises(KeyError):
                self.store.delete(bad, remover)

    def test_ignores_corrupt_files(self):
        self.add('válido', 0)
        (Path(self.folder.name) / 'dictados' / '2026-01-01_000000-000.json').write_text('{roto', encoding='utf-8')
        self.assertEqual(self.store.list()['total'], 1)


class FakeWin:
    def __init__(self, pid=1234, held=0, sent=4, clipboard_error=None):
        self.pid, self.held, self.sent, self.clipboard_error = pid, held, sent, clipboard_error
        self.clipboard, self.sends = None, 0

    def set_clipboard(self, text):
        if self.clipboard_error:
            raise self.clipboard_error
        self.clipboard = text

    def foreground_pid(self):
        return self.pid

    def key_down(self, vk):
        if self.held:
            self.held -= 1
            return True
        return False

    def send_ctrl_v(self):
        self.sends += 1
        return self.sent


class PasteTest(unittest.TestCase):
    def test_pastes_into_other_window(self):
        win = FakeWin()
        self.assertEqual(paste.deliver('hola', 'cursor', api=win, sleep=lambda s: None), 'cursor')
        self.assertEqual(win.clipboard, 'hola')
        self.assertEqual(win.sends, 1)

    def test_clipboard_mode_never_sends_keys(self):
        win = FakeWin()
        self.assertEqual(paste.deliver('hola', 'clipboard', api=win), 'clipboard')
        self.assertEqual(win.sends, 0)
        self.assertEqual(win.clipboard, 'hola')

    def test_own_window_or_no_window_only_copies(self):
        for pid in (os.getpid(), None):
            win = FakeWin(pid=pid)
            self.assertEqual(paste.deliver('hola', 'cursor', api=win), 'copied')
            self.assertEqual(win.sends, 0)

    def test_waits_for_modifiers_and_gives_up(self):
        win = FakeWin(held=3)
        self.assertEqual(paste.deliver('hola', 'cursor', api=win, sleep=lambda s: None), 'cursor')
        stuck = FakeWin(held=10**9)
        self.assertEqual(paste.deliver('hola', 'cursor', api=stuck, wait=0.01, sleep=lambda s: None), 'copied')
        self.assertEqual(stuck.sends, 0)

    def test_blocked_send_input_reports_copied(self):
        self.assertEqual(paste.deliver('hola', 'cursor', api=FakeWin(sent=0), sleep=lambda s: None), 'copied')

    def test_clipboard_error_propagates(self):
        with self.assertRaises(OSError):
            paste.deliver('hola', 'cursor', api=FakeWin(clipboard_error=OSError('ocupado')))


class LiveFeedbackTest(unittest.TestCase):
    """CHG-006: level, microphone name, silence warning and preview text in the indicator."""
    def run_dictation(self, h, wait=0.0, reads=5):
        h.controller.toggle(); h.wait_reads(reads)
        time.sleep(wait)
        h.controller.toggle(); h.wait_idle()
        return [e for e in h.events if e['state'] == 'recording']

    def test_first_event_names_microphone_and_updates_carry_level(self):
        h = Harness(); self.addCleanup(h.close)
        recording = self.run_dictation(h, reads=20)
        self.assertTrue(recording[0]['start'])
        self.assertEqual(recording[0]['mic'], 'Logitech BRIO')
        self.assertEqual(recording[0]['model'], 'multi_turbo')  # without a label lookup, the id
        levels = [e['level'] for e in recording if 'level' in e]
        self.assertGreater(max(levels), 0.5)
        self.assertTrue(all(0 <= v <= 1 for v in levels))

    def test_first_event_names_the_model_in_use(self):
        """CHG-007: the indicator shows the saved model, the one this dictation transcribes with."""
        labels = {'multi_turbo': 'Whisper large-v3-turbo'}
        h = Harness(model_label=labels.get); self.addCleanup(h.close)
        self.assertEqual(self.run_dictation(h)[0]['model'], 'Whisper large-v3-turbo')
        broken = Harness(model_label=Mock(side_effect=OSError('disco'))); self.addCleanup(broken.close)
        self.assertEqual(self.run_dictation(broken)[0]['model'], 'multi_turbo')

    def test_silence_warning_appears_and_clears(self):
        clock = Clock()
        h = Harness(mic=FakeMic(amplitude=0.0), clock=clock); self.addCleanup(h.close)
        h.controller.toggle(); h.wait_reads(3)
        clock.now = 4; h.wait_reads(h.mic.reads + 3)
        h.mic.amplitude = 0.2; clock.now = 5; h.wait_reads(h.mic.reads + 3)
        h.controller.toggle(); h.wait_idle()
        warnings = [e['warning'] for e in h.events if 'warning' in e]
        self.assertEqual(warnings[0], 'No llega sonido de Logitech BRIO. ¿Es el correcto?')
        self.assertIsNone(warnings[-1])

    def test_preview_text_with_live_engine_does_not_change_final(self):
        h = Harness(mic=FakeMic(limit=30)); self.addCleanup(h.close)  # 3 s of audio: one final block
        with patch('dictation.PARTIAL_EVERY', 0.02):
            recording = self.run_dictation(h, wait=0.3, reads=20)
        self.assertIn('vista previa', [e.get('partial') for e in recording])
        self.assertTrue(all(n <= 12 * audio.TARGET_RATE for n in h.engine.fast_calls))
        h.deliver.assert_called_once_with('hola mundo', 'cursor')

    def test_no_preview_on_cpu_whisper_or_when_disabled(self):
        for engine_live, setting, note in ((False, True, True), (True, False, False)):
            with self.subTest(engine_live=engine_live, setting=setting):
                engine = FakeEngine(); engine.live_ok = engine_live
                h = Harness(engine=engine, settings={'live_partials': setting}); self.addCleanup(h.close)
                with patch('dictation.PARTIAL_EVERY', 0.02):
                    recording = self.run_dictation(h, wait=0.2, reads=20)
                self.assertEqual(engine.fast_calls, [])
                notes = [e.get('partial_note') for e in recording if e.get('partial_note')]
                self.assertEqual(bool(notes), note)

    def test_preview_skips_when_engine_is_busy(self):
        h = Harness(); self.addCleanup(h.close)
        lock = h.controller.gpu_lock
        with patch('dictation.PARTIAL_EVERY', 0.02):
            h.controller.toggle(); h.wait_reads(20)
            lock.acquire()  # a meeting is using the engine
            try:
                before = len(h.engine.fast_calls)
                time.sleep(0.2)
                self.assertEqual(len(h.engine.fast_calls), before)
            finally:
                lock.release()
            h.controller.toggle(); h.wait_idle()
        h.deliver.assert_called_once()


class RoutesTest(unittest.TestCase):
    def setUp(self):
        import app
        from transcriptor import container
        from fastapi.testclient import TestClient
        self.app = app
        self.core = container
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        for target, value in (('settings.PATH', root / 'settings.json'),
                              ('transcriptor.container.dictation_store', DictationStore(lambda: root))):
            patcher = patch(target, value)
            patcher.start(); self.addCleanup(patcher.stop)
        self.registered = []
        self.busy = set()
        def register(name, spec, callback, allow_bare=False):
            if spec in self.busy:
                raise container.hotkey.HotkeyBusy(spec)
            self.registered.append((name, spec))
        for target, value in (('transcriptor.container.hotkeys.register', register), ('transcriptor.container.hotkeys.unregister', Mock()),
                              ('transcriptor.container.hotkeys.available', lambda: True)):
            patcher = patch(target, value)
            patcher.start(); self.addCleanup(patcher.stop)
        self.client = TestClient(app.app)

    def test_settings_roundtrip_and_hotkey_registration(self):
        state = self.client.get('/dictation-settings').json()
        self.assertEqual((state['hotkey'], state['hotkey_label'], state['paste']), ('ctrl+d', 'Ctrl+D', 'cursor'))
        with patch('transcriptor.container.broadcast') as sent:
            saved = self.client.post('/dictation-settings', json={'hotkey': 'Alt+Ctrl+Space', 'paste': 'clipboard',
                                                                  'sounds': False, 'language': 'en'})
        sent.assert_any_call({'type': 'settings_changed'})  # other windows reload Ajustes (CHG-013)
        self.assertEqual(saved.status_code, 200, saved.text)
        body = saved.json()
        self.assertEqual((body['hotkey'], body['hotkey_label'], body['paste'], body['sounds'], body['language']),
                         ('ctrl+alt+space', 'Ctrl+Alt+Espacio', 'clipboard', False, 'en'))
        self.assertIn(('dictate', 'ctrl+alt+space'), self.registered)
        self.assertIn(('repaste', 'ctrl+alt+v'), self.registered)

    def test_busy_hotkey_is_rejected_and_previous_kept(self):
        self.busy.add('ctrl+shift+d')
        response = self.client.post('/dictation-settings', json={'hotkey': 'ctrl+shift+d'})
        self.assertEqual(response.status_code, 409)
        self.assertIn('Ctrl+Shift+D', response.json()['detail'])
        self.assertEqual(self.client.get('/dictation-settings').json()['hotkey'], 'ctrl+d')

    def test_invalid_values_are_rejected(self):
        for body in ({'hotkey': 'd'}, {'hotkey': 'ctrl+alt+v'}, {'paste': 'teclado'}, {'language': 'fr'}):
            with self.subTest(body=body):
                self.assertEqual(self.client.post('/dictation-settings', json=body).status_code, 422)

    def test_list_search_and_delete(self):
        store = self.core.dictation_store
        first = store.save('Hola Juan', 1)
        store.save('Informe de ventas', 2, model='multi_turbo')
        listing = self.client.get('/dictations').json()
        self.assertEqual(listing['total'], 2)
        labels = {i['text']: i['model_label'] for i in listing['items']}
        self.assertEqual(labels['Hola Juan'], None)  # old dictations without a model show «—»
        self.assertTrue(labels['Informe de ventas'])
        found = self.client.get('/dictations', params={'q': 'juan'}).json()
        self.assertEqual([i['text'] for i in found['items']], ['Hola Juan'])
        with patch('trash.send_to_trash', side_effect=lambda paths: [os.remove(p) for p in paths]):
            self.assertEqual(self.client.delete(f"/dictations/{first['id']}").status_code, 200)
            self.assertEqual(self.client.delete(f"/dictations/{first['id']}").status_code, 404)
            self.assertEqual(self.client.delete('/dictations/..%2Fsettings').status_code, 404)
        self.assertEqual(self.client.get('/dictations').json()['total'], 1)

    def test_toggle_route_calls_controller(self):
        with patch.object(self.core.dictation, 'toggle', return_value='recording') as toggle:
            self.assertEqual(self.client.post('/dictation/toggle').json(), {'state': 'recording'})
        toggle.assert_called_once()


if __name__ == '__main__':
    unittest.main()


class ShortLabelTest(unittest.TestCase):
    def test_notes_are_dropped_for_the_tiny_line(self):
        import models
        catalog = {'a': {'label': 'Parakeet TDT v3 (rápido)'}, 'b': {'label': 'SpeechPulse · large-v3-turbo'},
                   'c': {'label': 'Whisper large-v3-turbo (descargar ~1.550 MB) — más preciso'}}
        with patch('models.resolve', catalog.get):
            self.assertEqual([models.short_label(k) for k in ('a', 'b', 'c', 'zz', None)],
                             ['Parakeet TDT v3', 'SpeechPulse · large-v3-turbo', 'Whisper large-v3-turbo', 'zz', ''])


class ModelSettingTest(unittest.TestCase):
    """CHG-007: choosing a model in ⚙ saves it, so dictation uses the one the widget shows."""
    def setUp(self):
        import app
        from fastapi.testclient import TestClient
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        catalog = {'multi_turbo': {'id': 'multi_turbo', 'label': 'Whisper turbo'},
                   'dl:parakeet': {'id': 'dl:parakeet', 'label': 'Parakeet (descargar)', 'download': 'parakeet'}}
        for target, value in (('settings.PATH', Path(self.tmp.name) / 'settings.json'),
                              ('transcriptor.container.models.resolve', catalog.get)):
            patcher = patch(target, value)
            patcher.start(); self.addCleanup(patcher.stop)
        self.client = TestClient(app.app)

    def test_available_model_is_saved(self):
        import settings
        response = self.client.post('/settings', json={'model': 'multi_turbo'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(settings.load()['model'], 'multi_turbo')

    def test_missing_or_pending_download_is_rejected(self):
        import settings
        before = settings.load()['model']
        for model in ('no_existe', 'dl:parakeet'):
            response = self.client.post('/settings', json={'model': model})
            self.assertEqual(response.status_code, 422, model)
            self.assertIn('descárgalo', response.json()['detail'])
        self.assertEqual(settings.load()['model'], before)


class SilenceSavingTest(unittest.TestCase):
    """CHG-008: pauses do not cost transcriptions."""
    def run_dictation(self, h, wait=0.3):
        with patch('dictation.PARTIAL_EVERY', 0.02):
            h.controller.toggle(); h.wait_reads(20)
            time.sleep(wait)
            h.controller.toggle(); h.wait_idle()

    def test_preview_skipped_when_new_audio_has_no_voice(self):
        h = Harness(mic=FakeMic(limit=30), speech=lambda samples: samples[:0]); self.addCleanup(h.close)
        self.run_dictation(h)
        self.assertEqual(h.engine.fast_calls, [])
        h.deliver.assert_called_once_with('hola mundo', 'cursor')  # Whisper trims on its own: not gated

    def test_preview_runs_when_detector_hears_voice(self):
        h = Harness(mic=FakeMic(limit=30), speech=lambda samples: samples); self.addCleanup(h.close)
        self.run_dictation(h)
        self.assertTrue(h.engine.fast_calls)

    def test_without_detector_only_absolute_silence_is_skipped(self):
        silent = Harness(mic=FakeMic(amplitude=0.0, limit=30), speech=lambda samples: None)
        self.addCleanup(silent.close)
        self.run_dictation(silent)
        self.assertEqual(silent.engine.fast_calls, [])
        failing = Harness(mic=FakeMic(limit=30), speech=Mock(side_effect=RuntimeError('onnx')))
        self.addCleanup(failing.close)
        self.run_dictation(failing)
        self.assertTrue(failing.engine.fast_calls)

    def test_engine_without_own_trimming_gets_only_voice(self):
        engine = FakeEngine(); engine.vad_filter = None  # like Parakeet
        h = Harness(engine=engine, speech=lambda samples: samples[:audio.TARGET_RATE]); self.addCleanup(h.close)
        text = h.controller.transcribe(np.ones(5 * audio.TARGET_RATE, dtype=np.float32), 'es')
        self.assertEqual(text, 'hola mundo')
        self.assertEqual([call[0] for call in engine.calls], [audio.TARGET_RATE])

    def test_engine_without_trimming_and_no_voice_is_not_called(self):
        engine = FakeEngine(); engine.vad_filter = None
        h = Harness(engine=engine, speech=lambda samples: samples[:0]); self.addCleanup(h.close)
        self.assertEqual(h.controller.transcribe(np.ones(audio.TARGET_RATE, dtype=np.float32), 'es'), '')
        self.assertEqual(engine.calls, [])

    def test_whisper_final_text_is_not_pretrimmed(self):
        speech = Mock(return_value=np.zeros(0, dtype=np.float32))
        h = Harness(speech=speech); self.addCleanup(h.close)
        h.controller.transcribe(np.ones(audio.TARGET_RATE, dtype=np.float32), 'es')
        speech.assert_not_called()
        self.assertEqual(len(h.engine.calls), 1)


class SpeechOnlyTest(unittest.TestCase):
    def test_joins_voice_stretches_and_reports_unavailable(self):
        from speech_detection import SpeechDetector
        samples = np.arange(10, dtype=np.float32)
        detector = SpeechDetector()
        with patch('faster_whisper.vad.get_speech_timestamps',
                   return_value=[{'start': 1, 'end': 3}, {'start': 6, 'end': 8}]):
            self.assertEqual(detector.speech_only(samples).tolist(), [1, 2, 6, 7])
            self.assertTrue(detector.contains_speech(samples))
        with patch('faster_whisper.vad.get_speech_timestamps', return_value=[]):
            self.assertEqual(len(detector.speech_only(samples)), 0)
            self.assertFalse(detector.contains_speech(samples))
        detector.error = 'sin onnx'
        self.assertIsNone(detector.speech_only(samples))
        self.assertIsNone(detector.contains_speech(samples))

    def test_real_silero_finds_no_voice_in_silence(self):
        from speech_detection import SpeechDetector
        result = SpeechDetector().speech_only(np.zeros(2 * audio.TARGET_RATE, dtype=np.float32))
        if result is None:
            self.skipTest('Silero no disponible')
        self.assertEqual(len(result), 0)
