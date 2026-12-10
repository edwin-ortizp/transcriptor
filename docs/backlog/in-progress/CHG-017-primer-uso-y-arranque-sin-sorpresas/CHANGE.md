# CHG-017 · Primer uso y arranque sin sorpresas
**Estado:** En verificación
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: la primera vez, una bienvenida corta te deja descargar el modelo, elegir micrófono y atajo de dictado. Tu micrófono queda encendido. Cerrar el widget con ✕ durante una reunión ya no la termina, y la bandeja muestra un punto rojo mientras grabas.
- Cómo comprobarlo tú: borra `settings.json`, abre la app y sigue la bienvenida; inicia una reunión, pulsa ✕ y mira que siga grabando en la bandeja.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Arreglos que molestan a diario: el micrófono viene apagado por defecto (`settings.py`), sin modelo Iniciar solo dice «Descarga el modelo en Ajustes», ✕ termina la grabación (`/close` → `session.stop()`), el ícono de la bandeja no cambia al grabar y quedan textos que dicen «Sesiones» (`index.html`, `app.py` notify).

## 2. Producto (product-manager)
- Problema / usuario: la primera reunión sale sin la voz propia o no arranca; un clic en ✕ corta una reunión.
- Incluye: bienvenida de primer uso (modelo con progreso, micrófono, atajo); micrófono encendido por defecto; «Descargar modelo» con progreso dentro del widget cuando falta; ✕ en reunión oculta el widget y la grabación sigue (aviso en la bandeja); ícono de bandeja con estado de grabación y «Terminar reunión» en su menú; «Sesiones» → «Reuniones» en los textos restantes.
- No incluye: detección de llamadas (CHG-015).
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un primer uso sin modelo, cuando abro la app, entonces la bienvenida permite descargarlo sin ir a Ajustes.
  - Dado una reunión grabando, cuando pulso ✕, entonces el widget se oculta, la grabación sigue y la bandeja lo indica.
  - Dado una grabación, entonces el ícono de la bandeja cambia y su menú ofrece Terminar reunión.
  - Ningún texto visible dice «Sesiones».

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Plantilla: Widget (tarjeta de descarga) y Diálogo (bienvenida, §4.1: varios campos que se confirman de una vez).
- Flujo y cantidad de pasos:
  - **Primer uso** (no existía `settings.json` al arrancar): al abrir la ventana principal aparece «Bienvenida» con tres partes en una sola pantalla: modelo, micrófono y dictado. Un clic en «Empezar» guarda todo; «Ahora no» la cierra. No vuelve a salir en ninguno de los dos casos.
  - **Sin modelo descargado**: el widget muestra la tarjeta de descarga en lugar de «Pulsa Iniciar…». Un clic en «Descargar modelo» y la barra avanza; al terminar, la tarjeta desaparece e Iniciar queda listo.
  - **✕ durante una reunión**: el widget se oculta y la reunión sigue (1 clic). La bandeja avisa la primera vez. Para volver: «Mostrar widget» o doble clic en la bandeja; para terminar: «Terminar reunión» en el menú de la bandeja.
- Qué contiene cada pantalla y qué es lo más importante:
```
Widget sin modelo (360×540)                Bienvenida (diálogo, 520 px)
┌──────────────────────────────┐            ┌──────────────────────────────────────────┐
│ ⠿ Reunión           YO OT ⋯ │            │ Bienvenida                                │
│──────────────────────────────│            │ Tres cosas y listo. Puedes cambiarlas     │
│                              │            │ después en Ajustes.                       │
│  ┌────────────────────────┐  │            │                                          │
│  │ ⇩ Falta el modelo      │  │            │ Modelo        [Whisper large-v3-turbo ▾] │
│  │ Whisper large-v3-turbo │  │            │               ≈ 1.550 MB · se descarga   │
│  │ ≈ 1.550 MB, una vez    │  │            │               una vez                     │
│  │ [Descargar modelo]     │  │            │ Mi micrófono  [Predeterminado de Win… ▾] │
│  │ ▓▓▓▓▓▓░░░░ 620/1550 MB │  │            │               [✓] Grabar mi voz («YO»)   │
│  └────────────────────────┘  │            │ Dictado       Ctrl+D en cualquier app     │
│                              │            │               Cámbialo en Ajustes › Dictado│
│ Listo                        │            │                                          │
│ 🎙 Predeterminado · Whisper… │            │                    [Ahora no] [Empezar]  │
│ (YO⌄)(OT⌄)  ⚑ 💾   [● Iniciar]│            └──────────────────────────────────────────┘
└──────────────────────────────┘
Bandeja: ícono con punto rojo mientras se graba · tooltip «Transcriptor · Grabando»
Menú: Mostrar widget · Abrir reuniones · Abrir dictados · Dictar · Terminar reunión (solo grabando) · Salir
```
  - Lo más importante: en la tarjeta, el botón; en la bienvenida, el modelo (sin él no se puede grabar).
- Estados (vacío / carga / error / éxito / validaciones):
  - Tarjeta: «Descargar modelo» → «Descargando… 620 / 1.550 MB» con barra (botón desactivado) → la tarjeta se va y el estado dice «Modelo descargado». Error: el texto del servidor en la tarjeta y el botón vuelve a «Reintentar».
  - Bienvenida: si el modelo elegido no está descargado, «Empezar» lo guarda y comienza la descarga; el progreso sigue en el widget y en Ajustes. Error al guardar: línea de error en el diálogo, que no se cierra.
  - ✕ sin reunión: igual que hoy (oculta el widget y libera el audio). ✕ con transcripción pendiente después de Terminar: se mantiene la confirmación de CHG-009.
- Información necesaria y momento de presentación: el tamaño de la descarga aparece antes de descargar; el aviso de la bandeja solo la primera vez que se oculta grabando en cada ejecución.
- Accesibilidad de uso (teclado, foco, errores): la bienvenida abre con el foco en el selector de modelo; Esc = «Ahora no». La barra es `role=progressbar` con `aria-valuenow`. El estado de la tarjeta es `role=status`.

### 3.2 Visual (ui-designer)
- Distribución: la tarjeta va centrada en `#log`, ancho máx. 280 px, con `--sp-4` de relleno; la bienvenida usa el diálogo propio (`ui-dialogs.js`/`.ui-dialog`) con filas de ajuste (`.setting-row`) de CHG-013.
- Componentes existentes a reutilizar (ruta): `static/ui-dialogs.js` (estructura y foco), `.setting-row` y `input.switch` de `static/manager.css`, iconos de `static/icons.js` (`download`, `mic`, `keyboard`, `chip`), botón primario `.primary`.
- Jerarquía, color, tipografía y espaciado (tokens): tarjeta `--surface` con borde `--line` y radio `--r-dialog`; título `--fs-body` 700; detalle `--fs-meta` `--muted`; barra con fondo `--line` y relleno `--accent`. Ícono de bandeja: el actual y una variante con punto `#e5484d` (`--rec`) de 18 px abajo a la derecha.
- Responsive y contraste: la tarjeta cabe a 300×360; la bienvenida baja a una columna por debajo de 560 px. Texto sobre `--surface` cumple 4,5:1 (tokens de CHG-009).

### 3.3 Escritura (ux-writer)
- Ubicación y estado: tarjeta del widget, diálogo de bienvenida, globo y menú de la bandeja, estado del widget al terminar.
- Textos finales (variables y variantes):
  - Tarjeta: título «Falta el modelo»; detalle «{modelo} · ≈ {MB} MB, se descarga una vez»; botón «Descargar modelo» / «Reintentar»; progreso «Descargando… {mb} / {total} MB».
  - Bienvenida: título «Bienvenida»; texto «Tres cosas y listo. Puedes cambiarlas después en Ajustes.»; filas «Modelo», «Mi micrófono» + interruptor «Grabar mi voz («YO»)», «Dictado» con «{atajo} en cualquier app · Cámbialo en Ajustes › Dictado»; botones «Ahora no» y «Empezar».
  - Bandeja: globo «La reunión sigue grabando» / «Ábrela desde aquí para terminarla.»; menú «Terminar reunión»; tooltip «Transcriptor · Grabando» / «Transcriptor · En pausa» / «Transcriptor · Listo».
  - Estado al terminar: «Reunión guardada · Consulta el resultado en Reuniones» y «Reunión finalizada con errores · Revisa Reuniones». Análisis fallido: «No se pudo completar el análisis. Revisa Reuniones.» Filtro del diálogo de abrir: «Reuniones (*.json;*.md;*.txt)».
- Reglas de docs/UX-WRITING.md aplicadas: verbo de acción en botones, sin «Sesiones» (la sección se llama Reuniones), números con punto de miles.
- Criterios de aceptación de los textos: ningún texto visible dice «Sesión guardada» ni «Sesiones»; los botones empiezan con verbo.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar: `settings.py`, `app.py`, `desktop.py`, `static/index.html`, `static/manager.html`, `static/manager.js` (o `static/welcome.js` nuevo), `static/manager.css`, `test_sessions.py`, `test_ui_static.py`, `tools/validate_session_ui.py`, README, `docs/UX-DESIGN.md`.
- Enfoque y patrones a seguir:
  - `settings.DEFAULTS`: `use_mic: True`, `onboarded: False`. `app.FIRST_RUN = not settings.PATH.is_file()` al importar; `/info` devuelve `onboarding = FIRST_RUN and not onboarded`. `SettingsReq` acepta `onboarded`, `use_mic` y `mic_id` (estos dos ya los usa `/source`; la bienvenida usa `/source` para el micrófono).
  - `/close`: si `session.state in ("recording","paused")` oculta la ventana y devuelve `{"ok": True, "recording": True}` sin detener; avisa a `desktop.hidden_while_recording()`. `Desktop.close_widget` (cierre nativo, Alt+F4) hace lo mismo con un callback `capturing()`.
  - Bandeja: `Desktop.activity` atiende los mensajes `status` (estado `recording`/`paused`/otro) y cambia `tray.icon`, `tray.title` y `tray.update_menu()`; el ítem «Terminar reunión» usa `visible=lambda i: self.capturing_state` y llama un callback `finish_capture` (= `session.stop` en un hilo).
  - Tarjeta: `index.html` decide con `modelInfo[savedModel].download`; reutiliza `POST /download/{key}` y el mensaje `download` (con `mb`/`total`) que ya existe; al terminar llama `loadModels()`.
  - Bienvenida: `<dialog id="welcomeDialog" class="ui-dialog">` en `manager.html` y `static/welcome.js`; carga `/models`, `/devices`, `/dictation-settings`; «Empezar» → `POST /settings {model?, onboarded:true}` (solo guarda el modelo si ya está descargado; si no, dispara `/download/{key}` y lo guarda al terminar, como `settings.js`), `POST /source {source:'Yo', enabled, id}`.
- Riesgos y mitigación: ocultar sin detener puede dejar una reunión olvidada → la bandeja muestra el punto rojo y el globo; pystray sin `update_menu` en otras plataformas → envuelto en try. Los usuarios actuales no ven la bienvenida porque ya tienen `settings.json`.
- Qué NO tocar: la lógica de captura y transcripción, el flujo de Terminar, CHG-015 (detección).

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| `use_mic` y `onboarded` por defecto | unit | backend | `test_sessions.test_first_run_defaults` |
| `/info` indica bienvenida solo en el primer uso | unit | backend | `test_sessions.test_info_onboarding` |
| `/close` con reunión activa no la detiene | unit | backend | `test_sessions.test_close_keeps_recording` |
| Tarjeta de descarga, bienvenida y textos sin «Sesiones» | estático | UI | `test_ui_static.test_first_run_ui` |
| La tarjeta aparece con un modelo sin descargar y lanza la descarga | e2e | navegador | `validate_first_run_browser` |
| La bienvenida aparece con `onboarding`, «Empezar» guarda y no vuelve | e2e | navegador | `validate_first_run_browser` |
- Comando para verificar: `python -m unittest` y `CHROMIUM_PATH=/opt/pw-browsers/chromium TRANSCRIPTOR_UI_EVIDENCE=<dir> python tools/validate_session_ui.py`.
- Regresión a vigilar: Iniciar con modelo descargado, cerrar sin reunión, la confirmación de transcripción pendiente, la bandeja en Windows (QA manual).

## 6. Documentación (tech-writer)
- Docs a actualizar: README (primer uso, ✕ durante una reunión, bandeja), `docs/UX-DESIGN.md` (bienvenida y tarjeta en §6 Estados).

## 7. Tareas
- [x] T1 · Tu voz se graba por defecto y la primera vez una bienvenida deja elegir modelo y micrófono — Resp: developer — Modelo: estandar — Archivos: settings.py, app.py, static/manager.html, static/welcome.js, static/manager.css — Hecho cuando: la bienvenida sale solo en el primer uso y guarda lo elegido
- [x] T2 · Sin modelo, el widget deja descargarlo ahí mismo con su progreso — Resp: developer — Modelo: estandar — Archivos: static/index.html — Hecho cuando: el validador descarga desde la tarjeta
- [x] T3 · ✕ durante una reunión oculta el widget sin terminarla; la bandeja muestra que se graba y permite terminar — Resp: developer — Modelo: estandar — Archivos: app.py, desktop.py, static/index.html — Hecho cuando: `/close` no detiene una reunión y la bandeja cambia de ícono
- [x] T4 · Los textos dicen «Reuniones» en lugar de «Sesiones» — Resp: developer — Modelo: estandar — Archivos: static/index.html, desktop.py, app.py — Hecho cuando: test_ui_static no encuentra «Sesiones» visible
- [x] T5 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_sessions.py, test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: los casos de §5 pasan
- [ ] T6 · Verificar en Windows: bandeja con punto rojo, ✕ grabando, bienvenida con settings.json borrado — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen
- [x] T7 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · developer.
  - `settings.py`: `use_mic: True`, `onboarded: False`. `app.FIRST_RUN` (no existía `settings.json` al importar) y `/info.onboarding`; `SettingsReq.onboarded`. `/models` devuelve `mb` (tamaño de la descarga).
  - `/close` durante `recording`/`paused` oculta el widget y devuelve `{ok, recording}` sin detener; `Desktop.close_widget` hace lo mismo con el callback `capturing`. `Desktop.hide_widget_recording` avisa en la bandeja una vez por reunión.
  - Bandeja: dos iconos (con punto rojo `#e5484d` al grabar o en pausa), `capture_activity` desde los mensajes `status`, ítem «Terminar reunión» visible solo grabando, `update_menu()`.
  - Widget: tarjeta `#modelCard` (Falta el modelo · tamaño · Descargar modelo / Reintentar · barra `role=progressbar`), reutiliza `/download/{key}` y el mensaje `download`; al terminar guarda el modelo descargado si era el guardado. Iniciar sin modelo enfoca el botón.
  - Bienvenida: `#welcomeDialog` + `static/welcome.js` (modelo, mi micrófono vía `/source`, dictado informativo); «Empezar», «Ahora no» y Esc guardan `onboarded`.
  - Textos: «Reunión guardada · Consulta el resultado en Reuniones», «Revisa Reuniones», filtro «Reuniones (*.json;*.md;*.txt)».
  - Pruebas: `test_sessions` (defaults, onboarding, `/close` grabando, tamaño de descarga; las pruebas previas fijan `use_mic: False` porque cuentan un bloque por fuente), `test_desktop` (cierre grabando, bandeja), `test_ui_static.test_first_run_ui`, validador `validate_first_run_browser` (descarga simulada con progreso, bienvenida una sola vez).
  - Resultados: `python -m unittest` 328 OK (1 omitida); `node --check` y `git diff --check` limpios; el validador pasa lo nuevo y llega a la parada conocida en `#log .line`.
  - Pendiente T6: la bandeja real (icono, menú y globo) y el cierre con Alt+F4 solo se prueban en Windows.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-10 — Origen: análisis de usabilidad pedido por el usuario. Hallazgos UX-14 a UX-17.
- 2026-12-10 — Decisión del usuario: micrófono encendido por defecto (quien ya tiene settings.json conserva lo suyo); la bienvenida también permite apagarlo.
- 2026-12-10 — Decisión de diseño: la bienvenida es una sola pantalla de diálogo (no un asistente de 3 pasos) para no alargar el primer uso; el atajo de dictado solo se muestra, se cambia en Ajustes › Dictado.
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Implementación terminada → En verificación
