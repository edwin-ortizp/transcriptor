# CHG-013 · Ajustes unificados en una sola sección
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-10
**Relacionado:** Depende de CHG-010 · Relacionado: CHG-011, CHG-014

## 0. En palabras simples
- Qué vas a ver distinto:
  - Todos los ajustes en un solo lugar: la sección Ajustes, con grupos (Captura y audio, Modelo e idioma, Dictado, Análisis, Privacidad, Diagnóstico).
  - El ⚙ del widget abre un panel rápido (transparencia, copiar, abrir .txt) con «Más ajustes…», que abre esta sección.
  - Ya no hay ajustes escondidos en Dictados ni en un modal de Configuración.
- Cómo comprobarlo tú:
  1. Pulsa ⚙ › «Más ajustes…» en el widget: se abre Ajustes.
  2. Cambia el idioma o el atajo de dictado: queda guardado sin pulsar Guardar.

## 1. Resumen
Hoy los ajustes están en tres sitios: `#settings` del widget, `#settingsDialog` (análisis, compresión, diagnóstico) y el `<details>` de Dictados. Se unifican en `#/ajustes/<grupo>` con filas icono+título+descripción+control (docs/UI-DESIGN §6) y guardado al cambiar, salvo Análisis (credenciales) que conserva Guardar y Probar conexión. El widget conserva solo la transparencia.

## 2. Producto (product-manager)
- Problema / usuario: El usuario no sabe dónde está cada ajuste; CHG-004 prometía los de dictado en Configuración y quedaron en el modal de Dictados.
- Incluye:
  - sección Ajustes con 6 grupos y rutas por grupo
  - migración de todos los campos de los 3 sitios sin perder ninguno
  - ⚙ del widget abre `#/ajustes`
  - guardado al cambiar
- No incluye:
  - nuevos ajustes
  - cambios en los endpoints salvo un agregador si hace falta
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el inventario de campos de los 3 sitios actuales, cuando reviso Ajustes, entonces están todos.
  - Dado un cambio en un ajuste, cuando reinicio la app, entonces se conserva.
  - Dada la API key, cuando la escribo, entonces solo se guarda al pulsar Guardar.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- **Plantilla:** Página de ajustes (docs/UX-DESIGN.md, Anatomía): barra lateral, cabecera de sección y una sola columna de 640 px como máximo.
- **Flujo y cantidad de pasos:**
  - Abrir Ajustes: 1 clic en la barra lateral, o `#/ajustes/<grupo>` (`captura`, `modelo`, `dictado`, `analisis`, `privacidad`, `diagnostico`), que desplaza hasta ese grupo.
  - Desde el widget: ⚙ abre un panel rápido; «Más ajustes…» abre `#/ajustes` en la ventana principal (1 clic más).
  - Desde Dictados: ⋯ › «Ajustes de dictado…» lleva a `#/ajustes/dictado` con historial (Atrás vuelve a Dictados).
  - Cambiar un ajuste: 1 acción, sin Guardar. Análisis: completar y pulsar Guardar.
- **Qué contiene cada pantalla y qué es lo más importante:**
  - **Cabecera:** «Ajustes» y, si hay una reunión en curso, su estado.
  - **Contenido:** seis grupos con título, en este orden:
    - **Captura y audio:** carpeta de transcripciones (Examinar…, Abrir, Restablecer), texto en vivo, detectar voz, comprimir audio de sesiones antiguas.
    - **Modelo e idioma:** modelo (con «Descargar ahora» si falta, e «Importar modelo (.zip)…»), descargar modelos desde, idioma, uso del procesador (solo sin GPU), liberar modelos sin uso, diccionario de reemplazos (Examinar…, Editar).
    - **Dictado:** atajo, al terminar, sonidos, idioma, conservar el audio (días), dictado activado.
    - **Análisis:** URL base, modelo, clave API, analizar automáticamente; debajo, «Límites y tarifas del proveedor» con su propio subtítulo; Guardar y «Probar conexión guardada».
    - **Privacidad:** modo discreto (interruptor con su explicación) e insights en vivo (Apagado / Solo local / Local + IA), que decide si se envía texto a la IA.
    - **Diagnóstico:** Comprobar.
  - **Widget, panel ⚙ rápido:** transparencia, «Opaca al pasar el mouse», Copiar texto, Abrir .txt y «Más ajustes…».
- **Estados:**
  - Guardado al cambiar: casillas, selects, radios y el atajo se guardan al instante; la fila muestra el error si el servidor lo rechaza y vuelve al valor guardado.
  - Campos de texto (carpeta, diccionario, días): se guardan al confirmar (Enter o al salir del campo). Bajo la fila se ve el resultado («Carpeta: …», «N reglas cargadas») o el error.
  - Durante una reunión, Modelo, Idioma y Uso del procesador quedan desactivados con «Termina la reunión para cambiarlo».
  - Descarga: «Descargar ahora» se desactiva y el progreso se ve bajo el modelo; al terminar, el modelo queda elegido.
  - Widget: si el modelo guardado falta, Iniciar no graba y la línea de estado dice «Descarga el modelo en Ajustes».
- **Modo discreto:** Ajustes queda tapado por «Contenido oculto», igual que las demás secciones (las rutas de carpetas pueden revelar nombres). Su botón de la barra ya no se deshabilita.
- **Información necesaria y cuándo se presenta:** cada fila lleva una descripción de una frase solo si hace falta para decidir (p. ej. «Se aplica a sesiones nuevas»). La línea «micrófono · modelo» del widget refleja al instante el modelo elegido en Ajustes.
- **Accesibilidad de uso:** cada control tiene su `<label for>`; los grupos son `<section aria-labelledby>` con `<h2>`; el orden de Tab sigue el de lectura; los mensajes de estado de cada fila usan `role="status"`.

```
Ajustes 1100×760
┌──────────────┬───────────────────────────────────────────────────────────────────┐
│ ◉ Transcriptor│ Ajustes                          ● Grabando 3:12 · Pausar Terminar│
│   Reuniones  ├───────────────────────────────────────────────────────────────────┤
│   Dictados   │   CAPTURA Y AUDIO                                    (640 px máx.) │
│   Diccionario│   ▢ Carpeta de transcripciones                                    │
│ ▸ Ajustes    │     [C:\Users\…\Transcripciones     ] Examinar… Abrir Restablecer  │
│              │     Carpeta: C:\Users\…\Transcripciones                            │
│              │   ◌ Texto en vivo                                          [■]    │
│              │     Gris mientras hablan; se reemplaza al terminar la frase       │
│              │   ◌ Detectar voz antes de transcribir                      [■]    │
│              │   ◌ Comprimir audio de sesiones antiguas          [Comprimir…]    │
│              │   MODELO E IDIOMA                                                 │
│              │   ◌ Modelo                         [Whisper large-v3-turbo ▾]     │
│              │   ◌ Idioma                                       [Español ▾]      │
│ ──────────── │   …  DICTADO · ANÁLISIS · PRIVACIDAD · DIAGNÓSTICO                │
│ ◎ Modo discr.│                                                                   │
└──────────────┴───────────────────────────────────────────────────────────────────┘

Widget · ⚙ panel rápido
┌──────────────────────────────┐
│ Transparencia · 90 %         │
│ ━━━━━━━━━━━━━━━━━●━━         │
│ ☑ Opaca al pasar el mouse    │
│ [Copiar texto] [Abrir .txt]  │
│ [Más ajustes…]               │
└──────────────────────────────┘
```

### 3.2 Visual (ui-designer)
- **Distribución:**
  - `.workspace[data-panel=ajustes]` con desplazamiento vertical; dentro, una columna centrada de 640 px como máximo con 24/32 px de margen.
  - Título de grupo (`h2`): `--fs-meta`, mayúsculas, `--faint`, 24 px por encima.
  - Fila de ajuste (UI-DESIGN §6): rejilla `16px 1fr auto`; icono de 16 px en `--muted`, título en `--text`, descripción en `--muted` `--fs-desc`, control a la derecha. 48 px, o 60 px con descripción, separadas por una línea `--line`.
  - Los controles anchos (carpeta, diccionario, el formulario de Análisis) bajan a una segunda línea a todo el ancho de la fila.
  - Las casillas se muestran como interruptor (UI-DESIGN §6) en `--accent`, sin palabra de estado.
- **Componentes a reutilizar:** `.workspace`, `.section-header`, `#privacyCover`, `.form-grid`, `.hint`, `.error`, `.primary`, `.diagnostic` (`static/manager.css`); iconos de `static/icons.js`.
- **Jerarquía, color, tipografía y espaciado:** solo tokens (`--sp-*`, `--fs-*`, colores de tokens.css).
- **Responsive y contraste:** sin desborde del documento a 760×500; por debajo de 620 px el control pasa bajo el título. Pares de color ya cubiertos por `test_contrast`.

### 3.3 Escritura (ux-writer)
- **Ubicación y estado:** títulos de grupo, títulos y descripciones de fila, el panel rápido del widget.
- **Textos finales:**
  - Grupos: «Captura y audio», «Modelo e idioma», «Dictado», «Análisis», «Privacidad», «Diagnóstico».
  - Filas nuevas o renombradas: «Texto en vivo» / «Gris mientras hablan; se reemplaza al terminar la frase»; «Detectar voz antes de transcribir» / «Omite bloques sin voz. No recorta el respaldo de audio»; «Liberar modelos sin uso» / «Tras 10 minutos; la siguiente sesión los vuelve a cargar»; «Modo discreto» / «Oculta el contenido en todas las ventanas; la captura continúa»; «Insights en vivo» / «Con IA se envían fragmentos al proveedor del análisis»; «Límites y tarifas del proveedor».
  - Bloqueo: «Termina la reunión para cambiarlo».
  - Widget: «Más ajustes…»; «Descarga el modelo en Ajustes».
  - El resto de los textos de los tres sitios se conserva.
- **Reglas de docs/UX-WRITING.md aplicadas:** mayúscula solo al inicio, descripciones sin punto final, verbos de acción en los botones, sin «Avanzado».
- **Criterios de aceptación de los textos:** ningún texto menciona «Configuración», «ventana de ajustes» ni «Aplicar»; los grupos se llaman igual en la sección, en las rutas documentadas y en README.

## 4. Diseño técnico (software-architect)
- **Archivos a crear o modificar:** `app.py`; `static/manager.html`, `static/manager.js`, `static/manager.css`, `static/settings.js` (nuevo), `static/dictations.js`, `static/index.html`, `static/session.js`, `static/insights.js`; pruebas y docs.
- **Enfoque:**
  - Backend:
    - `SettingsReq.language: Literal["", "es", "en"] | None` (422 si no).
    - `StartReq.model` y `language` opcionales; `/start` completa los que falten con `settings.load()`.
    - `POST /settings` y `POST /dictation-settings` emiten `{"type": "settings_changed"}` para que el widget y otras pestañas recarguen.
  - Ajustes en la ventana principal:
    - nuevo `<main class="workspace settings-workspace" data-panel="ajustes" hidden>` con seis `<section class="settings-group" id="settings-<slug>">`;
    - los campos de los tres sitios conservan sus id;
    - se eliminan `#settingsDialog` y `#dictationSettingsDialog`;
    - `settings.js` carga `/settings`, `/models`, `/insights-settings`, `/analysis-settings` y `/dictation-settings`, y guarda cada control al cambiar;
    - `window.showSettings(group)` recarga y desplaza hasta el grupo.
  - `manager.js`:
    - `applyRoute('ajustes')` → `showPanel('ajustes')` + `showSettings`;
    - desaparecen `sectionDialogs`, `openSection` y `pendingSection`;
    - `message()` reenvía `download` y `settings_changed`;
    - el formulario de Análisis (`openSettings`, `submit`, Probar, Comprimir, Diagnóstico) se conserva con los mismos id.
  - `dictations.js`: «Ajustes de dictado…» navega a `#/ajustes/dictado`; el formulario guarda cada cambio con `POST /dictation-settings`; la captura del atajo guarda al soltar la combinación.
  - Widget (`index.html`, `session.js`, `insights.js`):
    - `#settings` queda como panel rápido;
    - `/start` se envía solo con el título;
    - la línea de contexto usa el modelo guardado (o el de la reunión) y se refresca con `settings_changed`;
    - «Más ajustes…» abre `#/ajustes` con el mismo patrón que `#sessions`.
- **Riesgos y mitigación:**
  - Un cliente viejo envía `model` y `language` a `/start` → se siguen aceptando.
  - Guardar una ruta de carpeta en cada tecla → se guarda al confirmar.
  - La clave API guardada por error al salir del campo → Análisis no se guarda al cambiar: solo con Guardar.
  - El modelo por defecto no está descargado → el widget avisa y no inicia; Ajustes ofrece «Descargar ahora».
  - Pruebas y validador que esperan `#model` en el widget o el diálogo → se ajustan en este CHG.
- **Qué NO tocar:** la lógica de grabación, descarga, análisis y dictado; las API salvo lo indicado; el widget fuera de su panel ⚙ y de Iniciar (CHG-014 lo rediseña).

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| `POST /settings {language}` guarda; un idioma inválido da 422 | Unitario | API | `test_sessions.SettingsLanguageTest` |
| `/start` sin modelo ni idioma usa los guardados | Unitario | API | `test_sessions.SettingsLanguageTest` |
| `/settings` y `/dictation-settings` emiten `settings_changed` | Unitario | API | `test_sessions` / `test_dictation` |
| La sección tiene los 6 grupos, sin diálogos de ajustes, y el inventario de campos completo | Estático | UI | `test_ui_static.test_settings_section` |
| El widget solo conserva el panel rápido y «Más ajustes…» | Estático | UI | `test_ui_static.test_settings_section` |
| Rutas por grupo, guardado al cambiar, clave solo con Guardar, modelo en la línea del widget, modo discreto | E2E | UI | `validate_settings_browser` |
| Flujos existentes (análisis, dictados, rutas, nativo) | E2E | UI | `validate_session_ui.py` ajustado |
- **Comando para verificar:** `python -m unittest`, `node --check static/*.js`, `CHROMIUM_PATH=/opt/pw-browsers/chromium python tools/validate_session_ui.py`.
- **Regresión a vigilar:** el dictado usa el modelo guardado; la descarga e importación de modelos; la clave API nunca llega a settings.json.

## 6. Documentación (tech-writer)
- **Docs a actualizar:**
  - `README.md`: widget, carpeta de guardado, modelos, idioma, dictado, análisis, compresión y diagnóstico dicen «Ajustes › grupo».
  - `docs/UX-DESIGN.md` §2 (sin diálogos de sección; ninguna sección se deshabilita en modo discreto) y §5 (contenido de cada grupo; campos de texto al confirmar).

## 7. Tareas
- [x] T1 · Ajustes es una sección con seis grupos y rutas por grupo — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/manager.css, static/manager.js, static/settings.js — Hecho cuando: `#/ajustes/<grupo>` muestra el grupo y no queda `#settingsDialog`
- [x] T2 · Los ajustes se guardan al cambiarlos; Análisis solo con Guardar — Resp: developer — Modelo: estandar — Archivos: static/settings.js, static/dictations.js, app.py — Hecho cuando: el idioma y el atajo se conservan sin pulsar Guardar
- [x] T3 · El widget conserva un panel rápido con «Más ajustes…» e inicia con el modelo guardado — Resp: developer — Modelo: estandar — Archivos: static/index.html, static/session.js, static/insights.js, app.py — Hecho cuando: el widget ya no tiene `#model` y su línea muestra el modelo elegido en Ajustes
- [x] T4 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_sessions.py, test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan
- [x] T5 · Verificar en Windows: ⚙ › «Más ajustes…», cambiar idioma y atajo y reiniciar — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen en WebView2
- [x] T6 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · T5: verificado por el usuario en Windows.
- **Backend** (`app.py`):
  - `SettingsReq.language` (`""`, `es`, `en`; 422 si no).
  - `StartReq.model` y `language` son opcionales; `/start` usa los guardados si faltan, y sigue aceptando los dos campos.
  - `POST /settings` y `POST /dictation-settings` emiten `settings_changed`.
- **Ajustes** (`manager.html`, `settings.js`, `manager.css`):
  - `<main class="workspace settings-workspace" data-panel="ajustes">` con seis `section.settings-group` (`settings-<slug>`) y filas `.setting-row` (icono, título, descripción, control). Los campos conservan sus id.
  - Se eliminaron `#settingsDialog` y `#dictationSettingsDialog`.
  - Las casillas son interruptores (`input.switch`).
  - Iconos nuevos en `icons.js`: folder, globe, chip, gauge, keyboard, download, archive, lightbulb y clipboard.
  - `settings.js` carga y guarda Captura y audio, Modelo e idioma (descarga, importación, idioma bloqueado con Parakeet, bloqueo durante la reunión) y Privacidad. `window.showSettings(grupo)` recarga y desplaza hasta el grupo.
  - Una recarga no pisa el campo que tiene el foco.
- **`manager.js`**:
  - `applyRoute('ajustes')` → `showPanel` + `showSettings`; se quitaron `sectionDialogs`, `openSection` y `pendingSection`.
  - `message()` reenvía `download` y `settings_changed`; `renderCapture` emite `capture-changed`.
  - Análisis: `loadAnalysisSettings` no sobrescribe un formulario con cambios sin guardar (`analysisDirty`); al salir de la sección se vacía la clave.
- **`dictations.js`**:
  - Cada cambio de Ajustes › Dictado se guarda; el atajo, al completar la combinación; los días, al confirmar y con validación.
  - El aviso de plataforma o atajo ocupado va a `#dictationNotice`, separado del error de guardado.
  - «Ajustes de dictado…» navega con historial a `#/ajustes/dictado`.
- **Widget** (`index.html`, `session.js`, `insights.js`):
  - `#settings` es el panel rápido (transparencia, «Opaca al pasar el mouse», Copiar texto, Abrir .txt, «Más ajustes…»).
  - `/start` solo envía el título. Si el modelo guardado falta, avisa «Descarga el modelo en Ajustes».
  - La línea «micrófono · modelo» usa el modelo guardado (o el de la reunión) y se refresca con `settings_changed`.
  - «Más ajustes…» abre `#/ajustes` con el mismo patrón que Sesiones (`openManager`).
- **Pruebas**:
  - Nuevas: `test_sessions.test_saved_language_and_model_are_used_at_start`, el `settings_changed` en `test_dictation`, y `test_ui_static.test_settings_section` y `test_widget_quick_settings` (inventario de campos de los tres sitios).
  - Validador: `validate_settings_browser` comprueba la ruta por grupo; el atajo, el idioma y los días sin botón, con días inválidos; el modelo en la línea del widget; Parakeet; una carpeta inválida; texto en vivo; la clave no guardada; los insights; el modo discreto; el panel rápido y «Más ajustes…»; y las capturas.
  - Flujos ajustados: rutas, dictados, análisis, el bloqueo durante la reunión y la prueba nativa.
- **Hallazgos al validar**:
  - La recarga de Análisis podía sobrescribir la URL recién escrita (fallo intermitente de «Probar conexión»); se corrigió con `analysisDirty`.
  - La recarga por `settings_changed` borraba el error de validación de los días; se corrigió separando `#dictationNotice`.
  - Tras corregirlos, 5 de 5 ejecuciones llegan al corte conocido.
- **Resultados (Linux, Chromium)**:
  - La suite completa pasa: 320 pruebas, 1 omitida.
  - `node --check` y `git diff --check` salen limpios.
  - El validador pasa todo lo de Ajustes y se detiene, como antes, en `#log .line` por la captura sintética.
  - Capturas: settings, settings-dictation, settings-760, settings-private y widget-quick-settings.
- Falta T5 (QA en Windows).

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UX-4 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
- 2026-12-09 — Decisiones del usuario: modelo, idioma, descarga e importación quedan solo en Ajustes y el widget usa lo guardado al iniciar; el ⚙ del widget abre un panel rápido (transparencia, «Opaca al pasar el mouse», Copiar texto, Abrir .txt) con «Más ajustes…». Copiar y Abrir .txt pasarán al menú ⋯ en CHG-014.
- 2026-12-09 — Decisiones de diseño: Privacidad agrupa el modo discreto y los insights en vivo; en modo discreto Ajustes queda tapado, no deshabilitado; los campos de texto se guardan al confirmar (Enter o al salir), no en cada tecla. Ajuste a §1: el widget conserva además Copiar y Abrir .txt.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-10 — Cerrado por el usuario (Compuerta 3) → done/
- LECCIÓN(developer): una recarga asíncrona (al abrir la sección o con `settings_changed`) no debe pisar un campo que la persona está editando: se protege con el foco o con una marca de «sin guardar».
- LECCIÓN(qa-tester): en Playwright, una pestaña en segundo plano no ejecuta transiciones; trae la página al frente antes de una captura.
