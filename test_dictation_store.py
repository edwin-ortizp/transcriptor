"""CHG-005: dictation audio saved before transcribing, Opus compression, retention and retranscription."""
import json
import tempfile
import threading
import unittest
import wave
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

import audio_compress
import dictation
from dictation_store import DictationStore
from test_dictation import FakeEngine, FakeMic, Harness


def voice(seconds=3.0):
    times = np.arange(int(seconds * 16000)) / 16000
    return (np.sin(2 * np.pi * 220 * times) * .3).astype(np.float32)


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.now = datetime(2026, 12, 9, 10, 0, 0)
        self.store = DictationStore(lambda: self.root, now=lambda: self.now)
        self.folder = self.root / 'dictados'

    def record_with_audio(self, text='hola', seconds=3.0, minutes=0):
        self.now = datetime(2026, 12, 9, 10, 0, 0) + timedelta(minutes=minutes)
        record = self.store.create(seconds)
        self.store.save_audio(record['id'], voice(seconds))
        return self.store.update(record['id'], text=text, status='done')


class AudioStoreTest(Base):
    def test_wav_is_mono_16k_and_referenced(self):
        record = self.record_with_audio()
        path = self.store.audio_path(record['id'])
        self.assertEqual(path.suffix, '.wav')
        with wave.open(str(path)) as source:
            self.assertEqual((source.getnchannels(), source.getframerate(), source.getsampwidth()), (1, 16000, 2))
            self.assertAlmostEqual(source.getnframes() / 16000, 3.0, places=2)
        self.assertEqual(self.store.get(record['id'])['audio'], path.name)

    def test_compress_replaces_wav_with_verified_mono_opus(self):
        record = self.record_with_audio(seconds=10)
        wav_size = self.store.audio_path(record['id']).stat().st_size
        target = self.store.compress(record['id'])
        self.assertEqual(target.suffix, '.ogg')
        self.assertFalse((self.folder / f"{record['id']}.wav").exists())
        self.assertEqual(self.store.get(record['id'])['audio'], target.name)
        audio_compress.verify(target, 10, channels=1)
        self.assertLess(target.stat().st_size, wav_size / 8)
        # 16 kbps: about 20 KB for 10 s (120 KB per minute), with container overhead.
        self.assertLess(target.stat().st_size * 8 / 10 / 1000, 22)
        samples = dictation.read_audio(target)
        self.assertAlmostEqual(len(samples) / 16000, 10, delta=.1)

    def test_compression_failure_keeps_wav(self):
        record = self.record_with_audio()
        with self.assertRaises(audio_compress.CompressionError):
            self.store.compress(record['id'], verifier=Mock(side_effect=audio_compress.CompressionError('mal')))
        self.assertEqual(self.store.audio_path(record['id']).suffix, '.wav')
        self.assertFalse(list(self.folder.glob('*.ogg*')))
        self.assertEqual(self.store.pending_audio(), [record['id']])

    def test_crash_recovery_marks_placeholders_and_lists_pending_wavs(self):
        done = self.record_with_audio(minutes=0)
        self.now += timedelta(minutes=1)
        crashed = self.store.create(2)
        self.store.save_audio(crashed['id'], voice(2))
        self.now += timedelta(minutes=1)
        empty = self.store.create(1)  # died before writing audio
        self.assertEqual([r['id'] for r in self.store.list()['items']], [done['id']])  # placeholders hidden
        self.assertEqual(self.store.recover(), [crashed['id']])
        self.assertEqual(self.store.get(crashed['id'])['status'], 'untranscribed')
        with self.assertRaises(KeyError):
            self.store.get(empty['id'])
        self.assertEqual(self.store.pending_audio(), [done['id']])
        self.assertEqual(self.store.list()['total'], 2)

    def test_purge_respects_days_and_keeps_text(self):
        old = self.record_with_audio('viejo', minutes=0)
        self.now = datetime(2026, 12, 9, 10, 0, 0) + timedelta(days=40)
        new = self.store.save('nuevo', 1)
        purged = self.store.purge(30, now=self.now)
        self.assertEqual(purged, [old['id']])
        kept = self.store.get(old['id'])
        self.assertEqual((kept['text'], kept['audio']), ('viejo', None))
        self.assertIn('audio_purged_at', kept)
        self.assertFalse(list(self.folder.glob(f"{old['id']}.*[wg]*")))
        with self.assertRaises(KeyError):
            self.store.audio_path(old['id'])
        self.assertEqual(self.store.purge(30, now=self.now), [])
        self.assertEqual(self.store.get(new['id'])['text'], 'nuevo')

    def test_purge_skips_placeholders(self):
        record = self.store.create(1)
        self.store.save_audio(record['id'], voice(1))
        self.assertEqual(self.store.purge(0, now=self.now + timedelta(days=1)), [])

    def test_delete_trashes_json_and_audio(self):
        record = self.record_with_audio()
        removed = []
        self.store.delete(record['id'], removed.extend)
        self.assertEqual(sorted(p.suffix for p in removed), ['.json', '.wav'])

    def test_audio_path_rejects_foreign_names(self):
        record = self.record_with_audio()
        for name in ('../settings.json', 'otro.wav', f"{record['id']}.mp3"):
            with self.subTest(name=name):
                self.store.update(record['id'], audio=name)
                with self.assertRaises(KeyError):
                    self.store.audio_path(record['id'])
        with self.assertRaises(KeyError):
            self.store.audio_path('../x')


class ControllerAudioTest(unittest.TestCase):
    def make(self, **kwargs):
        h = Harness(**kwargs)
        self.addCleanup(h.close)
        h.compressed = []
        h.controller.compress = h.compressed.append
        return h

    def dictate(self, h, reads=10):
        h.controller.toggle(); h.wait_reads(reads); h.controller.toggle(); h.wait_idle()

    def test_audio_is_written_before_transcribing(self):
        h = self.make(mic=FakeMic(limit=10))
        seen = {}
        original = h.engine.transcribe
        def check(*args, **kwargs):
            seen['wavs'] = list((Path(h.folder.name) / 'dictados').glob('*.wav'))
            return original(*args, **kwargs)
        h.engine.transcribe = check
        self.dictate(h)
        self.assertEqual(len(seen['wavs']), 1)
        record = h.store.list()['items'][0]
        self.assertEqual((record['status'], record['text']), ('done', 'hola mundo'))
        self.assertEqual(h.compressed, [record['id']])

    def test_engine_failure_keeps_audio_as_untranscribed(self):
        h = self.make(engine=FakeEngine(fail=RuntimeError('sin memoria')), mic=FakeMic(limit=10))
        self.dictate(h)
        record = h.store.list()['items'][0]
        self.assertEqual(record['status'], 'untranscribed')
        self.assertTrue(h.store.audio_path(record['id']).is_file())
        self.assertIn('el audio quedó guardado en Dictados', h.events[-1]['message'])
        h.deliver.assert_not_called()
        self.assertEqual(h.compressed, [])

    def test_empty_result_leaves_nothing(self):
        h = self.make(engine=FakeEngine(text=' '), mic=FakeMic(limit=10))
        self.dictate(h)
        self.assertEqual(list((Path(h.folder.name) / 'dictados').iterdir()), [])

    def test_zero_retention_drops_audio_after_success(self):
        h = self.make(settings={'dictation_retention_days': 0}, mic=FakeMic(limit=10))
        self.dictate(h)
        record = h.store.list()['items'][0]
        self.assertIsNone(record['audio'])
        self.assertEqual(record['text'], 'hola mundo')
        self.assertFalse(list((Path(h.folder.name) / 'dictados').glob('*.wav')))
        self.assertEqual(h.compressed, [])

    def test_retranscribe_replaces_text_without_pasting(self):
        h = self.make(engine=FakeEngine(fail=RuntimeError('sin memoria')), mic=FakeMic(limit=10))
        self.dictate(h)
        record = h.store.list()['items'][0]
        h.engine.fail, h.engine.text = None, 'ahora sí con si go'
        updated = h.controller.retranscribe(record['id'])
        self.assertEqual((updated['text'], updated['status']), ('ahora sí con Siigo', 'done'))
        h.deliver.assert_not_called()
        self.assertEqual(h.compressed, [record['id']])  # WAV from a failed dictation now gets compressed
        self.assertEqual(h.store.last_text, 'ahora sí con Siigo')

    def test_retranscribe_reads_opus_and_rejects_concurrent_runs(self):
        h = self.make(mic=FakeMic(limit=10))
        self.dictate(h)
        record = h.store.list()['items'][0]
        h.store.compress(record['id'])
        h.engine.text = 'otra versión'
        self.assertEqual(h.controller.retranscribe(record['id'])['text'], 'otra versión')
        h.controller.retranscribing.add(record['id'])
        with self.assertRaises(RuntimeError):
            h.controller.retranscribe(record['id'])


class RoutesAudioTest(unittest.TestCase):
    def setUp(self):
        import app
        from transcriptor import container
        from fastapi.testclient import TestClient
        self.app = app
        self.core = container
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = DictationStore(lambda: self.root)
        for target, value in (('settings.PATH', self.root / 'settings.json'), ('transcriptor.container.dictation_store', self.store),
                              ('transcriptor.container.dictation.store', self.store)):
            patcher = patch(target, value)
            patcher.start(); self.addCleanup(patcher.stop)
        self.client = TestClient(app.app)

    def test_audio_route_serves_wav_and_ogg_and_404s(self):
        record = self.store.create(2)
        self.store.save_audio(record['id'], voice(2))
        self.store.update(record['id'], text='hola', status='done')
        response = self.client.get(f"/dictations/{record['id']}/audio")
        self.assertEqual((response.status_code, response.headers['content-type']), (200, 'audio/wav'))
        self.store.compress(record['id'])
        response = self.client.get(f"/dictations/{record['id']}/audio")
        self.assertEqual((response.status_code, response.headers['content-type']), (200, 'audio/ogg'))
        self.assertEqual(self.client.get('/dictations/2026-01-01_000000-000/audio').status_code, 404)
        self.assertEqual(self.client.get('/dictations/..%2Fsettings/audio').status_code, 404)

    def test_retranscribe_route(self):
        record = self.store.create(2)
        self.store.save_audio(record['id'], voice(2))
        engine = FakeEngine(text='nuevo texto')
        with patch.object(self.core.dictation, 'get_engine', return_value=engine):
            response = self.client.post(f"/dictations/{record['id']}/retranscribe")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()['text'], 'nuevo texto')
        self.core.dictation.retranscribing.add(record['id'])
        try:
            self.assertEqual(self.client.post(f"/dictations/{record['id']}/retranscribe").status_code, 409)
        finally:
            self.core.dictation.retranscribing.discard(record['id'])
        self.assertEqual(self.client.post('/dictations/2026-01-01_000000-000/retranscribe').status_code, 404)

    def test_apply_replacements_endpoint(self):
        """CHG-020: the saved replacements fix the text of one dictation; the audio is kept."""
        from corrections import Corrections
        rules = self.root / 'mappings.tsv'
        rules.write_text('cubernetis\tKubernetes\tword\tnocase\n', encoding='utf-8')
        record = self.store.create(2)
        self.store.save_audio(record['id'], voice(2))
        self.store.update(record['id'], text='hablamos de cubernetis hoy', status='done', model='fake')
        url = f"/dictations/{record['id']}/apply-replacements"
        with patch.object(self.core, 'current_corrections', lambda: Corrections(str(rules))):
            data = self.client.post(url).json()
            self.assertTrue(data['changed'])
            self.assertEqual(data['record']['text'], 'hablamos de Kubernetes hoy')
            self.assertIn('model_label', data['record'])
            self.assertEqual(self.store.get(record['id'])['text'], 'hablamos de Kubernetes hoy')
            self.assertTrue(self.store.audio_path(record['id']).is_file())
            self.assertFalse(self.client.post(url).json()['changed'])  # nothing left to fix
            self.assertEqual(self.client.post('/dictations/2026-01-01_000000-000/apply-replacements').status_code, 404)
            empty = self.store.create(1)
            self.assertEqual(self.client.post(f"/dictations/{empty['id']}/apply-replacements").status_code, 409)
            self.core.dictation.retranscribing.add(record['id'])
            try:
                self.assertEqual(self.client.post(url).status_code, 409)
            finally:
                self.core.dictation.retranscribing.discard(record['id'])

    def test_retention_setting_is_validated_and_saved(self):
        with patch('transcriptor.container.register_hotkeys', return_value=None):
            self.assertEqual(self.client.post('/dictation-settings', json={'retention_days': 7}).json()['retention_days'], 7)
            self.assertEqual(self.client.post('/dictation-settings', json={'retention_days': -1}).status_code, 422)

    def test_startup_maintenance_recovers_purges_and_enqueues(self):
        record = self.store.create(2)
        self.store.save_audio(record['id'], voice(2))
        self.store.update(record['id'], text='hola', status='done')
        with patch('transcriptor.container.enqueue_dictation_compression') as enqueue:
            self.core.maintain_dictation_audio(startup=True)
        enqueue.assert_called_once_with(record['id'])


class StereoUnchangedTest(unittest.TestCase):
    def test_session_defaults_are_still_stereo_24k(self):
        import inspect
        self.assertEqual(inspect.signature(audio_compress.encode).parameters['channels'].default, 2)
        self.assertEqual(inspect.signature(audio_compress.encode).parameters['bitrate'].default, 24000)
        self.assertEqual(inspect.signature(audio_compress.verify).parameters['channels'].default, 2)


if __name__ == '__main__':
    unittest.main()
