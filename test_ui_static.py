"""Static checks of the shared design system (CHG-009, docs/UI-DESIGN.md).

They read the files in static/ only: no browser, no server.
"""
import re
import unittest
from pathlib import Path

STATIC = Path(__file__).resolve().parent / 'static'
PAGES = ('index.html', 'manager.html', 'indicator.html')
# Characters that were used as icons; the icon set in icons.js replaces them.
ICON_GLYPHS = '▤◉📌⚙⚑💾🎙🔊▶↻✕⠿'


def read(name):
    return (STATIC / name).read_text(encoding='utf-8')


def code_lines(text):
    """Lines without whole-line comments, so documentation can name the native dialogs."""
    return [line for line in text.splitlines() if not line.strip().startswith(('//', '/*', '*'))]


def styles():
    """(name, css) for every stylesheet and every <style> block, except the token file."""
    for path in sorted(STATIC.glob('*.css')):
        if path.name != 'tokens.css':
            yield path.name, path.read_text(encoding='utf-8')
    for page in PAGES:
        for block in re.findall(r'<style>(.*?)</style>', read(page), re.S):
            yield page, block


def hex_color(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def luminance(rgb):
    def channel(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    high, low = sorted((luminance(hex_color(a)), luminance(hex_color(b))), reverse=True)
    return (high + 0.05) / (low + 0.05)


class DesignSystemTest(unittest.TestCase):
    def test_no_native_dialogs(self):
        native = re.compile(r'(?<![\w.])(confirm|alert|prompt)\s*\(|window\.(confirm|alert|prompt)\s*\(')
        for path in sorted(list(STATIC.glob('*.js')) + list(STATIC.glob('*.html'))):
            for number, line in enumerate(code_lines(path.read_text(encoding='utf-8')), 1):
                with self.subTest(file=path.name, line=line.strip()[:80]):
                    self.assertIsNone(native.search(line), 'Usa ui.confirm / ui.prompt (static/ui-dialogs.js)')

    def test_colors_only_in_tokens(self):
        color = re.compile(r'#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?)\(')
        for name, css in styles():
            with self.subTest(file=name):
                self.assertEqual(color.findall(css) and [m.group(0) for m in color.finditer(css)], [])
        for page in PAGES:
            markup = re.sub(r'<style>.*?</style>|<script>.*?</script>', '', read(page), flags=re.S)
            markup = re.sub(r'<svg data-brand.*?</svg>', '', markup, flags=re.S)  # third-party logos
            with self.subTest(file=page):
                self.assertEqual([m.group(0) for m in color.finditer(markup)], [])
        for path in sorted(STATIC.glob('*.js')):
            with self.subTest(file=path.name):
                found = re.findall(r'[\'"`]#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?[\'"`]|\brgba?\(', path.read_text(encoding='utf-8'))
                self.assertEqual(found, [])

    def test_font_scale(self):
        for name, css in styles():
            for size in re.findall(r'font-size\s*:\s*([^;}]+)', css):
                with self.subTest(file=name, size=size):
                    self.assertRegex(size.strip(), r'^(var\(--fs-[a-z]+\)|inherit|1em)(\s*!important)?$')
            for shorthand in re.findall(r'(?<![-\w])font\s*:\s*([^;}]+)', css):
                with self.subTest(file=name, font=shorthand):
                    self.assertNotRegex(shorthand, r'\d+px')

    def test_pages_link_tokens(self):
        for page in PAGES:
            with self.subTest(page=page):
                self.assertIn('<link rel="stylesheet" href="/static/tokens.css">', read(page))
        for page in ('index.html', 'manager.html'):
            with self.subTest(page=page):
                self.assertIn('<script src="/static/icons.js"></script>', read(page))
                self.assertIn('<script src="/static/ui-dialogs.js"></script>', read(page))

    def test_icons_and_labels(self):
        names = set(re.findall(r"^\s+'?([\w-]+)'?: '<", read('icons.js'), re.M))
        self.assertGreater(len(names), 10)
        for path in sorted(list(STATIC.glob('*.js')) + list(STATIC.glob('*.html'))):
            text = path.read_text(encoding='utf-8')
            used = set(re.findall(r'data-icon="([\w-]+)"', text)) | set(re.findall(r"Icons\.(?:svg|node)\('([\w-]+)'\)", text))
            with self.subTest(file=path.name):
                self.assertEqual(used - names, set())
            if path.suffix == '.html':
                for button in re.findall(r'<button[^>]*data-icon="[^"]*"[^>]*>', text):
                    with self.subTest(file=path.name, button=button[:70]):
                        self.assertIn('aria-label="', button)
            for glyph in ICON_GLYPHS:
                with self.subTest(file=path.name, glyph=glyph):
                    self.assertNotIn(glyph, text)
        self.assertNotIn('>×</button>', read('manager.html'))

    def test_contrast(self):
        tokens = dict(re.findall(r'--([\w-]+):\s*(#[0-9a-fA-F]{6});', read('tokens.css')))
        pairs = [('text', 'bg'), ('text', 'surface'), ('text', 'surface-raised'),
                 ('muted', 'bg'), ('muted', 'surface'), ('muted', 'surface-raised'),
                 ('faint', 'bg'), ('faint', 'surface'), ('faint', 'surface-raised'),
                 ('text', 'accent-bg'), ('text', 'danger-bg'), ('accent', 'bg'), ('danger', 'bg')]
        for fore, back in pairs:
            with self.subTest(pair=f'{fore} on {back}'):
                self.assertGreaterEqual(contrast(tokens[fore], tokens[back]), 4.5)


if __name__ == '__main__':
    unittest.main()
