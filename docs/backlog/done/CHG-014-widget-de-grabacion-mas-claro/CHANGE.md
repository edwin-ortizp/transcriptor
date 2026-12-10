# CHG-014 · Widget de grabación más claro
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-10
**Relacionado:** Depende de CHG-009 · Relacionado: CHG-013 (⚙ abre Ajustes), CHG-007

## 0. En palabras simples
- Qué vas a ver distinto:
  - La barra de arriba del widget queda con: título, YO/OT, un menú ⋯, minimizar y cerrar. Sesiones, Discreto y Fijar encima pasan al menú ⋯.
  - Abajo, el botón de Iniciar/Pausar es el único destacado; Terminar queda como botón secundario.
  - La transparencia del widget se ajusta en Ajustes › Captura y audio y se ve al instante.
  - Iconos de línea en lugar de emoji.
- Cómo comprobarlo tú:
  1. Abre el menú ⋯ del widget: están Abrir reuniones, Copiar texto, Abrir .txt, Fijar encima, Modo discreto y Ajustes….
  2. Graba una reunión: el botón principal destaca y Terminar no es rojo.

## 1. Resumen
La cabecera del widget tiene 8 controles de un carácter y el pie mezcla jerarquías. Se reduce la cabecera a 5 elementos con menú ⋯, se ordena el pie (botón principal único, fuentes YO/OT como pastillas con nivel, Marcar y Respaldo como iconos, Terminar secundario) y se adapta el modo discreto. Sin cambios de tamaño de ventana salvo necesidad.

## 2. Producto (product-manager)
- Problema / usuario: En un widget de 360 px los controles compiten; lo frecuente (iniciar/pausar) no destaca sobre lo raro (fijar encima).
- Incluye:
  - cabecera con menú ⋯
  - jerarquía del pie
  - modo discreto con los nuevos controles
  - accesibilidad: aria-label en todos los iconos
- No incluye:
  - el aviso de dictado (solo tokens, en CHG-009)
  - cambios en la captura
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el widget a 360×540 y a 300×360, cuando lo abro, entonces la cabecera y el pie caben sin desbordes.
  - Dado el modo discreto (320×64), cuando lo activo, entonces se ve el estado y los controles de iniciar/pausar.
  - Dado el teclado, cuando recorro el widget con Tab, entonces llego a todos los controles con foco visible.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- **Plantilla:** Widget (docs/UX-DESIGN.md, Anatomía): cabecera, contenido en vivo y pie de controles.
- **Flujo y cantidad de pasos:**
  - Iniciar, pausar, reanudar: 1 clic en el botón principal (sin cambios).
  - Terminar: 1 clic en «Terminar», secundario, junto al principal.
  - Lo poco frecuente pasa a ⋯ (2 clics): Abrir reuniones, Copiar texto, Abrir .txt, Fijar encima, Modo discreto, Ajustes….
  - Salir del modo discreto: 1 clic en el ojo, que es el único control de la cabecera compacta además de los de captura.
  - Transparencia: Ajustes › Captura y audio › «Transparencia del widget» (deslizador, se aplica en vivo) y «Opaca al pasar el mouse».
- **Qué contiene cada pantalla y qué es lo más importante:**
  - **Cabecera (5 elementos):** agarre + título (doble clic renombra), YO/OT, ⋯, minimizar, cerrar.
  - **Menú ⋯:** Abrir reuniones · Copiar texto · Abrir .txt — Fijar encima ✓ · Modo discreto ✓ — Ajustes…. «Fijar encima» solo en la ventana nativa; «Abrir .txt» desactivado hasta que haya archivo.
  - **Pie:** onda · fuentes YO y OT (pastillas con su nivel) · Marcar · Respaldo · … · Terminar (secundario) · botón principal (Iniciar / Pausar / Reanudar / Nueva sesión).
  - Lo más importante es el botón principal: es el único relleno con el color de acento.
- **Estados:** el botón principal mantiene sus estados (Iniciar, Iniciando…, Pausar, Reanudar, Terminando…, Nueva sesión). Durante la grabación se reduce al icono de pausa, relleno. Terminar solo aparece con una reunión en curso.
- **Modo discreto (320×64):** estado de la captura, el ojo «Mostrar contenido», Terminar y el botón principal. No hay ⋯: un menú no cabe en 64 px.
- **Información necesaria y cuándo se presenta:** la línea «micrófono · modelo» y la línea de estado no cambian. Los elementos del menú con estado (Fijar encima, Modo discreto) muestran una marca cuando están activos.
- **Accesibilidad de uso:** todos los botones de icono tienen `aria-label`; el ⋯ es un botón de menú (`aria-haspopup`, ↑/↓, Esc devuelve el foco); los elementos con estado son `menuitemcheckbox` con `aria-checked`. Tab recorre cabecera → pie con foco visible (anillo `--accent`).

```
Widget 360×540, grabando
┌──────────────────────────────────────┐
│ ⠿ Reunión semanal      (YO)(OT)  ⋯ – ✕│
│──────────────────────────────────────│
│ OT 00:12  Revisemos el presupuesto…   │
│ YO 00:19  De acuerdo, empiezo yo      │
│                       ┌────────────────────┐
│                       │ Abrir reuniones    │
│                       │ Copiar texto       │
│                       │ Abrir .txt         │
│                       │────────────────────│
│                       │ ✓ Fijar encima     │
│                       │   Modo discreto    │
│                       │────────────────────│
│                       │ Ajustes…           │
│                       └────────────────────┘
│ Grabando (whisper · cpu)              │
│ 🎙 BRIO 4K · Whisper large-v3-turbo   │
│ ∿∿ [🎙▾][🔊▾] ⚑ ▣        [Terminar] (⏸)│
└──────────────────────────────────────┘

Modo discreto 320×64
┌──────────────────────────────────────┐
│ ⠿ Grabando                 👁 [Terminar] (⏸)│
└──────────────────────────────────────┘
```

### 3.2 Visual (ui-designer)
- **Distribución:**
  - Cabecera: los iconos de 26 px con 2 px entre ellos; ⋯ abre el menú bajo el botón, alineado a la derecha.
  - Pie: el botón principal a la derecha, relleno (`--accent-bg`, borde `--accent-line`, texto `--text`); grabando, es un círculo de 34 px con el icono de pausa. Terminar es secundario (`--surface`, borde `--line`, texto `--text`), nunca rojo.
  - Fuentes: cada pastilla muestra el nivel de su fuente como un relleno de abajo arriba en `--accent-tint`.
- **Componentes existentes a reutilizar:** `static/ui-menu.js` (ampliado a `menuitemcheckbox`), los estilos `.ui-menu`, que pasan de `manager.css` a `tokens.css` para compartirlos, e `Icons` (`more`, `privacy`).
- **Jerarquía, color, tipografía y espaciado:** solo tokens. Un único botón relleno en el pie.
- **Responsive y contraste:** sin desborde a 360×540, 300×360 y 320×64; el foco visible usa `--accent` (contraste ya cubierto por `test_contrast`).

### 3.3 Escritura (ux-writer)
- **Ubicación y estado:** el menú ⋯, el ojo del modo discreto y las filas nuevas de Ajustes.
- **Textos finales:**
  - Botón ⋯: `aria-label` «Más acciones».
  - Menú: «Abrir reuniones», «Copiar texto», «Abrir .txt», «Fijar encima», «Modo discreto», «Ajustes…».
  - Ojo del modo discreto: «Mostrar contenido».
  - Ajustes › Captura y audio: «Transparencia del widget» / «Se aplica al instante; solo en la ventana del widget» y «Opaca al pasar el mouse».
  - Aviso al copiar: «Texto copiado».
- **Reglas de docs/UX-WRITING.md aplicadas:** mayúscula solo al inicio; «…» cuando el elemento abre otra vista; verbos de acción.
- **Criterios de aceptación de los textos:** ningún icono sin nombre accesible; el widget ya no dice «Sesiones» (la sección se llama Reuniones).

## 4. Diseño técnico (software-architect)
- **Archivos a crear o modificar:** `static/index.html`, `static/session.js`, `static/ui-menu.js`, `static/tokens.css`, `static/manager.css`, `static/manager.html`, `static/settings.js`; pruebas y docs.
- **Enfoque:**
  - Cabecera: `.tools` queda con `#widgetMenuButton` (⋯) + `#widgetMenu` (`.ui-menu`), `#reveal` (solo en modo discreto), `#min` y `#close`. Los id de las acciones se conservan dentro del menú: `#sessions`, `#copy`, `#open`, `#pin`, `#discretion`, y `#openSettings` sustituye a `#gear`.
  - `ui-menu.js`: admite `menuitemcheckbox`.
  - Los estilos `.ui-menu` pasan a `tokens.css` para usarlos en las dos ventanas.
  - El panel `#settings` del widget y su CSS se eliminan. La transparencia pasa a Ajustes (`#opacity`, `#opv`, `#ophover` en `manager.html`): `input` → `POST /opacity` (vista previa en vivo), `change` → `POST /settings`. El widget recibe `settings_changed`, relee `opacity`/`opacity_hover` y los aplica.
  - El pie conserva sus id (`#toggle`, `#finish`, `#mark`, `#backup`, `.src`); cambian las clases y el estilo. El nivel de cada fuente se pinta con la variable CSS `--lvl` desde el bucle de animación existente.
  - Modo discreto: la regla que oculta la cabecera respeta `#reveal`.
- **Riesgos y mitigación:**
  - El menú en una ventana de 64 px no cabe → en modo discreto no hay ⋯; el ojo queda directo.
  - Atajos y pruebas que pulsan `#discretion` o `#sessions` → los id se conservan; el validador abre el menú antes.
  - La opacidad aplicada desde otra ventana se pisa con la del puntero → el widget solo aplica la nueva si el puntero no está encima con «Opaca al pasar el mouse».
- **Qué NO tocar:** la captura, el aviso de dictado, las API (salvo usar `/opacity` desde Ajustes) y el contenido en vivo del widget.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| La cabecera tiene 4 botones (⋯, ojo, minimizar, cerrar) y el menú los 6 elementos | Estático | UI | `test_ui_static.test_widget_header_menu` |
| El widget ya no tiene ajustes; la transparencia está en Ajustes | Estático | UI | `test_ui_static.test_widget_header_menu`, `test_settings_section` |
| Todos los botones de icono tienen `aria-label` | Estático | UI | `test_ui_static.test_icons_and_labels` |
| Menú ⋯: teclado, Abrir reuniones, Modo discreto, Ajustes… | E2E | UI | `validate_widget_browser` |
| Tamaños 360×540, 300×360 y 320×64 sin desborde | E2E | UI | `validate_widget_browser` |
| La transparencia de Ajustes llega al widget | E2E | UI | `validate_settings_browser` |
| Flujos existentes (sesiones, discreto, grabación, nativo) | E2E | UI | `validate_session_ui.py` ajustado |
- **Comando para verificar:** `python -m unittest`, `node --check static/*.js`, `CHROMIUM_PATH=/opt/pw-browsers/chromium python tools/validate_session_ui.py`.
- **Regresión a vigilar:** el modo discreto compacto (geometría nativa), arrastrar desde la cabecera y el doble clic en el título.

## 6. Documentación (tech-writer)
- **Docs a actualizar:**
  - `README.md` («Ventana» y «Ajustes»): cabecera con ⋯, el pie y la transparencia en Ajustes.
  - `docs/UX-DESIGN.md` §5 (el widget no tiene panel de ajustes) y Anatomía del widget.

## 7. Tareas
- [x] T1 · La cabecera del widget queda con título, YO/OT, ⋯, minimizar y cerrar — Resp: developer — Modelo: estandar — Archivos: static/index.html, static/session.js, static/ui-menu.js, static/tokens.css, static/manager.css — Hecho cuando: el menú ⋯ lleva las 6 acciones y funciona con teclado
- [x] T2 · El botón principal es el único destacado; Terminar es secundario; las fuentes muestran su nivel — Resp: developer — Modelo: estandar — Archivos: static/index.html — Hecho cuando: las capturas a 360×540 y 300×360 lo muestran sin desbordes
- [x] T3 · Modo discreto con el ojo directo — Resp: developer — Modelo: estandar — Archivos: static/index.html, static/session.js — Hecho cuando: a 320×64 se ve el estado, el ojo y los controles de captura
- [x] T4 · La transparencia se ajusta en Ajustes y se ve en el widget al instante — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/settings.js, static/index.html — Hecho cuando: el validador cambia el valor y el widget lo recibe
- [x] T5 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan
- [x] T6 · Verificar en Windows: menú ⋯, modo discreto compacto, transparencia en vivo — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen en WebView2
- [x] T7 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · T6: verificado por el usuario en Windows.

- **2026-12-09 · developer.**
  - **Cabecera (`static/index.html`).** Quedan el título, YO/OT, ⋯ `#widgetMenuButton`, `#reveal` (solo en modo discreto), `#min` y `#close`.
    - Los botones Sesiones, Ocultar contenido, Fijar y ⚙ pasan al menú `#widgetMenu` con sus mismos ids. `#pin` y `#discretion` son `menuitemcheckbox` con `aria-checked`.
    - El panel `#settings` y su CSS se eliminaron.
  - **Menú compartido.** `ui-menu.js` admite `menuitemcheckbox`. Los estilos `.ui-menu` pasan de `manager.css` a `tokens.css`, para que el widget y la ventana principal compartan el componente.
  - **Pie.** `#toggle` relleno con `--accent-bg` y `--accent-line`, punto en `--rec`, sin estilo rojo al grabar. Terminar queda en `.btn` secundario. Cada fuente se llena desde abajo según `--lvl`, que `animate()` actualiza con el nivel.
  - **Transparencia.** Se mueve a Ajustes › Captura y audio, con las filas `#opacity`/`#opv` y `#ophover` (`.native-only`) en `manager.html`.
    - En `settings.js`: `input` → `POST /opacity` (en vivo) y `change` → `POST /settings`.
    - El widget relee el valor con `settings_changed` (`showOpacity`) y no lo aplica si el puntero está encima con «Opaca al pasar el mouse».
  - **API.** `/info` devuelve `pinned`, para marcar «Fijar encima» al abrir.
  - **Otros.** «Texto copiado» en el estado al copiar. Foco visible en los botones del widget.
  - **Pruebas.**
    - `test_ui_static`: `test_widget_header_menu` (orden y roles del menú, botones de la cabecera, jerarquía del pie, ojo en modo discreto) y `test_widget_settings_moved`, que reemplaza `test_widget_quick_settings`. La transparencia entra en el inventario de Ajustes.
    - Validador:
      - helpers `widget_menu` y `toggle_discreet`;
      - nuevo `validate_widget_browser`: menú con teclado (Enter, ↓, Fin, Esc devuelve el foco), capturas a 360×540, 300×360 y en modo discreto;
      - en el navegador, las filas de transparencia quedan ocultas, y ⋯ › Ajustes… abre la sección;
      - el flujo nativo mueve el control a 70 % y comprueba que se guarda.
  - **Resultados.** `python -m unittest`: 321 pruebas OK (1 omitida). `node --check` sin errores. `git diff --check` limpio. El validador llega a la parada conocida en `#log .line` (la captura sintética no produce texto).
  - **Pendiente.** No se ejecutó el flujo nativo en Windows: queda para T6.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UI-8, UI-9, UX-9 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
- 2026-12-09 — Decisión del usuario: la transparencia del widget pasa a Ajustes › Captura y audio, con vista previa en vivo; el panel rápido del ⚙ desaparece y el widget no repite ningún ajuste.
- 2026-12-09 — Decisiones de diseño: Copiar texto y Abrir .txt van al menú ⋯ (como se anunció en CHG-013); en modo discreto el ojo queda directo porque un menú no cabe en 64 px; «Sesiones» pasa a llamarse «Abrir reuniones».
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-10 — Cerrado por el usuario (Compuerta 3) → done/
- LECCIÓN: ninguna
