# CHG-009 · Sistema de diseño unificado: colores, iconos y diálogos propios
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-10
**Relacionado:** CHG-010, CHG-011, CHG-012, CHG-013, CHG-014 (dependen de este)

## 0. En palabras simples
- Qué vas a ver distinto:
  - Las tres ventanas (widget, Sesiones y aviso de dictado) usan los mismos colores, tamaños de letra y esquinas.
  - Los emoji de los botones (▤ ◉ 📌 ⚙ ⚑ 💾 🎙 🔊) se cambian por iconos de línea iguales en todas partes.
  - Las confirmaciones y preguntas («¿Borrar?», «Nuevo nombre») salen en un diálogo de la app, no en la ventanita gris del sistema.
- Cómo comprobarlo tú:
  1. Abre el widget y Sesiones lado a lado: el fondo, el azul y el texto gris coinciden.
  2. Borra un dictado o renombra un marcador: aparece un diálogo con el estilo de la app.

## 1. Resumen
Hoy hay tres juegos de colores (widget, Sesiones, aviso) y más de 15 colores fijos en `manager.css`, emoji como iconos y `confirm()`/`prompt()` nativos. Se crea `static/tokens.css` (tema oscuro único), `static/icons.js` (iconos SVG de línea) y `static/ui-dialogs.js` (confirmar/pedir texto), y se migran las tres ventanas a ellos. Es la base de CHG-010 a CHG-014. Reglas en docs/UI-DESIGN.md.

## 2. Producto (product-manager)
- Problema / usuario: El aspecto es incoherente entre ventanas y cada cambio de UI añade colores y tamaños sueltos; los diálogos nativos rompen el estilo y no siguen el modo discreto.
- Incluye:
  - tokens de color, tipografía (6 tamaños), espaciado y radios
  - conjunto de iconos SVG y sustitución de todos los emoji/glifos
  - diálogo propio que reemplaza todos los confirm()/prompt()/alert()
  - prefers-reduced-motion en las tres ventanas
- No incluye:
  - cambiar la estructura o navegación de las ventanas (CHG-010 en adelante)
  - tema claro
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el repo, cuando busco colores hexadecimales en `static/` fuera de `tokens.css` y de los logotipos, entonces no hay ninguno.
  - Dado el código, cuando busco `confirm(`, `prompt(` o `alert(` en `static/`, entonces no aparece ninguno.
  - Dadas las capturas de Playwright a 1100×760 y 760×500 y del widget, cuando las comparo con las anteriores, entonces la disposición es la misma y solo cambian colores, iconos y tipografía.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- **Flujo y cantidad de pasos.** No cambia ningún flujo. Lo único nuevo es el diálogo propio, que reemplaza a las 12 llamadas nativas:
  - Confirmar: abrir → (Cancelar | Acción). Es un paso, igual que hoy.
  - Pedir texto: abrir → escribir → (Cancelar | Guardar). Enter guarda y Esc cancela.
- **Qué contiene cada pantalla.** Las mismas pantallas, con colores, tamaños de letra e iconos nuevos. El diálogo lleva un título (la pregunta), una línea de consecuencia opcional, el campo de texto (solo al pedir texto) y los botones al pie.
- **Estados y validaciones:**
  - Pedir texto con límite (p. ej. un marcador, 300 caracteres): contador «12/300», y Guardar desactivado si está vacío o pasa del límite.
  - Si una acción falla después de confirmar, el error sigue saliendo por `notify`, como hoy.
- **Información necesaria y momento de presentación:**
  - El diálogo nombra el objeto («¿Eliminar el mapping «hola»?») y la consecuencia («Se creará un respaldo»).
  - **Widget en modo discreto (320×64).** No cabe un diálogo, así que se muestra una barra de una línea dentro del propio widget: «Quedan ~12 s por transcribir · [Cancelar] [Cerrar igual]».
- **Accesibilidad:**
  - El diálogo es un `<dialog>` modal con `aria-labelledby` y `aria-describedby`.
  - El foco empieza en **Cancelar** si la acción es destructiva, y en la acción o en el campo en los demás casos. Al cerrar, vuelve al botón que lo abrió.
  - Esc equivale a Cancelar, y un clic fuera no cierra el diálogo.
  - Todo botón con solo icono pasa a tener `aria-label`. Hoy les falta a `#pin`, `#gear`, `#min`, `#close`, a las fuentes 🎙/🔊 y a ▾.

```
Diálogo de confirmar (ventana principal y widget normal)
┌──────────────────────────────────────────────┐
│ ¿Eliminar el mapping «hola»?                 │  ← 18 px, --text
│ Se creará un respaldo.                       │  ← 13 px, --muted
│                                              │
│                      [ Cancelar ] [Eliminar] │  ← Eliminar: estilo peligro
└──────────────────────────────────────────────┘

Diálogo de pedir texto
┌──────────────────────────────────────────────┐
│ Renombrar marcador                           │
│ ┌──────────────────────────────────────────┐ │
│ │ Decisión de presupuesto                  │ │
│ └──────────────────────────────────────────┘ │
│                                       23/300 │  ← 11 px, --faint
│                      [ Cancelar ] [Guardar ] │  ← Guardar: primario
└──────────────────────────────────────────────┘

Widget en modo discreto (320×64): barra en lugar de diálogo
┌──────────────────────────────────────────────┐
│ Quedan ~12 s por transcribir                 │
│                  [Cancelar] [Cerrar igual]   │
└──────────────────────────────────────────────┘

Cabecera del widget (misma disposición; solo cambian los iconos)
 ⠿ Reunión semanal  (YO)(OT)   ☰ ◎ ⊼ ⚙ – ✕     ← hoy: ▤ ◉ 📌 ⚙ — ✕
                               └ SVG de línea de 16 px, currentColor ┘
```

### 3.2 Visual (ui-designer)
- **Distribución.** No cambia, salvo el diálogo: 360 px de ancho (como mucho el 92 % de la ventana), 24 px de margen interior, radio 10, fondo `--surface-raised` y botones al pie a la derecha con 8 px entre ellos.
- **Componentes a reutilizar:**
  - Los estilos de `<dialog>` y `.close-dialog` de `manager.css`.
  - Los estilos `.primary` y `.danger` de `manager.css`, que pasan a tokens.
  - El SVG de pausa en línea de `index.html:308`, que se mueve a `icons.js`.
  - `notify` de `manager.js:41` para los errores.
- **Tokens.** Van en `static/tokens.css` y valen para las tres ventanas.
  - Fondos:
    - `--bg #171b22`
    - `--surface #20262f`
    - `--surface-raised #262d38`
    - `--surface-hover #2a323e`
    - `--surface-selected #2f3a48`
  - Líneas y texto:
    - `--line #303946`
    - `--text #e8edf4`
    - `--muted #98a6b7`
    - `--faint #8996a7` (era `#7d8a9b`; subido para llegar a 4,5:1 sobre `--surface-raised`)
  - Acento:
    - `--accent #52bdff`
    - `--accent-bg #123d58`
    - `--accent-line #2c739d`
  - Estados:
    - `--danger #ff8990`
    - `--danger-bg #7a3036`
    - `--rec #ef5350` (punto y anillo de grabación)
    - `--ok #3fb950`
    - `--warn #e5b974`
    - `--warn-bg #342e23`
  - Fuentes de audio: `--yo #79caff` y `--otros #ffbd73`.
  - Tipografía: `--fs-headline 22px`, `--fs-display 18px`, `--fs-body 14px`, `--fs-ui 13px`, `--fs-desc 12px` y `--fs-meta 11px`.
  - Espaciado: `--sp-1 4px`, `--sp-2 8px`, `--sp-3 12px`, `--sp-4 16px`, `--sp-6 24px` y `--sp-8 32px`.
  - Radios: `--r-badge 4px`, `--r-control 6px`, `--r-card 8px`, `--r-dialog 10px`, `--r-widget 14px` y `--r-pill 999px`.
  - `--focus: 0 0 0 2px var(--accent)`.
  - Las transparencias que se usan hoy (`rgba(43,179,255,.1)`…) pasan a `color-mix(in srgb, var(--accent) 10%, transparent)`, que WebView2 admite.
- **Equivalencias para la migración (sin rediseñar):**
  - Tamaños de letra:
    - 9 y 10 → 11
    - 15 y 16 → 14
    - 17, 19 y 21 → 18
    - 23, 24 y 25 → 22
    - El 50 de `manager.css:4` (icono del estado vacío) pasa a un SVG de 48 px.
  - Radios:
    - 1, 2 y 3 → 4
    - 7 → 6
    - 9 y 12 → 8
    - 99 → 999
    - 50 % se mantiene en los puntos.
  - El widget pasa de `#1c1f24` a `--bg #171b22`: es un poco más oscuro, el mismo tono que Sesiones.
- **Iconos.** Cada uno sustituye a un carácter:
  - `sessions` ▤
  - `privacy` ◉
  - `pin` 📌
  - `settings` ⚙
  - `minimize` —
  - `close` ✕ y ×
  - `mic` 🎙
  - `speaker` 🔊
  - `chevron-down` ▾
  - `flag` ⚑
  - `backup` 💾
  - `play` ▶
  - `refresh` ↻
  - `grip` ⠿
  - `pause`

  El `●` del botón Iniciar se queda: es un punto de estado, no un icono.
- **Responsive y contraste:**
  - `--muted` y `--faint` sobre `--bg` y `--surface` llegan al menos a 4,5:1. Se comprueba en T5.
  - El texto blanco sobre `--accent-bg` y `--danger-bg` llega al menos a 4,5:1.
  - Los límites de ancho actuales (850, 620, 400 y 330 px, y 420 px de alto) no cambian.

### 3.3 Escritura (ux-writer)
- **Ubicación y estado.** Estos son los textos de los 12 diálogos que hoy son nativos. El resto de la interfaz no cambia.
- **Textos finales:**

| Dónde | Título | Consecuencia | Botones |
|---|---|---|---|
| Borrar dictado (`dictations.js:26`) | ¿Borrar este dictado? | Irá a la papelera | Cancelar · Borrar |
| Eliminar mapping (`dictionary.js:134`) | ¿Eliminar el mapping «{source}»? | Se creará un respaldo | Cancelar · Eliminar |
| Eliminar regla (`insight-rules.js:34`) | ¿Eliminar la regla «{phrase}»? | — | Cancelar · Eliminar |
| Eliminar término (`personal-terms.js:21`) | ¿Eliminar «{term}» del vocabulario personal? | Puede volver a aparecer en búsquedas futuras | Cancelar · Eliminar |
| Eliminar formato (`analysis-templates.js:59`) | ¿Eliminar el formato «{name}»? | — | Cancelar · Eliminar |
| Nombre de formato (`analysis-templates.js:52`) | Nombre del formato nuevo | campo | Cancelar · Guardar |
| Renombrar marcador (`manager.js:122`) | Renombrar marcador | campo con contador /300 | Cancelar · Guardar |
| Continuar análisis (`manager.js:246`) | ¿Continuar el análisis? | Una solicitud no tiene resultado confirmado y podría haber consumido cuota. Si continúas, se repetirá si hace falta | Cancelar · Continuar |
| Comprimir audio (`manager.js:388`) | ¿Comprimir el audio de {n} sesión(es)? | Se liberarán unos {MB}. Cada WAV se borra después de comprobar su archivo comprimido | Cancelar · Comprimir |
| Abrir archivo en el navegador (`manager.js:296`) | Abrir archivo | campo «Ruta completa a session.json o a un TXT» | Cancelar · Abrir |
| Frase sin insights (`insights.js:61`) | Frase que no debe generar insights | campo | Cancelar · Guardar |
| Cerrar el widget (`index.html:635`) | ¿Cerrar igual? | Quedan ~{s} s por transcribir. Se terminará en segundo plano antes de salir | Cancelar · Cerrar igual |

- **Reglas de docs/UX-WRITING.md aplicadas:**
  - Mayúscula solo al inicio.
  - Las consecuencias van sin punto final.
  - El objeto se nombra en el título y se cita con «».
  - El botón repite el verbo del título.
  - «Cancelar» siempre a la izquierda.
- **Criterios de aceptación de los textos:** cada diálogo coincide con la tabla, y ningún botón dice «Aceptar» ni «OK».

## 4. Diseño técnico (software-architect)
- **Archivos a crear:**
  - `static/tokens.css`: `:root` con los tokens, `@font-face` de Nunito, base (`color-scheme: dark`, `*:focus-visible { box-shadow: var(--focus) }`), `.tabular` y `@media (prefers-reduced-motion: reduce)`.
  - `static/icons.js`: `window.Icons = { name: '<svg …>' }`, más `Icons.hydrate(root=document)`, que sustituye cada `[data-icon]` por su SVG (con `aria-hidden="true"`, 16 px y `currentColor`), y `Icons.svg(name)` para el código que crea botones.
  - `static/ui-dialogs.js`: `window.ui = { confirm({title, message, confirmLabel, danger}) → Promise<boolean>, prompt({title, label, value, maxLength, confirmLabel}) → Promise<string|null> }`.
    - Crea un `<dialog>` cuando hace falta y lo reutiliza.
    - Por debajo de 200 px de alto (widget discreto) muestra la barra en línea.
    - Solo hay un diálogo abierto a la vez; las llamadas que lleguen mientras tanto esperan su turno.
- **Archivos a modificar:**
  - `static/manager.css`: reescribirlo por bloques, con una regla por línea, usando solo `var(--…)`.
  - `static/manager.html`: enlazar `tokens.css`, `icons.js` y `ui-dialogs.js`, y poner `data-icon` en lugar de los glifos.
  - `static/index.html`: enlazar los tres archivos, quitar del `<style>` en línea el `:root` y el `@font-face`, poner tokens en lugar de colores, y usar `data-icon` en cabecera y pie.
  - `static/indicator.html`: enlazar `tokens.css` y poner tokens en lugar de colores. La forma, el tamaño y la colocación no cambian.
  - Los JS con diálogos nativos: `dictations.js`, `dictionary.js`, `insight-rules.js`, `personal-terms.js`, `analysis-templates.js`, `manager.js`, `insights.js`, y el script en línea de `index.html`.
  - Los JS que crean botones con glifos: `manager.js:258` ▶, `dictations.js` ▶ e `insight-rules.js` ×.
- **Enfoque y patrones a seguir:**
  - JS sin módulos (scripts clásicos que cuelgan de `window`), como el resto del proyecto. No hay paso de compilación.
  - Los controladores que confirman pasan a `async`. Ejemplo: `if (!await ui.confirm({...})) return;`.
  - `analysis-templates.js` ya tiene una función local llamada `prompt()`: allí se usa `ui.prompt` y se deja la local tal cual.
  - El cierre del widget (`index.html:633-637`) usa `ui.confirm` y, si se confirma, la misma petición de cierre forzado que hoy.
  - Los SVG de los iconos se dibujan a mano en este repo, con trazo 1,5 en una caja de 24. **No se copian** de Hex ni de librerías con licencia incompatible.
- **Riesgos y mitigación:**
  - *WebView2 no carga `tokens.css` en el aviso.* El aviso se sirve desde el mismo servidor (`/static/indicator.html`), así que la ruta relativa funciona. Para evitar parpadeos se usa `<link>` en `<head>`, que bloquea el pintado.
  - *El diálogo nativo era síncrono.* Se revisa que ningún llamador dependa de un valor que vuelva enseguida. Hoy todos están en controladores de eventos.
  - *El modo compacto mide la altura del contenido* (`set_compact`, `desktop.py:46-80`). La barra en línea se muestra dentro del alto de 64 px y no lo cambia. Se cubre con una captura.
  - *Cambio visual involuntario.* Se hacen capturas antes y después en el mismo tamaño y se revisan a mano.
- **Qué NO tocar:**
  - La disposición, la navegación y la botonera (eso es CHG-010 y CHG-014).
  - Los textos de la interfaz que no son diálogos.
  - `desktop.py` y `app.py`.
  - El tamaño y el comportamiento del aviso.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| No hay `confirm(`, `alert(` ni `window.prompt(`/`prompt(` nativo en `static/` (salvo la función local de `analysis-templates.js`) | estático | unidad | nuevo `test_ui_static.py::test_no_native_dialogs` (regex sobre `static/*.js` y `*.html`) |
| No hay colores hexadecimales fuera de `tokens.css`, salvo los logotipos marcados con `data-brand` | estático | unidad | `test_ui_static.py::test_colors_only_in_tokens` |
| Los `font-size` de CSS solo usan `var(--fs-*)` | estático | unidad | `test_ui_static.py::test_font_scale` |
| Las tres páginas enlazan `tokens.css` | estático | unidad | `test_ui_static.py::test_pages_link_tokens` |
| Todos los `[data-icon]` existen en `icons.js`, y todo botón con solo icono tiene `aria-label` | estático | unidad | `test_ui_static.py::test_icons_and_labels` |
| `ui.confirm` resuelve true/false y `ui.prompt` devuelve el texto, null con Esc y respeta `maxLength`; el foco vuelve al botón | interacción | integración | `tools/validate_session_ui.py`: nuevo paso con Playwright |
| La barra en línea del widget discreto al cerrar con audio pendiente | interacción | integración | `validate_session_ui.py`: captura `widget-close-discreet.png` |
| La disposición no cambia: capturas de la ventana principal a 1100×760 y 760×500, del widget normal y discreto, y del aviso | visual | e2e | `validate_session_ui.py` (capturas de antes y después) |
| Contraste de `--muted` y `--faint` sobre `--bg` y `--surface`, y del texto sobre `--accent-bg` y `--danger-bg`, de al menos 4,5:1 | estático | unidad | `test_ui_static.py::test_contrast` (calcula la luminancia relativa desde `tokens.css`) |

- **Comandos para verificar:**
  - `python -m unittest -v`
  - `node --check static/*.js`
  - `git diff --check`
  - `python tools/validate_session_ui.py`
- **Regresiones a vigilar:**
  - Que el modo discreto oculte el contenido.
  - El modo compacto del widget (`test_desktop.py`).
  - Que el aviso no tome el foco.
  - La selección de texto, que solo se permite en la ventana de Sesiones.

## 6. Documentación (tech-writer)
- **Docs a actualizar:**
  - `docs/UI-DESIGN.md`: completar la tabla de tokens con los valores finales (`--rec`, `--accent-bg`, `--danger-bg`, `--warn-bg`) y la lista de iconos.
  - `README.md`, en «Validación de desarrollo»: mencionar `test_ui_static.py`.

## 7. Tareas
- [x] T1 · Mismos colores, letra y esquinas en las tres ventanas — Resp: developer — Modelo: estandar — Archivos: static/tokens.css (nuevo), static/manager.css, static/manager.html, static/index.html, static/indicator.html — Hecho cuando: las tres páginas enlazan tokens.css, no quedan colores hexadecimales fuera de tokens.css y las capturas solo cambian el tono
- [x] T2 · Iconos de línea en lugar de emoji y glifos — Resp: developer — Modelo: estandar — Archivos: static/icons.js (nuevo), static/index.html, static/manager.html, static/manager.js, static/dictations.js, static/insight-rules.js — Hecho cuando: no queda ningún glifo de la lista de §3.2 y todo botón con solo icono tiene aria-label
- [x] T3 · Diálogo propio en lugar de las ventanitas del sistema — Resp: developer — Modelo: estandar — Archivos: static/ui-dialogs.js (nuevo), dictations.js, dictionary.js, insight-rules.js, personal-terms.js, analysis-templates.js, manager.js, insights.js, index.html — Hecho cuando: los 12 casos de §3.3 usan ui.confirm/ui.prompt con esos textos, incluida la barra del widget discreto
- [x] T4 · Menos movimiento si el sistema lo pide — Resp: developer — Modelo: estandar — Archivos: static/tokens.css — Hecho cuando: con prefers-reduced-motion no hay transiciones y el punto de grabación queda fijo
- [x] T5 · Pruebas estáticas y capturas — Resp: developer — Modelo: estandar — Archivos: test_ui_static.py (nuevo), tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan y las capturas se guardan
- [x] T6 · Verificar en Windows con los pasos de §0 — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen en WebView2
- [x] T7 · Documentación — Resp: tech-writer — Archivos: docs/UI-DESIGN.md, README.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · T6: verificado por el usuario en Windows.
- 2026-12-09 — Entorno: se instalaron aquí las dependencias, PulseAudio con un sumidero virtual, `websockets` y el cliente Playwright de Python. Suite de partida: 304 OK, 1 omitida.
- 2026-12-09 — T1:
  - `static/tokens.css` reúne colores, la escala de letra, el espaciado, los radios, el foco y `@font-face`, y lo enlazan las tres páginas.
  - `manager.css` está reescrito con una regla por línea y solo `var(--…)`.
  - El CSS en línea del widget y del aviso usa tokens.
  - `--faint` subió a `#8996a7` porque la prueba de contraste falló con `#7d8a9b` (4,33:1).
- 2026-12-09 — T2:
  - `static/icons.js` tiene 19 iconos dibujados aquí y las funciones `Icons.svg`, `Icons.node` y `Icons.hydrate` (para `[data-icon]`).
  - Se sustituyeron todos los glifos: cabecera y pie del widget, cierre de diálogos, actualizar, estado vacío, ▶ de referencias y dictados, × de exclusiones y 🎙 en la línea de contexto y en el aviso (ahora un icono en línea).
  - Ahora tienen `aria-label` `#pin`, `#gear`, `#min`, `#close`, las fuentes y ▾.
  - Los logotipos de Obsidian y VS Code llevan `data-brand`.
- 2026-12-09 — T3:
  - `static/ui-dialogs.js` ofrece `ui.confirm`, `ui.prompt` y `ui.cancel`, con cola, foco en Cancelar si la acción es destructiva, vuelta del foco y Esc.
  - Por debajo de 200 px de alto muestra la barra compacta con `barText`.
  - Se migraron los 12 casos con los textos de §3.3.
  - La función local `prompt()` de `analysis-templates.js` pasó a llamarse `promptPreview()`.
  - **Fallo encontrado al capturar:** el widget llama a `setPrivate(true)` con cada mensaje y con cada reconexión, y eso cancelaba la barra al instante. Ahora `ui.cancel()` solo actúa al entrar en modo discreto, en las dos ventanas.
- 2026-12-09 — T4: `prefers-reduced-motion` global en `tokens.css`.
- 2026-12-09 — T5:
  - `test_ui_static.py` cubre 6 casos: diálogos nativos, colores, escala de letra, enlaces, iconos y etiquetas, y contraste.
  - `tools/validate_session_ui.py`:
    - fuera de Windows usa Chromium (`CHROMIUM_PATH`) y guarda las capturas en `TRANSCRIPTOR_UI_EVIDENCE`;
    - abre el widget fuera del modo discreto (antes fallaba en `#sessions`);
    - confirma con el diálogo propio y comprueba el foco;
    - comprueba el renombrado de marcadores con el contador y Guardar desactivado.
  - Resultados:
    - Suite: 310 OK, 1 omitida.
    - `node --check static/*.js`: OK.
    - Validador en Linux: pasa diccionario, revisión, términos y edición. Se detiene al esperar texto en vivo tras Iniciar (`#log .line`), y el código original sin este cambio se detiene en el mismo punto: es la captura sintética en este entorno. El resto se valida en Windows (T6).
    - Capturas de antes y después a 1100×760, 760×500, widget 360×540, 300×360 y discreto 320×64, y aviso de 380×78: la misma disposición y sin errores de JS.
- 2026-12-09 — T7: `docs/UI-DESIGN.md` (tabla de tokens con valores, uso de iconos y diálogos) y `README.md` (Validación de desarrollo).
- Pendiente: T6, verificación en Windows (WebView2).

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UI-1, UI-2, UI-3, UI-4, UI-5, UI-10, UX-7 (docs/backlog/ui-designer.md, ux-designer.md).
- 2026-12-09 — Especificadas §3-§7 a pedido del usuario. Inventario: 12 diálogos nativos, 67 colores hexadecimales en 4 archivos, 21 tamaños de letra y 12 radios distintos.
- 2026-12-09 — Decisión: en el widget discreto (64 px de alto) la confirmación es una barra en línea, porque un diálogo no cabe.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-10 — Cerrado por el usuario (Compuerta 3) → done/
- LECCIÓN: ninguna
