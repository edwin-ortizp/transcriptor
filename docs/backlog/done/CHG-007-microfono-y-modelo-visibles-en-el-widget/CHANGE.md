# CHG-007 · Micrófono y modelo visibles en el widget y el aviso
**Estado:** Cerrado
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-09
**Relacionado:** CHG-004, CHG-006 (aviso de dictado)

## 0. En palabras simples
- Qué vas a ver distinto:
  - En el widget, encima de los botones, hay una línea diminuta y gris: «🎙 Logitech BRIO · Whisper large-v3-turbo». No se muestra en modo discreto.
  - En el aviso de dictado, junto al micrófono, aparece también el modelo.
  - Al elegir otro modelo en ⚙ queda guardado, así que el dictado usa el mismo que ves.
- Cómo comprobarlo tú:
  1. Cambia el micrófono con ▾ y el modelo en ⚙: la línea cambia.
  2. Pulsa Ctrl+D: el aviso muestra ese mismo micrófono y modelo.

## 1. Resumen
El micrófono solo se veía en un tooltip y el modelo solo dentro de ⚙. Este cambio añade una línea de 10 px con los dos, lo muestra también en el aviso de dictado y guarda el modelo al elegirlo. Antes, el dictado usaba el modelo de la última reunión iniciada, aunque en ⚙ estuviera elegido otro.

## 3. UX/UI

```
 Escuchando…                                  ← estado (existente)
 🎙 Logitech BRIO · Whisper large-v3-turbo    ← nuevo: 10 px, gris, una línea, «…» si no cabe
 [〰] [🎙▾] [🔊▾] ⚑ 💾         [● Iniciar]

Aviso de dictado:
 ● Dictando 0:12  ▁▃▆▂▅           Esc cancela
 🎙 Logitech BRIO · Whisper large-v3-turbo
 …texto parcial
```

- La línea del widget va en gris atenuado, se recorta con «…» y muestra el texto completo al pasar el mouse.
- Se oculta en modo discreto y en ventanas de menos de 420 px de alto.
- Si «Yo» está apagado se añade « (apagado)», porque el dictado usa ese micrófono igual.

## 7. Tareas
- [x] T1 · Línea mínima con micrófono y modelo en el widget, y guardar el modelo al elegirlo — Resp: developer — Modelo: estandar — Archivos: static/index.html, app.py, test_dictation.py — Hecho cuando: la captura del widget muestra la línea y `POST /settings {model}` guarda o rechaza
- [x] T2 · Modelo en el aviso de dictado — Resp: developer — Modelo: estandar — Archivos: dictation.py, static/indicator.html, test_dictation.py — Hecho cuando: el evento `start` trae `model` y la captura lo muestra
- [x] T3 · Verificar en Windows con los pasos de §0 — Resp: qa-tester — Hecho cuando: los pasos de §0 se cumplen
- [x] T4 · Documentación — Resp: tech-writer — Archivos: README.md — Hecho cuando: se menciona la línea y el guardado del modelo

## 8. Bitácora de implementación (developer)
- 2026-12-09 — T1:
  - `#context` en `static/index.html`: 10 px, opacidad .75, una línea con «…» y `title` completo; oculto en modo discreto y en alturas ≤ 420 px.
  - Se actualiza desde `showSources`, `syncModel` y la carga inicial. El nombre del modelo va sin notas («(descargar…)», «— …»); si falta descargarlo se marca «(sin descargar)».
  - `POST /settings {model}` guarda el modelo (422 si no existe o falta descargarlo). El widget lo envía al elegir uno descargado, sin sesión bloqueada, y también al cargar si el modelo elegido difiere del guardado.
- 2026-12-09 — T2:
  - `DictationController(model_label=...)`; en la app, `models.short_label`. El evento `start` trae `model`, y el aviso muestra «🎙 {mic} · {modelo}». El aviso de silencio sigue reemplazando esa fila.
- 2026-12-09 — Pruebas:
  - Nuevas: modelo en el evento `start` (con etiqueta, sin ella y con fallo de la búsqueda), `short_label`, y guardado/rechazo de `POST /settings {model}`.
  - Suite: 296 OK, 1 omitida (preexistente).
  - Capturas con Playwright: widget a 360×540 (13 px de alto, oculto en discreto) y aviso de 380×78. Sin errores de JS.
- 2026-12-09 — T4: README, en «Ventana» y «Dictado».
- Pendiente: T3, verificación en Windows.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-09 — Pedido del usuario: ver el micrófono y el modelo «muy, muy pequeño», en el widget y en el aviso. El pedido cuenta como aprobación.
- 2026-12-09 — Decisión: guardar el modelo al elegirlo en ⚙, para que lo que se muestra sea lo que usa el dictado.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-09 — Verificación en Windows por el usuario: «Ya lo probé en Windows, funciona bien».
- 2026-12-09 — Cerrado por el usuario (Compuerta 3) → done/
- 2026-12-09 — LECCIÓN(product): si la interfaz muestra una elección (modelo, micrófono), debe guardarse al elegirla; si no, otra función puede usar un valor distinto del que se ve.
