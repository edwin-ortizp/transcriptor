# CHG-016 · Vocabulario y reemplazos por separado
**Estado:** En verificación
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: el Diccionario separa «Vocabulario» (nombres y siglas que el modelo debe reconocer) de «Reemplazos» (cuando se transcriba X, escribir Y). Ya no hay una ruta de archivo en Ajustes, y puedes crear un reemplazo seleccionando una palabra en una reunión o un dictado.
- Cómo comprobarlo tú: agrega «Kubernetes» al vocabulario y «cubernetis → Kubernetes» a los reemplazos; dicta la palabra y mira que salga bien.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Hoy «Mis términos» no llega al modelo (solo evita palabras sospechosas en la revisión), mientras que el vocabulario que sí llega a Whisper se deduce en silencio de los destinos de los mappings que empiezan con mayúscula (`corrections.hotwords()`). El mismo archivo se gestiona en Ajustes › Modelo y en Diccionario › Mis mappings, el predeterminado es una ruta del autor (`corrections.py:7`) y las Reglas de insights viven en el Diccionario sin relación con el reconocimiento.

## 2. Producto (product-manager)
- Problema / usuario: no se entiende dónde enseñar palabras al modelo ni la diferencia entre términos y mappings.
- Incluye: vista Vocabulario (une Mis términos y los hotwords; se envía a Whisper; aviso cuando el modelo no lo usa, p. ej. Parakeet); vista Reemplazos con prueba en vivo y el archivo elegido ahí; predeterminado `%LOCALAPPDATA%\Transcriptor\mappings.tsv` creado al primer uso; «Diccionarios del sistema» como consulta secundaria; Reglas de insights pasan a Ajustes › Análisis; «Siempre escribir como…» desde una selección en reuniones y dictados; «mapping» → «reemplazo» en toda la UI.
- No incluye: cambiar el formato TSV, sincronización en la nube.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un término en Vocabulario, cuando se transcribe con Whisper, entonces va en los hotwords aunque no exista un reemplazo.
  - Dado un usuario nuevo, cuando abre Reemplazos, entonces no ve una ruta inexistente: se crea su archivo personal al agregar el primero.
  - Dado que selecciono «cubernetis» en una reunión, cuando elijo «Siempre escribir como…» y escribo «Kubernetes», entonces queda un reemplazo nuevo.
  - Ajustes ya no tiene la fila «Diccionario de reemplazos».

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Plantilla: Lista y detalle, variante de tabla (Diccionario) y Página de ajustes (Reglas de insights en Análisis).
- Flujo y cantidad de pasos:
  - Diccionario con tres vistas: **Vocabulario** (por defecto), **Reemplazos** y **Del sistema**. Rutas `#/diccionario/{vocabulario,reemplazos,sistema}`; las viejas (`terminos`, `mappings`) redirigen y `reglas` lleva a `#/ajustes/analisis`.
  - Enseñar una palabra al modelo: Vocabulario → escribir → Agregar (1 paso).
  - Corregir una palabra mal transcrita: seleccionarla en una reunión o un dictado → «Siempre escribir como…» → escribir la forma correcta → Guardar. En una reunión se ofrece además aplicarlo a esa reunión (abre la vista previa de «Reaplicar reemplazos»).
  - Sin archivo de reemplazos, el primero que se agrega crea el archivo personal (`%LOCALAPPDATA%\Transcriptor\mappings.tsv`); no hay que pulsar «Crear archivo».
- Qué contiene cada pantalla y qué es lo más importante:
```
Diccionario   [Vocabulario] [Reemplazos] [Del sistema]
┌ Vocabulario ────────────────────────────────────────────────────────────┐
│ Nombres, siglas y palabras que el modelo debe reconocer. Whisper los    │
│ recibe como pistas y la revisión no los marca como sospechosos.         │
│ ⚠ Parakeet no usa el vocabulario; sí lo usa la revisión. (solo Parakeet)│
│ [ Ej.: nombre de un producto o sigla        ] [Agregar]                 │
│ Término                                   Acciones                      │
│ Kubernetes                                [Eliminar]                    │
│ DESDE UN REEMPLAZO  (se editan en Reemplazos)                           │
│ (Siigo) (SGSI) (OpenAI)                                                 │
└─────────────────────────────────────────────────────────────────────────┘
┌ Reemplazos ─────────────────────────────────────────────────────────────┐
│ Cuando se transcriba lo de la izquierda, se escribe lo de la derecha.   │
│ Se aplican a reuniones y dictados nuevos.                               │
│ Archivos  [C:\…\mappings.tsv          ] [Examinar…] [Editar]            │
│ [Buscar…]                         [Recargar] [Agregar reemplazo]        │
│ Se transcribe como │ Escribir │ Coincidencia │ Mayúsculas │ Archivo │ … │
└─────────────────────────────────────────────────────────────────────────┘
Selección en una reunión o dictado:  «cubernetis» → [Siempre escribir como…]
```
- Estados (vacío / carga / error / éxito / validaciones): Vocabulario vacío «Aún no hay palabras»; «Desde un reemplazo» vacío «Ninguna». Error al guardar un reemplazo rápido: aviso con el motivo. Éxito: «Reemplazo guardado · se aplica a reuniones y dictados nuevos».
- Información necesaria y momento de presentación: el aviso de Parakeet solo si el modelo guardado es Parakeet.
- Accesibilidad de uso (teclado, foco, errores): el selector de vistas conserva `aria-pressed`; el diálogo de «Siempre escribir como…» es `ui.prompt` (foco en el campo, Esc cancela).

### 3.2 Visual (ui-designer)
- Distribución: se mantiene la variante de tabla de CHG-012; «Desde un reemplazo» usa la lista de chips de CHG-015 (`.chip-list`); la fila de archivos usa `.setting-line`.
- Componentes existentes a reutilizar (ruta): `static/ui-dialogs.js` (`ui.prompt`, `ui.confirm`), `.chip-list` y `.setting-line` de `static/manager.css`, `#mappingFromSelection` (botón flotante existente).
- Jerarquía, color, tipografía y espaciado (tokens): títulos de bloque como `h3` de la sección; aviso de Parakeet en `--warn`.
- Responsive y contraste: sin cambios respecto a CHG-012.

### 3.3 Escritura (ux-writer)
- Ubicación y estado: selector de vistas, textos de las vistas, botones, botón de selección, aviso, Ajustes › Análisis.
- Textos finales (variables y variantes):
  - Vistas: «Vocabulario», «Reemplazos», «Del sistema».
  - Vocabulario: «Nombres, siglas y palabras que el modelo debe reconocer. Whisper los recibe como pistas y la revisión no los marca como sospechosos.»; «Parakeet no usa el vocabulario; sí lo usa la revisión.»; «Agregar palabra»; «Desde un reemplazo»; «Destinos de tus reemplazos que empiezan con mayúscula. Se editan en Reemplazos.»; «Ninguna».
  - Reemplazos: «Cuando se transcriba lo de la izquierda, se escribe lo de la derecha. Se aplican a reuniones y dictados nuevos; para una reunión anterior usa «Reaplicar reemplazos» en su detalle.»; «Archivos de reemplazos»; columnas «Se transcribe como», «Escribir»; «Agregar reemplazo», «Guardar reemplazo», «Editar reemplazo», «Aplicar reemplazos guardados», «Buscar reemplazos», «No hay reemplazos para mostrar.», «¿Eliminar el reemplazo «{origen}»?», «Reemplazo eliminado. Respaldo: {ruta}».
  - Selección: «Siempre escribir como…»; diálogo «Siempre escribir como…» / «Cuando se transcriba «{texto}», escribir:» / «Guardar»; luego en reuniones «¿Aplicarlo también a esta reunión?» / «Ver cambios».
  - Reuniones: «Reaplicar reemplazos»; revisión: «Crear reemplazo», «Ver reemplazos».
- Reglas de docs/UX-WRITING.md aplicadas: español sin anglicismos («mapping» → «reemplazo»), botones con verbo.
- Criterios de aceptación de los textos: ningún texto visible contiene «mapping».

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar: `app.py`, `corrections.py`, `personal_terms.py`, `static/manager.html`, `static/manager.js`, `static/dictionary.js`, `static/personal-terms.js`, `static/settings.js`, `static/review.js`, `static/session-edits.js`, `static/manager.css`, `test_dictionary*.py`/`test_sessions.py`, `test_ui_static.py`, `tools/validate_session_ui.py`, README, `docs/UX-DESIGN.md`.
- Enfoque y patrones a seguir:
  - `dictionary_selection()`: sin `--dict`, variable ni preferencia, el predeterminado es el archivo personal más el del autor (`corrections.DEFAULT`) solo si existe; origen «Predeterminado». `create-personal` con origen predeterminado crea el archivo sin cambiar `dict_paths`.
  - Vocabulario para Whisper: `Corrections.hotwords(extra=…)` pone primero los términos personales (`PersonalTerms.terms()`) y luego los destinos en mayúscula; se usa donde hoy se asigna `hotwords` (`app.py`).
  - `GET /dictionary/vocabulary` → `{from_replacements: [...], model_uses_vocabulary: bool}`.
  - Vistas: nombres internos `personal`/`mappings`/`system`; slugs nuevos y alias en `manager.js`. El bloque de reglas de insights se mueve a `#settings-analisis` (mismos id) y se carga al mostrar Ajustes.
  - La fila `#dict`/`#browse`/`#dictOpen`/`#dictInfo` se mueve de Ajustes › Modelo a Reemplazos (mismos id y manejadores de `settings.js`, que expone `window.loadDictionaryFiles`).
  - «Siempre escribir como…»: el botón flotante existente también funciona en `#dictationText`; usa `ui.prompt`, `GET /dictionary/mappings`, `create-personal` si no hay archivo, y `POST /dictionary/mappings/{file}/rules`.
- Riesgos y mitigación: quien usaba el archivo del autor sin preferencia lo conserva como adicional; enlaces viejos redirigen; hotwords limitados a 200 caracteres como hoy.
- Qué NO tocar: formato TSV, `MappingStore`, la revisión de palabras sospechosas.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Hotwords con términos personales primero | unit | backend | `test_dictionary.VocabularyTest.test_corrections_vocabulary` |
| Predeterminado = archivo personal (+ el del autor si existe) | unit | backend | `test_dictionary.DictionaryApiTest.test_default_replacements_file` |
| Primer reemplazo crea el archivo sin cambiar preferencias | integración | backend | `test_dictionary.DictionaryApiTest.test_default_replacements_file` |
| `/dictionary/vocabulary` | integración | backend | `test_dictionary.DictionaryApiTest.test_vocabulary_endpoint` |
| Vistas, rutas, textos sin «mapping», fila de archivos en Reemplazos, reglas en Análisis | estático | UI | `test_ui_static.test_vocabulary_and_replacements` |
| Siempre escribir como… desde un dictado; vistas y redirecciones | e2e | navegador | `validate_dictations_browser`, `validate_routes_browser`, `validate_dictionary_browser` |
- Comando para verificar: `python -m unittest` y el validador.
- Regresión a vigilar: editar reemplazos, revisión de palabras, Reaplicar reemplazos, reglas de insights.

## 6. Documentación (tech-writer)
- Docs a actualizar: README (Diccionario, reemplazos, vocabulario, reglas de insights), `docs/UX-DESIGN.md` §2 y §5.

## 7. Tareas
- [x] T1 · El vocabulario llega a Whisper y se ve de dónde sale cada palabra — Resp: developer — Modelo: estandar — Archivos: corrections.py, personal_terms.py, app.py, static/manager.html, static/personal-terms.js — Hecho cuando: hotwords incluye los términos personales y la vista los muestra
- [x] T2 · Reemplazos con su archivo en el mismo lugar y archivo personal por defecto — Resp: developer — Modelo: estandar — Archivos: app.py, static/manager.html, static/dictionary.js, static/settings.js — Hecho cuando: Ajustes ya no tiene la fila y el primer reemplazo crea el archivo
- [x] T3 · «Siempre escribir como…» desde reuniones y dictados — Resp: developer — Modelo: estandar — Archivos: static/manager.js — Hecho cuando: el validador crea un reemplazo desde un dictado
- [x] T4 · Reglas de insights en Ajustes › Análisis y «reemplazo» en toda la interfaz — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/*.js — Hecho cuando: test_ui_static no encuentra «mapping» visible
- [x] T5 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_*.py, tools/validate_session_ui.py — Hecho cuando: §5 pasa
- [ ] T6 · Verificar en Windows con el archivo del autor y uno nuevo — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen
- [x] T7 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · developer.
  - `corrections.py`: `replacement_words()` (destinos con mayúscula) y `hotwords(limit=200, extra=())` con el vocabulario primero. Se corrigió un error anterior: `hotwords()` quitaba siempre la última palabra aunque cupiera; ahora solo corta en un límite de palabra si supera 200 caracteres.
  - `personal_terms.py`: `PersonalTerms.terms()` (lista de palabras; vacía si el archivo no se puede leer).
  - `app.py`: `dictionary_selection()` predeterminado = `%LOCALAPPDATA%\Transcriptor\mappings.tsv` + `corrections.DEFAULT` solo si existe; `create-personal` no escribe `dict_paths` con el predeterminado; `dict_state()` no da «No encontrado» por el archivo personal aún no creado; `vocabulary_hotwords()` en las dos asignaciones de `hotwords` de reuniones; `GET /dictionary/vocabulary`; mensajes «reemplazos». `dictation.py`: parámetro `vocabulary` para que el dictado también envíe el vocabulario.
  - UI: vistas Vocabulario (por defecto), Reemplazos y Del sistema; slugs `vocabulario`/`reemplazos`/`sistema` con alias `terminos`, `mappings` y `reglas` → `#/ajustes/analisis`. Vocabulario con aviso de Parakeet y chips «Desde un reemplazo». La fila `#dict`/`#browse`/`#dictOpen`/`#dictInfo` pasó a Reemplazos (`window.loadDictionaryFiles` en `settings.js`); las reglas de insights a Ajustes › Análisis (sin `<details>`, «Probar las reglas» como subtítulo), cargadas por `showSettings`.
  - «Siempre escribir como…»: el botón de selección funciona en `#transcript` y `#dictationText`; `window.quickReplacement` (dictionary.js) pide el destino con `ui.prompt`, crea el archivo personal si no hay uno editable y guarda; en reuniones ofrece «Ver cambios» (Reaplicar reemplazos). «Agregar reemplazo» también crea el archivo personal sin pasos previos.
  - Textos: «mapping» → «reemplazo» en toda la interfaz (manager.html, dictionary.js, review.js, session-edits.js y mensajes del backend); «Agregar al diccionario personal» → «Agregar al vocabulario» y «Gestionar mis términos» → «Ver vocabulario» en la revisión.
  - Pruebas: `test_dictionary` (`test_corrections_vocabulary`, `test_default_replacements_file`, `test_vocabulary_endpoint`), `test_ui_static.test_vocabulary_and_replacements` (incluye que ningún texto visible diga «mapping») y los ajustes de `test_dictionary_section`/`test_settings_section`; dobles de `hotwords(extra=)` en `test_dictation` y `test_reliability`. Validador: vocabulario y chips, rutas viejas, reglas en Ajustes, contador de la fila de archivos y «Siempre escribir como…» desde un dictado.
  - Resultados: `python -m unittest` OK (1 omitida); `node --check` y `git diff --check` limpios; el validador pasa lo nuevo y llega a la parada conocida (`#log .line`).
  - Capturas: `dictionary-vocabulary.png`, `dictionary-mappings.png`, `always-write-as.png`, `settings-insight-rules.png`.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-10 — Origen: análisis pedido por el usuario («los mappings son diferentes al diccionario»). Hallazgos UX-12 y UX-13.
- 2026-12-10 — Decisión del usuario: los destinos con mayúscula siguen entrando al vocabulario y se muestran en «Desde un reemplazo».
- 2026-12-10 — Decisión de diseño: el archivo del autor no se migra; si existe, queda como archivo adicional del predeterminado.
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Implementación terminada → En verificación
