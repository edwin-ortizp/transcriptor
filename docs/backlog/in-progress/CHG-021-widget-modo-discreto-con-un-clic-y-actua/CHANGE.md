# CHG-021 · Widget: modo discreto con un clic y actualizaciones sin sorpresas
**Estado:** En verificación
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: el ojo vuelve a la cabecera del widget, junto a ⋯. Un clic oculta el contenido (modo discreto) y otro clic lo muestra, como antes del rediseño. Además, si actualizas la app (git pull) mientras sigue abierta en la bandeja, la ventana principal y el widget te avisan que debes salir y volver a abrirla, y las páginas ya no quedan a medias con archivos viejos.
- Cómo comprobarlo tú: en el widget pulsa el ojo: queda la barra discreta; pulsa el ojo otra vez: vuelve todo. Para la actualización: con la app abierta haz git pull; debe salir el aviso «Se actualizó la app». Sal desde la bandeja, abre de nuevo y revisa que ⋯ y Diccionario funcionan.

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
CHG-014 movió «Modo discreto» al menú ⋯ y el ojo solo aparecía ya en modo discreto: se perdió el acceso de un clic que el usuario usa a diario. Además, tras un git pull con la app en la bandeja, el servidor viejo (rutas viejas) servía HTML/JS nuevos y WebView2 podía mezclar JS en caché: el ⋯ del widget no respondía y Diccionario daba error. Se reprodujo Diccionario con ajustes antiguos (sin preferencias, `dict_paths` viejo o inexistente, modelo propio): todas sus rutas responden bien, así que la causa es el servidor desactualizado.

## 3. UX/UI
- Plantilla: widget (cabecera).
```
Normal:     [● Reunión  …            ] [YO][OT]  [👁] [⋯] [—] [✕]
Discreto:   [● Grabando 12:04] [👁 Mostrar contenido] [Terminar] [Pausar]
Aviso:      ┌ Se actualizó la app · Sal desde la bandeja y vuelve a abrirla ┐
```
- El ojo es un botón de alternar (`aria-pressed`): «Ocultar contenido» / «Mostrar contenido» como título y nombre accesible. Se quita «Modo discreto» del ⋯ para no tener dos controles; Fijar encima sigue en el ⋯.
- Aviso de actualización: aviso persistente (no se cierra solo) en la ventana principal y una línea en el widget; texto «Se actualizó la app · Sal desde la bandeja y vuelve a abrirla».

## 4. Diseño técnico
- `static/index.html` + `static/session.js`: el ojo `#discretion` (icono `privacy`) en la cabecera; desaparecen `#reveal` y el ítem del menú. `setPrivate` actualiza `aria-pressed`, título y etiqueta.
- `app.py`: middleware que añade `Cache-Control: no-cache` a `/static/*` y a las páginas (el navegador revalida con ETag/Last-Modified). `code_version()`: huella de los `*.py` y `static/*` (mtime y tamaño) calculada al arrancar; `/info` devuelve `version` y `stale` (la huella en disco ya no coincide).
- `static/manager.js` y el widget consultan `/info` al cargar y al recuperar el foco; si `stale`, muestran el aviso.
- README: sección «Actualizar».
- No se toca: el modo discreto en sí (`/discretion`, la barra de 320×64) ni Diccionario.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| El ojo está en la cabecera, fuera del ⋯, y alterna | estático | UI | `test_ui_static` (widget header) |
| `Cache-Control: no-cache` en estáticos y páginas; `/info` con `version` y `stale` | integración | backend | `test_reliability` o `test_desktop` |
| Diccionario con ajustes antiguos (sin preferencias, `dict_paths` viejo o inexistente) | integración | backend | `test_dictionary` |
| Un clic en el ojo entra y otro sale; aviso cuando `stale` | e2e | navegador | `validate_session_ui.py` |

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [x] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [x] T1 · El ojo vuelve a la cabecera del widget y alterna con un clic — Resp: developer — Modelo: estandar — Archivos: static/index.html, static/session.js — Hecho cuando: un clic oculta y otro muestra
- [x] T2 · Sin archivos viejos en caché y aviso cuando la app se actualizó con ella abierta — Resp: developer — Modelo: estandar — Archivos: app.py, static/manager.js, static/index.html — Hecho cuando: las cabeceras están y el aviso aparece al cambiar el código
- [x] T3 · Pruebas, capturas y documentación (README «Actualizar», UX-DESIGN) — Resp: developer — Modelo: estandar — Archivos: test_*.py, tools/validate_session_ui.py, README.md, docs/UX-DESIGN.md — Hecho cuando: §5 pasa
- [ ] T4 · Verificar en Windows tras un git pull — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen

## 8. Bitácora de implementación (developer)
- 2026-12-10 — Reproducción de Diccionario con ajustes antiguos (sin preferencias, `dict_paths` de Dictate, ruta inexistente, modelo propio, archivos personales): todas las rutas responden 200. La causa probable del error es la app que siguió en la bandeja tras el git pull: servidor con rutas viejas (p. ej. sin `/dictionary/vocabulary`) sirviendo HTML/JS nuevos. No hay bloqueo de instancia única; abrir de nuevo con la app viva no reemplaza el servidor viejo.
- 2026-12-10 — Ojo `#discretion` en la cabecera del widget, antes de ⋯ (`aria-pressed`, nombre «Ocultar/Mostrar contenido»); se quitan `#reveal` y «Modo discreto» del ⋯.
- 2026-12-10 — `app.py`: middleware `Cache-Control: no-cache` en `/`, `/manager` y `/static/*`; `code_version()` (huella de `*.py` y `static/`) y `/info` con `version` y `stale`. `static/update-check.js` (al cargar, al recuperar el foco y cada minuto) muestra `#updateNotice` en ambas ventanas. Limitación: esta primera vez el servidor viejo no conoce `stale`, así que el aviso funciona a partir de la próxima actualización.
- 2026-12-10 — Pruebas: `test_desktop.UpdateTest`, `test_dictionary.OldSettingsDictionaryTest`, `test_ui_static` (cabecera y aviso), validador (ojo, aviso; capturas `widget.png`, `widget-discreet.png`, `widget-update-notice.png`, `manager-update-notice.png`). 350 pruebas OK; validador hasta la parada conocida.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-10 — Origen: el usuario echó de menos el botón de un clic del modo discreto (quitado en CHG-014 sin revisarlo) y vio el ⋯ del widget sin responder y un error en Diccionario tras un git pull.
- 2026-12-10 — Decisión: un solo control (el ojo); se quita «Modo discreto» del ⋯.
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Implementación terminada → En verificación
