"""CHG-018: search inside meeting text and export a meeting as .md, .txt or .docx."""
import tempfile
import time
import unittest
import zipfile
import io
from pathlib import Path

import session_export
from dictation_store import folded
from session_repository import SessionRepository

DATA = {'title': 'Planeación', 'date': '2026-12-10T10:02:00', 'history': [
    {'type': 'text', 'source': 'Yo', 'time': '00:00:05', 'text': 'Revisamos el presupuesto de marzo.'},
    {'type': 'note', 'time': '00:01:00', 'text': 'Pendiente: <enviar> & confirmar'},
    {'type': 'text', 'source': 'Otros', 'time': '00:02:10', 'text': '  '},
]}


class ExportTest(unittest.TestCase):
    def test_text_and_markdown(self):
        self.assertEqual(session_export.render(DATA, 'txt').decode(),
                         'Planeación — 2026-12-10 10:02\n\n[00:00:05] [Yo] Revisamos el presupuesto de marzo.\n'
                         '[00:01:00] [Nota] Pendiente: <enviar> & confirmar\n')
        markdown = session_export.render(DATA, 'md').decode()
        self.assertTrue(markdown.startswith('# Planeación\n\n*2026-12-10 10:02*\n'))
        self.assertIn('**00:00:05 · Yo** Revisamos el presupuesto de marzo.', markdown)

    def test_docx_opens_with_speaker_and_time(self):
        raw = session_export.render({**DATA, 'title': 'Con\x07control'}, 'docx')
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            self.assertEqual(sorted(archive.namelist()), ['[Content_Types].xml', '_rels/.rels', 'word/document.xml'])
            document = archive.read('word/document.xml').decode()
        self.assertIn('<w:b/></w:rPr><w:t xml:space="preserve">00:00:05 · Yo </w:t>', document)
        self.assertIn('Revisamos el presupuesto de marzo.', document)
        self.assertIn('Pendiente: &lt;enviar&gt; &amp; confirmar', document)
        self.assertIn('Concontrol', document)
        import xml.dom.minidom
        xml.dom.minidom.parseString(document)  # well formed
        with self.assertRaises(ValueError):
            session_export.render(DATA, 'pdf')


class SearchTest(unittest.TestCase):
    def test_snippet_ignores_case_and_accents(self):
        text = 'a' * 100 + ' Hablamos del Presupuésto anual ' + 'b' * 100
        found = session_export.snippet(text, 'presupuesto', folded)
        self.assertEqual(found['match'], 'Presupuésto')
        self.assertTrue(found['before'].startswith('…') and found['after'].endswith('…'))
        self.assertEqual(len(found['before']), 61)
        self.assertIsNone(session_export.snippet(text, 'ausente', folded))
        self.assertIsNone(session_export.snippet(text, '   ', folded))
        self.assertEqual(session_export.snippet('ﬁn de año', 'año', folded)['match'], 'año')

    def test_repository_searches_text_and_refreshes_on_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            txt = folder / 'vieja.txt'
            txt.write_text('# Vieja\n\n[00:00:01] [Otros] Hablamos del presupuesto\n', encoding='utf-8')
            repo = SessionRepository(lambda: folder, lambda: None, folder / 'index.json')
            sid = repo.list()['sessions'][0]['session_id']
            [hit] = repo.search('PRESUPUESTO', folded)
            self.assertEqual(hit, {'session_id': sid, 'snippet': {'before': 'Hablamos del ', 'match': 'presupuesto', 'after': ''}})
            self.assertEqual(repo.search('Otros', folded), [])  # the speaker prefix is not text
            time.sleep(.01)
            txt.write_text('# Vieja\n\n[00:00:01] [Otros] Ahora hablamos de cronograma\n', encoding='utf-8')
            self.assertEqual(repo.search('presupuesto', folded), [])
            self.assertEqual(len(repo.search('cronograma', folded)), 1)


if __name__ == '__main__':
    unittest.main()
