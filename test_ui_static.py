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
                 ('text', 'accent-bg'), ('text', 'danger-bg'), ('accent', 'bg'), ('danger', 'bg'),
                 ('text', 'surface-selected'), ('muted', 'surface-selected'), ('danger', 'surface-raised')]
        for fore, back in pairs:
            with self.subTest(pair=f'{fore} on {back}'):
                self.assertGreaterEqual(contrast(tokens[fore], tokens[back]), 4.5)


class ManagerShellTest(unittest.TestCase):
    """CHG-010: sidebar sections, routes and the capture header in the main window."""

    def test_manager_shell(self):
        html = read('manager.html')
        sidebar = html[html.index('<aside class="sidebar"'):html.index('</aside>')]
        sections = re.findall(r'<button id="(\w+)"[^>]*data-section="([\w-]+)"', sidebar)
        self.assertEqual(sections, [('navMeetings', 'reuniones'), ('showDictations', 'dictados'),
                                    ('showDictionary', 'diccionario'), ('configure', 'ajustes')])
        self.assertIn('aria-label="Secciones"', sidebar)
        for name in ('Reuniones', 'Dictados', 'Diccionario', 'Ajustes', 'Modo discreto', 'Mostrar widget'):
            self.assertIn(f'<span class="label">{name}</span>', sidebar)
        # The old top button bar and its badge are gone; the section header carries the capture state.
        self.assertNotIn('class="header-actions"', html)
        self.assertNotIn('id="sessionBadge"', html)
        for element in ('sectionTitle', 'capture', 'captureState', 'captureTime', 'captureTitle', 'capturePause',
                        'captureStop', 'prepare', 'sessionMeta', 'sessionMenuButton', 'listMenuButton'):
            self.assertIn(f'id="{element}"', html)
        self.assertIn('id="sessionList" role="listbox"', html)
        self.assertIn('placeholder="Buscar reuniones"', html)
        for menu in ('listMenu', 'sessionMenu'):
            self.assertRegex(html, rf'id="{menu}" class="ui-menu" role="menu" hidden')
        self.assertIn('>Renombrar…</button>', html)
        self.assertIn('>Eliminar…</button>', html)
        self.assertIn('>Abrir archivo…</button>', html)
        order = [html.index(f'<script src="/static/{name}"></script>') for name in
                 ('icons.js', 'ui-dialogs.js', 'ui-menu.js', 'router.js', 'manager.js', 'dictations.js')]
        self.assertEqual(order, sorted(order))
        # Every route the router knows is one the API accepts.
        router = read('router.js')
        self.assertIn("const SECTIONS = ['reuniones', 'dictados', 'diccionario', 'ajustes'];", router)
        manager = read('manager.js')
        self.assertIn("title:'¿Terminar la reunión?'", manager)
        self.assertIn("'Esa reunión ya no existe'", manager)
        css = read('manager.css')
        self.assertIn('grid-template-columns: 200px minmax(0, 1fr)', css)
        self.assertIn('grid-template-columns: 56px minmax(0, 1fr)', css)


    def test_dictations_section(self):
        """CHG-011: Dictados is a panel of the main window, not a dialog."""
        html = read('manager.html')
        self.assertNotIn('id="dictationsDialog"', html)
        self.assertIn('<main class="workspace" data-panel="reuniones">', html)
        self.assertIn('<main class="workspace" data-panel="dictados" hidden>', html)
        self.assertNotIn('id="dictationSettingsDialog"', html)  # its fields moved to Ajustes › Dictado (CHG-013)
        self.assertIn('id="dictationList" role="listbox"', html)
        self.assertIn('placeholder="Buscar dictados"', html)
        self.assertIn('>Ajustes de dictado…</button>', html)
        self.assertIn('>Borrar…</button>', html)
        days = re.findall(r'role="menuitemradio" data-days="(\d+)"', html)
        self.assertEqual(days, ['0', '7', '30', '90', '365'])
        # The privacy cover sits outside every panel, so it covers whichever is shown.
        self.assertLess(html.index('id="privacyCover"'), html.index('data-panel="reuniones"'))
        script = read('dictations.js')
        for text in ('Aún no hay dictados', 'Ningún dictado coincide', 'Ese dictado ya no existe', 'Dictado copiado',
                     "title:'¿Borrar este dictado?'", 'Se pegó en', 'Micrófono'):
            self.assertIn(text, script)
        self.assertIn("section === 'reuniones' || section === 'dictados'", read('router.js'))


    def test_dictionary_section(self):
        """CHG-012: Diccionario is a panel with its view switch in the section header."""
        html = read('manager.html')
        self.assertNotIn('id="dictionaryDialog"', html)
        self.assertIn('<main class="workspace dictionary-workspace" data-panel="diccionario" hidden>', html)
        tools = html[html.index('data-for="diccionario"'):]
        tools = tools[:tools.index('</div>')]
        self.assertIn('aria-label="Vistas del diccionario"', tools)
        self.assertEqual(re.findall(r'data-dictionary-view="(\w+)"[^>]*>([^<]+)<', tools),
                         [('personal', 'Vocabulario'), ('mappings', 'Reemplazos'), ('system', 'Del sistema')])
        for section in ('dictionarySystem', 'dictionaryMappings', 'dictionaryPersonal'):
            self.assertIn(f'<section id="{section}"', html)
        script = read('dictionary.js')
        self.assertIn('window.showDictionary', script)
        self.assertNotIn('showModal', script)
        self.assertNotIn('sectionDialogs', read('manager.js'))


    # Every field of the three places that held settings before CHG-013: the widget ⚙ panel, the «Configurar
    # análisis» dialog and the «Ajustes de dictado» dialog. «Aplicar» buttons are gone: text fields save on confirm.
    WIDGET_SETTINGS = ('outputDir', 'outputBrowse', 'outputReset', 'outputOpen', 'outputInfo', 'live', 'model',
                       'dlBtn', 'importBtn', 'dlsource', 'modelHint', 'modelSource', 'speechDetection',
                       'unloadModels', 'cpuField', 'cpumode', 'insightDefault', 'lang',
                       'opacity', 'opv', 'ophover')  # transparency moved in CHG-014
    DICTIONARY_FILES = ('dict', 'browse', 'dictOpen', 'dictInfo')  # in Diccionario › Reemplazos since CHG-016
    ANALYSIS_SETTINGS = ('baseUrl', 'apiModel', 'apiKey', 'keyState', 'clearKey', 'automatic', 'outputParam',
                         'contextTokens', 'outputTokens', 'partialTokens', 'consolidationTokens', 'finalTokens',
                         'requestsMinute', 'tokensMinute', 'tokenizerEncoding', 'chunkChars', 'maxCalls', 'timeout',
                         'inputPrice', 'outputPrice', 'compressAudio', 'compressionState', 'runDiagnostics',
                         'diagnosticsState', 'diagnosticsList', 'settingsState', 'testApi')
    DICTATION_SETTINGS = ('dictationHotkey', 'dictationSounds', 'dictationLanguage', 'dictationRetention',
                          'dictationEnabled', 'dictationSettingsError')
    # CHG-014: the widget ⋯ menu, in order, with the ids the header buttons had.
    WIDGET_MENU = (('menuitem', 'sessions', 'Abrir reuniones'), ('menuitem', 'copy', 'Copiar texto'),
                   ('menuitem', 'open', 'Abrir .txt'), ('menuitemcheckbox', 'pin', 'Fijar encima'),
                   ('menuitem', 'openSettings', 'Ajustes…'))

    def test_vocabulary_and_replacements(self):
        """CHG-016: Vocabulario and Reemplazos are separate, the files row sits with the replacements, the insight
        rules live in Ajustes › Análisis and no visible text says «mapping»."""
        html = read('manager.html')
        dictionary = html[html.index('data-panel="diccionario"'):]
        dictionary = dictionary[:dictionary.index('</main>')]
        settings = html[html.index('data-panel="ajustes"'):]
        settings = settings[:settings.index('</main>')]
        replacements = dictionary[dictionary.index('id="dictionaryMappings"'):dictionary.index('id="dictionaryPersonal"')]
        for name in self.DICTIONARY_FILES:
            with self.subTest(files=name):
                self.assertEqual(html.count(f'id="{name}"'), 1)
                self.assertIn(f'id="{name}"', replacements)
        self.assertIn('Archivos de reemplazos', replacements)
        self.assertNotIn('Diccionario de reemplazos', html)
        self.assertIn('Se aplican a reuniones y dictados nuevos', replacements)
        self.assertIn('<th>Se transcribe como</th><th>Escribir</th>', replacements)
        analysis = settings[settings.index('id="settings-analisis"'):settings.index('id="settings-privacidad"')]
        for name in ('dictionaryInsights', 'insightRuleForm', 'insightRulesRows', 'insightExclusionForm', 'insightTest'):
            with self.subTest(rules=name):
                self.assertIn(f'id="{name}"', analysis)
        self.assertIn('Reglas de insights', analysis)
        vocabulary = dictionary[dictionary.index('id="dictionaryPersonal"'):]
        for text in ('Whisper los recibe como pistas', 'Parakeet no usa el vocabulario; sí lo usa la revisión.',
                     'Agregar palabra', 'Desde un reemplazo', 'id="vocabularyFromReplacements" class="chip-list readonly"',
                     'id="vocabularyModelNote"'):
            with self.subTest(vocabulary=text):
                self.assertIn(text, vocabulary)
        # «mapping» only survives in ids, classes and API paths, never as visible text.
        visible = re.sub(r'<[^>]+>', ' ', html)
        self.assertNotRegex(visible.lower(), r'mapping')
        for name in ('dictionary.js', 'review.js', 'session-edits.js', 'manager.js', 'personal-terms.js', 'settings.js'):
            # A literal with spaces is prose; ids, classes and API paths have none.
            for a, b in re.findall(r"'([^'\n]*)'|`([^`\n]*)`", read(name)):
                literal = a or b
                if ' ' in literal and re.search(r'(?i)\bmappings?\b', literal):
                    with self.subTest(script=name, text=literal):
                        self.fail('visible text mentions «mapping»')
        manager = read('manager.js')
        self.assertIn("const dictionaryViews = {vocabulario:'personal', reemplazos:'mappings', sistema:'system'};", manager)
        self.assertIn("const dictionaryAliases = {terminos:'personal', mappings:'mappings'};", manager)
        self.assertIn("if (target.view === 'reglas') { route.go(route.format('ajustes', 'analisis')", manager)
        self.assertIn("selectionMapping.textContent = 'Siempre escribir como…'", manager)
        self.assertIn("$('dictationText').contains(node)", manager)
        self.assertIn("title:'¿Aplicarlo también a esta reunión?'", manager)
        script = read('dictionary.js')
        self.assertIn("window.quickReplacement=", script)
        self.assertIn("const ask=`Cuando se transcriba «${source}», escribir:`;", script)
        self.assertIn("ui.prompt({title:'Siempre escribir como…',message:ask,label:ask", script)
        self.assertIn("/dictionary/mappings/create-personal", script)
        self.assertIn("window.loadDictionaryFiles", read('settings.js'))
        self.assertIn("window.loadInsightRules?.()", read('settings.js'))
        self.assertIn("'/dictionary/vocabulary'", read('personal-terms.js'))

    def test_search_export_rename(self):
        """CHG-018: search inside the text with a highlighted fragment, Guardar como…, open, pencil, name at the end."""
        html, manager, widget = read('manager.html'), read('manager.js'), read('index.html')
        menu = html[html.index('id="sessionMenu"'):]
        menu = menu[:menu.index('</div>')]
        self.assertEqual(re.findall(r'role="menuitem"[^>]*>([^<]+)<', menu),
                         ['Renombrar…', 'Guardar como…', 'Abrir carpeta', 'Abrir con la app predeterminada', 'Eliminar…'])
        self.assertIn('<button id="renameInline" type="button" class="icon-only" aria-label="Renombrar reunión" title="Renombrar reunión" data-icon="edit" disabled></button>', html)
        self.assertIn("$('renameInline').onclick = () => $('renameSession').click();", read('session-edits.js'))
        self.assertIn("edit: '", read('icons.js'))
        self.assertIn("api('/sessions/search?q=' + encodeURIComponent(query))", manager)
        self.assertIn("const mark = document.createElement('mark'); mark.textContent = hit.match;", manager)
        self.assertIn('fragment.append(hit.before, mark, hit.after)', manager)  # text nodes, never markup
        self.assertIn("}, 250);", manager)
        for text in ("title:'Guardar como…', message:'Elige el formato del archivo'", "label:'Documento de Word (.docx)'",
                     "label:'Markdown (.md)'", "label:'Texto (.txt)'", 'notify(`Guardado en ${result.path}`)',
                     'notify(`No se pudo guardar: ${e.message}`)', '/open-folder', '/open-file'):
            with self.subTest(manager=text):
                self.assertIn(text, manager)
        self.assertIn("choose: (options) => open(options || {}, 'choose'),", read('ui-dialogs.js'))
        for text in ("title:'¿Cómo se llama esta reunión?', message:'Así la encuentras luego en Reuniones'",
                     "confirmLabel:'Guardar', cancelLabel:'Omitir'", "'Nombre guardado'", 'askedName.has(m.session_id)'):
            with self.subTest(widget=text):
                self.assertIn(text, widget)

    def test_analysis_providers(self):
        """CHG-019: a provider selector fills the URL and limits; only Personalizado shows them."""
        import analysis
        html, manager = read('manager.html'), read('manager.js')
        self.assertEqual(re.findall(r'<option value="(\w+)">([^<]+)</option>', html[html.index('id="apiProvider"'):html.index('id="providerHint"')]),
                         [('openai', 'OpenAI'), ('openrouter', 'OpenRouter'), ('ollama', 'Ollama (local)'), ('custom', 'Personalizado')])
        limits = html[html.index('<div id="providerLimits">'):html.index('<div class="settings-actions">')]
        for name in ('outputParam', 'contextTokens', 'outputTokens', 'chunkChars', 'inputPrice', 'outputPrice'):
            with self.subTest(limit=name):
                self.assertIn(f'id="{name}"', limits)
        self.assertIn("Límites y tarifas del proveedor", limits)
        self.assertIn("if (config.model) showProvider(providerOf(config)); else applyProvider('openai');", manager)
        self.assertIn("$('providerLimits').hidden = !custom; $('baseUrl').readOnly = !custom;", manager)
        self.assertIn("'Ollama no usa clave; se guardará «ollama» como marcador'", manager)
        # Every preset is a configuration the backend accepts.
        block = re.search(r'const PROVIDER_BASE = \{(.*?)\};\nconst PROVIDERS = \{(.*?)\n\};', manager, re.S)
        to_py = lambda text: eval('{' + re.sub(r'(^|[{,]\s*)(\w+):', r'\1"\2":', text.strip().replace('null', 'None')) + '}')
        base = to_py(block.group(1))
        for name, body in re.findall(r'\n  (\w+): \{(.*?)\},', block.group(2) + '\n', re.S):
            with self.subTest(provider=name):
                preset = {**base, **to_py(body.replace('\n', ' '))}
                preset.pop('hint')
                analysis.validate_config({**analysis.DEFAULTS, **preset})

    def test_dictation_replacements(self):
        """CHG-020: «Crear reemplazo…» in the dictation menu, and applying it to that dictation."""
        html, script, manager = read('manager.html'), read('dictations.js'), read('manager.js')
        menu = html[html.index('id="dictationItemMenu"'):]
        menu = menu[:menu.index('</div>')]
        self.assertEqual(re.findall(r'role="menuitem"[^>]*>([^<]+)<', menu), ['Volver a transcribir', 'Crear reemplazo…', 'Borrar…'])
        for text in ("title:'¿Qué se transcribe mal?', message:'Escribe la palabra o frase tal como aparece'",
                     "confirmLabel:'Continuar'", "window.quickReplacement?.(source)",
                     "title:'¿Aplicarlo también a este dictado?', message:'Cambia el texto guardado; el audio no cambia', confirmLabel:'Aplicar'",
                     "/apply-replacements`, 'POST'", "'Dictado actualizado' : 'Este dictado no tenía esa palabra'",
                     "$('replaceInDictation').disabled = !item.text || busy || privateView;"):
            with self.subTest(text=text):
                self.assertIn(text, script)
        self.assertIn("if (place === 'dictation') return window.offerDictationReplacement?.();", manager)
        # Two dialogs in a row: the first one's late "close" must not settle the second.
        dialogs = read('ui-dialogs.js')
        self.assertIn('if (settled) return;', dialogs)
        self.assertIn('if (active && active.finish === done) active = null;', dialogs)

    def test_settings_section(self):
        """CHG-013: Ajustes is one page with six titled groups and every setting of the app."""
        html = read('manager.html')
        self.assertIn('<main class="workspace settings-workspace" data-panel="ajustes" hidden>', html)
        for dialog in ('settingsDialog', 'dictationSettingsDialog'):
            self.assertNotIn(f'id="{dialog}"', html)
        page = html[html.index('data-panel="ajustes"'):]
        page = page[:page.index('</main>')]
        groups = re.findall(r'<section class="settings-group" id="settings-(\w+)"[^>]*>\s*<h2[^>]*>([^<]+)</h2>', page)
        self.assertEqual(groups, [('captura', 'Captura y audio'), ('modelo', 'Modelo e idioma'), ('dictado', 'Dictado'),
                                  ('analisis', 'Análisis'), ('privacidad', 'Privacidad'), ('diagnostico', 'Diagnóstico')])
        for name in self.WIDGET_SETTINGS + self.ANALYSIS_SETTINGS + self.DICTATION_SETTINGS + ('discreetSetting',):
            with self.subTest(field=name):
                self.assertEqual(html.count(f'id="{name}"'), 1)
                self.assertIn(f'id="{name}"', page)
        self.assertEqual(page.count('name="dictationPaste"'), 2)
        self.assertNotIn('<details', page)  # no «Avanzado» fold (docs/UX-DESIGN.md §5)
        self.assertNotIn('>Aplicar<', page)
        # Each label points to a field that exists.
        for target in re.findall(r'<label for="(\w+)"', page):
            with self.subTest(label=target):
                self.assertIn(f'id="{target}"', page)
        self.assertIn('Termina la reunión para cambiarlo', page)
        self.assertIn('<script src="/static/settings.js"></script>', html)
        self.assertLess(html.index('/static/dictations.js'), html.index('/static/settings.js'))
        manager = read('manager.js')
        self.assertIn("ajustes:'Ajustes'", manager)
        self.assertIn("const settingsGroups = ['captura','modelo','dictado','analisis','privacidad','diagnostico'];", manager)
        self.assertNotIn("$('configure').disabled", manager)  # no section is disabled in discreet mode
        self.assertIn("route.format('ajustes', 'dictado')", read('dictations.js'))
        self.assertIn('window.showSettings', read('settings.js'))

    def test_widget_settings_moved(self):
        """CHG-013/014: the widget repeats no setting; model, language and transparency come from Ajustes."""
        widget = read('index.html')
        for name in self.WIDGET_SETTINGS + self.DICTIONARY_FILES + ('settings', 'gear', 'moreSettings'):
            with self.subTest(moved=name):
                self.assertNotIn(f'id="{name}"', widget)
        self.assertIn("sessionAction('/start', { title: $('title').textContent })", widget)
        self.assertIn("openManager('#/ajustes')", read('session.js'))
        self.assertNotIn('insightDefault', read('insights.js'))
        self.assertIn("api('/opacity', 'POST'", read('settings.js'))
        self.assertIn('Transparencia del widget', read('manager.html'))

    def test_widget_header_menu(self):
        """CHG-014: the header keeps title, sources, ⋯, minimize and close; the rest lives in the ⋯ menu."""
        widget = read('index.html')
        header = widget[widget.index('<header'):widget.index('</header>')]
        menu = header[header.index('<div id="widgetMenu"'):header.index('</div>', header.index('<div id="widgetMenu"'))]
        self.assertIn('class="ui-menu" role="menu"', menu)
        items = re.findall(r'role="(menuitem\w*)" id="(\w+)"[^>]*>([^<]+)<', menu)
        self.assertEqual(tuple(items), self.WIDGET_MENU)
        self.assertEqual(menu.count('<hr>'), 2)
        self.assertIn('id="widgetMenuButton" title="Más acciones" aria-label="Más acciones"', header)
        # CHG-021: the eye is back in the header, one click to hide or show.
        self.assertIn('id="discretion" title="Ocultar contenido" aria-label="Ocultar contenido" aria-pressed="false" data-icon="privacy"', header)
        for name in ('min', 'close'):
            self.assertIn(f'id="{name}"', header)
        outside = header.replace(menu, '')
        self.assertEqual(re.findall(r'<button[^>]*class="ic[^"]*" id="(\w+)"', outside), ['discretion', 'widgetMenuButton', 'min', 'close'])
        self.assertIn('<script src="/static/ui-menu.js"></script>', widget)
        self.assertIn("ui.menu($('widgetMenuButton'), $('widgetMenu'))", read('session.js'))
        self.assertIn('[role=menuitemcheckbox]', read('ui-menu.js'))
        self.assertIn('.ui-menu {', read('tokens.css'))
        self.assertNotIn('.ui-menu', read('manager.css'))
        # Footer hierarchy: only the main button is filled; Terminar is never red.
        self.assertIn('background: var(--accent-bg); border: 1px solid var(--accent-line)', widget)
        self.assertNotIn('#toggle.on', widget)
        self.assertIn("--lvl", widget)
        self.assertIn('body.discreet .tools > :not(#discretion) { display:none !important; }', widget)
        self.assertNotIn('reveal', widget + read('session.js'))
        # CHG-021: both windows warn when the app was updated while it runs.
        notice = 'role="alert" hidden>Se actualizó la app · Sal desde la bandeja y vuelve a abrirla<'
        for page in (widget, read('manager.html')):
            self.assertIn(notice, page)
            self.assertIn('<script src="/static/update-check.js"></script>', page)
        self.assertIn('box.hidden = !info.stale;', read('update-check.js'))
        self.assertIn("eye.setAttribute('aria-pressed', String(enabled)); eye.title = label;", read('session.js'))


    def test_first_run_ui(self):
        """CHG-017: welcome on first use, download card in the widget, «Reuniones» everywhere."""
        manager = read('manager.html')
        dialog = manager[manager.index('<dialog id="welcomeDialog"'):]
        dialog = dialog[:dialog.index('</dialog>')]
        for name in ('welcomeModel', 'welcomeMic', 'welcomeUseMic', 'welcomeHotkey', 'welcomeLater', 'welcomeStart'):
            self.assertIn(f'id="{name}"', dialog)
        self.assertIn('>Bienvenida<', dialog)
        self.assertIn('Tres cosas y listo. Puedes cambiarlas después en Ajustes.', dialog)
        self.assertLess(manager.index('/static/settings.js'), manager.index('/static/welcome.js'))
        welcome = read('welcome.js')
        self.assertIn("(await api('/info')).onboarding", welcome)
        self.assertIn("{ onboarded: true }", welcome)
        widget = read('index.html')
        card = widget[widget.index('<section id="modelCard"'):]
        card = card[:card.index('</section>')]
        self.assertIn('>Falta el modelo<', card)
        self.assertIn('role="progressbar"', card)
        self.assertIn('>Descargar modelo</button>', card)
        self.assertIn("post('/download/' + m.download)", widget)
        self.assertIn("if (r.pending && await ui.confirm", widget)  # pending transcription still asks
        for name in ('index.html', 'manager.html', 'session.js', 'manager.js', 'settings.js'):
            with self.subTest(file=name):
                self.assertNotIn('Sesiones', read(name))
                self.assertNotIn('Sesión guardada', read(name))

    def test_call_suggestion_ui(self):
        """CHG-015: the suggestion window and its settings."""
        call = read('call.html')
        for name, text in (('callRecord', 'Grabar'), ('callDismiss', 'Ahora no'), ('callFinish', 'Terminar reunión'),
                           ('callKeep', 'Seguir grabando')):
            self.assertRegex(call, f'id="{name}"[^>]*>(<span[^>]*></span>)?{text}</button>')
        self.assertIn('`No sugerir para ${offer.app}`', call)
        self.assertIn("'La llamada terminó'", call)
        self.assertIn('¿Grabar y transcribir la reunión?', call)
        for url in ('/call/record', '/call/dismiss', '/call/ignore', '/call/finish', '/call/keep'):
            self.assertIn(f"act('{url}')", call)
        manager = read('manager.html')
        page = manager[manager.index('id="settings-captura"'):manager.index('id="settings-modelo"')]
        self.assertIn('Sugerir grabar al detectar una llamada', page)
        self.assertIn('id="callSuggest"', page)
        self.assertIn('Apps que no se sugieren', page)
        self.assertIn('id="callIgnoreList"', page)
        self.assertIn("textContent: 'Ninguna'", read('settings.js'))

if __name__ == '__main__':
    unittest.main()
