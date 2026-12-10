# CHG-018 · Buscar en el texto, exportar y renombrar reuniones
**Estado:** En verificación
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: la búsqueda de Reuniones encuentra palabras dentro del texto y muestra el fragmento; cada reunión tiene «Guardar como…» (.md, .txt, .docx), «Abrir carpeta» y un lápiz para renombrar; al terminar una reunión se pide su nombre.
- Cómo comprobarlo tú: busca una palabra que se dijo en una reunión; expórtala a .docx y ábrela en Word.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Hoy la búsqueda de reuniones solo mira el título y corre en el navegador (`manager.js`), exportar se limita a Obsidian, Insiders o copiar, y renombrar es doble clic en el título del widget, que también sirve para arrastrar.

## 2. Producto (product-manager)
- Problema / usuario: encontrar «la reunión donde se habló de X» y compartir el texto con otros.
- Incluye: búsqueda en el servidor sobre título y texto con fragmento resaltado (como Dictados); «Guardar como…» .md/.txt/.docx; «Abrir carpeta» y «Abrir con la app predeterminada»; lápiz de renombrar en el detalle; pedir nombre al terminar, con sugerencia del análisis si existe.
- No incluye: PDF, compartir por enlace.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado una reunión con «presupuesto» en el texto, cuando busco «presupuesto», entonces aparece con el fragmento resaltado.
  - Dado una reunión, cuando elijo Guardar como… .docx, entonces el archivo abre en Word con hablantes y horas.
  - Dado que termino una reunión, entonces se me pide un nombre y puedo omitirlo.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Plantilla: Lista y detalle (Reuniones) y Widget (pedir nombre al terminar).
- Flujo y cantidad de pasos:
  - Buscar en el texto: escribir en «Buscar reuniones» (1 paso). Cada coincidencia muestra el fragmento con la palabra resaltada; las que coinciden solo por título no muestran fragmento.
  - Exportar: ⋯ de la reunión → «Guardar como…» → elegir .md, .txt o .docx → elegir dónde guardar (2–3 pasos). En el navegador se descarga.
  - Abrir: ⋯ → «Abrir carpeta» o «Abrir con la app predeterminada» (1 paso).
  - Renombrar: lápiz junto al título del detalle → el diálogo existente de renombrar (CHG-010).
  - Al terminar una reunión cuyo título sigue siendo «Reunión», el widget pregunta el nombre (`ui.prompt`). «Omitir» la deja como está.
- Qué contiene cada pantalla y qué es lo más importante:
```
Reuniones  [Buscar reuniones: presupuesto        ]
┌ HOY ───────────────────────────────┐   Reunión de planeación   [✎]  [Obsidian][Insiders] [⋯]
│ Reunión de planeación       10:02  │                                        ┌───────────────────────────┐
│ …revisamos el [presupuesto] de     │                                        │ Renombrar…                │
│ marzo con el equipo…               │                                        │ Guardar como…             │
│ 42:10 · Analizada                  │                                        │ Abrir carpeta             │
└────────────────────────────────────┘                                        │ Abrir con la app predet.  │
                                                                              │ ───────────────────────── │
Widget al terminar:                                                           │ Eliminar…                 │
┌ ¿Cómo se llama esta reunión? ────────┐                                      └───────────────────────────┘
│ Así la encuentras luego en Reuniones │   Guardar como…: [Documento de Word (.docx)] [Markdown (.md)]
│ [Reunión                           ] │                  [Texto (.txt)]                 [Cancelar]
│                  [Omitir] [Guardar]  │
└──────────────────────────────────────┘
```
- Estados (vacío / carga / error / éxito / validaciones): sin coincidencias «No hay reuniones que coincidan · Prueba con otra búsqueda» (existente); error al exportar: aviso con el motivo; éxito: «Guardado en {ruta}» o «Descargado {archivo}». La búsqueda en el texto espera 250 ms tras escribir; mientras tanto filtra por título como hoy.
- Información necesaria y momento de presentación: el fragmento solo cuando hay búsqueda; la pregunta del nombre solo una vez por reunión y solo si el título es el predeterminado.
- Accesibilidad de uso (teclado, foco, errores): el lápiz es un botón con `aria-label` «Renombrar reunión»; el resaltado usa `<mark>`; los diálogos son de `ui-dialogs.js` (foco en el campo o en Cancelar, Esc cancela).

### 3.2 Visual (ui-designer)
- Distribución: el fragmento es una tercera línea de la fila (`.row-snippet`, 2 líneas como máximo); el lápiz va a la derecha del `h1` en `.session-title-row`.
- Componentes existentes a reutilizar (ruta): `static/ui-menu.js` (⋯ de la reunión), `static/ui-dialogs.js` (`ui.prompt`; elección de formato con un diálogo propio de 3 botones en `ui-dialogs.js` → `ui.choose`), `static/icons.js` (`edit`), diálogo `#renameDialog`.
- Jerarquía, color, tipografía y espaciado (tokens): fragmento en `--fs-meta` y `--muted`; `<mark>` con `--accent` al 25 % y texto `--text`.
- Responsive y contraste: a 760 px el fragmento se mantiene en 2 líneas con elipsis.

### 3.3 Escritura (ux-writer)
- Ubicación y estado: menú ⋯ de la reunión, diálogo de formato, avisos, diálogo del widget.
- Textos finales (variables y variantes):
  - Menú: «Renombrar…», «Guardar como…», «Abrir carpeta», «Abrir con la app predeterminada», «Eliminar…».
  - Formato: título «Guardar como…», mensaje «Elige el formato del archivo», botones «Documento de Word (.docx)», «Markdown (.md)», «Texto (.txt)», «Cancelar».
  - Avisos: «Guardado en {ruta}», «Descargado {archivo}», «No se pudo guardar: {motivo}».
  - Lápiz: `aria-label`/`title` «Renombrar reunión».
  - Widget: título «¿Cómo se llama esta reunión?», mensaje «Así la encuentras luego en Reuniones», botones «Guardar» y «Omitir»; aviso «Nombre guardado».
- Reglas de docs/UX-WRITING.md aplicadas: botones con verbo o con el formato explícito; sin «Exportar» en inglés técnico.
- Criterios de aceptación de los textos: los textos anteriores aparecen tal cual.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar: `session_export.py` (nuevo), `session_repository.py`, `app.py`, `static/manager.html`, `static/manager.js`, `static/manager.css`, `static/ui-dialogs.js`, `static/index.html`, `test_session_export.py` (nuevo), `test_sessions.py`, `test_ui_static.py`, `tools/validate_session_ui.py`, README, `docs/UX-DESIGN.md`.
- Enfoque y patrones a seguir:
  - Búsqueda: `SessionRepository.search(q)` recorre las reuniones registradas, lee la transcripción (`txt_path`) con caché por `(mtime_ns, tamaño)` y compara sin mayúsculas ni tildes (`dictation_store.folded`). Devuelve `{session_id, snippet}` con ±60 caracteres alrededor de la primera coincidencia y la posición del resaltado. `GET /sessions/search?q=` (máx. 200 caracteres). Sin índice: cientos de reuniones se leen en milisegundos tras la primera vez.
  - `manager.js`: con búsqueda, debounce de 250 ms, une los resultados del servidor con el filtro por título; pinta el fragmento con nodos de texto y `<mark>` (nada de `innerHTML`).
  - Exportar: `session_export.render(data, fmt)` → bytes para `md`, `txt` y `docx` (`zipfile` con `[Content_Types].xml`, `_rels/.rels`, `word/document.xml`; un párrafo por fragmento con hora y hablante en negrita). `POST /sessions/{sid}/export {format}`: en la ventana nativa abre el diálogo de guardar (`FileDialog.SAVE`, nombre sugerido = nombre de la transcripción) y escribe el archivo; `GET /sessions/{sid}/export?format=` devuelve el archivo como descarga para el navegador.
  - `POST /sessions/{sid}/open-folder` (Explorador con el archivo seleccionado) y `POST /sessions/{sid}/open-file` (`os.startfile` de la transcripción).
  - Widget: al pasar a `finished` con `path`, si el título es «Reunión» y no se preguntó por esa reunión, `ui.prompt`; «Guardar» usa `GET /sessions/{sid}/editing` y `PATCH /sessions/{sid}/title` (existentes).
- Riesgos y mitigación: archivos grandes en la búsqueda → caché por mtime y lectura solo del texto; caracteres de control en .docx → se eliminan antes de escribir el XML; el diálogo de guardar bloquea un hilo del servidor solo mientras está abierto.
- Qué NO tocar: formato de los archivos de reunión, el renombrado de archivos de CHG-010.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Búsqueda en el texto, sin tildes, con fragmento y caché | unit | backend | `test_session_export.SearchTest` |
| md/txt/docx (el .docx abre con `zipfile` y trae hablante y hora) | unit | backend | `test_session_export.ExportTest` |
| Endpoints de búsqueda, exportar y abrir | integración | backend | `test_sessions.test_search_export_and_open` |
| Menú, lápiz, `ui.choose`, fragmento con `<mark>`, pregunta del widget | estático | UI | `test_ui_static.test_search_export_rename` |
| Buscar «presupuesto», descargar .docx, lápiz, nombre al terminar | e2e | navegador | `validate_search_export_browser` |
- Comando para verificar: `python -m unittest` y el validador.
- Regresión a vigilar: filtro por título, renombrar, el menú ⋯ y Eliminar, el fin de reunión en el widget.

## 6. Documentación (tech-writer)
- Docs a actualizar: README (Reuniones: buscar, guardar como, abrir, renombrar), `docs/UX-DESIGN.md` §3 (lista y detalle) y §4 (diálogos).

## 7. Tareas
- [x] T1 · Buscar encuentra palabras dentro del texto y muestra el fragmento — Resp: developer — Modelo: estandar — Archivos: session_repository.py, app.py, static/manager.js, static/manager.css — Hecho cuando: buscar «presupuesto» muestra la reunión con el fragmento resaltado
- [x] T2 · Guardar como… .md, .txt y .docx, y abrir carpeta o archivo — Resp: developer — Modelo: estandar — Archivos: session_export.py, app.py, static/manager.html, static/manager.js, static/ui-dialogs.js — Hecho cuando: el .docx se abre con hablantes y horas
- [x] T3 · Lápiz para renombrar y nombre al terminar — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/index.html — Hecho cuando: el validador renombra desde el lápiz y desde el widget
- [x] T4 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_*.py, tools/validate_session_ui.py — Hecho cuando: §5 pasa
- [ ] T5 · Verificar en Windows: diálogo de guardar, abrir el .docx en Word, Abrir carpeta — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen
- [x] T6 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · developer.
  - `session_export.py` (nuevo): `render(data, fmt)` para .md, .txt y .docx (zipfile con `[Content_Types].xml`, `_rels/.rels` y `word/document.xml`; hora y hablante en negrita; caracteres de control eliminados) y `snippet()` (±60 caracteres alrededor de la primera coincidencia, sin mayúsculas ni tildes, con posiciones correctas aunque el plegado cambie la longitud).
  - `session_repository.py`: `transcript_text()` (texto sin prefijos `[hh:mm:ss] [Hablante]`, caché por mtime y tamaño) y `search()`.
  - `app.py`: `GET /sessions/search?q=` (máx. 200), `GET /sessions/{sid}/export?format=` (descarga), `POST /sessions/{sid}/export` (diálogo de guardar en la ventana nativa; en el navegador devuelve la URL de descarga), `POST /sessions/{sid}/open-folder` (Explorador con el archivo seleccionado) y `/open-file`.
  - UI: fragmento `.row-snippet` con `<mark>` hecho con nodos de texto, debounce de 250 ms y filas que crecen solo con fragmento; menú ⋯ con Guardar como…, Abrir carpeta y Abrir con la app predeterminada; `ui.choose` en `ui-dialogs.js`; lápiz `#renameInline` (ícono `edit`) que abre el renombrado existente; el widget pide el nombre al terminar una reunión con título «Reunión» (una vez por reunión, `GET …/editing` + `PATCH …/title`).
  - Pruebas: `test_session_export` (4), `test_sessions.test_search_export_and_open`, `test_ui_static.test_search_export_rename`; validador `validate_search_export_browser` (busca «QZTHIRD», descarga y abre el .docx, lápiz, nombre desde el widget con un fin de reunión simulado).
  - Resultados: `python -m unittest` OK (1 omitida); `node --check` y `git diff --check` limpios; el validador pasa lo nuevo y llega a la parada conocida.
  - Capturas: `meetings-search.png`, `export-choose.png`, `widget-name-meeting.png`.
  - Pendiente T5: el diálogo de guardar nativo, abrir el .docx en Word y «Abrir carpeta» solo se prueban en Windows.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-10 — Origen: análisis de usabilidad pedido por el usuario. Hallazgos UX-18 a UX-20.
- 2026-12-10 — Decisión de diseño: búsqueda por lectura directa con caché por fecha de modificación, sin índice (plan aprobado).
- 2026-12-10 — Decisión de diseño: el análisis termina minutos después de la reunión, así que el nombre se pide con el título actual y sin esperar una sugerencia de la IA.
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Implementación terminada → En verificación
