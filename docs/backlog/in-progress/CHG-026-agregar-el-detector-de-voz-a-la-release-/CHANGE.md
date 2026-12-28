# CHG-026 · Agregar el detector de voz a la release de Hex
**Estado:** En verificación
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-28 · **Aprobado:** 2026-12-28 · **Cerrado:** —
**Relacionado:** CHG-025 (flujo «Publicar modelo para Hex» y release `modelos-hex-v1`).

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: la release `modelos-hex-v1` suma `silero-vad-v6.2.zip` (1,2 MB), el detector de voz de Hex, y sus pasos dicen que se copia junto al modelo. Las partes de Cohere Transcribe 2 que ya están no se tocan ni se vuelven a subir.
- Cómo comprobarlo tú: lanza otra vez «Publicar modelo para Hex» en Actions. Al terminar, la release tiene el nuevo zip y los pasos actualizados.

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
Hex baja aparte, de Hugging Face, su detector de voz Silero VAD (`silero-vad-v6.2-F32.gguf`). Si falta, lo intenta otra vez en cada dictado y en cada parte de una reunión (`src/transcription/speech_detector.rs`), y en el computador corporativo eso hace saltar una alerta de conexión cada vez. Con el modelo instalado a mano desde `modelos-hex-v1`, el detector nunca llega. Este cambio lo agrega a la misma release con su licencia MIT.

## 4. Diseño técnico
- **Archivo:** `silero-vad-v6.2-F32.gguf` de `handy-computer/silero-vad-v6.2-gguf`, revisión `a9b2d61c20ae4ddf3644edb34969e8185a485448`, 1.241.056 bytes, SHA-256 `0d871a800c420fdd5d1b17a3aea4296d1c39608f0ff4a9295eb76457eb1c88e6`. Son los valores de Hex (`SPEECH_DETECTOR_ARTIFACT` en `src/transcription/models.rs`). Hex lo busca en `%LOCALAPPDATA%\hex\models\` por nombre y tamaño. Licencia MIT, Silero Team; conversión a GGUF de handy-computer (su NOTICE: solo reempaqueta los pesos, sin reentrenar).
- **`tools/empaquetar_modelos_hex.py`:** suma la entrada `silero-vad-v6.2` a `MODELS`, con `hex_name` «el detector de voz de Hex». Cada modelo declara su archivo de sumas (`sums`): Cohere sigue con `sha256sums.txt`, que ya está en la release, y el detector usa `silero-vad-v6.2-sha256sums.txt`. El zip solo se parte si pasa de 1.200 MiB; si no, queda entero (`silero-vad-v6.2.zip`). `ORIGEN.md` lleva el texto del NOTICE. `main` acepta varios nombres de modelo.
- **`tools/licencias/silero-vad-mit.txt` (nuevo):** el LICENSE MIT del repositorio de Hugging Face en esa revisión.
- **`.github/workflows/modelos-hex.yml`:** antes de empaquetar, lee los adjuntos de la release con `gh release view "$TAG" --json assets`. Si la release no existe, empaqueta todos los modelos y la crea, como hoy. Si existe, solo empaqueta los modelos cuyo archivo de sumas no está, los sube con `gh release upload "$TAG"` (sin `--clobber`, así nunca reemplaza un adjunto) y actualiza el texto con `gh release edit "$TAG" --notes-file`.
- **Pasos (release y README):** después de copiar el modelo, descomprimir `silero-vad-v6.2.zip` y copiar `silero-vad-v6.2-F32.gguf`, sin cambiarle el nombre, a la misma carpeta; luego cerrar Hex desde la bandeja y abrirlo. Una línea explica que sin ese archivo Hex intenta bajarlo de Hugging Face en cada dictado.
- **No tocar:** las partes de Cohere Transcribe 2 ni su `sha256sums.txt` en la release; la app.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Las pruebas de CHG-025 siguen pasando | regresión | herramienta | `test_empaquetar_modelos_hex.py` |
| Un modelo pequeño queda en un solo `.zip`, sin partes, con su archivo de sumas propio | unitaria | herramienta | `test_empaquetar_modelos_hex.py::test_modelo_pequeno_sin_partes` |
| El detector y su licencia MIT van en el zip | unitaria | herramienta | `test_empaquetar_modelos_hex.py::test_detector_lleva_licencia_mit` |
| Relanzar el flujo agrega solo el detector y deja intactas las partes de Cohere | manual | GitHub | Actions › Publicar modelo para Hex › Run workflow |

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [x] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [x] T1 · El script también empaqueta el detector de voz — Resp: developer — Modelo: estandar — Archivos: tools/empaquetar_modelos_hex.py, tools/licencias/silero-vad-mit.txt, test_empaquetar_modelos_hex.py — Hecho cuando: las pruebas pasan
- [x] T2 · El flujo agrega a la release solo lo que falta y actualiza su texto — Resp: developer — Modelo: estandar — Archivos: .github/workflows/modelos-hex.yml, tools/release-modelos-hex.md — Hecho cuando: el flujo no reemplaza adjuntos que ya existen
- [x] T3 · README con el paso del detector de voz — Resp: developer — Modelo: estandar — Archivos: README.md — Hecho cuando: «Modelos para Hex» nombra `silero-vad-v6.2-F32.gguf`
- [ ] T4 · Relanzar el flujo y revisar la release — Resp: qa-tester — Hecho cuando: `modelos-hex-v1` tiene `silero-vad-v6.2.zip` y su suma coincide, y las partes de Cohere son las mismas
- [ ] T5 · En el computador corporativo, Hex deja de avisar sobre Hugging Face — Resp: qa-tester — Hecho cuando: varios dictados seguidos sin alerta

## 8. Bitácora de implementación (developer)
- 2026-12-28 — T1: entrada `silero-vad-v6.2` en `MODELS`, archivo de sumas por modelo, zip entero si no pasa de 1.200 MiB, `--existentes` para saltar lo que ya está y `dist/assets.txt` con lo que hay que subir. Sin modelos, empaqueta todos. `tools/licencias/silero-vad-mit.txt` es el LICENSE del repositorio de Hugging Face en esa revisión; el NOTICE va en `ORIGEN.md`. Probado con el archivo real: `silero-vad-v6.2.zip` de 1,2 MB, y con la lista de adjuntos actual solo empaqueta el detector. `python -m unittest test_empaquetar_modelos_hex`: 4 pruebas OK.
- 2026-12-28 — T2: el flujo lee los adjuntos con `gh release view`; si la release existe, sube solo lo que falta con `gh release upload` (sin `--clobber`) y actualiza el texto con `gh release edit`. Texto de la release con el detector y su paso.
- 2026-12-28 — T3: README «Modelos para Hex» con el detector de voz.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-28 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-28 — Origen: con Cohere Transcribe 2 instalado desde `modelos-hex-v1`, el usuario reportó que Hex avisa todo el tiempo de la conexión a Hugging Face. La causa es el detector de voz faltante; se le entregó el archivo verificado aparte y pidió agregarlo a la release.
- 2026-12-28 — Aprobado por el usuario (Compuerta 2)
- 2026-12-28 — Movido a in-progress/ (En desarrollo)
- 2026-12-28 — Implementación terminada → En verificación
