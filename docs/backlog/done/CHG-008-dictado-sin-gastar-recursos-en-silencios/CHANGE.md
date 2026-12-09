# CHG-008 · Dictado sin gastar recursos en silencios
**Estado:** Cerrado
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-09
**Relacionado:** CHG-004 (dictado), CHG-006 (vista previa)

## 0. En palabras simples
- Qué vas a ver distinto:
  - Nada en pantalla. Al hacer pausas mientras dictas, el equipo deja de trabajar en vano: la vista previa no se vuelve a calcular si desde la última no dijiste nada.
  - Con Parakeet, las pausas largas se recortan antes de transcribir el texto final, igual que ya hace Whisper.
- Cómo comprobarlo tú: dicta una frase, quédate 10 segundos callado y termina. La vista previa no cambia durante la pausa, el texto pegado es el mismo de siempre y el uso de GPU/CPU baja durante la pausa (Administrador de tareas).

## 1. Resumen
Hoy la vista previa del dictado vuelve a transcribir los últimos 12 s cada 1,2 s mientras llega audio, aunque sea silencio. Con Parakeet además el texto final procesa también las pausas, porque ese motor no recorta silencios. Este cambio reutiliza el detector de voz que ya usan las reuniones (Silero, sin conexión). Si no está disponible, se recurre a un umbral de volumen, de modo que nunca se descarta audio con voz por error. La opción «Detección de voz» de ⚙ también lo apaga.

## 7. Tareas
- [x] T1 · Saltar la vista previa cuando el audio nuevo no tiene voz — Resp: developer — Modelo: estandar — Archivos: dictation.py, speech_detection.py, app.py, test_dictation.py — Hecho cuando: una prueba con silencio tras la voz muestra que no hay transcripciones de vista previa extra
- [x] T2 · Recortar silencios del texto final con motores sin recorte propio (Parakeet) — Resp: developer — Modelo: estandar — Archivos: dictation.py, speech_detection.py, test_dictation.py — Hecho cuando: el motor recibe solo los tramos con voz, y si no hay voz responde «No se detectó voz» sin transcribir
- [x] T3 · Verificar en Windows con los pasos de §0 — Resp: qa-tester — Hecho cuando: los pasos se cumplen
- [x] T4 · Documentación — Resp: tech-writer — Archivos: README.md — Hecho cuando: «Dictado» lo menciona

## 8. Bitácora de implementación (developer)
- 2026-12-09 — T1/T2:
  - `SpeechDetector.speech_only(samples)` une los tramos con voz que da Silero; las pausas de menos de 2 s se conservan (valor por defecto de faster-whisper). Devuelve un arreglo vacío si no hay voz y `None` si el detector no está disponible. `contains_speech` comparte la misma llamada.
  - `DictationController(speech=...)`; en la app usa `session.detector.speech_only` si «Detección de voz» está activa.
  - Vista previa: solo se evalúa el audio nuevo desde la última vista previa. Sin voz, se salta. Si el detector no está disponible, solo se salta cuando ningún tramo de 0,1 s supera `audio.SILENCE_RMS`.
  - Texto final: solo los motores sin `vad_filter` (Parakeet) reciben el audio recortado. Whisper sigue con su propio filtro, así que no se recorta dos veces.
- 2026-12-09 — Pruebas: 9 nuevas (`SilenceSavingTest`, `SpeechOnlyTest`, con Silero real sobre silencio). Suite: 304 OK, 1 omitida (preexistente).
- 2026-12-09 — T4: README, en «Dictado».
- Pendiente: T3, verificación en Windows. Medir el uso de GPU/CPU en pausas solo es posible allí.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-09 — Pedido del usuario: «Sí, créalo como CHG-008 e impleméntalo». Cuenta como aprobación.
- 2026-12-09 — Decisión: si el detector falla, se transcribe como hoy. Solo se salta lo que está por debajo del umbral de silencio absoluto (`audio.SILENCE_RMS`).
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-09 — Verificación en Windows por el usuario: «Ya lo probé en Windows, funciona bien».
- 2026-12-09 — Cerrado por el usuario (Compuerta 3) → done/
- 2026-12-09 — LECCIÓN: ninguna
