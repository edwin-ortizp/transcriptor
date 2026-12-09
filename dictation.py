"""Dictation: a toggle hotkey records the microphone, transcribes it locally and pastes the text.

The controller only coordinates. Microphone, engine, clipboard and storage come in through
the constructor so the whole cycle can be tested without hardware or Windows.
"""
import threading
import time

import numpy as np

import audio
import models

MAX_SECONDS = 600
TICK = 0.5
READ_FRAMES = int(audio.CAPTURE_RATE * 0.1)
MESSAGES = {
    'done': 'Listo',
    'copied': 'Copiado; pega con Ctrl+V',
    'clipboard': 'Copiado; pega con Ctrl+V',
    'empty': 'No se detectó voz',
    'cancelled': 'Dictado cancelado',
    'limit': 'Se alcanzó el límite de 10 minutos',
    'busy': 'Transcribiendo…',
    'loading': 'Cargando modelo…',
    'nothing': 'Aún no hay un dictado para volver a pegar',
}


def split(samples, max_seconds):
    """Blocks of at most max_seconds, cut at the quietest recent point; no sample is lost."""
    limit = int(max_seconds * audio.TARGET_RATE)
    blocks, rest = [], samples
    while len(rest) > limit:
        cut = audio._quietest_cut(rest[:limit])
        if cut <= 0 or cut > limit:
            cut = limit
        blocks.append(rest[:cut])
        rest = rest[cut:]
    if len(rest):
        blocks.append(rest)
    return blocks


class DictationController:
    def __init__(self, *, open_mic, get_engine, gpu_lock, corrections, store, deliver, emit,
                 settings_load, foreground_app=lambda: None, on_recording=lambda active: None,
                 sound=lambda kind: None, clock=time.monotonic, max_seconds=MAX_SECONDS):
        self.open_mic, self.get_engine, self.gpu_lock = open_mic, get_engine, gpu_lock
        self.corrections, self.store, self.deliver, self.emit = corrections, store, deliver, emit
        self.settings_load, self.foreground_app = settings_load, foreground_app
        self.on_recording, self.sound, self.clock, self.max_seconds = on_recording, sound, clock, max_seconds
        self.lock = threading.Lock()
        self.state = 'idle'
        self.blocks = []
        self.stop_event = None
        self.recorder = None
        self.worker = None
        self.started_at = None
        self.reason = None

    # --- public actions ----------------------------------------------------------------
    def busy(self):
        return self.state != 'idle'

    def toggle(self):
        with self.lock:
            state = self.state
        if state == 'idle':
            return self.start()
        if state == 'recording':
            return self.finish()
        self._emit(self.state, MESSAGES['busy'])
        return self.state

    def start(self):
        config = self.settings_load()
        with self.lock:
            if self.state != 'idle' or not config.get('dictation_enabled', True):
                return self.state
            self.state = 'recording'
            self.blocks, self.reason = [], None
            self.stop_event = threading.Event()
            self.started_at = self.clock()
        try:
            device = self.open_mic(config.get('mic_id') or None)
        except Exception as exc:
            self._reset()
            self._emit('error', f'No se pudo abrir el micrófono: {exc}')
            return 'idle'
        ready = threading.Event()
        self.recorder = threading.Thread(target=self._record, args=(device, self.stop_event, ready),
                                         name='dictation-record', daemon=True)
        self.recorder.start()
        ready.wait(5)
        if self.state != 'recording':  # the microphone failed while opening
            return self.state
        self.on_recording(True)
        self.sound('start')
        self._emit('recording', seconds=0)
        threading.Thread(target=self._preload, name='dictation-preload', daemon=True).start()
        return 'recording'

    def cancel(self):
        with self.lock:
            if self.state != 'recording':
                return self.state
            self.state = 'cancelling'
        self._stop_recorder()
        self._reset()
        self._emit('cancelled', MESSAGES['cancelled'])
        return 'idle'

    def finish(self, reason=None):
        with self.lock:
            if self.state != 'recording':
                return self.state
            self.state = 'transcribing'
            self.reason = reason
        self._stop_recorder()
        self.sound('stop')
        samples = np.concatenate(self.blocks) if self.blocks else np.zeros(0, dtype=np.float32)
        self.blocks = []
        self.worker = threading.Thread(target=self._process, args=(samples,), name='dictation-transcribe', daemon=True)
        self.worker.start()
        return 'transcribing'

    def repaste_last(self):
        text = self.store.last_text
        if not text:
            self._emit('error', MESSAGES['nothing'])
            return None
        try:
            result = self.deliver(text, self.settings_load().get('dictation_paste', 'cursor'))
        except Exception as exc:
            self._emit('error', f'No se pudo pegar: {exc}')
            return None
        if result != 'cursor':
            self._emit('done', MESSAGES['copied'])
        return result

    def language(self, config, model_id):
        if models.is_english_only(model_id or ''):
            return 'en'
        return config.get('dictation_language') or config.get('language') or None

    def transcribe(self, samples, language):
        """Text for samples (16 kHz mono float32) with the shared engine; mappings applied."""
        engine = self.get_engine()
        fixes = self.corrections()
        texts = []
        for block in split(samples, engine.chunk[1]):
            with self.gpu_lock:
                previous_vad = getattr(engine, 'vad_filter', None)
                previous_hotwords = getattr(engine, 'hotwords', None)
                try:
                    if previous_vad is not None:
                        engine.vad_filter = True  # dictation has silence at both ends
                    if previous_hotwords is not None:
                        engine.hotwords = fixes.hotwords()
                    text = engine.transcribe(block, language)
                finally:
                    if previous_vad is not None:
                        engine.vad_filter = previous_vad
                    if previous_hotwords is not None:
                        engine.hotwords = previous_hotwords
            if text and text.strip():
                texts.append(text.strip())
        return fixes.apply(' '.join(texts)).strip()

    # --- workers -------------------------------------------------------------------------
    def _record(self, device, stop_event, ready):
        last_tick = 0.0
        try:
            with device.recorder(samplerate=audio.CAPTURE_RATE) as rec:
                ready.set()
                while not stop_event.is_set():
                    block = audio._to_16k_mono(rec.record(numframes=READ_FRAMES))
                    if stop_event.is_set():
                        break
                    self.blocks.append(block)
                    elapsed = self.clock() - self.started_at
                    if elapsed - last_tick >= TICK:
                        last_tick = elapsed
                        self._emit('recording', seconds=int(elapsed))
                    if elapsed >= self.max_seconds:
                        threading.Thread(target=self.finish, args=('limit',), daemon=True).start()
                        break
        except Exception as exc:
            ready.set()
            with self.lock:
                failed = self.state == 'recording'
            if failed:
                self._reset()
                self._emit('error', f'No se pudo abrir el micrófono: {exc}')

    def _stop_recorder(self):
        if self.stop_event:
            self.stop_event.set()
        if self.recorder and self.recorder is not threading.current_thread():
            self.recorder.join(2)
        self.on_recording(False)

    def _preload(self):
        try:
            self.get_engine()
        except Exception:
            pass  # reported when transcribing

    def _process(self, samples):
        config = self.settings_load()
        duration = len(samples) / audio.TARGET_RATE
        model_id = config.get('model')
        try:
            if self.reason == 'limit':
                self._emit('transcribing', MESSAGES['limit'])
            else:
                self._emit('transcribing')
            text = self.transcribe(samples, self.language(config, model_id)) if len(samples) else ''
        except Exception as exc:
            self._reset()
            self._emit('error', f'No se pudo transcribir el dictado: {exc}')
            return
        if not text:
            self._reset()
            self._emit('empty', MESSAGES['empty'])
            return
        target = self.foreground_app()
        record = None
        try:
            record = self.store.save(text, duration, model=model_id, language=self.language(config, model_id),
                                     target_app=target)
        except Exception as exc:
            self._emit('error', f'No se pudo guardar el dictado en el historial: {exc}')
        with self.lock:
            self.state = 'pasting'
        try:
            result = self.deliver(text, config.get('dictation_paste', 'cursor'))
        except Exception as exc:
            self._reset()
            self._emit('error', f'No se pudo pegar ni copiar el texto: {exc}', text=text)
            return
        if record:
            try:
                self.store.update(record['id'], pasted=result)
            except Exception:
                pass
        self._reset()
        self._emit('done', MESSAGES['done'] if result == 'cursor' else MESSAGES[result],
                   result=result, id=record and record['id'], text=text)

    # --- helpers -------------------------------------------------------------------------
    def _reset(self):
        with self.lock:
            self.state = 'idle'
            self.stop_event = None
        self.on_recording(False)

    def _emit(self, state, message=None, **extra):
        payload = {'type': 'dictation', 'state': state, 'message': message, **extra}
        try:
            self.emit(payload)
        except Exception:
            pass
