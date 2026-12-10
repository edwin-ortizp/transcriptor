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
LEVEL_EVERY = 0.12      # ~8 level updates per second for the indicator
SILENT_WARNING = 3.0    # seconds without signal before warning about the microphone
PARTIAL_EVERY = 1.2     # seconds between preview transcriptions
PARTIAL_WINDOW = 12.0   # preview only the most recent seconds
PARTIAL_SLOW = 2.0      # a slower preview pauses previews for PARTIAL_PAUSE
PARTIAL_PAUSE = 3.0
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
    'no_live': 'Texto en vivo no disponible con este modelo en CPU',
    'default_mic': 'Micrófono predeterminado',
}


def silence_warning(mic):
    return f'No llega sonido de {mic}. ¿Es el correcto?'


def read_audio(path):
    """16 kHz mono float32 from a dictation's .wav or .ogg."""
    import wave
    if str(path).endswith('.wav'):
        with wave.open(str(path), 'rb') as source:
            raw = source.readframes(source.getnframes())
            channels = source.getnchannels()
        samples = np.frombuffer(raw, dtype='<i2').astype(np.float32) / 32768
        return samples.reshape(-1, channels).mean(axis=1) if channels > 1 else samples
    import av
    chunks = []
    with av.open(str(path)) as reader:
        resampler = av.AudioResampler(format='flt', layout='mono', rate=audio.TARGET_RATE)
        for frame in reader.decode(audio=0):
            for converted in resampler.resample(frame):
                chunks.append(converted.to_ndarray().reshape(-1))
        for converted in resampler.resample(None):
            chunks.append(converted.to_ndarray().reshape(-1))
    return np.concatenate(chunks).astype(np.float32) if chunks else np.zeros(0, dtype=np.float32)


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
                 sound=lambda kind: None, clock=time.monotonic, max_seconds=MAX_SECONDS,
                 compress=lambda dictation_id: None, model_label=lambda model_id: model_id or '',
                 speech=lambda samples: None, vocabulary=lambda: ()):
        self.open_mic, self.get_engine, self.gpu_lock = open_mic, get_engine, gpu_lock
        self.corrections, self.store, self.deliver, self.emit = corrections, store, deliver, emit
        self.settings_load, self.foreground_app = settings_load, foreground_app
        self.on_recording, self.sound, self.clock, self.max_seconds = on_recording, sound, clock, max_seconds
        self.compress, self.model_label = compress, model_label
        # speech(samples) -> voice-only samples (empty when there is none) or None when it cannot tell.
        self.speech = speech
        self.vocabulary = vocabulary  # CHG-016: the person's own terms go to the model before the replacements
        self.lock = threading.Lock()
        self.state = 'idle'
        self.blocks = []
        self.stop_event = None
        self.recorder = None
        self.worker = None
        self.started_at = None
        self.reason = None
        self.mic_name = None
        self.partials = None
        self.retranscribing = set()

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
        try:
            model = self.model_label(config.get('model'))
        except Exception:
            model = config.get('model') or ''
        self._emit('recording', seconds=0, level=0, mic=self.mic_name, model=model, start=True)
        self.partials = threading.Thread(target=self._partials_loop, args=(self.stop_event, config),
                                         name='dictation-partials', daemon=True)
        self.partials.start()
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
        if getattr(engine, 'vad_filter', None) is None:
            # Engines without their own silence trimming (Parakeet) get only the stretches with voice.
            voice = self._speech(samples)
            if voice is not None:
                samples = voice
        texts = []
        for block in split(samples, engine.chunk[1]):
            with self.gpu_lock:
                previous_vad = getattr(engine, 'vad_filter', None)
                previous_hotwords = getattr(engine, 'hotwords', None)
                try:
                    if previous_vad is not None:
                        engine.vad_filter = True  # dictation has silence at both ends
                    if previous_hotwords is not None:
                        engine.hotwords = fixes.hotwords(extra=self.vocabulary())
                    text = engine.transcribe(block, language)
                finally:
                    if previous_vad is not None:
                        engine.vad_filter = previous_vad
                    if previous_hotwords is not None:
                        engine.hotwords = previous_hotwords
            if text and text.strip():
                texts.append(text.strip())
        return fixes.apply(' '.join(texts)).strip()

    def _speech(self, samples):
        try:
            return self.speech(samples)
        except Exception:
            return None

    def _has_voice(self, samples):
        """Whether new audio may hold speech. Unsure means yes: only clear silence is skipped."""
        voice = self._speech(samples)
        if voice is not None:
            return len(voice) > 0
        frame = audio.TARGET_RATE // 10
        loudest = max((float(np.sqrt(np.mean(samples[i:i + frame] ** 2))) for i in range(0, len(samples), frame)),
                      default=0.0)
        return loudest >= audio.SILENCE_RMS

    # --- workers -------------------------------------------------------------------------
    def _record(self, device, stop_event, ready):
        self.mic_name = getattr(device, 'name', None) or MESSAGES['default_mic']
        last_tick, silent_since, warned = -LEVEL_EVERY, None, False
        try:
            with device.recorder(samplerate=audio.CAPTURE_RATE) as rec:
                ready.set()
                while not stop_event.is_set():
                    block = audio._to_16k_mono(rec.record(numframes=READ_FRAMES))
                    if stop_event.is_set():
                        break
                    self.blocks.append(block)
                    elapsed = self.clock() - self.started_at
                    rms = float(np.sqrt(np.mean(block ** 2))) if len(block) else 0.0
                    update = {}
                    if rms < audio.SILENCE_RMS:
                        silent_since = elapsed if silent_since is None else silent_since
                        if not warned and elapsed - silent_since >= SILENT_WARNING:
                            warned = True
                            update['warning'] = silence_warning(self.mic_name)
                    else:
                        silent_since = None
                        if warned:
                            warned = False
                            update['warning'] = None
                    if update or elapsed - last_tick >= LEVEL_EVERY:
                        last_tick = elapsed
                        self._emit('recording', seconds=int(elapsed), level=round(min(1.0, rms * 12), 3), **update)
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

    def _partials_loop(self, stop_event, config):
        """Preview text while recording. Never blocks a meeting: a busy engine skips the cycle."""
        try:
            engine = self.get_engine()  # also preloads the model for the final transcription
        except Exception:
            return  # reported when transcribing
        if not config.get('live_partials', True):
            return
        if not getattr(engine, 'live_ok', False):
            self._emit('recording', partial_note=MESSAGES['no_live'])
            return
        language = self.language(config, config.get('model'))
        paused_until, last_size = 0.0, 0
        while not stop_event.wait(PARTIAL_EVERY):
            if self.clock() < paused_until:
                continue
            blocks = list(self.blocks)
            size = sum(len(b) for b in blocks)
            if size < audio.TARGET_RATE or size == last_size:
                continue  # under a second, or nothing new since the last preview
            joined = np.concatenate(blocks)
            fresh, last_size = joined[last_size:], size
            if not self._has_voice(fresh):
                continue  # a pause: the preview would repeat the same words
            window = int(min(engine.chunk[1], PARTIAL_WINDOW) * audio.TARGET_RATE)
            samples = joined[-window:]
            if not self.gpu_lock.acquire(blocking=False):
                continue
            started = self.clock()
            try:
                text = engine.transcribe(samples, language, fast=True)
            except Exception:
                text = ''
            finally:
                self.gpu_lock.release()
            if self.clock() - started > PARTIAL_SLOW:
                paused_until = self.clock() + PARTIAL_PAUSE
            if text and text.strip() and not stop_event.is_set():
                self._emit('recording', partial=text.strip())

    def _process(self, samples):
        config = self.settings_load()
        duration = len(samples) / audio.TARGET_RATE
        model_id = config.get('model')
        language = self.language(config, model_id)
        record = None
        if len(samples):
            # The audio goes to disk before transcribing: an engine failure or a crash keeps it.
            try:
                record = self.store.create(duration, model=model_id, language=language, mic=self.mic_name)
                self.store.save_audio(record['id'], samples)
            except Exception as exc:
                self._emit('error', f'No se pudo guardar el audio del dictado: {exc}')
        try:
            if self.reason == 'limit':
                self._emit('transcribing', MESSAGES['limit'])
            else:
                self._emit('transcribing')
            text = self.transcribe(samples, language) if len(samples) else ''
        except Exception as exc:
            kept = False
            if record:
                try:
                    self.store.update(record['id'], status='untranscribed')
                    kept = bool(self.store.get(record['id']).get('audio'))
                except Exception:
                    pass
            self._reset()
            suffix = '; el audio quedó guardado en Dictados' if kept else ''
            self._emit('error', f'No se pudo transcribir el dictado: {exc}{suffix}')
            return
        if not text:
            if record:
                try:
                    self.store.remove(record['id'])
                except Exception:
                    pass
            self._reset()
            self._emit('empty', MESSAGES['empty'])
            return
        target = self.foreground_app()
        try:
            if record:
                record = self.store.update(record['id'], text=text, status='done', target_app=target)
            else:
                record = self.store.save(text, duration, model=model_id, language=language, target_app=target,
                                         mic=self.mic_name)
        except Exception as exc:
            record = None
            self._emit('error', f'No se pudo guardar el dictado en el historial: {exc}')
        with self.lock:
            self.state = 'pasting'
        try:
            result = self.deliver(text, config.get('dictation_paste', 'cursor'))
        except Exception as exc:
            self._reset()
            self._after_saved(record, config)
            self._emit('error', f'No se pudo pegar ni copiar el texto: {exc}', text=text)
            return
        if record:
            try:
                self.store.update(record['id'], pasted=result)
            except Exception:
                pass
        self._reset()
        self._after_saved(record, config)
        self._emit('done', MESSAGES['done'] if result == 'cursor' else MESSAGES[result],
                   result=result, id=record and record['id'], text=text)

    def _after_saved(self, record, config):
        """Compress the kept audio, or drop it at once when the retention is zero days."""
        if not record or not record.get('audio'):
            return
        try:
            if int(config.get('dictation_retention_days', 30)) <= 0:
                self.store.drop_audio(record['id'])
            else:
                self.compress(record['id'])
        except Exception:
            pass  # the WAV stays; startup recovery retries the compression

    def retranscribe(self, dictation_id):
        """Transcribe a saved dictation again with the current model. Never pastes."""
        with self.lock:
            if dictation_id in self.retranscribing:
                raise RuntimeError('Ya se está transcribiendo este dictado')
            self.retranscribing.add(dictation_id)
        try:
            path = self.store.audio_path(dictation_id)
            samples = read_audio(path)
            config = self.settings_load()
            model_id = config.get('model')
            language = self.language(config, model_id)
            text = self.transcribe(samples, language)
            if not text:
                record = self.store.update(dictation_id, status='untranscribed', model=model_id)
                self._emit('retranscribed', MESSAGES['empty'], id=dictation_id)
                return record
            record = self.store.update(dictation_id, text=text, status='done', model=model_id, language=language)
            if path.suffix == '.wav':
                self._after_saved(record, config)
            self._emit('retranscribed', 'Texto actualizado', id=dictation_id)
            return self.store.get(dictation_id)
        finally:
            with self.lock:
                self.retranscribing.discard(dictation_id)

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
