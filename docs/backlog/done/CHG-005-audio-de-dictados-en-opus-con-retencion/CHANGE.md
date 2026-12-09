# CHG-005 · Audio de dictados en Opus con retención
**Estado:** Cerrado
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-09
**Relacionado:** CHG-004 (lo necesita implementado), CHG-003 (reutiliza su compresión)

## 0. En palabras simples
- Qué vas a ver distinto:
  - Cada dictado guarda también su audio, comprimido: un minuto pesa unos 120 KB.
  - En Sesiones → Dictados cada dictado tiene un botón ▶ para escucharlo y otro, «Volver a transcribir», por si el texto salió mal o cambiaste de modelo.
  - El audio se borra solo pasados 30 días; el texto se queda. Los días se cambian en Configuración.
  - Si la transcripción falla, el audio no se pierde: puedes reintentar desde el historial.
- Cómo comprobarlo tú:
  1. Dicta algo y abre Dictados: pulsa ▶ y escúchalo.
  2. Pulsa «Volver a transcribir»: el texto se actualiza.
  3. Cambia la retención a 0 días y reinicia la app: el ▶ desaparece y el texto sigue.

```mermaid
flowchart LR
  A[Terminar dictado] --> B[Guardar WAV]:::nuevo
  B --> C[Transcribir]
  C --> D[Convertir a Opus]:::nuevo
  D --> E{¿Opus válido?}:::nuevo
  E -- Sí --> F[Borrar WAV]:::nuevo
  E -- No --> G[Conservar WAV]:::nuevo
  F --> H[Pasados N días: borrar audio y conservar texto]:::nuevo
  classDef nuevo stroke-width:3px
```

## 1. Resumen
CHG-004 guarda solo el texto de cada dictado. Este cambio también guarda el audio, para poder escucharlo y volver a transcribirlo, y para que un fallo del motor no haga perder lo dicho. Se graba primero en WAV mono, que resiste un cierre inesperado. Se convierte a Opus con el mismo procedimiento seguro de CHG-003, y el WAV solo se borra si el Opus es válido. Una retención configurable (30 días por defecto) borra el audio antiguo y conserva el texto.

## 2. Producto (product-manager)
- Problema / usuario: quien dicta quiere revisar lo que dijo cuando el texto sale mal, o volver a transcribir con otro modelo, sin llenar el disco ni OneDrive.
- Incluye:
  - El audio de cada dictado en Opus mono de 16 kbps.
  - Reproducción desde el historial.
  - Volver a transcribir con el modelo actual.
  - Retención configurable en días: 0 significa «no guardar audio» y 30 es el valor por defecto.
  - Purga al iniciar y cada hora.
  - Conservar el audio cuando la transcripción falla.
- No incluye:
  - Exportar el audio.
  - Comprimir durante la grabación.
  - Calidad configurable.
  - Borrar el texto por antigüedad.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un dictado terminado, cuando se procesa, entonces queda un `.ogg` junto a su `.json` y no queda WAV.
  - Dado un fallo de conversión o de verificación, cuando ocurre, entonces el WAV se conserva, se reproduce igual y el dictado se ve normal.
  - Dado un fallo del motor de transcripción, cuando termina el dictado, entonces se guarda con el texto vacío, el estado «Sin transcribir» y su audio, y se puede reintentar con «Volver a transcribir».
  - Dado un dictado con audio, cuando pulso «Volver a transcribir», entonces el texto se reemplaza con el del modelo actual y no se pega en ninguna ventana.
  - Dados dictados con audio más antiguo que la retención, cuando inicia la app o pasa una hora, entonces su audio se borra y su texto se conserva.
  - Dada una retención de 0 días, cuando termina un dictado, entonces no se guarda audio. Si la transcripción falla, el audio se conserva igual hasta la siguiente purga, para poder reintentar.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Flujo y cantidad de pasos: escuchar es un clic. Volver a transcribir es un clic y un estado de progreso en la tarjeta.
- Qué contiene cada pantalla y qué es lo más importante: en la tarjeta del dictado (CHG-004) se añaden ▶ (con el reproductor `<audio>` nativo al desplegarse) y «Volver a transcribir». En Configuración → Dictado se añade «Conservar el audio».
- Estados:
  - Sin audio (purgado o con retención 0): no se muestran ▶ ni «Volver a transcribir», y se ve «Audio borrado tras {N} días».
  - Transcribiendo de nuevo: el botón queda deshabilitado con «Transcribiendo…».
  - Error: «No se pudo transcribir: {detalle}».
  - Sin transcribir: la etiqueta «Sin transcribir» y el botón destacado.
- Información necesaria y momento de presentación: la retención aparece en Ajustes con el espacio aproximado: «≈ 120 KB por minuto».
- Accesibilidad de uso: los botones con `aria-label` («Escuchar dictado de las 10:42», «Volver a transcribir»); el progreso con `aria-live`.

### 3.2 Visual (ui-designer)
- Distribución:

```
┌──────────────────────────────────────────────────────────┐
│ Hoy 10:42 · 0:18        [▶] [Volver a transcribir] [Copiar] [🗑] │
│ Hola Juan, te confirmo que la reunión del jueves…        │
│ ▸ ───●──────────── 0:05 / 0:18                           │
├──────────────────────────────────────────────────────────┤
│ Hoy 09:10 · 0:31  [Sin transcribir]  [▶] [Volver a transcribir] │
└──────────────────────────────────────────────────────────┘

Configuración → Dictado
  Conservar el audio     [ 30 ] días  (0 = no guardar) · ≈ 120 KB por minuto
```

- Componentes existentes a reutilizar (ruta): el reproductor de sesiones y `audioStatus` en `static/manager.js`, y la tarjeta de dictado de CHG-004.
- Jerarquía, color, tipografía y espaciado: los botones secundarios siguen el estilo de los existentes. La etiqueta «Sin transcribir» usa el color de aviso que ya existe en `manager.css`.
- Responsive y contraste: los botones se apilan en anchos menores de 760 px. Se mantiene el contraste AA.

### 3.3 Escritura (ux-writer)
- Ubicación y estado: la tarjeta de dictado y Ajustes.
- Textos finales:
  - «Volver a transcribir»
  - «Transcribiendo…»
  - «Sin transcribir»
  - «Audio borrado tras {N} días»
  - «Conservar el audio {N} días (0 = no guardar) · ≈ 120 KB por minuto»
  - «No se pudo transcribir: {detalle}»
- Reglas de docs/UX-WRITING.md aplicadas: el archivo no existe aún. Se usan las mismas convenciones que en CHG-004.
- Criterios de aceptación de los textos: siempre se dice qué pasa con el texto cuando se borra el audio: se conserva.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar:
  - Crear: `test_dictation_store.py`.
  - Modificar: `dictation.py`, `dictation_store.py`, `audio_compress.py`, `test_audio_compress.py`, `settings.py`, `app.py`, `static/manager.html`, `static/manager.js`, `README.md`.
- Enfoque y patrones a seguir:
  - **Escritura.** Al terminar el dictado, `dictation_store.save_audio(id, samples)` escribe `<id>.wav` (16 kHz, mono, PCM de 16 bits) con `recording.atomic_bytes`, **antes** de transcribir. Así un fallo del motor o un cierre no pierden el audio.
  - **Conversión.** `audio_compress.encode` y `verify` reciben `channels=2` y `bitrate=BITRATE` (24 kbps) por defecto, para no cambiar el comportamiento de CHG-003. Los dictados usan `channels=1` y `bitrate=16000`: `layout='mono'` y verificación de 1 canal. Se reutiliza `compress_file` con `functools.partial`. La conversión va a la cola de compresión existente (`enqueue_compression`, `app.py:1515`) o a un trabajador equivalente, fuera del hilo del dictado.
  - **Orden seguro**, como en CHG-003:
    1. Se escribe y se verifica `.ogg`.
    2. Se actualiza el `.json` (`audio: "<id>.ogg"`) con `atomic_json`.
    3. Se borra el WAV.
    - Al arrancar, un WAV sin `.ogg` válido se vuelve a convertir.
  - **Retención.** Se añade `dictation_retention_days: 30` a `settings.py`. `dictation_store.purge(now, days)` borra el `.ogg` o el `.wav` de los dictados con `created_at` anterior al límite y anota `audio_purged_at` en su `.json`. Se ejecuta en `lifespan` y cada hora dentro de `maintain_models` (`app.py:112`), con `asyncio.to_thread`. Con 0 días, `save_audio` sigue escribiendo, para poder reintentar si falla el motor, y la purga posterior a una transcripción exitosa lo borra de inmediato.
  - **Rutas.**
    - `GET /dictations/{id}/audio`: `FileResponse` con `media_type` según la extensión, como en `app.py:1742`, y validación de que la ruta queda dentro de `dictados/`.
    - `POST /dictations/{id}/retranscribe`: usa el mismo camino de transcripción del `DictationController` (bloques, mappings y `session.gpu`), sin pegar. Responde 409 si ya hay una re-transcripción de ese dictado en curso.
  - **Fallo del motor.** El dictado se guarda con `text: ""` y `status: "untranscribed"`. El indicador de CHG-004 añade «el audio quedó guardado en Dictados».
- Riesgos y mitigación:
  - **El Opus mono no se reproduce en WebView2.** Se comprueba en T2 con Edge y Chrome, como en CHG-003.
  - **Se rompe la compresión de sesiones estéreo.** El parámetro tiene por defecto 2 y la suite de `test_audio_compress.py` queda igual.
  - **OneDrive o el antivirus bloquean el borrado.** Se usa `_retry` de `audio_compress.py`; si falla, se reintenta en la siguiente purga.
  - **Re-transcribir durante una reunión.** Espera en `session.gpu` como el dictado normal.
- Qué NO tocar: la compresión de sesiones (salvo el parámetro de canales), `AudioBackup`, el formato de `session.json` y el flujo de pegado de CHG-004.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Opus mono: tamaño menor, duración conservada, 1 canal | Integración | Alta | `test_audio_compress.py` |
| Sesiones estéreo siguen igual (por defecto 2 canales) | Regresión | Alta | `test_audio_compress.py` |
| Fallo de conversión o verificación conserva el WAV y el `.json` lo referencia | Unitaria | Alta | `test_dictation_store.py` |
| Cierre simulado entre pasos no pierde audio; al arrancar se reconvierte | Unitaria | Alta | `test_dictation_store.py` |
| Fallo del motor guarda «Sin transcribir» con audio | Unitaria | Alta | `test_dictation_store.py` |
| Re-transcripción reemplaza el texto, no pega y responde 409 si está en curso | Integración | Alta | `test_dictation_store.py` |
| Purga borra solo audio vencido y conserva el texto; retención 0 | Unitaria | Alta | `test_dictation_store.py` |
| Ruta de audio rechaza ids con `..` o ajenos a `dictados/` | Unitaria | Alta | `test_dictation_store.py` |
| Windows real: escuchar, volver a transcribir, purga con fecha antigua | Manual | Alta | Pasos de §0 |
- Comando para verificar: `python -m unittest discover -p "test_*.py"`
- Regresión a vigilar: `test_audio_compress.py`, `test_sessions.py` (audio de sesiones) y las pruebas de CHG-004 (`test_dictation.py`).

## 6. Documentación (tech-writer)
- Docs a actualizar: `README.md`, sección «Dictado» de CHG-004: dónde se guarda el audio, el tamaño aproximado, la retención y volver a transcribir.

## 7. Tareas
- [x] T1 · Comprimir audio mono sin cambiar las sesiones estéreo — Resp: developer — Modelo: estandar — Archivos: audio_compress.py, test_audio_compress.py — Hecho cuando: los casos mono y la regresión estéreo pasan
- [x] T2 · Guardar el audio de cada dictado de forma segura y escucharlo en el historial — Resp: developer — Modelo: estandar — Archivos: dictation.py, dictation_store.py, app.py, static/manager.js, test_dictation_store.py — Hecho cuando: se reproduce en Edge y Chrome y los casos de fallo y cierre pasan
- [x] T3 · Volver a transcribir y guardar los dictados que fallaron — Resp: developer — Modelo: estandar — Archivos: dictation.py, dictation_store.py, app.py, static/manager.js, test_dictation_store.py — Hecho cuando: los casos de re-transcripción y fallo del motor pasan
- [x] T4 · Retención configurable del audio — Resp: developer — Modelo: estandar — Archivos: settings.py, dictation_store.py, app.py, static/manager.html, static/manager.js, test_dictation_store.py — Hecho cuando: los casos de purga pasan y el ajuste se guarda
- [x] T5 · Verificar en Windows con los pasos de §0 — Resp: qa-tester — Hecho cuando: todos los criterios de §2 pasan y se anota el KB por minuto medido en §8
- [x] T6 · Actualizar documentación — Resp: tech-writer — Archivos: README.md — Hecho cuando: §6 está al día

## 8. Bitácora de implementación (developer)
- 2026-12-09 — Inicio. Base: 273 tests en verde (1 omitido, previo), con CHG-006 ya implementado.
- 2026-12-09 — T1: `audio_compress.encode(channels, bitrate)` y `verify(channels)`; por defecto siguen en estéreo 24 kbps y la suite de sesiones no cambió. Opus mono de 16 kbps medido en prueba: < 22 kbps con contenedor para un tono de 10 s.
- 2026-12-09 — T2: `dictation_store`: `create` (marcador `pending`), `save_audio` (WAV mono 16 kHz con `atomic_bytes`) **antes** de transcribir, `compress` (orden seguro de CHG-003), `pending_audio`, `recover` (un `pending` con audio pasa a `untranscribed`, sin audio se borra), `audio_path` validado. Ruta `GET /dictations/{id}/audio` y ▶ en el historial. Opus de 4 s reproducido en Chromium (duración 4,0 s). WebView2 no se probó directamente.
- 2026-12-09 — T3: fallo del motor → `untranscribed` con audio y aviso «…; el audio quedó guardado en Dictados»; `retranscribe` lee WAV u Ogg (PyAV), aplica mappings, no pega, 409 si ya corre; ruta `POST /dictations/{id}/retranscribe` y botón con estado «Transcribiendo…». Sin modelo descargado el botón muestra el error del servidor.
- 2026-12-09 — T4: `dictation_retention_days` (0–3650, 30 por defecto) en ajustes; `purge` al iniciar y cada hora en `maintain_models`; conserva el texto y anota `audio_purged_at`. Con 0 días se borra el audio tras una transcripción exitosa.
- 2026-12-09 — T6: README.
- 2026-12-09 — Compresión de dictados en una cola propia (`enqueue_dictation_compression`), fuera de los locks de sesiones. El indicador ignora los eventos `retranscribed`.
- 2026-12-09 — Suite: 292 tests OK (1 omitido, previo). Pendiente T5 en Windows: ▶ en la ventana de la app (WebView2), volver a transcribir con modelo real, purga real y KB por minuto medidos.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Decisión del usuario: guardar el audio de los dictados en Opus con retención; 30 días por defecto y configurable.
- 2026-12-09 — Decisión del usuario: los dictados usan Opus mono de **16 kbps** (≈ 120 KB por minuto), suficiente para voz. Las sesiones siguen en 24 kbps estéreo. La cifra es un cálculo; T5 la mide.
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-09 — Verificación en Windows por el usuario: «Ya lo probé en Windows, funciona bien». No se anotó el tamaño en KB por minuto.
- 2026-12-09 — Cerrado por el usuario (Compuerta 3) → done/
- 2026-12-09 — LECCIÓN(developer): guardar el audio antes de transcribir hace que un fallo del motor no pierda el dictado; seguir ese orden en flujos nuevos.
