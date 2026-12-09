"""Dictation history: one small JSON per dictation in <output>/dictados/."""
import json
import re
import threading
import unicodedata
from datetime import datetime
from pathlib import Path

import recording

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

    def save(self, text, duration, model=None, language=None, target_app=None, pasted=None):
        with self.lock:
            dictation_id, stamp = self._new_id()
            record = {'id': dictation_id, 'created_at': stamp.isoformat(timespec='seconds'),
                      'duration': round(float(duration), 2), 'text': text, 'model': model,
                      'language': language, 'target_app': target_app, 'pasted': pasted}
            recording.atomic_json(self.folder() / f'{dictation_id}.json', record)
            self.last = record
            return record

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
            if self.last and self.last.get('id') == dictation_id:
                self.last = record
            return record

    def _all(self):
        records = []
        for path in self.folder().glob('*.json'):
            if not ID.match(path.stem):
                continue
            try:
                records.append(json.loads(path.read_text(encoding='utf-8')))
            except (OSError, ValueError):
                continue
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
            records = self._all()
            self.last = records[0] if records else None
        return (self.last or {}).get('text') or ''

    def delete(self, dictation_id, remover):
        with self.lock:
            path = self._path(dictation_id)
            if not path.is_file():
                raise KeyError('Ese dictado no existe')
            remover([path])
            if self.last and self.last.get('id') == dictation_id:
                self.last = None
            return path
