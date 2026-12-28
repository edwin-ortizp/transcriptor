Copia de **Cohere Transcribe 2** (GGUF Q8_0) para usarlo en [Hex](https://github.com/anomalyco/hex) en equipos donde Hugging Face está bloqueado.

- Es el mismo archivo que Hex descarga para "Cohere Transcribe 2": `cohere-transcribe-2.0-Q8_0.gguf`, 2.352.361.856 bytes, SHA-256 `5541edf296d1c2eac72aa299d653ad750dc1161c8986e1a3df560c3f1507d9ca`.
- Licencia Apache-2.0. Modelo original de Cohere y Cohere Labs; conversión a GGUF de handy-computer. El `.zip` trae `LICENSE.txt` y `ORIGEN.md`.
- Va en dos partes porque GitHub no acepta archivos de más de 2 GB. Lo publica el flujo `.github/workflows/modelos-hex.yml` (CHG-025).

## Instalar en Windows

1. Descarga `cohere-transcribe-2.zip.001` y `cohere-transcribe-2.zip.002` en la misma carpeta.
2. En esa carpeta, en una ventana de `cmd`, únelas:
   ```
   copy /b cohere-transcribe-2.zip.001 + cohere-transcribe-2.zip.002 cohere-transcribe-2.zip
   ```
3. (Opcional) Compara la huella con la de `sha256sums.txt`:
   ```
   certutil -hashfile cohere-transcribe-2.zip SHA256
   ```
4. Descomprime `cohere-transcribe-2.zip` y copia `cohere-transcribe-2.0-Q8_0.gguf`, sin cambiarle el nombre, a `%LOCALAPPDATA%\hex\models\`.
5. Abre Hex y elige **Cohere Transcribe 2** en el selector de modelos. La primera vez revisa el archivo antes de usarlo.

Otra opción para el paso 4: en el selector de Hex, **Add model file…** y elige el `.gguf`.
