# CHG-025 · Publicar modelos para Hex desde GitHub
**Estado:** En verificación
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-28 · **Aprobado:** 2026-12-28 · **Cerrado:** —
**Relacionado:** release `modelos-v1` (modelos de transcriptor); Hex (anomalyco/hex, MIT), que solo usa modelos GGUF.

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: en GitHub, en la pestaña Actions del repo, aparece «Publicar modelo para Hex». Al lanzarlo, GitHub baja Cohere Transcribe 2 de Hugging Face, comprueba que es el archivo correcto y crea la release `modelos-hex-v1` con el modelo en dos partes, su licencia y los pasos para instalarlo en Hex. La app transcriptor no cambia.
- Cómo comprobarlo tú: lanza el flujo, abre la release y baja las dos partes en el computador corporativo. Únelas, copia el modelo a la carpeta de Hex y elige «Cohere Transcribe 2» en Hex.

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
El computador corporativo bloquea Hugging Face y Hex no puede bajar sus modelos. Los `.zip` de `modelos-v1` no le sirven a Hex (son CTranslate2 y ONNX; Hex solo usa GGUF). Este cambio agrega un flujo manual de GitHub Actions que publica en una release el GGUF exacto que Hex descarga para «Cohere Transcribe 2», con su licencia Apache-2.0, sin meterlo en el historial de Git. Las sesiones de Claude no pueden crear releases; el flujo lo hace con el token del propio GitHub.

## 4. Diseño técnico
- **Modelo:** `cohere-transcribe-2.0-Q8_0.gguf` de `handy-computer/cohere-transcribe-2.0-gguf`, revisión `c5ee570b152bafdede71a08da15a10526d889209`, 2.352.361.856 bytes, SHA-256 `5541edf296d1c2eac72aa299d653ad750dc1161c8986e1a3df560c3f1507d9ca`. Son los mismos valores fijados en el catálogo de Hex (`src/transcription/artifacts.rs`, `COHERE_2_ARTIFACT`). Original: Cohere Labs `cohere-transcribe-2.0`, Apache-2.0. En FLEURS español la ficha del GGUF da 2,92 % WER (Q8_0).
- **`tools/empaquetar_modelos_hex.py` (nuevo):** baja la URL fijada (`https://huggingface.co/<repo>/resolve/<revisión>/<archivo>`), comprueba tamaño y SHA-256 y aborta si no coinciden. Arma `cohere-transcribe-2.zip` sin compresión (`ZIP_STORED`, `allowZip64`, igual que `tools/empaquetar_modelos.py`) con la carpeta `cohere-transcribe-2/` y dentro: el `.gguf` con su nombre exacto (Hex lo reconoce por nombre y tamaño), `LICENSE.txt` y `ORIGEN.md`. Lo parte en `cohere-transcribe-2.zip.001` y `.002` de 1.200 MiB como máximo, porque GitHub no acepta adjuntos de más de 2 GiB, y escribe `sha256sums.txt` con el zip entero y cada parte. Solo usa la biblioteca estándar. Los valores del modelo van en un diccionario, para poder sumar otros modelos después.
- **`tools/licencias/apache-2.0.txt` (nuevo):** texto completo de la licencia Apache 2.0, que va como `LICENSE.txt` dentro del zip.
- **`tools/release-modelos-hex.md` (nuevo):** texto de la release con los pasos de instalación en Windows (abajo).
- **`.github/workflows/modelos-hex.yml` (nuevo):** solo `workflow_dispatch`, con la entrada `tag` (por defecto `modelos-hex-v1`), `permissions: contents: write`, en `ubuntu-latest`:
  1. `actions/checkout`.
  2. `python3 tools/empaquetar_modelos_hex.py dist`.
  3. `gh release create "$TAG" dist/cohere-transcribe-2.zip.001 dist/cohere-transcribe-2.zip.002 dist/sha256sums.txt --title "Modelos para Hex v1 (Cohere Transcribe 2)" --notes-file tools/release-modelos-hex.md`, con `GH_TOKEN: ${{ github.token }}`. Si la release ya existe, falla sin tocarla.
- **Pasos de instalación (release y README):** bajar las dos partes a una carpeta; en `cmd`, `copy /b cohere-transcribe-2.zip.001 + cohere-transcribe-2.zip.002 cohere-transcribe-2.zip`; opcional `certutil -hashfile cohere-transcribe-2.zip SHA256` contra `sha256sums.txt`; descomprimir; copiar `cohere-transcribe-2.0-Q8_0.gguf` sin renombrar a `%LOCALAPPDATA%\hex\models\`; en Hex elegir «Cohere Transcribe 2». Alternativa: «Add model file…» en el selector de Hex. Hex comprueba el SHA-256 la primera vez.
- **README:** en «Repositorio y modelos», un párrafo «Modelos para Hex» que enlaza la release `modelos-hex-v1` y aclara que los `.zip` de `modelos-v1` no sirven para Hex.
- **Riesgos:** subir un archivo a `.github/workflows/` exige el permiso `workflow` del token; si GitHub lo rechaza, el usuario lo sube desde su PC. El repo es público: el modelo queda descargable por cualquiera, lo que la licencia Apache-2.0 permite con su texto incluido. El runner necesita unos 7 GB libres (modelo, zip y partes); el script borra el `.gguf` suelto y el zip entero cuando ya no los necesita.
- **No tocar:** la app, `download.py`, `tools/empaquetar_modelos.py`, la release `modelos-v1`.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Un archivo con tamaño o SHA-256 distinto aborta sin crear zip | unitaria | herramienta | `test_empaquetar_modelos_hex.py::test_rechaza_archivo_distinto` |
| El zip trae el modelo con su nombre exacto, `LICENSE.txt` y `ORIGEN.md`, y las partes unidas dan el mismo zip que `sha256sums.txt` | unitaria | herramienta | `test_empaquetar_modelos_hex.py::test_partes_unidas_dan_el_zip` |
| El flujo publica la release con las dos partes y las sumas | manual | GitHub | Actions › Publicar modelo para Hex › Run workflow |
| En el computador corporativo, Hex transcribe con Cohere Transcribe 2 sin contactar Hugging Face | manual | Windows | qa-tester |

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [x] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [x] T1 · Script que baja, verifica, empaqueta y parte el modelo — Resp: developer — Modelo: estandar — Archivos: tools/empaquetar_modelos_hex.py, tools/licencias/apache-2.0.txt, test_empaquetar_modelos_hex.py — Hecho cuando: las dos pruebas pasan
- [x] T2 · Flujo manual de GitHub y texto de la release — Resp: developer — Modelo: estandar — Archivos: .github/workflows/modelos-hex.yml, tools/release-modelos-hex.md — Hecho cuando: el flujo aparece en Actions con «Run workflow»
- [x] T3 · README con la release para Hex y sus pasos — Resp: developer — Modelo: estandar — Archivos: README.md — Hecho cuando: «Repositorio y modelos» enlaza `modelos-hex-v1`
- [x] T4 · Lanzar el flujo y revisar la release — Resp: qa-tester — Hecho cuando: `modelos-hex-v1` tiene las dos partes y `sha256sums.txt`, y la suma del zip unido coincide
- [ ] T5 · Verificar en el computador corporativo: unir, copiar y transcribir en Hex — Resp: qa-tester — Hecho cuando: Hex muestra «Cohere Transcribe 2» instalado y dicta en español

## 8. Bitácora de implementación (developer)
- 2026-12-28 — T1: `tools/empaquetar_modelos_hex.py` (biblioteca estándar) y `tools/licencias/apache-2.0.txt`. Probado con el archivo real: tamaño y SHA-256 coinciden; partes de 1.258.291.200 y 1.094.083.870 bytes; unidas dan el zip de `sha256sums.txt` y el zip se abre sin errores. `python -m unittest test_empaquetar_modelos_hex`: 2 pruebas OK.
- 2026-12-28 — T2: `.github/workflows/modelos-hex.yml` (solo `workflow_dispatch`, `contents: write`) y `tools/release-modelos-hex.md`.
- 2026-12-28 — T3: párrafo «Modelos para Hex» en README, en «Repositorio y modelos».
- 2026-12-28 — T4: el usuario lanzó el flujo (run 52348358705, 18 min, éxito). Release `modelos-hex-v1` con `cohere-transcribe-2.zip.001` (1.258.291.200 B), `.002` (1.094.083.870 B) y `sha256sums.txt`. Descargadas desde GitHub: las sumas coinciden y el `.gguf` dentro del zip unido tiene el SHA-256 de Hex.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-28 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-28 — Origen: pedido del usuario de tener un modelo grande para Hex en el computador corporativo, donde Hugging Face está bloqueado. Eligió Cohere Transcribe 2 (2,35 GB, en dos partes) frente a la versión Nano, y publicarlo con un flujo de GitHub, porque las sesiones de Claude no pueden crear releases. Ya se comprobó desde otra máquina que el archivo fijado coincide en tamaño y SHA-256 con el catálogo de Hex.
- 2026-12-28 — Aprobado por el usuario (Compuerta 2)
- 2026-12-28 — Movido a in-progress/ (En desarrollo)
- 2026-12-28 — Implementación terminada → En verificación
