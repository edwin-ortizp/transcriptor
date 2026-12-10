# CHG-011 · Dictados como sección propia
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-10
**Relacionado:** Depende de CHG-010 · Relacionado: CHG-004, CHG-005

## 0. En palabras simples
- Qué vas a ver distinto:
  - Dictados deja de ser una ventana emergente: es una sección de la barra lateral.
  - A la izquierda, la lista de dictados por día con la primera línea y la hora; a la derecha, el dictado elegido completo.
  - En el detalle ves con qué micrófono, modelo e idioma se hizo, el audio para escucharlo y botones de Copiar y Borrar.
  - Arriba a la derecha, «Se guardan 30 días ▾» para cambiar la retención.
- Cómo comprobarlo tú:
  1. Dicta algo con Ctrl+D: aparece arriba en la lista sin recargar.
  2. Elige un dictado: ves el texto, el audio y sus datos; Copiar lo pone en el portapapeles.

## 1. Resumen
El modal `#dictationsDialog` (tarjetas, «Cargar más» y ajustes en `<details>`) se convierte en la sección `#/dictados` con patrón lista→detalle, tabla de datos (duración, micrófono, modelo, idioma) y menú de retención en la cabecera. Los ajustes de dictado se mueven a Ajustes › Dictado (CHG-013); mientras tanto quedan en un enlace «Ajustes de dictado» de la cabecera. Se reutilizan los cargadores de `dictations.js`.

## 2. Producto (product-manager)
- Problema / usuario: Revisar y reutilizar dictados obliga a abrir un modal que tapa todo; no se sabe con qué micrófono o modelo salió un dictado.
- Incluye:
  - sección lista→detalle con búsqueda y agrupación por día
  - detalle con audio, Copiar, menú ⋯ (Volver a transcribir, Borrar…) y tabla de datos
  - menú de retención
  - actualización en vivo por `/ws`
- No incluye:
  - cambios en el flujo de dictado, el atajo o el aviso
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un dictado nuevo, cuando termina, entonces aparece arriba en la lista sin recargar.
  - Dado el modo discreto, cuando abro Dictados, entonces el texto está oculto y no puedo copiar ni reproducir.
  - Dado que el dictado no guarda micrófono o modelo (dictados viejos), cuando lo abro, entonces la fila muestra «—».

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- **Plantilla:** Lista y detalle (docs/UX-DESIGN.md, Anatomía). «Ajustes de dictado…» y «Borrar…» usan la plantilla Diálogo.
- **Flujo y cantidad de pasos:**
  - Abrir Dictados: 1 clic en la barra lateral, «Abrir dictados» en la bandeja o `#/dictados/<id>`.
  - Ver un dictado: 1 clic en la lista, o ↑/↓ y Enter.
  - Copiar: 1 clic. Borrar: ⋯ → «Borrar…» → confirmar.
  - Cambiar la retención del audio: «Audio: 30 días ▾» → opción (2 clics).
- **Qué contiene cada pantalla y qué es lo más importante:**
  - **Cabecera:** título «Dictados», el menú de retención y un ⋯ con «Ajustes de dictado…». El estado de captura sigue a la derecha si hay una reunión en curso. «Preparar sesión» solo aparece en Reuniones.
  - **Lista** (300 px): búsqueda «Buscar dictados», filas agrupadas por día. Cada fila muestra la primera línea del texto y la hora; debajo, la duración y «Sin transcribir» si aplica. Al final, «Cargar más» si quedan dictados.
  - **Detalle:** lo más importante es el **texto completo**, seleccionable. Encima, la línea «Hoy · 11:12 · 0:42» con [Copiar] y ⋯ («Volver a transcribir», «Borrar…»). Debajo, el audio y una tabla con Duración, Micrófono, Modelo, Idioma y «Se pegó en».
- **Estados:**
  - **Sin dictados:** «Aún no hay dictados / Pulsa Ctrl+D en cualquier aplicación para dictar» (con el atajo real).
  - **Búsqueda sin resultados:** «Ningún dictado coincide / Prueba con otra búsqueda».
  - **Sin selección:** «Elige un dictado / Su texto y sus datos aparecen aquí».
  - **Sin texto** (falló la transcripción): «El audio está guardado; usa Volver a transcribir».
  - **Sin audio:** «Audio borrado tras N días» si se purgó; si no, «Sin audio».
  - **Dato que falta** (dictados viejos sin micrófono): «—».
  - **Retranscribiendo:** el ítem del menú dice «Transcribiendo…» y queda desactivado. Al terminar se avisa «Texto actualizado» o «No se detectó voz».
  - **Dictado de la ruta que ya no existe:** aviso «Ese dictado ya no existe» y se abre el primero.
- **En vivo:** al terminar un dictado o una retranscripción, la lista se recarga sin perder la selección; el nuevo aparece arriba.
- **Modo discreto:** Dictados sigue disponible en la barra, pero la lista y el detalle quedan tapados por «Contenido oculto»; el audio se pausa y no se puede copiar. Diccionario y Ajustes siguen desactivados.
- **Accesibilidad de uso:** igual que Reuniones. La lista es un `listbox` con una sola parada de Tab; ↑/↓, Inicio y Fin mueven el foco y Enter abre. Los menús usan `role="menu"`; las opciones de retención son `menuitemradio` con `aria-checked`.

```
Dictados 1100×760
┌──────────────┬───────────────────────────────────────────────────────────────────┐
│ ◉ Transcriptor│ Dictados        [Audio: 30 días ▾] [⋯]                            │
│   Reuniones  ├──────────────────────────┬────────────────────────────────────────┤
│ ▸ Dictados   │ Buscar dictados          │ Hoy · 11:12 · 0:42        [Copiar] [⋯] │
│   Diccionario│ HOY                      │ Hola, te escribo para confirmar la     │
│   Ajustes    │ ▌Hola, te escribo… 11:12 │ reunión del jueves…                    │
│              │  0:42                    │ ┌ ▶ audio ───────────────────────────┐ │
│              │ AYER                     │ └────────────────────────────────────┘ │
│              │  Recordar que…    18:03  │ Duración      0:42                     │
│              │  0:12 · Sin transcribir  │ Micrófono     BRIO 4K                  │
│ ──────────── │ [Cargar más]             │ Modelo        Parakeet TDT v3          │
│ ◎ Modo discr.│                          │ Idioma        Español                  │
│ ▢ Mostrar wid│                          │ Se pegó en    Code.exe                 │
└──────────────┴──────────────────────────┴────────────────────────────────────────┘

Menú de retención              Menú ⋯ del detalle
┌────────────────────┐          ┌──────────────────────┐
│   No guardar audio │          │ Volver a transcribir │
│   7 días           │          │──────────────────────│
│ ✓ 30 días          │          │ Borrar…              │ ← rojo
│   90 días          │          └──────────────────────┘
│   1 año            │
└────────────────────┘
```

### 3.2 Visual (ui-designer)
- **Distribución:** la misma rejilla de CHG-010: `.workspace[data-panel=dictados]` con `.list-pane` de 300 px (240 px por debajo de 850 px; apilada por debajo de 620 px) y el detalle con 32 px de margen. El texto ocupa 70ch como máximo.
- **Componentes a reutilizar:**
  - `.session-row`, `.row-*`, `.list-group-label` y `.list-empty` (`static/manager.css`);
  - `ui.menu` (`static/ui-menu.js`), `ui.confirm` (`static/ui-dialogs.js`) e `Icons` (`static/icons.js`);
  - `#privacyCover`, que pasa a tapar cualquier sección.
- **Jerarquía, color, tipografía y espaciado:**
  - texto del dictado en `--fs-body`, con `line-height` 1.6 y `pre-wrap`;
  - metadatos en `--fs-desc` y `--muted`;
  - tabla `dl` en dos columnas: etiqueta en `--muted` y valor en `--text`;
  - «Sin transcribir» como insignia `--warn` (radio `--r-pill`);
  - «Borrar…» en `--danger`; solo tokens.
- **Responsive y contraste:** pares ya probados en `test_contrast`; sin desbordes horizontales a 760×500.

### 3.3 Escritura (ux-writer)
- **Ubicación y estado:** la cabecera, la lista, el detalle, los menús y los avisos.
- **Textos finales:**
  - «Dictados», «Buscar dictados», «Cargar más», «Copiar», «Volver a transcribir», «Transcribiendo…», «Borrar…» y «Ajustes de dictado…»;
  - «Audio: {N} días» (1 → «1 día»; 365 → «1 año»; 0 → «Audio: no se guarda»). Opciones del menú: «No guardar audio», «7 días», «30 días», «90 días», «1 año»;
  - tabla: «Duración», «Micrófono», «Modelo», «Idioma» (Español, Inglés, Automático o «—») y «Se pegó en»;
  - avisos: «Dictado copiado», «Dictado enviado a la papelera», «Texto actualizado», «No se detectó voz», «El audio se guardará {N} días» y «Ese dictado ya no existe»;
  - confirmación: «¿Borrar este dictado? / Irá a la papelera junto con su audio» [Borrar].
- **Reglas de docs/UX-WRITING.md aplicadas:** mayúscula solo al inicio, «…» en las acciones que abren otra cosa, duraciones «0:42», «Dictado» como nombre fijo. Se corrige la línea de retención: lo que se borra es el audio, no el texto.
- **Criterios de aceptación de los textos:** ningún texto menciona «modal», «registro» ni «retención»; el atajo mostrado es el configurado.

## 4. Diseño técnico (software-architect)
- **Archivos a crear o modificar:**
  - `dictation_store.py` y `dictation.py`: guardar `mic`.
  - `app.py`: `GET /dictations` añade `model_label`.
  - `static/manager.html`, `static/manager.js`, `static/manager.css`, `static/dictations.js`, `static/router.js` y `static/ui-menu.js`.
- **Enfoque:**
  - `showSection(name)` en `manager.js` alterna los `[data-panel]` y las `.section-tools`, el título, `aria-current` y `#prepare`.
  - `applyRoute` envía `dictados` a `window.showDictations(id)`.
  - El teclado de la lista se extrae a `listKeys(list)`, para usarlo en ambas listas.
  - `dictations.js` conserva `load`, `loadSettings`, el atajo y el formulario, y reemplaza `card()` por `renderList` y `renderDetail`.
  - El formulario de ajustes pasa sin cambios a `#dictationSettingsDialog`.
  - `router.js`: `dictados` acepta id.
  - `ui-menu.js`: reconoce `menuitemradio`.
- **Riesgos y mitigación:**
  - Romper las rutas de CHG-010 → `validate_routes_browser` se actualiza y corre.
  - Que el audio siga sonando al cambiar de sección o en modo discreto → se pausa en `showSection` y en `privacy-changed`.
  - Dictados viejos sin `mic` ni `model` → se muestra «—».
- **Qué NO tocar:** el flujo de dictado, el atajo global, el aviso (`indicator.html`) y la API de paginación.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Se guarda el micrófono del dictado | Unidad | Backend | `test_dictation_store.test_saves_mic`, `test_dictation` (proceso) |
| `/dictations` trae `model_label` | Integración | API | `test_dictation_store` / `test_sessions` |
| Sección presente, sin modal, con textos y menús | Estático | UI | `test_ui_static.test_dictations_section` |
| Lista por día, teclado, detalle con «—», Copiar, Borrar…, retención, ajustes, en vivo y discreto | E2E | UI | `tools/validate_session_ui.py::validate_dictations_browser` |
| Rutas de CHG-010 siguen funcionando | E2E | UI | `validate_routes_browser` |
- **Comando para verificar:** `python -m unittest`, `node --check static/*.js`, `CHROMIUM_PATH=/opt/pw-browsers/chromium python tools/validate_session_ui.py`.
- **Regresión a vigilar:** los tests de foco del aviso de dictado (`test_desktop`) y el pegado (`test_dictation`).

## 6. Documentación (tech-writer)
- **Docs a actualizar:**
  - `README.md`, sección «Dictado»: la sección, sus datos y la retención.
  - `docs/UX-DESIGN.md` §2: Dictados ya es sección y en modo discreto queda tapado.
  - `docs/UX-WRITING.md`: la línea de retención del audio.

## 7. Tareas
- [x] T1 · Dictados se abre como sección con lista por día y detalle — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/manager.css, static/manager.js, static/dictations.js, static/router.js — Hecho cuando: `#/dictados/<id>` muestra la lista y el detalle, sin modal
- [x] T2 · El detalle muestra micrófono, modelo e idioma — Resp: developer — Modelo: estandar — Archivos: dictation_store.py, dictation.py, app.py, static/dictations.js — Hecho cuando: los dictados nuevos guardan el micrófono y los viejos muestran «—»
- [x] T3 · Menú de retención y «Ajustes de dictado…» en la cabecera — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/dictations.js, static/ui-menu.js — Hecho cuando: cambiar la retención la guarda y el diálogo de ajustes funciona como antes
- [x] T4 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_dictation_store.py, test_dictation.py, test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan
- [x] T5 · Verificar en Windows: dictar con Ctrl+D y ver que aparece arriba; copiar y escuchar — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen en WebView2
- [x] T6 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md, docs/UX-WRITING.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · T5: verificado por el usuario en Windows.
- **Paneles** (`manager.html`, `manager.js`): hay dos `<main class="workspace" data-panel>`, Reuniones y Dictados.
  - `showPanel(name)` alterna los paneles y las `.section-tools` de la cabecera, cambia el título y oculta «Preparar sesión» fuera de Reuniones. Al cambiar de panel pausa el reproductor de reuniones y emite `section-hidden`, que también pausa el audio del dictado.
  - `markSection` solo marca la barra; Diccionario y Ajustes siguen como diálogos sobre el panel visible, y al cerrarlos se vuelve a él.
  - `#privacyCover` ahora está en `.app` (debajo de la cabecera de 52 px) y tapa el panel visible. En modo discreto se deshabilitan solo Diccionario y Ajustes.
- **Lista compartida**: el teclado de la lista pasó a `listKeys(list)`; Dictados reusa `listKeys`, `listEmpty`, `dayLabel`, `hourText`, `clock` y las clases `.session-row`, `.row-*` y `.list-group-label`.
- **`dictations.js`**:
  - Conserva `load`, `loadSettings`, la captura del atajo y el formulario. Reemplaza `card()` por `renderList` y `renderDetail`.
  - `window.showDictations(id)` recarga cada vez que se muestra la sección; un id desconocido avisa «Ese dictado ya no existe».
  - La lista se recarga ante los estados `done` y `retranscribed` de `/ws`.
  - El menú de retención (`menuitemradio`) llama a `POST /dictation-settings {retention_days}`; el formulario completo quedó en `#dictationSettingsDialog`.
- **Backend**: `DictationStore.save/create(mic=…)`; `DictationController._process` pasa `self.mic_name`. `GET /dictations` añade `model_label` (`models.short_label`), sin escribirlo en el archivo.
- **Otros**: `router.js` acepta `#/dictados/<id>`. `ui-menu.js` también maneja `menuitemradio`. Se quitaron `#dictationsDialog` y las reglas `.dictation-card*`.
- **Pruebas**:
  - `test_dictation`: se guarda `mic` y un dictado viejo sin `mic` se sigue listando; `/dictations` devuelve `model_label`.
  - `test_ui_static.test_dictations_section`.
  - Validador: `validate_dictations_browser` (grupos Hoy/Ayer, ruta, teclado, «—», Copiar, retención de 90 días, diálogo de ajustes, dictado nuevo en vivo, Borrar…, modo discreto, 760×500, id inexistente) y `validate_routes_browser` ajustado.
- **Resultados (Linux, Chromium)**: la suite completa da 316 OK (1 omitida); `node --check` y `git diff --check` salen limpios. El validador pasa todo lo nuevo y se detiene, como antes, en `#log .line` por la captura sintética. Capturas: dictations y dictations-760.
- **Corrección durante la prueba**: la sección solo cargaba la primera vez, así que si se abría vacía no veía dictados creados después. Ahora recarga cada vez que se muestra.
- Falta T5 (QA en Windows).

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UX-2, UX-8, UX-10 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
- 2026-12-09 — Especificadas §3-§7 a pedido del usuario.
- 2026-12-09 — Decisión: en modo discreto Dictados sigue disponible y se tapa, en lugar de desactivarse; así se cumple el criterio de §2.
- 2026-12-09 — Decisión: los ajustes de dictado pasan a un diálogo «Ajustes de dictado…» hasta CHG-013, y la retención del audio también tiene su menú rápido en la cabecera.
- 2026-12-09 — Decisión: Copiar es un botón con texto y las demás acciones van en ⋯, para que «Borrar…» quede aparte y al final.
- 2026-12-09 — Decisión: la paginación sigue en 50 por página con «Cargar más»; no cambia la API.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-10 — Cerrado por el usuario (Compuerta 3) → done/
- LECCIÓN: ninguna
