"""A saved meeting as a file to share: Markdown, plain text or Word (.docx). CHG-018.

The .docx is written by hand with zipfile: one paragraph per fragment, time and speaker in bold.
No dependency is added for it.
"""
import io
import re
import zipfile
from xml.sax.saxutils import escape

FORMATS = {'md': '.md', 'txt': '.txt', 'docx': '.docx'}
MEDIA = {'md': 'text/markdown; charset=utf-8', 'txt': 'text/plain; charset=utf-8',
         'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
# XML 1.0 forbids most control characters; a transcript should never have them, but a .docx must open.
CONTROL = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f]')


def fragments(data):
    """(time, speaker, text) for the spoken text and the notes, in order."""
    out = []
    for item in data.get('history') or []:
        text = (item.get('text') or '').strip()
        if not text:
            continue
        speaker = 'Nota' if item.get('type') == 'note' else (item.get('source') or '')
        out.append((item.get('time') or '', speaker, text))
    return out


def heading(data):
    date = (data.get('date') or data.get('created_at') or '')[:16].replace('T', ' ')
    return data.get('title') or 'Reunión', date


def to_text(data):
    title, date = heading(data)
    lines = [f'{title} — {date}' if date else title, '']
    lines += [f'[{time}] [{speaker}] {text}' if speaker else f'[{time}] {text}' for time, speaker, text in fragments(data)]
    return '\n'.join(lines) + '\n'


def to_markdown(data):
    title, date = heading(data)
    lines = [f'# {title}', '']
    if date:
        lines += [f'*{date}*', '']
    for time, speaker, text in fragments(data):
        label = f'{time} · {speaker}' if speaker else time
        lines += [f'**{label}** {text}', '']
    return '\n'.join(lines)


def _run(text, bold=False):
    props = '<w:rPr><w:b/></w:rPr>' if bold else ''
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(CONTROL.sub("", text))}</w:t></w:r>'


def _paragraph(*runs, style=None):
    props = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ''
    return f'<w:p>{props}{"".join(runs)}</w:p>'


def to_docx(data):
    title, date = heading(data)
    body = [_paragraph(_run(title, bold=True), style='Title')]
    if date:
        body.append(_paragraph(_run(date)))
    for time, speaker, text in fragments(data):
        label = f'{time} · {speaker} ' if speaker else f'{time} '
        body.append(_paragraph(_run(label, bold=True), _run(text)))
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                f'<w:body>{"".join(body)}<w:sectPr/></w:body></w:document>')
    files = {
        '[Content_Types].xml': (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>'),
        '_rels/.rels': (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/></Relationships>'),
        'word/document.xml': document,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def render(data, fmt):
    if fmt not in FORMATS:
        raise ValueError('Formato no admitido')
    if fmt == 'docx':
        return to_docx(data)
    return (to_markdown(data) if fmt == 'md' else to_text(data)).encode('utf-8')


def snippet(text, query, folded, width=60):
    """The first match of `query` in `text` with `width` characters around it, ignoring case and accents.

    Returns {'before', 'match', 'after'} or None. `folded` must keep one character per character of
    the original for the positions to line up, so the text is folded character by character.
    """
    needle = folded(query.strip())
    if not needle:
        return None
    chars = [folded(c) for c in text]
    flat, owner = [], []
    for index, piece in enumerate(chars):
        flat.append(piece)
        owner.extend([index] * len(piece))
    position = ''.join(flat).find(needle)
    if position < 0:
        return None
    start, end = owner[position], owner[position + len(needle) - 1] + 1
    before, after = text[max(0, start - width):start], text[end:end + width]
    clean = lambda s: re.sub(r'\s+', ' ', s)
    return {'before': ('…' if start > width else '') + clean(before).lstrip(), 'match': clean(text[start:end]),
            'after': clean(after).rstrip() + ('…' if end + width < len(text) else '')}
