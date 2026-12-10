# CHG-015 · Sugerir grabar al detectar una llamada
**Estado:** En verificación
**Nivel:** L
**Modelo sugerido:** razonamiento
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: cuando empieza una llamada en Teams, Zoom, Meet, Webex, Slack o Discord, aparece una ventanita abajo a la derecha: «Llamada de Teams detectada · ¿Grabar y transcribir la reunión?» con Grabar y Ahora no. Al terminar la llamada te pregunta si terminas la reunión.
- Cómo comprobarlo tú: abre una llamada de prueba en Teams o Meet; en unos segundos sale la sugerencia; Grabar abre el widget grabando con el título «Llamada de Teams».

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Idea tomada de Hex (anomalyco/hex, MIT; se toma la idea, no el código). Hoy hay que acordarse de abrir el widget y pulsar Iniciar; si se olvida, la reunión se pierde. Un hilo ligero mira qué app tiene el micrófono abierto (registro de privacidad de Windows `CapabilityAccessManager\ConsentStore\microphone`, `LastUsedTimeStop = 0`, leído con `winreg` cada 2–3 s) y, si es una app de llamadas conocida o un navegador con título de llamada (`EnumWindows`), ofrece grabar. Sin dependencias nuevas ni audio ni red.

## 2. Producto (product-manager)
- Problema / usuario: quien graba reuniones olvida iniciar la captura o pierde los primeros minutos.
- Incluye: detección local en Windows; ventanita de sugerencia sin robar el foco (Grabar, Ahora no, ⋯ No sugerir para <app>), oculta a los 30 s; sugerencia de terminar cuando la app suelta el micrófono 30 s (Terminar reunión / Seguir grabando); interruptor «Sugerir grabar al detectar una llamada» y lista de apps excluidas en Ajustes › Captura y audio; el detector se pausa mientras se graba o dicta y excluye al propio Transcriptor.
- No incluye: calendario, grabar automáticamente sin preguntar (pregunta abierta), macOS/Linux (el detector queda apagado), leer URLs del navegador.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado que Teams toma el micrófono durante 3 s, cuando no hay grabación, entonces aparece la sugerencia con «Llamada de Teams detectada».
  - Dado «Ahora no», cuando la misma app sigue con el micrófono, entonces no vuelve a sugerir hasta que lo suelte 60 s.
  - Dado «No sugerir para Teams», entonces Teams no vuelve a sugerir y aparece en la lista de excluidas de Ajustes.
  - Dado un navegador con el micrófono 20 s sin título reconocido, entonces sugiere «Llamada en Chrome detectada».
  - El detector no consume más de 0,1 % de CPU en reposo.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Plantilla: Widget (ventanita de sugerencia, ventana flotante propia como el aviso de dictado) y Página de ajustes (filas nuevas en Captura y audio).
- Flujo y cantidad de pasos:
  - Una app de llamadas toma el micrófono 3 s (un navegador sin título reconocido, 20 s) → aparece la sugerencia abajo a la derecha, sin quitar el foco → **Grabar** (1 clic): empieza la reunión con el título «Llamada de Teams» y se muestra el widget.
  - **Ahora no**: se oculta y no vuelve a sugerir para esa app hasta que suelte el micrófono 60 s. Si no se responde en 30 s, cuenta como «Ahora no».
  - **No sugerir para Teams**: se oculta y Teams entra en «Apps que no se sugieren» (Ajustes › Captura y audio, con Quitar).
  - Si la reunión empezó desde la sugerencia y la app suelta el micrófono 30 s: «La llamada terminó» con **Terminar reunión** / **Seguir grabando**. Nunca termina sola.
  - Si se empieza a grabar o dictar por otro lado, la sugerencia se retira.
- Qué contiene cada pantalla y qué es lo más importante:
```
Sugerencia (380×112, abajo a la derecha, siempre encima, sin foco)
┌──────────────────────────────────────────────┐
│ ● Llamada de Teams detectada                  │
│   ¿Grabar y transcribir la reunión?           │
│   [● Grabar]  [Ahora no]   No sugerir para Teams│
└──────────────────────────────────────────────┘
Fin de la llamada (misma ventana)
┌──────────────────────────────────────────────┐
│ ● La llamada terminó                          │
│   La reunión «Llamada de Teams» sigue grabando│
│   [Terminar reunión]  [Seguir grabando]       │
└──────────────────────────────────────────────┘
Ajustes › Captura y audio
  ◌ Sugerir grabar al detectar una llamada     [✓]
    Teams, Zoom, Meet, Webex, Slack o Discord usando el micrófono
  ◌ Apps que no se sugieren                    Teams [Quitar] · Zoom [Quitar]   (o «Ninguna»)
```
  - Lo más importante: el botón Grabar (único relleno).
- Estados (vacío / carga / error / éxito / validaciones): si Grabar falla (p. ej. falta el modelo), la ventanita muestra el error y se abre el widget con su tarjeta de descarga (CHG-017). Lista vacía de excluidas: «Ninguna».
- Información necesaria y momento de presentación: el nombre de la app en el título; nada del contenido de la llamada.
- Accesibilidad de uso (teclado, foco, errores): la ventana no toma el foco (se usa con el mouse o desde el widget); los botones tienen texto; el título es `role=status` para lectores de pantalla.

### 3.2 Visual (ui-designer)
- Distribución: igual que el aviso de dictado (`static/indicator.html`): fondo `--bg`, relleno 12/16 px, punto `--rec` animado, título `--fs-body` 700, línea `--fs-desc` `--muted`, fila de botones.
- Componentes existentes a reutilizar (ruta): `static/tokens.css`, `static/icons.js` (`record`), estilos de botón del widget; filas `.setting-row` e `input.switch` de Ajustes.
- Jerarquía, color, tipografía y espaciado (tokens): Grabar con `--accent-bg`/`--accent-line`; Ahora no secundario; «No sugerir para…» como enlace `--muted`.
- Responsive y contraste: ventana fija de 380×112; el texto largo se corta con «…».

### 3.3 Escritura (ux-writer)
- Ubicación y estado: ventanita (sugerencia, fin de llamada, error) y Ajustes.
- Textos finales (variables y variantes):
  - Sugerencia: «Llamada de {App} detectada» / «Llamada en {Navegador} detectada»; «¿Grabar y transcribir la reunión?»; «Grabar», «Ahora no», «No sugerir para {App}».
  - Título de la reunión: «Llamada de {App}» / «Llamada en {Navegador}».
  - Fin: «La llamada terminó»; «La reunión «{título}» sigue grabando»; «Terminar reunión», «Seguir grabando».
  - Ajustes: «Sugerir grabar al detectar una llamada» / «Teams, Zoom, Meet, Webex, Slack o Discord usando el micrófono»; «Apps que no se sugieren»; «Quitar»; «Ninguna».
- Reglas de docs/UX-WRITING.md aplicadas: botones con verbo; sin jerga técnica (no se menciona el registro de Windows).
- Criterios de aceptación de los textos: los nombres de app salen del catálogo, no del título de la ventana.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar: `call_detector.py` (nuevo), `app.py`, `desktop.py`, `settings.py`, `static/call.html` (nuevo), `static/manager.html`, `static/settings.js`, `test_call_detector.py` (nuevo), `test_desktop.py`, `test_sessions.py`, `test_ui_static.py`, `tools/validate_session_ui.py`, README, `docs/UX-DESIGN.md`.
- Enfoque y patrones a seguir:
  - **Fuente** (`RegistrySource`, solo Windows): `winreg` sobre `HKCU\Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone` y su subclave `NonPackaged`; en uso = `LastUsedTimeStart > 0 and LastUsedTimeStop == 0`. Excluye la ruta del propio ejecutable (`sys.executable`). Fuera de Windows, `NullSource` (lista vacía).
  - **Títulos**: solo para navegadores con el micrófono, `EnumWindows` + `GetWindowThreadProcessId` + `QueryFullProcessImageNameW` (ctypes, como `paste.py`) para leer los títulos de ventanas de ese ejecutable.
  - **Catálogo**: ejecutables y paquetes de Teams, Zoom, Webex, Slack, Discord y Skype; navegadores Chrome, Edge, Firefox, Brave, Opera y Vivaldi; servicios web por título: Meet, Zoom, Teams, Webex, Jitsi, Whereby, Slack, Discord.
  - **`CallDetector`** (lógica pura, reloj inyectable): `tick()` cada 2,5 s en un hilo propio; esperas 3 s / 20 s, «Ahora no» silencia hasta 60 s fuera del micrófono, la sugerencia expira a los 30 s (= Ahora no), fin de llamada a los 30 s solo para reuniones iniciadas desde la sugerencia; no sugiere mientras `busy()` (grabación o dictado) ni si `call_suggest` está apagado o la app está en `call_ignore`. Emite `{"type":"call", "offer":…, "ended":…}` por `broadcast`.
  - **API**: `GET /call`, `POST /call/record` (inicia con `start()` y el título de la sugerencia, muestra el widget), `/call/dismiss`, `/call/ignore`, `/call/finish` (= `/stop`), `/call/keep`. `SettingsReq` acepta `call_suggest` y `call_ignore` (lista para quitar apps).
  - **Ventana**: cuarta ventana pywebview `static/call.html` (380×112, sin marco, `on_top`, `focus=False`, oculta); `Desktop.activity` la muestra abajo a la derecha del área de trabajo con un mensaje `call` y la oculta cuando no hay nada.
  - El hilo solo corre con la ventana nativa (`run_window`); las pruebas y el validador llaman `tick()` con una fuente falsa.
- Riesgos y mitigación: falsos positivos (apps que abren el micrófono sin llamada) → esperas, Ahora no y excluir; claves de registro ausentes o sin permiso → la fuente devuelve vacío; nunca se guardan títulos de ventanas.
- Qué NO tocar: captura de audio, dictado, CHG-016.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Espera de 3 s para apps conocidas y 20 s para navegadores sin título | unit | backend | `test_call_detector.test_waits` |
| Título del navegador decide el servicio (Meet en Chrome) | unit | backend | `test_call_detector.test_browser_titles` |
| Ahora no / expiración silencian hasta 60 s fuera del micrófono | unit | backend | `test_call_detector.test_snooze` |
| Ignorar y el interruptor apagan la sugerencia; no sugiere ocupado | unit | backend | `test_call_detector.test_ignore_disabled_busy` |
| Fin de llamada solo si la reunión vino de la sugerencia | unit | backend | `test_call_detector.test_call_ended` |
| Lectura del registro y exclusión del propio ejecutable | unit | backend | `test_call_detector.test_registry_source` (winreg falso) |
| `/call/record` inicia la reunión con el título; `/call/ignore` guarda la app | integración | backend | `test_sessions.test_call_endpoints` |
| La ventana de llamada no toma el foco y se muestra/oculta con `call` | unit | desktop | `test_desktop` |
| Ventanita y filas de Ajustes | e2e | navegador | `validate_call_browser` |
- Comando para verificar: `python -m unittest` y el validador.
- Regresión a vigilar: iniciar y terminar reuniones, aviso de dictado, Ajustes › Captura y audio.

## 6. Documentación (tech-writer)
- Docs a actualizar: README (sección de la ventana y bandeja, privacidad), `docs/UX-DESIGN.md` §1 Superficies (cuarta ventana).

## 7. Tareas
- [x] T1 · El Transcriptor nota cuando una app de llamadas usa el micrófono, sin gastar recursos — Resp: developer — Modelo: razonamiento — Archivos: call_detector.py, app.py — Hecho cuando: test_call_detector pasa
- [x] T2 · Aparece la ventanita con Grabar, Ahora no y No sugerir; Grabar inicia la reunión — Resp: developer — Modelo: estandar — Archivos: static/call.html, desktop.py, app.py — Hecho cuando: el validador graba desde la ventanita
- [x] T3 · Al terminar la llamada pregunta si terminas la reunión — Resp: developer — Modelo: estandar — Archivos: call_detector.py, static/call.html — Hecho cuando: el caso de fin pasa
- [x] T4 · En Ajustes se apaga la sugerencia y se quitan apps excluidas — Resp: developer — Modelo: estandar — Archivos: settings.py, static/manager.html, static/settings.js — Hecho cuando: el validador cambia ambos
- [x] T5 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_call_detector.py, test_sessions.py, test_desktop.py, test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: §5 pasa
- [ ] T6 · Verificar en Windows con Teams, Zoom y Meet reales — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen y no hay sugerencias falsas al usar el dictado
- [x] T7 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: §6 está hecho

## 8. Bitácora de implementación (developer)

- 2026-12-10 · developer.
  - `call_detector.py`: `RegistrySource` (winreg, `LastUsedTimeStop == 0`, excluye `sys.executable`), `window_titles` (EnumWindows + QueryFullProcessImageNameW, solo para navegadores con el micrófono), catálogo `APPS`/`BROWSERS`/`WEB_CALLS`, `CallDetector` con reloj inyectable (esperas 3/20 s, Ahora no hasta 60 s fuera, sugerencia que expira a 30 s, fin de llamada a 30 s solo si la reunión vino de la sugerencia, sin sugerir con grabación o dictado en curso) e hilo cada 2,5 s.
  - `app.py`: `calls` (fuente nula hasta `run_window`, que pone `default_source()` y arranca el hilo), `GET /call`, `POST /call/{record,dismiss,ignore,finish,keep}`; `SettingsReq.call_suggest` y `call_ignore` (solo quita). `settings.py`: `call_suggest: True`, `call_ignore: []`.
  - `desktop.py`: cuarta ventana `static/call.html` (380×112, `on_top`, `focus=False`, oculta) que `call_activity` muestra abajo a la derecha del área de trabajo con un mensaje `call`.
  - `static/call.html`: sugerencia (Grabar, Ahora no, No sugerir para {App}) y fin de llamada (Terminar reunión, Seguir grabando); errores en la línea de detalle.
  - Ajustes › Captura y audio: interruptor `#callSuggest` y lista `#callIgnoreList` con Quitar.
  - Si Grabar falla (p. ej. falta el modelo), la ventanita se oculta y el widget se muestra con su tarjeta de descarga (CHG-017); el error vuelve en la respuesta.
  - Pruebas: `test_call_detector` (6 casos, registro falso), `test_sessions.test_call_endpoints`, `test_desktop.test_call_window_never_takes_focus`, `test_ui_static.test_call_suggestion_ui`, validador `validate_call_browser` (Meet en Chrome, Ahora no, Grabar con Teams, fin de llamada, Terminar) y la sección de Ajustes en `validate_settings_browser`.
  - Resultados: `python -m unittest` OK (1 omitida); `node --check` y `git diff --check` limpios; el validador pasa lo nuevo y llega a la parada conocida.
  - Pendiente T6: la lectura real del registro y de los títulos solo se prueba en Windows con Teams, Zoom y Meet.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel L)
- 2026-12-10 — Origen: análisis de Hex pedido por el usuario. Hallazgo UX-11 (docs/backlog/ux-designer.md).
- 2026-12-10 — Limitaciones conocidas: en el navegador solo se ve el título de la pestaña activa; una app conocida puede abrir el micrófono sin estar en llamada (se amortigua con la espera de 3 s y «Ahora no»).
- 2026-12-10 — Decisión del usuario: la sugerencia viene activada por defecto.
- 2026-12-10 — Decisión del usuario: siempre pregunta; no hay «Grabar siempre». Decisión de diseño: «No sugerir para {App}» va como enlace en la fila de botones (un menú ⋯ no cabe en 112 px).
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Nivel L sin dividir: el detector, la ventana y los ajustes no tienen valor por separado.
- 2026-12-10 — Implementación terminada → En verificación
