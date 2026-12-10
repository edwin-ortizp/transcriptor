# CHG-010 · Ventana principal con barra lateral y estado de captura
**Estado:** Cerrado
**Nivel:** L
**Modelo sugerido:** razonamiento
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-10
**Relacionado:** Depende de CHG-009 · Base de CHG-011, CHG-012, CHG-013

## 0. En palabras simples
- Qué vas a ver distinto:
  - La ventana «Sesiones» pasa a ser la ventana principal, con una barra a la izquierda: Reuniones, Dictados, Diccionario y Ajustes.
  - Desaparece la fila de botones de arriba (Widget, Dictados, Diccionario, Ocultar, Configuración).
  - Mientras grabas, arriba a la derecha de cualquier sección ves el punto rojo, el tiempo y los botones Pausar y Terminar.
  - En el detalle de una reunión, las acciones poco usadas (Renombrar, Insiders, Eliminar…) van en un menú ⋯.
- Cómo comprobarlo tú:
  1. Abre la ventana: ves la barra lateral con las cuatro secciones.
  2. Inicia una reunión desde el widget y cambia de sección en la ventana: el tiempo sigue visible y Pausar funciona.
  3. En la bandeja, «Abrir sesiones» abre directamente Reuniones.

## 1. Resumen
La ventana de Sesiones solo piensa en reuniones y usa una botonera de botones de texto para abrir modales. Se reestructura como ventana principal con barra lateral, enrutado por hash (`#/reuniones/<id>`…), cabecera de sección de 52 px con estado de captura accionable, y el detalle de reunión con metadatos, título grande, 1-3 iconos y menú ⋯. En este CHG las secciones Dictados, Diccionario y Ajustes pueden seguir abriendo los modales actuales; CHG-011/012/013 los convierten. Reglas en docs/UX-DESIGN.md §2-3.

## 2. Producto (product-manager)
- Problema / usuario: Navegar a Dictados, Diccionario o ajustes exige abrir modales; no hay rutas para que el widget o la bandeja abran algo concreto; para pausar hay que ir al widget.
- Incluye:
  - barra lateral (solo iconos por debajo de 850 px) con pie: modo discreto, Mostrar widget, versión
  - enrutado por hash y `POST /show-manager {route}`
  - cabecera de sección con estado de captura, Pausar y Terminar
  - lista de reuniones agrupada por día y navegable con ↑/↓
  - detalle de reunión con menú ⋯
- No incluye:
  - convertir Dictados, Diccionario y Ajustes en secciones (CHG-011/012/013)
  - cambios en las pestañas internas de la reunión más allá de su estilo
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dada la ventana a 1100×760 y a 760×500, cuando la abro, entonces veo la barra lateral y la lista de reuniones sin desbordes.
  - Dada una reunión en curso, cuando estoy en cualquier sección, entonces veo el tiempo y puedo pausar y terminar.
  - Dado `#/reuniones/<id>` en la URL, cuando recargo, entonces se abre esa reunión.
  - Dado el modo discreto, cuando lo activo desde la barra lateral, entonces se oculta el contenido en ambas ventanas como hoy.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- **Plantilla:** Lista y detalle (docs/UX-DESIGN.md, Anatomía). Los tres diálogos que se conservan usan la plantilla Diálogo.
- **Flujo y cantidad de pasos:**
  - Abrir una sección: 1 clic en la barra lateral, o un enlace directo desde la bandeja o el widget.
  - Pausar o terminar desde la ventana principal: 1 clic (Pausar) o 2 (Terminar → confirmar).
  - Abrir una reunión: 1 clic en la lista, o ↑/↓ con el teclado.
- **Qué contiene cada pantalla y qué es lo más importante:**
  - **Barra lateral (siempre visible):** Reuniones, Dictados, Diccionario y Ajustes; al pie, Modo discreto y Mostrar widget. La sección activa lleva `aria-current="page"`.
  - **Cabecera de sección:**
    - El título «Reuniones» a la izquierda.
    - A la derecha, **el estado de captura**, que es lo más importante: punto rojo, «Grabando · 12:40», el título de la reunión en curso (al pulsarlo se abre), Pausar o Reanudar, y Terminar.
    - Sin captura en curso, ese sitio lo ocupa el único botón primario: «Preparar sesión».
  - **Lista de reuniones** (columna de 300 px):
    - Arriba, búsqueda, ↻ y un menú ⋯ con «Abrir archivo…».
    - Filas agrupadas por día (Hoy, Ayer, «lun 7 dic»). Cada fila lleva el título y la hora en la primera línea, y la duración y el estado del análisis en la segunda.
    - La reunión en curso aparece arriba, con «Grabando» en rojo.
  - **Detalle:**
    - Línea de metadatos («Hoy · 11:12 · 0:38:12 · Finalizada»), título de 22 px y, a la derecha, Obsidian, Insiders y un menú ⋯ con «Renombrar…» y «Eliminar…».
    - Debajo, el reproductor, y luego las pestañas, que no cambian salvo en el estilo.
  - **Dictados, Diccionario y Ajustes.** En este CHG abren los diálogos de siempre: Dictados, Diccionario (en la vista pedida) y Configuración. La barra lateral marca la sección mientras el diálogo está abierto y vuelve a Reuniones al cerrarlo. CHG-011, CHG-012 y CHG-013 los convierten en secciones.
- **Rutas por hash.** La ruta se actualiza al navegar y, al recargar, se vuelve al mismo sitio.
  - `#/reuniones`
  - `#/reuniones/<id>` y `#/reuniones/<id>/<pestaña>`, con `transcripcion`, `marcadores`, `analisis`, `insights` o `palabras`
  - `#/dictados`
  - `#/diccionario` y `#/diccionario/<vista>`, con `sistema`, `mappings`, `terminos` o `reglas`
  - `#/ajustes`

  Una ruta desconocida lleva a `#/reuniones`.
- **Estados:**
  - **Sin reuniones:** «Aún no hay reuniones / Prepara una sesión o inicia una desde el widget».
  - **Búsqueda sin resultados:** «No hay reuniones que coincidan / Prueba con otra búsqueda».
  - **Sin selección:** «Elige una reunión / Su texto, audio y análisis aparecen aquí».
  - **Cargando:** «Cargando…» en `--muted` dentro del detalle.
  - **Error:** `notify`, como hoy.
  - **Estados de transición** (iniciando, pausando, terminando): el texto termina en «…» y los botones quedan desactivados.
  - **Reunión de la ruta que ya no existe:** aviso «Esa reunión ya no existe», y se abre la primera de la lista.
- **Modo discreto:**
  - La barra lateral sigue visible y se puede usar, pero Diccionario y Ajustes quedan desactivados, como hoy.
  - La lista y el detalle se tapan con «Contenido oculto».
  - En la cabecera, el estado de captura sigue visible sin el título de la reunión, y Pausar y Terminar siguen funcionando.
- **Información necesaria y cuándo se presenta:**
  - El tiempo de captura se calcula con `duration` del último estado más el reloj local mientras se graba, y queda fijo en pausa.
  - «Terminar» se confirma porque, desde esta ventana, un clic por error corta la reunión. El texto es «¿Terminar la reunión? / Se guardará y dejará de grabar».
- **Accesibilidad de uso:**
  - La barra lateral es un `<nav aria-label="Secciones">` con botones.
  - La lista es un `role="listbox"` con `aria-activedescendant`: ↑/↓ mueve la selección, Inicio y Fin van a los extremos y Enter abre.
  - Los menús ⋯ usan `role="menu"`: ↑/↓ recorre, Esc cierra y el foco vuelve al botón.
  - El estado de captura va en `aria-live="polite"`. El temporizador lleva `aria-hidden`, para que no se anuncie cada segundo.
  - Tab recorre barra lateral → cabecera → lista → detalle.

```
Ventana principal 1100×760 (sin captura)
┌──────────────┬───────────────────────────────────────────────────────────────────┐
│ ◉ Transcriptor│ Reuniones                                   [ Preparar sesión ]   │ 52 px
│              ├──────────────────────────┬────────────────────────────────────────┤
│ ▸ Reuniones  │ 🔍 Buscar reuniones  ↻ ⋯ │ Hoy · 11:12 · 0:38:12 · Finalizada     │
│   Dictados   │ HOY                      │ Arcade launch plan          ◆ ⋈ ⋯      │
│   Diccionario│ ▌Arcade launch     11:12 │ ┌ reproductor ───────────────────────┐ │
│   Ajustes    │  0:38:12 · Completado    │ └────────────────────────────────────┘ │
│              │  Sesión antigua    09:05 │ Transcripción  Marcadores 2  Análisis… │
│              │  0:12:40 · Sin análisis  │ ─────────────────────────────────────  │
│              │ AYER                     │ Yo 00:00:01                            │
│ ──────────── │  Design review     16:30 │ …                                      │
│ ◎ Modo discr.│  0:24:00 · Completado    │                                        │
│ ▢ Mostrar wid│                          │                                        │
└──────────────┴──────────────────────────┴────────────────────────────────────────┘

Cabecera con captura en curso / en pausa
│ Reuniones          ● Grabando · 12:40 · Reunión semanal   [ Pausar ] [ Terminar ] │
│ Reuniones          ‖ En pausa · 12:40 · Reunión semanal  [ Reanudar ] [ Terminar ]│

Menú ⋯ del detalle               Ventana 760×500 (barra solo con iconos)
        ┌──────────────┐          ┌────┬─────────────────┬──────────────────────┐
        │ Renombrar…   │          │ ◉  │ Reuniones  [Preparar sesión]           │
        │──────────────│          │ ▤  ├─────────────────┬──────────────────────┤
        │ Eliminar…    │ ← rojo   │ 🎙 │ lista 240 px    │ detalle              │
        └──────────────┘          │ Aa │                 │                      │
                                  │ ⚙  │                 │                      │
                                  └────┴─────────────────┴──────────────────────┘
```

```mermaid
flowchart LR
  T[Bandeja: Abrir reuniones / Abrir dictados] -->|POST /show-manager route| H{hash}
  W[Widget: botón Sesiones] -->|route #/reuniones| H
  S[Barra lateral] --> H
  H -->|#/reuniones/id/pestaña| R[Lista + detalle + pestaña]
  H -->|#/dictados| D[Diálogo Dictados]
  H -->|#/diccionario/vista| X[Diálogo Diccionario]
  H -->|#/ajustes| A[Diálogo Configuración]
  D & X & A -->|al cerrar| R
```

### 3.2 Visual (ui-designer)
- **Distribución:** una rejilla de 3 columnas.
  - Barra lateral de 200 px, sobre `--bg`.
  - Lista de 300 px, sobre `--surface`.
  - Detalle flexible, sobre `--surface`.
  - La cabecera de sección mide 52 px y abarca lista y detalle, con una línea `--line` debajo.
  - **Por debajo de 850 px:** la barra lateral pasa a 56 px y muestra solo iconos con `title`, y la lista a 240 px.
  - **Por debajo de 620 px** (solo en el navegador): la lista va encima del detalle con 180 px de alto, como hoy.
- **Componentes existentes a reutilizar:**
  - `tokens.css`, `icons.js` y `ui-dialogs.js` (CHG-009).
  - `notify`, `showTab`, `loadDetail`, `refreshList` y `renderList` (`static/manager.js`).
  - El reproductor `#playback` y los botones `#openObsidian` y `#openInsiders`.
  - Los diálogos `#dictationsDialog`, `#dictionaryDialog` y `#settingsDialog`.
  - Los manejadores de `session-edits.js` (`#renameSession`) y `session-delete.js` (`#deleteSession`), que se conservan con los mismos id dentro del menú ⋯.
- **Componente nuevo:** el menú `static/ui-menu.js`, que se abre con un botón ⋯ y es reutilizable en CHG-011 y CHG-012.
  - Aspecto: `--surface-raised`, radio 10, `--shadow` y filas de 32 px.
  - La opción destructiva va al final, después de un separador, en `--danger`.
- **Iconos nuevos en `icons.js`:**
  - `meetings` (dos personas)
  - `dictation` (micrófono con ondas)
  - `dictionary` («Aa»)
  - `widget` (ventana pequeña)

  Se reutilizan `settings`, `privacy`, `more` y `refresh`.
- **Jerarquía, color, tipografía y espaciado:**
  - Barra lateral: filas de 32 px con radio 6, `--fs-ui`, texto `--muted` e icono de 16 px. La sección activa lleva `--surface-selected` y `--text`.
  - Cabecera: título en `--fs-display`. El estado de captura va en `--fs-ui` con el tiempo en `.tabular`. El punto es de 8 px en `--rec` (fijo en pausa, con el icono `pause`).
  - Fila de lista:
    - 52 px de alto, con 8 px y 12 px de margen interior y radio 6.
    - Primera línea: título en `--fs-ui` 700 con «…», y la hora en `--fs-meta` `--faint` tabular.
    - Segunda línea: en `--fs-desc` `--muted`.
    - Al pasar el puntero, `--surface-hover`; seleccionada, `--surface-selected`, sin borde de acento.
    - Los rótulos de día van en `--fs-meta` 700 `--faint`, en mayúsculas.
  - Detalle: los metadatos en `--fs-desc` `--muted`, y el título en `--fs-headline`. La insignia de estado se suprime y su texto pasa a los metadatos.
  - Pestañas: subrayado de 2 px en `--accent` y texto activo en `--text` (hoy es `--accent`). Los contadores van en `--faint`.
  - Un solo primario por pantalla: «Preparar sesión» o, durante la captura, ninguno, porque Pausar y Terminar son secundarios.
- **Responsive y contraste:**
  - A 1100×760 y a 760×500 no hay desplazamiento horizontal.
  - Los colores son los de CHG-009, ya comprobados al menos a 4,5:1.
  - El foco es visible en filas, menús y barra lateral.

### 3.3 Escritura (ux-writer)
- **Ubicación y estado:** los textos nuevos de la barra lateral, la cabecera, la lista, el detalle, los menús y la bandeja. El resto de la ventana conserva sus textos.
- **Textos finales:**

| Dónde | Texto |
|---|---|
| Título de la ventana | Transcriptor |
| Barra lateral | Reuniones · Dictados · Diccionario · Ajustes |
| Pie de la barra | Modo discreto (con `aria-pressed`) · Mostrar widget |
| Cabecera sin captura | Reuniones · [Preparar sesión] |
| Cabecera grabando | Grabando · {m:ss o h:mm:ss} · {título} · [Pausar] [Terminar] |
| Cabecera en pausa | En pausa · {tiempo} · {título} · [Reanudar] [Terminar] |
| Cabecera en transición | Iniciando… / Pausando… / Terminando… |
| Confirmar Terminar | ¿Terminar la reunión? · Se guardará y dejará de grabar · [Cancelar] [Terminar] |
| Búsqueda | Buscar reuniones |
| Menú ⋯ de la lista | Abrir archivo… |
| Rótulos de día | Hoy · Ayer · {día abreviado} {d} {mes abreviado} (p. ej. «lun 7 dic») |
| Segunda línea de la fila | {duración} · {estado del análisis} — en curso: «Grabando» / «En pausa» |
| Metadatos del detalle | {Hoy / Ayer / d mes} · {hh:mm} · {duración} · {Finalizada / Guardada / TXT antiguo} |
| Menú ⋯ del detalle | Renombrar… · Eliminar… |
| Sin reuniones | Aún no hay reuniones / Prepara una sesión o inicia una desde el widget |
| Sin resultados | No hay reuniones que coincidan / Prueba con otra búsqueda |
| Sin selección | Elige una reunión / Su texto, audio y análisis aparecen aquí |
| Reunión inexistente | Esa reunión ya no existe |
| Bandeja | Mostrar widget · Abrir reuniones · Abrir dictados · Dictar ({atajo}) · Salir |

- **Reglas de docs/UX-WRITING.md aplicadas:**
  - Mayúscula solo al inicio.
  - «…» en Renombrar, Eliminar, Abrir archivo y en los estados en curso.
  - « · » entre metadatos.
  - Duraciones como «0:42» o «1:12:05», en tabulares.
  - Sin punto final en las líneas de los estados vacíos.
  - «Reunión» para la sección y «sesión» para la que está en curso o en preparación.
- **Criterios de aceptación de los textos:** los textos coinciden con la tabla, la ventana ya no dice «Sesiones» como sección, y la bandeja dice «Abrir reuniones».

## 4. Diseño técnico (software-architect)
- **Archivos a crear:**
  - `static/ui-menu.js`: `ui.menu(button, items)`, donde cada elemento es un botón existente o `{label, onSelect, danger}`. Se ocupa de abrir y cerrar, del teclado y de devolver el foco.
  - `static/router.js`:
    - `route.parse(hash)` → `{section, id, view}`
    - `route.go(path, {replace})`
    - Un evento `route-changed` que se lanza en `hashchange` y al cargar.
- **Archivos a modificar:**
  - `static/manager.html`: armazón `aside.sidebar` + `header.section-header` + `main` (lista y detalle); los botones de la cabecera vieja pasan a la barra lateral **con los mismos id** (`showDictations`, `showDictionary`, `configure`, `privacy`, `showWidget`); el menú ⋯ con `#renameSession` y `#deleteSession`; y el título «Transcriptor».
  - `static/manager.css`: nueva rejilla, barra lateral, cabecera, filas de lista, menú y límites de ancho. Se elimina el CSS de `header`, `.header-actions`, `.brand` y `.session-row`.
  - `static/manager.js`:
    - `renderList` agrupa por día y crea `role="option"`.
    - Navegación con teclado.
    - `loadDetail` y `showTab` actualizan la ruta con `replace`.
    - `message()` alimenta `renderCapture()`.
    - Botones Pausar, Reanudar y Terminar (`/pause`, `/resume`, `/stop`).
    - `setPrivate` deja la barra lateral visible.
    - Se escucha `route-changed`.
  - `static/dictations.js`, `static/dictionary.js` y `#configure`: al abrir, la ruta pasa a `#/dictados`, `#/diccionario/<vista>` o `#/ajustes`; al cerrar el diálogo, `route.go` vuelve a la última ruta de reuniones. `window.openDictionary({view})` se mantiene.
  - `static/icons.js`: 4 iconos nuevos.
  - `app.py`: `POST /show-manager` acepta un cuerpo opcional `{route}`. Se valida con `^#/[a-z0-9/_-]{0,120}$` y, si no es válida, devuelve 422.
  - `desktop.py`:
    - `show_manager(route=None)` muestra la ventana y, si hay ruta, ejecuta `evaluate_js(f"location.hash = {json.dumps(route)}")`.
    - Bandeja: «Abrir reuniones» (`#/reuniones`) y «Abrir dictados» (`#/dictados`).
    - Título de la ventana: «Transcriptor».
  - `static/session.js`: en el navegador abre `/manager#/reuniones`, y en la ventana nativa envía `{route:'#/reuniones'}`.
- **Enfoque y patrones a seguir:**
  - Scripts clásicos sin módulos, como el resto. `router.js` y `ui-menu.js` se cargan antes que `manager.js`.
  - Se conservan los id de los elementos que usan los demás scripts y el validador, para no tocar su lógica.
  - La ruta es la fuente de verdad de la sección y de la reunión seleccionadas. `loadDetail` usa `history.replaceState`, así que seleccionar no llena el historial; cambiar de sección sí añade una entrada.
  - Temporizador: se guarda `{duration, receivedAt}` de cada estado y un `setInterval` de 1 s solo actúa mientras `captureState === 'recording'`.
- **Riesgos y mitigación:**
  - *Romper scripts que dependen de la cabecera vieja.* Se conservan los id y se pasa el validador completo, que usa `#showDictionary`, `#configure`, `#privacy` y `#prepare`.
  - *Inyección por la ruta en `evaluate_js`.* La ruta se valida con la expresión regular y se pasa por `json.dumps`.
  - *Bucles entre ruta y diálogo* (cerrar un diálogo cambia la ruta, y la ruta abre el diálogo). El cierre usa `replace` y el enrutador ignora la ruta si ya coincide con el estado.
  - *Tiempo desfasado tras suspender el equipo.* Cada mensaje de estado vuelve a fijar la base; como mucho se desfasa hasta el siguiente.
  - *760×500:* 56 + 240 + 464 px para el detalle. El reproductor ya baja a otra línea por debajo de 850 px.
- **Qué NO tocar:**
  - El contenido de las pestañas.
  - Los diálogos de Dictados, Diccionario y Configuración por dentro (CHG-011 a CHG-013).
  - El widget, salvo la ruta del botón Sesiones.
  - `indicator.html`.
  - Los endpoints de captura, salvo `/show-manager`.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| `POST /show-manager {route}` muestra la ventana y fija el hash; una ruta no válida da 422; sin cuerpo funciona como hoy | unidad | api | `test_desktop.py::test_show_manager_route` (con `evaluate_js` simulado) y `test_sessions.py::test_show_manager_route_validation` |
| La bandeja tiene «Abrir reuniones» y «Abrir dictados» con sus rutas | unidad | escritorio | `test_desktop.py::test_tray_routes` |
| `manager.html` tiene `nav[aria-label=Secciones]` con 4 secciones, conserva los id de botones y ya no tiene la cabecera `header-actions` | estático | unidad | `test_ui_static.py::test_manager_shell` |
| Rutas: `#/reuniones/<id>/analisis` abre esa reunión y esa pestaña al cargar; una ruta desconocida lleva a `#/reuniones`; un id inexistente avisa y abre la primera | interacción | e2e | `tools/validate_session_ui.py::validate_routes_browser` |
| Lista: grupos Hoy y otra fecha; ↑/↓ cambia la selección y la ruta; Enter abre | interacción | e2e | `validate_routes_browser` |
| Cabecera: al iniciar desde el widget se ve «Grabando» y el tiempo avanza; Pausar en la ventana deja el widget en «Reanudar»; Terminar pide confirmación y Cancelar no termina | interacción | e2e | `validate_browser` (flujo de captura existente) |
| Modo discreto: la barra lateral sigue usable, el contenido se tapa, el estado de captura se ve sin título, y Diccionario y Ajustes quedan desactivados | interacción | e2e | `validate_browser` |
| Dictados, Diccionario y Ajustes abren su diálogo y marcan la sección; al cerrar, vuelve a Reuniones con la reunión anterior | interacción | e2e | `validate_dictionary_browser` (adaptado) |
| Sin desplazamiento horizontal a 1100×760 ni a 760×500; capturas por estado (sin captura, grabando, en pausa, discreto, 760) | visual | e2e | `validate_browser` |

- **Comandos para verificar:**
  - `python -m unittest -v`
  - `node --check static/*.js`
  - `git diff --check`
  - `python tools/validate_session_ui.py`
- **Regresiones a vigilar:**
  - Que no se pueda reproducir audio durante una captura (`playbackBlocked`).
  - El texto de mappings desde una selección.
  - La apertura en Obsidian y en Insiders (`--editors-only`).
  - El cierre de diálogos en modo discreto.
  - Que la ventana se oculte al cerrarla.

## 6. Documentación (tech-writer)
- **Docs a actualizar:**
  - `README.md`: las secciones «Widget y gestor de sesiones» (navegación, rutas, estado de captura) y «Bandeja y cierre» (los textos nuevos del menú).
  - `docs/UX-DESIGN.md`: completar la anatomía con las medidas finales, si cambian al implementar.

## 7. Tareas
- [x] T1 · Barra lateral en lugar de la botonera de arriba, con Modo discreto y Mostrar widget al pie — Resp: developer — Modelo: razonamiento — Archivos: static/manager.html, static/manager.css, static/manager.js, static/icons.js — Hecho cuando: las capturas a 1100×760 y 760×500 muestran la barra (solo iconos a 760) y los id de siempre funcionan
- [x] T2 · Enlaces directos a cada sección desde la bandeja y el widget — Resp: developer — Modelo: razonamiento — Archivos: static/router.js (nuevo), static/manager.js, static/dictations.js, static/dictionary.js, app.py, desktop.py, static/session.js — Hecho cuando: las rutas de §3.1 funcionan al cargar y al navegar, y /show-manager {route} pasa sus pruebas
- [x] T3 · Estado de la grabación con Pausar y Terminar en todas las secciones — Resp: developer — Modelo: razonamiento — Archivos: static/manager.html, static/manager.js, static/manager.css — Hecho cuando: el tiempo avanza mientras se graba, Pausar y Reanudar se reflejan en el widget, y Terminar pide confirmación
- [x] T4 · Lista de reuniones por día y con teclado — Resp: developer — Modelo: estandar — Archivos: static/manager.js, static/manager.css, static/ui-menu.js (nuevo) — Hecho cuando: hay grupos por día, ↑/↓ y Enter funcionan, y «Abrir archivo…» está en el menú ⋯
- [x] T5 · Detalle con metadatos, título grande y menú ⋯ — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/manager.css, static/manager.js — Hecho cuando: Renombrar… y Eliminar… funcionan desde el menú y los metadatos siguen §3.3
- [x] T6 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_desktop.py, test_sessions.py, test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan
- [x] T7 · Verificar en Windows con los pasos de §0 — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen en WebView2, incluida la bandeja
- [x] T8 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · T7: verificado por el usuario en Windows.
- **Armazón** (`manager.html`, `manager.css`): `body` es una rejilla `200px | 1fr` (56 px por debajo de 850 px, con las etiquetas ocultas solo a la vista). La barra lateral `nav.sections` tiene `#navMeetings`, `#showDictations`, `#showDictionary` y `#configure`, que conservan sus id; en el pie, `#privacy` («Modo discreto», `aria-pressed`) y `#showWidget`. La cabecera de sección (52 px) tiene `#sectionTitle`, `#capture` y `#prepare`. `.workspace` es una rejilla `300px | 1fr` (240 px por debajo de 850 px; apilada por debajo de 620 px), y `#privacyCover` la tapa solo a ella. La botonera vieja, `#sessionBadge` y sus reglas se quitaron; `nav` pasó a `.tab-nav`.
- **Rutas** (`router.js`, nuevo): `route.parse/format/go/current`. `hashchange` emite `route-changed`; `go(…, {replace:true})` solo reescribe la dirección. `manager.js`: `applyRoute` abre la sección; las reuniones y pestañas reescriben la ruta con `syncRoute`. `openDictations` y `openDictionary` se envuelven en `DOMContentLoaded` para que también las llamadas desde review.js o «Crear mapping» marquen la sección. Al cerrar un diálogo de sección se vuelve a `#/reuniones/<id>`.
- **Discreción al arrancar**: la ventana empieza oculta hasta el primer estado del servidor. Una ruta de sección pedida antes espera a ese estado (`pendingSection`) en lugar de rebotar a Reuniones.
- **Backend**: `POST /show-manager` acepta `{route}` opcional, validado con `^#/[a-z0-9/_-]{0,120}$` (si no, 422). `Desktop.show_manager(route)` hace `evaluate_js("location.hash = " + json.dumps(route))`. La bandeja ofrece «Abrir reuniones» y «Abrir dictados». La ventana se titula «Transcriptor». El widget abre `#/reuniones`.
- **Cabecera de captura**: `renderCapture` toma `duration` del estado y avanza con `performance.now()` mientras se graba. Pausar/Reanudar llama a `/pause` o `/resume`. Terminar confirma con `ui.confirm` y llama a `/stop`. El título lleva a la reunión en curso y se oculta en modo discreto.
- **Lista**: grupos por día con `role=group`; filas `role=option` de 52 px con hora absoluta, duración `m:ss`/`h:mm:ss` y estado. Sus estados vacíos siguen §3.2. **Desviación**: en lugar de `aria-activedescendant` se usa *roving tabindex*: la lista es una parada de Tab, ↑/↓/Inicio/Fin mueven el foco y Enter abre. Así el foco sigue siendo un botón real y nativo.
- **Menús** (`ui-menu.js`, nuevo): ⋯ de la lista («Abrir archivo…») y del detalle («Renombrar…», «Eliminar…»), con ↑/↓/Inicio/Fin/Esc; el foco vuelve al botón.
- **Contraste**: «Grabando» en la fila no usa `--rec` (4,37:1 sobre `--surface`); va en `--text` con el punto rojo delante. La hora de la fila seleccionada pasa a `--muted`, porque `--faint` sobre `--surface-selected` da 3,8:1. `test_contrast` suma los pares sobre `--surface-selected`.
- **Detalle más angosto** (600 px a 1100): el reproductor va debajo del título, el título se corta con «…» y las pestañas se desplazan en horizontal en lugar de partirse.
- **Pruebas**: `test_desktop.test_show_manager_route`, `test_desktop.test_tray_routes`, `test_sessions.test_show_manager_route_validation` y `test_ui_static.ManagerShellTest.test_manager_shell`. En el validador, `validate_routes_browser` (rutas, teclado, menús, 760×500, modo discreto) y los controles de captura de la cabecera; Renombrar ahora abre primero el menú ⋯.
- **Resultados en este contenedor (Linux, Chromium)**: suite completa 314 OK (1 omitida); `node --check static/*.js` y `git diff --check` limpios; `--editors-only` OK. El validador completo llega a `validate_routes_browser`, Diccionario, Revisión y Ediciones, y se detiene como antes de este cambio en `#log .line`, porque la captura sintética no produce texto aquí. Con esa espera quitada (copia temporal), también pasan los controles de captura de la cabecera; luego se detiene en el análisis «sin texto», por la misma causa. Capturas: shell-meetings, shell-capture, shell-session-menu, shell-760 y shell-private.
- Falta T7 (QA en Windows/WebView2, incluida la bandeja).

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel L)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UI-6, UI-7, UX-1, UX-5, UX-6, UX-8 (docs/backlog/ui-designer.md, ux-designer.md).
- 2026-12-09 — Especificadas §3-§7 a pedido del usuario.
- 2026-12-09 — Decisión: Dictados, Diccionario y Ajustes siguen abriendo sus diálogos, pero ya con ruta y con la sección marcada. Así CHG-010 se entrega solo y CHG-011, CHG-012 y CHG-013 solo cambian el contenido.
- 2026-12-09 — Decisión: el pie de la barra no muestra versión, porque la app no tiene número de versión.
- 2026-12-09 — Decisión: Terminar se confirma desde la ventana principal (no desde el widget), porque allí un clic por error corta la reunión.
- 2026-12-09 — Decisión: en la lista, hora absoluta dentro de cada día en lugar de «Hace 2 h», porque los grupos por día ya dan la referencia.
- 2026-12-09 — Decisión: se conservan los id de los botones de la cabecera vieja, para no tocar dictionary.js, session-edits.js, session-delete.js ni el validador.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-10 — Cerrado por el usuario (Compuerta 3) → done/
- LECCIÓN: ninguna
