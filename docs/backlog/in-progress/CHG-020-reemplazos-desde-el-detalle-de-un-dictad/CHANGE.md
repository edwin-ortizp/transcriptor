# CHG-020 · Reemplazos desde el detalle de un dictado
**Estado:** En verificación
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: el menú ⋯ de un dictado tiene «Crear reemplazo…» (sin seleccionar texto), y después de guardar un reemplazo desde un dictado puedes aplicarlo también al texto de ese dictado.
- Cómo comprobarlo tú: abre un dictado donde salió «cubernetis», crea el reemplazo «cubernetis → Kubernetes» desde el ⋯, elige «Aplicar» y mira que el texto del dictado ya dice «Kubernetes».

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
Pedido del usuario tras CHG-016: crear reemplazos desde los dictados. Hoy solo se puede seleccionando texto («Siempre escribir como…») y el reemplazo solo afecta dictados nuevos, así que el dictado donde se vio el error sigue mal. Se agrega una entrada en el ⋯ del dictado y la opción de corregir ese mismo dictado.

## 3. UX/UI
- Plantilla: Lista y detalle (Dictados).
- Flujo:
  - ⋯ del dictado → «Crear reemplazo…» → `ui.prompt` «¿Qué se transcribe mal?» (prellenado con la selección si la hay) → el diálogo existente «Siempre escribir como…» → Guardar (3 pasos).
  - Tras guardar un reemplazo desde un dictado (por el ⋯ o por la selección): `ui.confirm` «¿Aplicarlo también a este dictado?» / «Cambia el texto guardado; el audio no cambia» / «Aplicar». Aplicar usa todos los reemplazos guardados sobre el texto del dictado.
  - Resultado: «Dictado actualizado» o «Este dictado no tenía esa palabra». Error: aviso con el motivo.
```
Dictados › detalle                          [Copiar] [⋯]
                                                     ┌────────────────────────┐
Hola, hablamos de cubernetis el jueves               │ Volver a transcribir   │
                                                     │ Crear reemplazo…       │
                                                     │ ────────────────────── │
                                                     │ Borrar…                │
                                                     └────────────────────────┘
┌ ¿Aplicarlo también a este dictado? ────┐
│ Cambia el texto guardado; el audio no  │
│                  [Cancelar] [Aplicar]  │
└────────────────────────────────────────┘
```
- Textos: «Crear reemplazo…»; «¿Qué se transcribe mal?» / «Escribe la palabra o frase tal como aparece» / «Continuar»; «¿Aplicarlo también a este dictado?» / «Cambia el texto guardado; el audio no cambia» / «Aplicar»; «Dictado actualizado»; «Este dictado no tenía esa palabra».
- Accesibilidad: diálogos de `ui-dialogs.js` (foco en el campo o en Aplicar, Esc cancela).

## 4. Diseño técnico
- `app.py`: `POST /dictations/{id}/apply-replacements` → `current_corrections().apply(text)`; si cambia, `dictation_store.update(id, text=…)`, emite `dictation` para refrescar la lista y devuelve `{changed, record}`. 404 si no existe; 409 si no tiene texto o se está transcribiendo.
- `static/dictionary.js`: `quickReplacement(source)` devuelve también lo guardado, sin cambiar su uso actual (sigue resolviendo `true`/`false`).
- `static/manager.js`: el botón de selección, en `dictation`, ofrece Aplicar tras guardar. `static/dictations.js` + `manager.html`: ítem `#replaceInDictation` y la misma oferta.
- No se toca: el audio, el texto pegado en otras apps, `MappingStore`.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Aplicar reemplazos a un dictado (cambia, sin cambios, 404, sin texto) | integración | backend | `test_dictation_store.test_apply_replacements_endpoint` |
| Ítem del menú, textos y oferta tras la selección | estático | UI | `test_ui_static.test_dictation_replacements` |
| Crear reemplazo desde el ⋯ y aplicarlo al dictado | e2e | navegador | `validate_dictations_browser` |

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [x] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [x] T1 · «Crear reemplazo…» en el ⋯ del dictado — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/dictations.js — Hecho cuando: crea un reemplazo sin seleccionar texto
- [x] T2 · Aplicar el reemplazo nuevo al texto de ese dictado — Resp: developer — Modelo: estandar — Archivos: app.py, static/manager.js, static/dictations.js, static/dictionary.js — Hecho cuando: el texto del dictado cambia y la lista se actualiza
- [x] T3 · Pruebas, capturas y documentación — Resp: developer — Modelo: estandar — Archivos: test_*.py, tools/validate_session_ui.py, README.md — Hecho cuando: §5 pasa y el README lo explica
- [ ] T4 · Verificar en Windows con un dictado real — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen

## 8. Bitácora de implementación (developer)
- 2026-12-10 — `POST /dictations/{id}/apply-replacements` (app.py): aplica los reemplazos guardados al texto del dictado; 404 si no existe, 409 si no tiene texto o se está volviendo a transcribir; el audio no se toca. Devuelve `{changed, record}`.
- 2026-12-10 — Menú ⋯ del dictado: «Crear reemplazo…» (prellenado con la selección, si la hay) → `quickReplacement` → oferta «¿Aplicarlo también a este dictado?». El botón de selección en un dictado hace la misma oferta.
- 2026-12-10 — Error encontrado y corregido en `ui-dialogs.js`: con dos diálogos seguidos, el evento `close` tardío del primero dejaba sin estado al segundo y su botón no respondía. Ahora cada diálogo se resuelve una sola vez y solo limpia su propio estado. Afectaba también a «Siempre escribir como…» → «Ver cambios» en reuniones, según el tiempo.
- 2026-12-10 — Pruebas: `test_dictation_store.test_apply_replacements_endpoint`, `test_ui_static.test_dictation_replacements`; validador (Aplicar tras la selección y desde el ⋯, captura `dictation-replace-menu.png`). 347 pruebas OK; el validador llega a la parada conocida.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-10 — Origen: pedido del usuario («desde los dictados debería poder crear mappings»); lo básico ya está en CHG-016 (selección → «Siempre escribir como…»).
- 2026-12-10 — Decisión de diseño: aplicar al dictado usa todos los reemplazos guardados, sin vista previa (un dictado es corto y el cambio se ve al instante); el audio no se toca.
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Implementación terminada → En verificación
