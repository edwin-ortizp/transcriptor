"""Dictation history: one small JSON per dictation in <output>/dictados/."""
import io
import json
import re
import threading
import unicodedata
import wave
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path

import numpy as np

import audio_compress
import recording

RATE = 16000
OPUS_BITRATE = 16000  # mono voice: about 120 KB per minute
AUDIO_SUFFIXES = ('.ogg', '.wav')

ID = re.compile(r'^\d{4}-\d{2}-\d{2}_\d{6}-\d{3}$')


def folded(text):
    """Case- and accent-insensitive form for searching."""
    decomposed = unicodedata.normalize('NFD', text or '')
    return ''.join(c for c in decomposed if unicodedata.category(c) != 'Mn').casefold()


class DictationStore:
    def __init__(self, folder_fn, now=datetime.now):
        self.folder_fn, self.now = folder_fn, now
        self.lock = threading.RLock()
        self.last = None

    def folder(self):
        folder = Path(self.folder_fn()) / 'dictados'
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def _path(self, dictation_id):
        if not ID.match(str(dictation_id)):
            raise KeyError('Ese dictado no existe')
        folder = self.folder().resolve()
        path = (folder / f'{dictation_id}.json').resolve()
        if path.parent != folder:
            raise KeyError('Ese dictado no existe')
        return path

    def _new_id(self):
        stamp = self.now()
        base = stamp.strftime('%Y-%m-%d_%H%M%S-') + f'{stamp.microsecond // 1000:03d}'
        candidate, ms = base, stamp.microsecond // 1000
        while (self.folder() / f'{candidate}.json').exists():
            ms = (ms + 1) % 1000
            candidate = base[:-3] + f'{ms:03d}'
        return candidate, stamp

    def save(self, text, duration, model=None, language=None, target_app=None, pasted=None, status='done', mic=None):
        with self.lock:
            dictation_id, stamp = self._new_id()
            record = {'id': dictation_id, 'created_at': stamp.isoformat(timespec='seconds'),
                      'duration': round(float(duration), 2), 'text': text, 'model': model,
                      'language': language, 'mic': mic, 'target_app': target_app, 'pasted': pasted,
                      'status': status, 'audio': None}
            recording.atomic_json(self.folder() / f'{dictation_id}.json', record)
            if status == 'done':
                self.last = record
            return record

    def create(self, duration, model=None, language=None, mic=None):
        """A placeholder written before transcribing, so the audio is never orphaned."""
        return self.save('', duration, model=model, language=language, status='pending', mic=mic)

    # --- audio -----------------------------------------------------------------------------
    def save_audio(self, dictation_id, samples):
        """Write 16 kHz mono PCM16 next to the JSON before anything can fail."""
        path = self._path(dictation_id).with_suffix('.wav')
        pcm = (np.clip(np.asarray(samples, dtype=np.float32), -1, 1) * 32767).astype('<i2')
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(pcm.tobytes())
        recording.atomic_bytes(path, buffer.getvalue())
        self.update(dictation_id, audio=path.name)
        return path

    def audio_path(self, dictation_id):
        record = self.get(dictation_id)
        name = record.get('audio')
        if not name:
            raise KeyError('Este dictado no tiene audio')
        folder = self.folder().resolve()
        path = (folder / name).resolve()
        if path.parent != folder or path.suffix not in AUDIO_SUFFIXES or path.stem != dictation_id:
            raise KeyError('Este dictado no tiene audio')
        if not path.is_file():
            raise KeyError('El audio de este dictado ya no está disponible')
        return path

    def compress(self, dictation_id, encoder=None, verifier=None):
        """WAV -> verified Opus -> JSON points to it -> WAV deleted. Any failure keeps the WAV."""
        with self.lock:
            record = self.get(dictation_id)
        wav = self._path(dictation_id).with_suffix('.wav')
        if record.get('audio') != wav.name or not wav.is_file():
            return None
        target = audio_compress.compress_file(
            wav, encoder=encoder or partial(audio_compress.encode, channels=1, bitrate=OPUS_BITRATE),
            verifier=verifier or partial(audio_compress.verify, channels=1))
        with self.lock:
            current = self.get(dictation_id)
            if current.get('audio') != wav.name:  # purged or deleted meanwhile
                audio_compress._retry(target.unlink)
                return None
            self.update(dictation_id, audio=target.name)
        audio_compress._retry(wav.unlink)
        return target

    def pending_audio(self):
        """Dictations whose WAV still waits for compression (after a crash or a failed attempt)."""
        return [r['id'] for r in self._all(include_pending=True)
                if (r.get('audio') or '').endswith('.wav') and r.get('status') == 'done']

    def drop_audio(self, dictation_id, **marks):
        with self.lock:
            record = self.get(dictation_id)
            folder = self.folder()
            for suffix in AUDIO_SUFFIXES:
                path = folder / f'{dictation_id}{suffix}'
                if path.exists():
                    audio_compress._retry(path.unlink)
            return self.update(dictation_id, audio=None, **marks) if record.get('audio') else record

    def purge(self, days, now=None):
        """Delete audio older than the retention; the text always stays. Returns purged ids."""
        limit = (now or self.now()) - timedelta(days=max(0, int(days)))
        purged = []
        for record in self._all(include_pending=True):
            if not record.get('audio') or record.get('status') == 'pending':
                continue
            try:
                created = datetime.fromisoformat(record['created_at'])
            except (KeyError, ValueError):
                continue
            if created >= limit:
                continue
            try:
                self.drop_audio(record['id'], audio_purged_at=(now or self.now()).isoformat(timespec='seconds'))
                purged.append(record['id'])
            except OSError:
                continue  # locked by a player or a sync client: next purge retries
        return purged

    def remove(self, dictation_id):
        """Discard a placeholder and its audio (nothing was said)."""
        with self.lock:
            for path in (self._path(dictation_id), *(self.folder() / f'{dictation_id}{s}' for s in AUDIO_SUFFIXES)):
                if path.exists():
                    audio_compress._retry(path.unlink)

    def get(self, dictation_id):
        path = self._path(dictation_id)
        if not path.is_file():
            raise KeyError('Ese dictado no existe')
        return json.loads(path.read_text(encoding='utf-8'))

    def update(self, dictation_id, **fields):
        with self.lock:
            record = self.get(dictation_id)
            record.update(fields)
            recording.atomic_json(self._path(dictation_id), record)
            if (self.last and self.last.get('id') == dictation_id) or (record.get('status') == 'done' and record.get('text')):
                self.last = record
            return record

    def recover(self):
        """At startup nothing is transcribing: a placeholder left by a crash becomes retryable."""
        recovered = []
        for record in self._all(include_pending=True):
            if record.get('status') != 'pending':
                continue
            if record.get('audio'):
                self.update(record['id'], status='untranscribed')
                recovered.append(record['id'])
            else:
                self.remove(record['id'])
        return recovered

    def _all(self, include_pending=False):
        records = []
        for path in self.folder().glob('*.json'):
            if not ID.match(path.stem):
                continue
            try:
                record = json.loads(path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if include_pending or record.get('status') != 'pending':
                records.append(record)
        records.sort(key=lambda r: (r.get('created_at') or '', r.get('id') or ''), reverse=True)
        return records

    def list(self, q='', page=0, size=50):
        records = self._all()
        needle = folded(q.strip())
        if needle:
            records = [r for r in records if needle in folded(r.get('text'))]
        page = max(0, int(page))
        return {'items': records[page * size:(page + 1) * size], 'total': len(records), 'page': page, 'size': size}

    @property
    def last_text(self):
        if self.last is None:
            records = [r for r in self._all() if r.get('text')]
            self.last = records[0] if records else None
        return (self.last or {}).get('text') or ''

    def delete(self, dictation_id, remover):
        with self.lock:
            path = self._path(dictation_id)
            if not path.is_file():
                raise KeyError('Ese dictado no existe')
            audio = [self.folder() / f'{dictation_id}{s}' for s in AUDIO_SUFFIXES]
            remover([path, *(a for a in audio if a.exists())])
            if self.last and self.last.get('id') == dictation_id:
                self.last = None
            return path
