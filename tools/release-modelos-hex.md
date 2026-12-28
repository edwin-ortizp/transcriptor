Copia de **Cohere Transcribe 2** (GGUF Q8_0) y del **detector de voz de Hex** (Silero VAD v6.2) para usar [Hex](https://github.com/anomalyco/hex) en equipos donde Hugging Face está bloqueado.

- `cohere-transcribe-2.zip.001` y `.002`: el mismo archivo que Hex descarga para "Cohere Transcribe 2", `cohere-transcribe-2.0-Q8_0.gguf` (2.352.361.856 bytes, SHA-256 `5541edf296d1c2eac72aa299d653ad750dc1161c8986e1a3df560c3f1507d9ca`). Licencia Apache-2.0; modelo original de Cohere y Cohere Labs, conversión a GGUF de handy-computer. Va en dos partes porque GitHub no acepta archivos de más de 2 GB.
- `silero-vad-v6.2.zip`: el detector de voz que Hex baja aparte, `silero-vad-v6.2-F32.gguf` (1.241.056 bytes, SHA-256 `0d871a800c420fdd5d1b17a3aea4296d1c39608f0ff4a9295eb76457eb1c88e6`). Licencia MIT; Silero VAD de Silero Team, conversión a GGUF de handy-computer. Sin este archivo, Hex intenta bajarlo de Hugging Face en cada dictado.
- Cada `.zip` trae `LICENSE.txt` y `ORIGEN.md`. Las huellas están en `sha256sums.txt` y `silero-vad-v6.2-sha256sums.txt`. Lo publica el flujo `.github/workflows/modelos-hex.yml` (CHG-025 y CHG-026).

## Instalar en Windows

1. Descarga `cohere-transcribe-2.zip.001`, `cohere-transcribe-2.zip.002` y `silero-vad-v6.2.zip` en la misma carpeta.
2. En esa carpeta, en una ventana de `cmd`, une las dos partes del modelo:
   ```
   copy /b cohere-transcribe-2.zip.001 + cohere-transcribe-2.zip.002 cohere-transcribe-2.zip
   ```
3. (Opcional) Compara la huella con la de `sha256sums.txt`:
   ```
   certutil -hashfile cohere-transcribe-2.zip SHA256
   ```
4. Descomprime los dos `.zip` y copia `cohere-transcribe-2.0-Q8_0.gguf` y `silero-vad-v6.2-F32.gguf`, sin cambiarles el nombre, a `%LOCALAPPDATA%\hex\models\`.
5. Cierra Hex desde la bandeja, ábrelo y elige **Cohere Transcribe 2** en el selector de modelos. La primera vez revisa el archivo antes de usarlo.

Otra opción para el modelo en el paso 4: en el selector de Hex, **Add model file…** y elige el `.gguf`. El detector de voz siempre va en la carpeta.
