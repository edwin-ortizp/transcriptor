# CHG-006 · Actividad del micrófono y texto parcial en el aviso de dictado
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-09
**Relacionado:** CHG-004 (amplía su aviso flotante), CHG-005 (se implementa después)

## 0. En palabras simples
- Qué vas a ver distinto:
  - Mientras dictas, el aviso de abajo muestra unas barritas que se mueven con tu voz y el nombre del micrófono que se está usando.
  - Si pasan 3 segundos sin que llegue sonido, el aviso te dice «No llega sonido de {micrófono}. ¿Es el correcto?».
  - Debajo aparece, en letra pequeña y gris, lo que se va entendiendo. Es solo una vista previa: el texto que se pega se transcribe completo al terminar.
- Cómo comprobarlo tú:
  1. Pulsa Ctrl+D y habla: las barras se mueven, ves el nombre de tu micrófono y aparece el texto parcial.
  2. Silencia el micrófono o elige uno desconectado y dicta: aparece el aviso ámbar.

```mermaid
flowchart LR
  A[Ctrl+D] --> B[Grabando]
  B --> C[Nivel y micrófono en el aviso]:::nuevo
  B --> D{¿Llega sonido?}:::nuevo
  D -- No, 3 s --> E[Aviso: No llega sonido]:::nuevo
  B --> F{¿Motor con texto en vivo?}:::nuevo
  F -- Sí --> G[Texto parcial pequeño]:::nuevo
  F -- No, Whisper en CPU --> H[Solo nivel y micrófono]:::nuevo
  classDef nuevo stroke-width:3px
```

## 1. Resumen
El aviso de CHG-004 solo mostraba «Dictando 0:12». El usuario cambia y conecta micrófonos con frecuencia y no sabe si el micrófono está captando. Este cambio añade al aviso:
- un medidor de nivel;
- el nombre del micrófono;
- un aviso si no llega sonido;
- texto parcial discreto, con la misma regla que el texto en vivo de las reuniones.

El texto final no cambia: se sigue transcribiendo completo al terminar.

## 2. Producto (product-manager)
- Problema / usuario: quien dicta no sabe si el micrófono elegido está captando, sobre todo después de cambiar o conectar uno.
- Incluye:
  - medidor de nivel;
  - nombre del micrófono;
  - aviso de silencio;
  - texto parcial cuando el motor lo permite (GPU o Parakeet) y la opción de texto en vivo está activa.
- No incluye: elegir el micrófono desde el aviso (se sigue haciendo en el widget) ni corregir el texto parcial.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un dictado en curso, cuando hablo, entonces las barras del aviso se mueven al menos 5 veces por segundo y se ve el nombre del micrófono.
  - Dado un micrófono que no entrega sonido, cuando pasan 3 s de silencio, entonces aparece «No llega sonido de {micrófono}. ¿Es el correcto?», y desaparece al detectar voz.
  - Dado un motor con texto en vivo, cuando llevo más de 1 s hablando, entonces aparece el texto parcial y se actualiza aproximadamente cada 1–2 s.
  - Dado Whisper en CPU, cuando dicto, entonces no hay texto parcial y el aviso lo explica una vez.
  - Dada una reunión usando el motor, cuando dicto, entonces el texto parcial se salta ese ciclo y no retrasa la reunión.
  - Dado cualquier caso, cuando termino, entonces el texto pegado es la transcripción completa, no el parcial.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Flujo y cantidad de pasos: no cambia; la información aparece sola en el aviso.
- Qué contiene cada pantalla y qué es lo más importante: lo primero es saber que está grabando y que llega voz (punto rojo y barras); después, qué micrófono es; al final, el texto parcial.
- Estados:
  - grabando con voz: barras activas;
  - silencio de 3 s o más: aviso ámbar en la fila del micrófono;
  - sin texto en vivo: «Texto en vivo no disponible con este modelo en CPU» en la fila del parcial;
  - transcribiendo, listo y error: igual que en CHG-004.
- Información necesaria y momento de presentación: el nombre del micrófono aparece desde el primer instante.
- Accesibilidad de uso: el aviso no recibe foco; `aria-live` solo en la fila de estado; las barras son decorativas (`aria-hidden`); se respeta `prefers-reduced-motion` en el pulso.

### 3.2 Visual (ui-designer)
- Distribución:

```
┌──────────────────────────────────────────────┐
│ ● Dictando 0:12  ▁▃▆▂▅           Esc cancela │
│ 🎙 Logitech BRIO                              │
│ …te confirmo que la reunión del jueves se mu │
└──────────────────────────────────────────────┘
```

- Componentes existentes a reutilizar (ruta): `static/indicator.html` (CHG-004), con la fuente Nunito y los colores del widget.
- Jerarquía, color, tipografía y espaciado:
  - estado en 14 px seminegrita;
  - micrófono en 12 px gris `#9aa4af`, y en ámbar `#d29922` cuando hay aviso;
  - parcial en 12 px gris `#c9d1d9`, en una línea, recortado por la izquierda.
  - Tamaño: 380×78 px.
- Responsive y contraste: tamaño fijo; el texto claro sobre `#1c1f24` cumple AA.

### 3.3 Escritura (ux-writer)
- Ubicación y estado: el aviso de dictado.
- Textos finales:
  - «No llega sonido de {micrófono}. ¿Es el correcto?»
  - «Texto en vivo no disponible con este modelo en CPU»
  - «Micrófono predeterminado», si no hay nombre
- Reglas de docs/UX-WRITING.md aplicadas: el archivo no existe; se siguen las convenciones de CHG-004.
- Criterios de aceptación de los textos: el aviso de silencio nombra el micrófono concreto.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar: `dictation.py`, `desktop.py`, `static/indicator.html`, `test_dictation.py`, `test_desktop.py`, `README.md`.
- Enfoque y patrones a seguir:
  - **`_record`.** Calcula el RMS por bloque y emite `recording` con `level` (0–1) unas 8 veces por segundo. El primer evento lleva `start: True` y `mic` (`device.name`). Lleva el tiempo en silencio (RMS < `audio.SILENCE_RMS`) y emite `warning` al pasar de 3 s, y `warning: null` al volver la voz.
  - **Hilo `_partials_loop`.** Funciona solo con `live_partials` activo y un motor con `live_ok`, con la misma regla que `Session.on_partial` (`app.py`).
    - Cada 1,2 s transcribe los últimos `min(chunk[1], 12)` s con `fast=True`, tomando `gpu_lock` sin bloquear: si está ocupado, se salta el ciclo.
    - Si una inferencia tarda más de 2 s, pausa 3 s.
    - No aplica mappings al parcial.
  - **`desktop.py`.** Solo el evento con `start: True` mueve y muestra la ventana. Tamaño 380×78.
- Riesgos y mitigación:
  - **Carga de CPU.** Los parciales solo corren con GPU o Parakeet, con un ciclo de 1,2 s, sin bloquear y con pausa si el motor va lento.
  - **Muchos mensajes por el WebSocket.** Unos 8 por segundo de tamaño mínimo; el gestor los ignora porque solo reacciona a `done`.
  - **El parcial confunde con el final.** Va en letra pequeña y gris, y el final se transcribe completo.
- Qué NO tocar: la transcripción final, el pegado, el historial ni las sesiones.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Eventos con `level`, `mic` y `start` | Unitaria | Alta | `test_dictation.py` |
| Aviso de silencio aparece y se limpia | Unitaria | Alta | `test_dictation.py` |
| Parciales con `live_ok`, sin ellos con `live_ok=False` o `live_partials` apagado | Unitaria | Alta | `test_dictation.py` |
| Parcial se salta con `gpu_lock` ocupado | Unitaria | Alta | `test_dictation.py` |
| El texto final no depende de los parciales | Unitaria | Alta | `test_dictation.py` |
| Solo el primer evento muestra y mueve el aviso | Unitaria | Media | `test_desktop.py` |
| Windows real: barras, nombre, aviso de silencio, parcial con GPU o Parakeet | Manual | Alta | Pasos de §0 |
- Comando para verificar: `python -m unittest discover -p "test_*.py"`
- Regresión a vigilar: las pruebas de CHG-004 (`test_dictation.py`, `test_desktop.py`).

## 6. Documentación (tech-writer)
- Docs a actualizar: `README.md`, sección «Dictado» (contenido del aviso).

## 7. Tareas
- [x] T1 · Medir el nivel, nombrar el micrófono y avisar si no llega sonido — Resp: developer — Modelo: estandar — Archivos: dictation.py, test_dictation.py — Hecho cuando: los casos de nivel y silencio pasan
- [x] T2 · Texto parcial mientras se dicta — Resp: developer — Modelo: estandar — Archivos: dictation.py, test_dictation.py — Hecho cuando: los casos de parciales pasan
- [x] T3 · Mostrarlo en el aviso — Resp: developer — Modelo: estandar — Archivos: static/indicator.html, desktop.py, test_desktop.py — Hecho cuando: la captura del aviso con datos simulados se ve como en §3.2
- [x] T4 · Verificar en Windows con los pasos de §0 — Resp: qa-tester — Hecho cuando: los criterios de §2 pasan
- [x] T5 · Actualizar documentación — Resp: tech-writer — Archivos: README.md — Hecho cuando: §6 está al día

## 8. Bitácora de implementación (developer)
- 2026-12-09 — Inicio. Base: 268 tests en verde (1 omitido, previo).
- 2026-12-09 — T1: `_record` emite `level` (~8/s), `mic` y `start` en el primer evento, y `warning` tras 3 s bajo `audio.SILENCE_RMS` (se limpia con `warning: null`).
- 2026-12-09 — T2: `_partials_loop` reemplaza la precarga: carga el motor y, con `live_partials` y `live_ok`, transcribe cada 1,2 s los últimos ≤12 s con `fast=True` tomando `gpu_lock` sin bloquear; pausa 3 s si tarda > 2 s. Sin `live_ok` emite `partial_note`.
- 2026-12-09 — T3: `static/indicator.html` en tres filas (380×78) y `desktop.py` solo mueve/muestra con `start`. Revisado en Chromium con mensajes simulados: grabando con parcial, aviso de silencio con nota de CPU y «Listo»; corregido el medidor que quedaba visible al terminar.
- 2026-12-09 — T5: README («Dictado»).
- 2026-12-09 — Suite: 273 tests OK (1 omitido, previo). Pendiente T4 en Windows: barras reales, nombre del micrófono al cambiarlo, aviso con micrófono silenciado y parcial con GPU o Parakeet.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: pedido del usuario tras CHG-004. No sabe si el micrófono capta al cambiar de micrófono y quiere ver texto parcial discreto en el aviso. El pedido cuenta como aprobación.
- 2026-12-09 — Decisión: los parciales siguen la regla de las reuniones. Con Whisper en CPU no hay parciales, porque saturarían el procesador; el medidor y el nombre del micrófono sí aparecen siempre.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-09 — Verificación en Windows por el usuario: «Ya lo probé en Windows, funciona bien».
- 2026-12-09 — Cerrado por el usuario (Compuerta 3) → done/
- 2026-12-09 — LECCIÓN(developer): un `display:flex` en CSS gana al atributo `hidden`; en páginas nuevas incluir `[hidden]{display:none!important}`.
- 2026-12-09 — LECCIÓN(qa-tester): un micrófono simulado sin límite produce más de 12 s de audio y parte el texto en varios bloques; acotarlo en las pruebas.
