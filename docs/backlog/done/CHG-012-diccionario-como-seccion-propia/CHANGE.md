# CHG-012 · Diccionario como sección propia
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-10
**Relacionado:** Depende de CHG-010

## 0. En palabras simples
- Qué vas a ver distinto:
  - El Diccionario deja de ser una ventana emergente grande: es una sección con cuatro vistas (Sistema, Mis mappings, Mis términos, Reglas de insights).
  - «Crear mapping» desde la transcripción o desde una palabra sospechosa te lleva a la vista Mis mappings con el texto ya puesto.
- Cómo comprobarlo tú:
  1. Selecciona texto en una transcripción y pulsa «Crear mapping»: se abre Diccionario › Mis mappings con el formulario lleno.
  2. Vuelve atrás: regresas a la reunión donde estabas.

## 1. Resumen
El modal `#dictionaryDialog` (1040×820 con pestañas internas) pasa a la sección `#/diccionario/<vista>` con selector de vista en la cabecera. `window.openDictionary({view})` se sustituye por navegación a la ruta, conservando el prellenado. Se reutilizan los renderizadores de `dictionary.js`, `personal-terms.js` e `insight-rules.js`.

## 2. Producto (product-manager)
- Problema / usuario: El modal del diccionario tapa la reunión y no se puede volver al punto de origen; no se puede enlazar a una vista.
- Incluye:
  - sección con 4 vistas y rutas
  - enlaces profundos desde «Crear mapping» y tarjetas de revisión, con vuelta atrás
  - estado vacío por vista
- No incluye:
  - cambios en la lógica de mappings, términos o reglas
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado «Crear mapping» con texto seleccionado, cuando lo pulso, entonces se abre `#/diccionario/mappings` con el texto prellenado.
  - Dado que vengo de una reunión, cuando pulso Atrás, entonces vuelvo a esa reunión y pestaña.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- **Plantilla:** Lista y detalle (docs/UX-DESIGN.md, Anatomía), en su variante de tabla: cada vista es una tabla a todo el ancho que se edita en su sitio, así que no hay columna de detalle. El selector de vista va en la cabecera, como indica la anatomía («título · [vista]»).
- **Flujo y cantidad de pasos:**
  - Abrir el Diccionario: 1 clic en la barra lateral (se abre en Sistema) o `#/diccionario/<vista>`.
  - Cambiar de vista: 1 clic en el selector.
  - «Crear mapping» desde la transcripción o desde una palabra sospechosa: 1 clic. Abre `#/diccionario/mappings` con el formulario lleno y el foco en «Corregir por». Atrás (botón del navegador o Alt+←) vuelve a la reunión y la pestaña de origen.
- **Qué contiene cada pantalla y qué es lo más importante:**
  - **Cabecera:** «Diccionario» y el selector con «Sistema», «Mis mappings», «Mis términos» y «Reglas de insights». A la derecha, el estado de captura si hay una reunión en curso.
  - **Contenido:** la vista elegida con su texto de ayuda, barra de herramientas, tabla y paginación. Es el mismo contenido de hoy; solo deja de estar dentro de un diálogo.
- **Estados:** se mantienen los vacíos de cada vista: «No hay términos para esta búsqueda.», «No hay mappings para mostrar.», «No hay términos personales para mostrar.» y «No hay reglas para mostrar.». Los errores y avisos siguen en su línea de estado.
- **Modo discreto:** como en Reuniones y Dictados: la sección sigue disponible y la tapa «Contenido oculto» la cubre. Solo Ajustes queda deshabilitado hasta CHG-013.
- **Información necesaria y cuándo se presenta:** al llegar desde «Crear mapping», el texto de origen ya está escrito y, si viene de una palabra sospechosa, la línea de estado lo confirma al guardar («Término atendido»), como hoy.
- **Accesibilidad de uso:** el selector es un `<nav aria-label="Vistas del diccionario">` con botones `aria-pressed`. Tab va de la barra lateral al selector y luego al contenido. La sección ya no se cierra con Esc porque no es un diálogo; se vuelve con Atrás o con la barra lateral.

```
Diccionario 1100×760
┌──────────────┬───────────────────────────────────────────────────────────────────┐
│ ◉ Transcriptor│ Diccionario  [Sistema][Mis mappings][Mis términos][Reglas de ins.] │
│   Reuniones  ├───────────────────────────────────────────────────────────────────┤
│   Dictados   │ Reglas personales para próximas grabaciones…                      │
│ ▸ Diccionario│ Buscar origen, destino o archivo…   [Recargar] [Agregar mapping]  │
│   Ajustes    │ ┌ Agregar mapping ──────────────────────────────────────────────┐ │
│              │ │ Se reconoce como [qzthird      ]  Corregir por [|          ] │ │
│              │ └───────────────────────────────────────────────────────────────┘ │
│              │ Se reconoce como │ Corregir por │ Coincidencia │ … │ Acciones     │
│ ──────────── │ si go            │ Siigo        │ Palabra      │ … │ Editar Elim. │
│ ◎ Modo discr.│                              Anterior  1/1  Siguiente            │
└──────────────┴───────────────────────────────────────────────────────────────────┘
```

### 3.2 Visual (ui-designer)
- **Distribución:**
  - `.workspace[data-panel=diccionario]` en una sola columna, con márgenes de 24/32 px y el desplazamiento dentro de la vista.
  - El selector es un grupo segmentado en la cabecera, con 32 px de alto y radio `--r-control`. La vista activa usa `--surface-selected` y `--text`; las demás, `--muted`.
  - Si no hay ancho, el selector se desplaza en horizontal en lugar de partirse.
- **Componentes a reutilizar:** las clases `.dictionary-panel`, `.dictionary-toolbar`, `.dictionary-table-wrap` y `.dictionary-pagination` (`static/manager.css`); `#privacyCover`; `.section-tools` de CHG-011.
- **Jerarquía, color, tipografía y espaciado:** solo tokens. Las tablas no cambian.
- **Responsive y contraste:** sin desborde del documento a 760×500 (las tablas se desplazan dentro de su contenedor, como hoy). Pares de color ya cubiertos por `test_contrast`.

### 3.3 Escritura (ux-writer)
- **Ubicación y estado:** los botones del selector en la cabecera.
- **Textos finales:** «Diccionario», «Sistema», «Mis mappings», «Mis términos» y «Reglas de insights». El resto de los textos no cambia.
- **Reglas de docs/UX-WRITING.md aplicadas:** mayúscula solo al inicio y «Mapping» como nombre fijo.
- **Criterios de aceptación de los textos:** ningún texto habla de «ventana» ni de «cerrar» el diccionario.

## 4. Diseño técnico (software-architect)
- **Archivos a crear o modificar:** `static/manager.html`, `static/manager.js`, `static/manager.css` y `static/dictionary.js`.
- **Enfoque:**
  - El contenido de `#dictionaryDialog` pasa tal cual (los mismos id) a `<main class="workspace dictionary-workspace" data-panel="diccionario" hidden>`, y el selector pasa a `.section-tools[data-for=diccionario]`. El diálogo se elimina.
  - `dictionary.js`:
    - `window.showDictionary(view)` carga las vistas y muestra la pedida;
    - `window.openDictionary({view, mappingSource, reviewContext})` deja el prellenado pendiente y navega con historial a `#/diccionario/<vista>`. Lo usan `review.js` y la selección de la transcripción, sin cambios;
    - al mostrarse, aplica el prellenado.
  - `manager.js`:
    - `applyRoute` envía `diccionario` a `showPanel('diccionario')` + `showDictionary`;
    - `sectionDialogs` queda solo con Ajustes;
    - en modo discreto solo Ajustes se deshabilita;
    - se quita el envoltorio `openSection` del Diccionario.
- **Riesgos y mitigación:**
  - Perder el prellenado si la ruta ya es la misma, sin `hashchange` → `openDictionary` llama directamente a `showDictionary` en ese caso.
  - El aviso «Los mappings se actualizaron» dependía de `dialog.open` → ahora depende de que el panel esté visible.
- **Qué NO tocar:** la lógica y las API de mappings, términos y reglas; `personal-terms.js`, `insight-rules.js` y `review.js`, salvo lo imprescindible.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| La sección existe, sin diálogo, con el selector de 4 vistas | Estático | UI | `test_ui_static.test_dictionary_section` |
| Vistas y rutas `#/diccionario/<vista>`, flujos de mappings, términos y reglas | E2E | UI | `validate_dictionary_browser` y `validate_routes_browser` (ajustados) |
| «Crear mapping» desde una palabra sospechosa prellena y Atrás vuelve a la reunión y la pestaña | E2E | UI | `validate_review_browser` |
| Modo discreto tapa el Diccionario | E2E | UI | `validate_dictionary_browser` |
- **Comando para verificar:** `python -m unittest`, `node --check static/*.js`, `CHROMIUM_PATH=/opt/pw-browsers/chromium python tools/validate_session_ui.py`.
- **Regresión a vigilar:** el conflicto de mappings (archivo cambiado por fuera) y la revisión de palabras sospechosas.

## 6. Documentación (tech-writer)
- **Docs a actualizar:**
  - `README.md` («Diccionarios globales y mappings personales» y «Palabras sospechosas»): sección en lugar de ventana y vuelta con Atrás.
  - `docs/UX-DESIGN.md` §2 y Anatomía: el Diccionario es sección y usa la variante de tabla.

## 7. Tareas
- [x] T1 · El Diccionario se abre como sección con el selector de vistas en la cabecera — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/manager.css, static/manager.js, static/dictionary.js — Hecho cuando: `#/diccionario/<vista>` muestra la vista sin diálogo
- [x] T2 · «Crear mapping» lleva a Mis mappings con el texto puesto y Atrás vuelve a la reunión — Resp: developer — Modelo: estandar — Archivos: static/dictionary.js, static/manager.js — Hecho cuando: el validador lo comprueba desde una palabra sospechosa
- [x] T3 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan
- [x] T4 · Verificar en Windows: Crear mapping desde la transcripción y volver con Atrás — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen en WebView2
- [x] T5 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · T4: verificado por el usuario en Windows.
- **Marcado** (`manager.html`): el contenido de `#dictionaryDialog` pasó tal cual, con los mismos id, a `<main class="workspace dictionary-workspace" data-panel="diccionario">`. El selector de vista es `nav.view-switch` en `.section-tools[data-for=diccionario]`, con botones `aria-pressed`. La nota del pie del diálogo quedó como `.dictionary-foot`. El diálogo se eliminó.
- **`dictionary.js`**:
  - `window.showDictionary(view)` carga términos y mappings, muestra la vista y aplica un prellenado pendiente.
  - `window.openDictionary({view, mappingSource, reviewContext})` guarda el prellenado y navega con historial a `#/diccionario/<vista>`; si la ruta ya es esa, llama directamente a `showDictionary`.
  - `review.js` y la selección de la transcripción siguen llamando a `openDictionary` sin cambios.
  - El aviso de `dictionary-changed` ahora depende de que el panel esté visible.
- **`manager.js`**: `applyRoute` envía `diccionario` a `showPanel` y `showDictionary`; `sectionDialogs` queda solo con Ajustes. Se quitó el envoltorio de `openDictionary`. En modo discreto solo Ajustes se deshabilita.
- **CSS**: `.dictionary-workspace` en una columna; `.view-switch` segmentado (vista activa en `--surface-selected`). Se quitaron las reglas de `#dictionaryDialog` y `.dictionary-content`.
- **Pruebas**:
  - `test_ui_static.test_dictionary_section`.
  - Validador:
    - `validate_routes_browser` comprueba el selector, `aria-pressed` y la ruta al cambiar de vista; en modo discreto solo Ajustes se deshabilita.
    - `validate_dictionary_browser` comprueba la tapa en modo discreto y la altura a 760×500, y vuelve a Reuniones al final.
    - `validate_review_browser` usa Atrás y comprueba que vuelve a `#/reuniones/<id>/palabras` tras «Gestionar mis términos» y «Crear mapping».
  - La prueba nativa abre y deja el panel.
- **Resultados (Linux, Chromium)**: la suite completa pasa (1 omitida); `node --check` y `git diff --check` salen limpios. El validador pasa todo lo del Diccionario y se detiene, como antes, en `#log .line` por la captura sintética. Capturas: dictionary-mappings, dictionary-760 y dictionary-from-review.
- Falta T4 (QA en Windows).

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UX-3 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
- 2026-12-09 — Especificadas §3-§7 a pedido del usuario.
- 2026-12-09 — Decisión: el Diccionario usa la variante de tabla de «Lista y detalle». Las filas se editan en su sitio, así que una columna de detalle solo quitaría ancho a las tablas.
- 2026-12-09 — Decisión: en modo discreto el Diccionario queda tapado en lugar de desactivarse, igual que Reuniones y Dictados.
- 2026-12-09 — Decisión: «Crear mapping» navega con historial, para que Atrás vuelva a la reunión. Los cambios de vista dentro del Diccionario reescriben la ruta sin crear historial.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-10 — Cerrado por el usuario (Compuerta 3) → done/
- LECCIÓN: ninguna
