# Transcriptor de reuniones (Whisper local)

Transcribe en vivo el audio que suena en el PC y, opcionalmente, el micrófono. Usa faster-whisper en local, así que el audio no sale del equipo. El análisis de texto mediante API es opcional y está desactivado hasta configurarlo y habilitarlo.

## Uso

```bash
pip install -r requirements.txt
# Solo en equipos con GPU NVIDIA:
pip uninstall -y onnxruntime
pip install -r requirements-gpu.txt

python app.py                  # abre la ventana propia (puerto 8791 o el siguiente libre)
python app.py --browser        # en el navegador
python app.py --download turbo # descarga Whisper large-v3-turbo (~1,5 GB) y sale; también: parakeet
python app.py --cpu            # forzar CPU
python app.py --threads 4      # núcleos a usar en CPU
```

**Modelos:** la app busca primero en la carpeta `modelos/` y luego en las de SpeechPulse (`%LOCALAPPDATA%\SpeechPulse\models`, cuyas DLL de CUDA también aprovecha). Si un modelo no está, aparece en el selector como "(descargar …)": al pulsar "Descargar ahora" en **Ajustes › Modelo e idioma** se baja **una sola vez** a `modelos/` con barra de progreso. Más carpetas: variable `TRANSCRIPTOR_MODELS_DIR`.

## Repositorio y modelos

El repositorio Git contiene el código, la fuente Nunito y los vocabularios globales de español e inglés (~1,5 MB), con sus licencias. El `.gitignore` deja fuera:

| Excluido | Por qué |
|---|---|
| `modelos/` | Pesan 0,6–1,5 GB; GitHub rechaza archivos > 100 MB. Cada equipo los obtiene una vez. |
| `transcripciones/` | Son las conversaciones grabadas: privadas. |
| `settings.json` | Preferencias de cada equipo (IDs de micrófono, etc.). Se crea solo con valores por defecto. |
| `transcriptor.log`, `__pycache__/` | Archivos generados. |

**De dónde salen los modelos** (se descargan de Hugging Face; son las mismas fuentes que usan por defecto las librerías faster-whisper y onnx-asr):

| Modelo | Repositorio que se descarga | Modelo original y licencia |
|---|---|---|
| Whisper large-v3-turbo | [mobiuslabsgmbh/faster-whisper-large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo) — conversión a CTranslate2 de Mobius Labs | OpenAI `whisper-large-v3-turbo`, MIT |
| Parakeet TDT v3 | [istupakov/parakeet-tdt-0.6b-v3-onnx](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx) — conversión a ONNX (int8) | NVIDIA `parakeet-tdt-0.6b-v3`, CC-BY-4.0 |

**Copia en GitHub (si Hugging Face está bloqueado):** los mismos modelos están como `.zip` en la release [`modelos-v1`](https://github.com/edwin-ortizp/transcriptor/releases/tag/modelos-v1) de este repositorio, con su licencia y `ORIGEN.md` dentro (`whisper-large-v3-turbo.zip` ~1,5 GB, `parakeet-tdt-v3.zip` ~640 MB). Se generan con `python tools/empaquetar_modelos.py` a partir de los modelos de SpeechPulse. Los `.zip` no están en el historial de Git: son archivos adjuntos de la release.

**Modelos para Hex:** [Hex](https://github.com/anomalyco/hex) solo usa modelos GGUF, así que los `.zip` de `modelos-v1` no le sirven. La release [`modelos-hex-v1`](https://github.com/edwin-ortizp/transcriptor/releases/tag/modelos-hex-v1) trae **Cohere Transcribe 2** (el mismo `.gguf` que Hex descarga, 2,35 GB, Apache-2.0) en dos partes, porque GitHub no acepta archivos de más de 2 GB, y el **detector de voz** de Hex (`silero-vad-v6.2.zip`, 1,2 MB, MIT). Sin el detector, Hex intenta bajarlo de Hugging Face en cada dictado. La crea, o le suma lo que falte, el flujo manual **Actions › Publicar modelo para Hex** (`.github/workflows/modelos-hex.yml`, que usa `tools/empaquetar_modelos_hex.py`). Para instalarlo en Windows:
1. Baja `cohere-transcribe-2.zip.001`, `.002` y `silero-vad-v6.2.zip` a una carpeta y une las partes en `cmd`: `copy /b cohere-transcribe-2.zip.001 + cohere-transcribe-2.zip.002 cohere-transcribe-2.zip` (la huella está en `sha256sums.txt`; `certutil -hashfile cohere-transcribe-2.zip SHA256`).
2. Descomprime los dos `.zip` y copia `cohere-transcribe-2.0-Q8_0.gguf` y `silero-vad-v6.2-F32.gguf`, sin cambiarles el nombre, a `%LOCALAPPDATA%\hex\models\`.
3. Cierra Hex desde la bandeja, ábrelo y elige **Cohere Transcribe 2** en el selector de modelos (o usa **Add model file…** para el modelo).

**Formas de tener el modelo en un equipo:**
1. **Descarga automática** (`python app.py --download turbo` o el botón en la app): intenta Hugging Face y, si no responde, usa la release de GitHub.
   - **Solo GitHub** (equipos donde Hugging Face está bloqueado): `python app.py --download turbo --source github`, o en **Ajustes › Modelo e idioma** → "Descargar modelos desde" → "Solo GitHub" (queda guardado). Así la app **nunca** contacta Hugging Face: ni para descargar ni las librerías por su cuenta (`HF_HUB_OFFLINE=1`). Con un modelo ya instalado y el análisis mediante API desactivado, la transcripción no necesita conexiones de red.
2. **Importar un .zip** bajado a mano desde la release (con el navegador): **Ajustes › Modelo e idioma** → "Importar modelo (.zip)…" o `python app.py --import whisper-large-v3-turbo.zip`.
3. **Copiar la carpeta** de un modelo a `modelos/` (p. ej. `multi_turbo` de SpeechPulse).
4. **Tener SpeechPulse instalado.**

En **Ajustes › Modelo e idioma**, debajo del modelo, se ve de dónde viene el elegido.

## Actualizar

1. **Sal** de la app desde el icono de la bandeja (cerrar las ventanas no basta: sigue funcionando con el código anterior).
2. `git pull`
3. `pip install -r requirements.txt` (solo instala algo si cambió; no hace daño repetirlo).
4. Abre la app de nuevo (`transcriptor.bat`).

Si haces `git pull` con la app abierta, la ventana principal y el widget muestran «Se actualizó la app · Sal desde la bandeja y vuelve a abrirla»: hasta entonces algunas secciones pueden fallar, porque el servidor sigue con el código viejo. Las ventanas ya no guardan scripts viejos en caché.

## Instalar en un portátil (sin GPU ni SpeechPulse)

1. Instala Python 3.11 o superior y `git clone` del repositorio (trae solo el código).
2. En la carpeta: `pip install -r requirements.txt` (no instales `requirements-gpu.txt`).
3. Consigue el modelo **una vez**, de cualquiera de estas formas:
   - `python app.py --download turbo` (~1,5 GB), o
   - abre la app, elige "Whisper large-v3-turbo (descargar …)" y pulsa Iniciar, o
   - **sin internet:** copia la carpeta `%LOCALAPPDATA%\SpeechPulse\models\multi_turbo` del PC a `transcriptor\modelos\multi_turbo` en el portátil (USB o Sync). Se detecta sola.
4. Abre `transcriptor.bat`. En **Ajustes › Modelo e idioma** → "Uso del procesador" eliges cuántos núcleos usa (Ligero por defecto).

Para tener un respaldo rápido: `python app.py --download parakeet` (~640 MB).

Las transcripciones se guardan en `transcripciones/AAAA-MM-DD_HHMMSS-<título>.md` (el título se edita en la cabecera de la ventana), una línea por fragmento:

```
[00:12:34] [Otros] texto de la persona remota
[00:12:41] [Yo] mi respuesta
```

**Ventana:** widget sin marco que se arrastra desde la cabecera o el título (doble clic en el título para renombrarlo). La cabecera solo muestra el título, las fuentes YO/OT, el **ojo** (un clic oculta el contenido y otro lo muestra), **⋯**, — y ✕. El menú ⋯ reúne Abrir reuniones, Copiar texto, Abrir .txt, **Fijar encima** (la deja siempre encima) y **Ajustes…**, que abre Ajustes en la ventana principal; se maneja con el teclado (↑/↓, Inicio, Fin, Esc). Abajo, Iniciar/Pausar es el único botón relleno; Terminar es secundario, y cada fuente se ilumina por dentro con su nivel de audio. En modo discreto (320×64) solo quedan el estado, el ojo «Mostrar contenido», Terminar y el botón principal. — minimiza y ✕ oculta el widget: sin reunión libera el audio; durante una reunión **la grabación sigue** y la bandeja lo indica con un punto rojo y «Terminar reunión» en su menú. La aplicación permanece en la bandeja. Desde allí puedes volver a abrirla, dictar o elegir Salir. Una tercera ventana, el aviso de dictado, solo aparece mientras dictas. **Sugerencia de llamada:** cuando Teams, Zoom, Webex, Slack, Discord o una llamada de Meet en el navegador usan el micrófono unos segundos, aparece abajo a la derecha una ventanita «Llamada de Teams detectada · ¿Grabar y transcribir la reunión?» con **Grabar**, **Ahora no** y **No sugerir para Teams**; no toma el foco y se oculta sola a los 30 s. Grabar inicia la reunión con el título «Llamada de Teams»; cuando la app suelta el micrófono 30 s, pregunta si terminas la reunión (nunca termina sola). Se detecta leyendo, cada 2,5 s, la lista de apps que usan el micrófono que Windows guarda para su icono de privacidad: no escucha audio, no usa red ni guarda títulos de ventanas. Se apaga en **Ajustes › Captura y audio**, donde también se quitan las apps excluidas. Sobre los botones, una línea diminuta y gris muestra el micrófono y el modelo en uso, por ejemplo «🎙 Logitech BRIO · Whisper large-v3-turbo». Se oculta en modo discreto y en ventanas muy bajas. El modelo y el idioma se eligen en **Ajustes › Modelo e idioma**: quedan guardados al momento, el widget inicia con ellos y el dictado usa el mismo modelo. Si el modelo guardado aún no está descargado, el widget muestra «Falta el modelo» con su tamaño y el botón **Descargar modelo**, con la barra de progreso; Iniciar se habilita al terminar. Tu micrófono («YO») viene encendido por defecto. La primera vez que abres la app, la ventana principal muestra una **Bienvenida** de una pantalla: modelo, micrófono y atajo de dictado (todo cambia después en Ajustes). Los círculos YO/OT se iluminan cuando cada fuente habla. Tipografía Nunito incluida en `static/fonts` (licencia OFL). Sin consola: doble clic en `transcriptor.bat`.

**Fuentes en el pie, siempre a la mano y cambiables en caliente:** 🎙 enciende/apaga el micrófono (tachado = apagado) y su ▾ elige cuál; 🔊 hace lo mismo con la salida de audio capturada (Otros). Se pueden cambiar en plena grabación sin reiniciar: las horas siguen continuas y el .md anota el cambio (`[00:12:03] — micrófono: Logitech BRIO —`).

**Ajustes:** todos están en la sección **Ajustes** de la ventana principal, en una sola página con grupos: Captura y audio, Modelo e idioma, Dictado, Análisis, Privacidad y Diagnóstico (`#/ajustes/<grupo>`: `captura`, `modelo`, `dictado`, `analisis`, `privacidad`, `diagnostico`). Cada cambio se guarda al hacerlo; las rutas (carpeta, diccionario) y los días se guardan al pulsar Enter o salir del campo. Solo Análisis tiene **Guardar**, porque lleva la clave. **Privacidad** reúne el modo discreto y los insights en vivo de las sesiones nuevas (Apagado, Solo local o Local + IA, que envía fragmentos al proveedor del análisis). Durante una reunión, el modelo, el idioma y el uso del procesador no se pueden cambiar. **Captura y audio** incluye la transparencia del widget (30–100 %, se aplica al instante mientras mueves el control) y «Opaca al pasar el mouse»; solo aparecen con la ventana nativa. El widget no repite ningún ajuste. Todo se recuerda en `settings.json`. Una selección explícita nunca cambia al dispositivo predeterminado si desaparece; la opción «Predeterminado de Windows» sí resuelve el predeterminado actual.

## Dictado

Además de grabar reuniones, puedes dictar en cualquier aplicación sin abrir el Transcriptor (debe estar abierto, aunque sea en la bandeja):

1. Pulsa **Ctrl+D**: empieza a grabar el micrófono elegido y aparece abajo un aviso pequeño que no le quita el foco a la aplicación donde escribes. Muestra «Dictando 0:12 · Esc cancela», unas barras que se mueven con tu voz, el micrófono y el modelo con que se transcribe y, en gris, una vista previa de lo que se va entendiendo. Si pasan 3 segundos sin sonido avisa «No llega sonido de {micrófono}. ¿Es el correcto?». La vista previa sigue la regla del texto en vivo de las reuniones: con Whisper en CPU no aparece (el aviso lo dice) y el texto que se pega siempre se transcribe completo al terminar.
2. Habla. Puedes cambiar de ventana con Alt+Tab o el mouse: la grabación sigue.
3. Pulsa **Ctrl+D** otra vez: se transcribe con el mismo modelo local, el vocabulario y los reemplazos de las sesiones, y el texto se pega en la ventana que tengas activa **en ese momento**. También queda en el portapapeles.

- **Esc** cancela mientras grabas (solo entonces; el resto del tiempo Esc funciona normal en las demás apps).
- **Ctrl+Alt+V** vuelve a pegar el último dictado.
- **Dictados** (barra lateral de la ventana principal) guarda el historial: a la izquierda la lista por día (Hoy, Ayer, fecha) con búsqueda que no distingue mayúsculas ni tildes; a la derecha el dictado elegido completo, su audio y sus datos (duración, micrófono, modelo, idioma y dónde se pegó; «—» si un dictado viejo no lo guardó). **Copiar** lo pone en el portapapeles y el menú ⋯ ofrece **Volver a transcribir** con el modelo actual (no pega nada; solo actualiza el texto), **Crear reemplazo…** (ver «Siempre escribir como…») y **Borrar…** (va a la Papelera con su audio). Cada dictado tiene su dirección `#/dictados/<id>`; un dictado nuevo aparece arriba sin recargar. En modo discreto la sección queda tapada. Cada dictado es un `.json` en `<carpeta de guardado>/dictados/` con su audio al lado.
- **Audio de los dictados:** se escribe en WAV antes de transcribir, así que si el motor falla el dictado queda como «Sin transcribir» con su audio y puedes reintentar. Al terminar se convierte a Opus mono de 16 kbps (≈ 120 KB por minuto, cifra calculada) con la misma verificación de las sesiones: el WAV solo se borra si el Opus es válido; si no, se conserva y se reintenta al abrir la app.
- **Conservar el audio** (menú «Audio: 30 días» en la cabecera de Dictados, o en **Ajustes › Dictado**; 30 días por defecto): pasado ese tiempo se borra el audio y el texto se queda. Se aplica al abrir la app y cada hora. Con 0 no se guarda audio de los dictados que salen bien.
- **Ajustes › Dictado** (también desde Dictados → ⋯ → «Ajustes de dictado…»; Atrás vuelve a Dictados): atajo (haz clic en el campo y pulsa la combinación; se guarda al soltarla), «Pegar en el cursor» o «Solo copiar», sonidos, idioma y activar/desactivar.

Límites:
- **Ctrl+D se reserva para el Transcriptor** mientras esté abierto: deja de llegar a otras aplicaciones (marcador en el navegador, borrar en Outlook, rellenar hacia abajo en Excel). Si te estorba, cámbialo en los ajustes. Si otra aplicación ya registró el atajo, aparece «El atajo … está en uso por otra aplicación».
- Si la ventana activa es una aplicación abierta como administrador, o el propio Transcriptor, Windows no permite pegar: el texto queda copiado y el aviso dice «Copiado; pega con Ctrl+V».
- El dictado reemplaza lo que hubiera en el portapapeles.
- Un dictado dura como máximo 10 minutos; al llegar al límite se termina y transcribe solo.
- Puedes dictar con una reunión grabando: no la interrumpe ni aparece en su transcripción (comparten el modelo, así que el dictado espera su turno).
- El texto aparece al terminar, no mientras hablas. En CPU, Parakeet responde más rápido que Whisper.
- Las pausas no gastan GPU ni CPU: la vista previa solo se recalcula cuando dijiste algo nuevo, y con Parakeet los silencios largos se recortan antes de transcribir (Whisper ya lo hacía). Usa el mismo detector de voz que las reuniones; si apagas «Detectar voz antes de transcribir» en **Ajustes › Captura y audio**, solo se omite el silencio absoluto en la vista previa.
- Solo en Windows; los atajos y el pegado usan funciones del sistema, sin instalar nada más.

`GET /dictations?q=`, `DELETE /dictations/{id}`, `GET /dictations/{id}/audio`, `POST /dictations/{id}/retranscribe`, `GET/POST /dictation-settings` y `POST /dictation/toggle`; los eventos `{"type":"dictation"}` llegan por `/ws`.

## Recuperación y ahorro de recursos

Las fuentes «Yo» y «Otros» se supervisan de forma independiente. Si una captura termina con error, la otra continúa y aparece **Reconectando** en la fuente afectada. Se reintenta el mismo dispositivo después de 1, 2, 5 y luego cada 10 segundos, hasta recuperarlo o hasta pausar, terminar, apagar o cambiar esa fuente. No se abre otra captura mientras la anterior siga cerrándose. Los errores comunicados por el controlador permiten detectar una desconexión; un controlador que entregue ceros sin error no se interpreta automáticamente como desconectado.

Una selección explícita ausente tampoco se sustituye al iniciar. Puedes elegir otro dispositivo desde su flecha; la lista se actualiza al abrirla. **Predeterminado de Windows** permite utilizar el dispositivo que Windows tenga configurado en ese momento. La sesión registra la interrupción y su duración en notas y en `source_gaps` de `session.json`. Ese intervalo es audio **no capturado**, no silencio observado. Si existe respaldo WAV, sus canales mantienen la línea temporal con relleno de ceros: las notas y `source_gaps` distinguen el hueco de un silencio real. El respaldo conserva el audio anterior al fallo y la voz capturada tras recuperarse.

Un error identificado de CUDA/cuDNN/cuBLAS durante la inferencia cambia al mismo modelo en CPU y reintenta una sola vez el bloque final afectado. El resto del proceso permanece en CPU; reiniciar la aplicación permite volver a intentar GPU. Se conservan contexto y reemplazos, se ajustan los bloques y se desactiva el provisional cuando el motor CPU lo necesita. Los errores ajenos a CUDA no provocan este cambio. Un bloque que tampoco pueda transcribirse en CPU queda señalado con sus tiempos; la aplicación continúa con los siguientes y conserva el respaldo si estaba habilitado.

En **Ajustes** («Detectar voz antes de transcribir» en Captura y audio, «Liberar modelos sin uso» en Modelo e idioma), ambas opciones están activadas por defecto, incluso en configuraciones anteriores que todavía no tengan estas claves:

- **Detectar voz antes de transcribir:** utiliza Silero ONNX incluido en `faster-whisper`, en CPU y sin descargas adicionales. Solo descarta bloques donde no detecta voz; los demás llegan íntegros al motor. Se aplica al comenzar la próxima sesión, sin recortar el respaldo ni cambiar tiempos. Si el detector falla, se avisa y continúa la transcripción habitual. Whisper no ejecuta un segundo filtro VAD cuando la detección previa funciona; al desactivarla o fallar, conserva su filtro interno anterior. La detección de voz puede equivocarse: se puede desactivar si una muestra de voz o un entorno no funcionan bien.
- **Liberar modelos tras 10 minutos sin uso:** libera los motores de transcripción entre sesiones, una vez procesado todo el audio. No libera durante una sesión pausada ni durante una carga o inferencia. La próxima sesión muestra **Cargando modelo**. Desactivarla conserva el modelo preparado; no carga uno que ya se hubiera liberado. El detector pequeño de Silero puede permanecer en la caché de la biblioteca.

`GET/POST /settings` incorpora `speech_detection` y `unload_models_when_idle`. `/sources` y los eventos `sources` conservan sus campos anteriores y añaden por fuente `health` (`idle`, `healthy`, `reconnecting` o `disabled`), `error` y `effective_id`.

## Comparar modelos con muestras propias

La herramienta es local e independiente de las sesiones: no abre micrófonos, no carga preferencias ni reemplazos, no busca conversaciones y no descarga modelos. Elige únicamente archivos de prueba que quieras comparar. El manifiesto de ejemplo está en `tools/benchmark.example.json`; ajusta los IDs a los modelos instalados y las rutas a tus muestras. Cada muestra contiene `audio` y `reference`, o `reference_file` para leer una referencia UTF-8. Las rutas relativas se resuelven desde el manifiesto.

```powershell
python tools/benchmark_transcription.py C:/pruebas/manifest.json --device cpu --vad both --threads 4 --output C:/pruebas/comparacion-cpu
python tools/benchmark_transcription.py C:/pruebas/manifest.json --device cuda --vad on --output C:/pruebas/comparacion-cuda
```

Admite WAV PCM de 16 bits, mono o estéreo, a 16 o 48 kHz; rechaza archivos vacíos, incompletos o de otro formato. Utiliza la misma conversión a mono/16 kHz de la captura. Los bloques de comparación duran hasta 12 segundos en todos los modelos; no reproducen exactamente la segmentación variable de una reunión.

Cada combinación modelo/VAD corre secuencialmente en un proceso nuevo, con una pasada de calentamiento por muestra y tres repeticiones medidas. `auto` elige CUDA si está disponible, pero una vez elegido el dispositivo no permite cambiar silenciosamente a CPU. `cuda` falla expresamente si el motor no puede usarlo. Un proceso dispone de hasta 10 minutos; el error de una combinación no impide ejecutar las demás. La salida termina con código 1 si hubo errores, o 2 si la entrada es inválida.

Genera `.json` y `.csv` sin sobrescribir archivos existentes. Incluye referencia, texto reconocido, WER/CER como proporciones (0 = sin errores), tiempos, factor de tiempo real (RTF = tiempo de inferencia/duración), tiempo de carga y pico RAM del proceso completo, **no VRAM**. El JSON añade los tres textos y tiempos, versiones, PID, modelo, idioma y configuración. El texto principal y sus métricas corresponden a la repetición con tiempo mediano. Normaliza Unicode NFC, mayúsculas, puntuación y símbolos, conservando acentos; CER excluye espacios. Una referencia vacía con texto reconocido tiene tasas indefinidas (`null`) y conserva los conteos de errores.

`--vad on/off/both` compara la detección previa de la aplicación. En Whisper, `off` conserva el VAD interno previo, y el resultado lo identifica con `whisper_internal_vad`; no significa desactivar todos sus filtros. Las mediciones incluyen detección e inferencia, pero excluyen carga y lectura/conversión del WAV. Un corpus representativo debería incluir español conversacional, nombres técnicos, ruido, respuestas breves y referencias revisadas antes de elegir un modelo.

**Validación inicial (2026-11-02):** muestras sintéticas locales generadas con Windows System.Speech, voz Microsoft Helena Desktop (es-ES), PCM mono de 48 kHz. Texto de prueba: «Hola. Esta es una prueba de voz.» y respuesta breve «Sí.». Silero detectó ambas también con amplitud multiplicada por 0,1 y 0,03; silencio digital y ruido gaussiano leve se probaron por separado. Whisper Turbo y Parakeet completaron comparaciones reales en CPU (detección previa on/off) y CUDA (on), en procesos separados y con salidas JSON/CSV. Estas muestras verifican el funcionamiento, no demuestran precisión general en reuniones. Las desconexiones, el fallo CUDA y la concurrencia se comprueban con dobles de prueba; queda pendiente observar desconexión/reconexión y fallo GPU físicos.

## Vocabulario y reemplazos

**Diccionario** es una sección de la ventana principal. Su cabecera tiene un selector con tres vistas: **Vocabulario**, **Reemplazos** y **Del sistema**, cada una con su dirección (`#/diccionario/vocabulario`, `…/reemplazos`, `…/sistema`). Las direcciones anteriores siguen funcionando: `…/terminos` abre Vocabulario, `…/mappings` abre Reemplazos y `…/reglas` lleva a **Ajustes › Análisis**, donde ahora están las **Reglas de insights**.

- **Vocabulario:** nombres, siglas y palabras que el modelo debe reconocer. Whisper los recibe como pistas al transcribir reuniones y dictados, y la revisión de palabras sospechosas no los marca. Se guardan en `%LOCALAPPDATA%\Transcriptor\terms.tsv`, fuera del repo, una palabra por línea en UTF-8, con revisión del archivo, respaldos y guardado seguro. Debajo, **Desde un reemplazo** muestra los destinos de tus reemplazos que empiezan con mayúscula (por ejemplo `Siigo`): también llegan al modelo y se editan en Reemplazos. Parakeet no usa el vocabulario; con ese modelo un aviso lo indica, y la revisión sí lo usa. Las pistas se limitan a 200 caracteres, con tus palabras primero.
- **Reemplazos:** cuando se transcriba lo de la izquierda, se escribe lo de la derecha, como `si go` → `Siigo`. Se aplican a reuniones y dictados nuevos; para una reunión anterior usa **Reaplicar reemplazos** en su detalle. Puedes buscar, agregar, editar y eliminar; ver el archivo de cada uno y probar texto con los reemplazos guardados. Un destino vacío elimina la coincidencia. La fila **Archivos de reemplazos** (ruta, **Examinar…** y **Editar**) está en esta vista.
- **Del sistema:** vocabulario general de español e inglés, más el glosario de términos propios. Permite buscar y paginar entradas, consultar su origen, versión y número de términos. Es de solo lectura: los cambios se realizan en el repo. Los datos Hunspell y sus licencias están en `dictionaries/`, con commit y checksums en `sources.json`; no se descargan durante el uso. Se muestran entradas de referencia, sin expandir afijos ni afirmar que todas las formas derivadas o variantes regionales estén incluidas. El glosario propio comienza vacío y su formato está documentado en `dictionaries/README.md`.

**Siempre escribir como…** Al seleccionar una palabra o frase en la transcripción de una reunión o en un dictado aparece este botón. Escribe la forma correcta y pulsa **Guardar**: queda un reemplazo nuevo. En una reunión se ofrece además **Ver cambios**, que abre la vista previa de «Reaplicar reemplazos» para esa reunión. En un dictado se ofrece **Aplicar**, que corrige el texto guardado de ese dictado con tus reemplazos (el audio no cambia). Sin seleccionar nada, en el dictado usa ⋯ → **Crear reemplazo…** y escribe la palabra tal como se transcribió.

Se conservan los TSV existentes, con formato `origen\tdestino\tword|any\tcase|nocase`. `word` compara una palabra o frase completa, `any` cualquier parte; `case` distingue mayúsculas y `nocase` las ignora. Se admiten las variantes antiguas de dos o tres columnas, con `word` y `nocase` como valores por defecto. Se preserva la prioridad actual de grupos y de reglas largas.

La selección mantiene esta prioridad: `--dict ruta.tsv` > variable `TRANSCRIPTOR_DICT` > la ruta elegida en Reemplazos > el predeterminado. El predeterminado es tu archivo personal `%LOCALAPPDATA%\Transcriptor\mappings.tsv`, que se crea al agregar el primer reemplazo, más `~/Sync/android-apps-backups/dictate-keyboard/dictate_mappings-tcl.tsv` solo si existe en el equipo (no se traslada). Varios archivos se separan con `;`. El gestor muestra la configuración efectiva y exige elegir dónde agregar si hay varios archivos editables. Una ruta elegida no sustituye un `--dict` o variable de entorno activos, y los vocabularios de `dictionaries/` están protegidos contra escritura.

Antes de modificar un TSV existente se crea a su lado un respaldo con sufijo `.bak-<fecha>-<id>`. Se conservan comentarios, líneas vacías, BOM UTF-8, saltos de línea y el orden de las reglas. Las líneas malformadas se muestran como avisos, se ignoran al aplicar correcciones y no se eliminan al editar otras filas. Se rechazan campos vacíos en el origen, tabulaciones o saltos de línea dentro de los campos y nuevas combinaciones duplicadas de origen, coincidencia y tratamiento de mayúsculas.

El guardado comprueba la revisión del archivo y utiliza un temporal y reemplazo atómico. Si otro programa cambia el TSV, no se sobrescribe silenciosamente: el formulario conserva el borrador y **Recargar** permite revisar el estado actual. Si la regla original sigue siendo identificable, se puede guardar el borrador sobre esa regla; si cambió o desapareció, hay que reabrirla o elegir explícitamente usar el borrador como una regla nueva.

**Los cambios afectan a las próximas grabaciones.** Cada sesión fija sus reglas y las palabras de orientación de Whisper al iniciar. Editar reemplazos no altera una grabación en curso ni reescribe transcripciones anteriores. **Probar texto** usa las reglas actualmente guardadas y no ejecuta el motor de transcripción.

La gestión de vocabulario y reemplazos no utiliza la API ni modifica automáticamente las transcripciones. La búsqueda local de términos no reconocidos se describe a continuación.

## Palabras sospechosas

En el detalle de una sesión hay una cuarta pestaña: **Palabras sospechosas**. Pulsa **Buscar palabras** para revisar una sesión terminada; también funciona con sesiones anteriores y TXT antiguos. Abrir la pestaña, terminar una grabación o cambiar un diccionario no inicia la búsqueda automáticamente.

La búsqueda es local, sin llamadas a la API. Compara el texto guardado con español e inglés mediante `spylls` y sus reglas Hunspell (`.dic` y `.aff`), el glosario del repo, el vocabulario y las coincidencias de los reemplazos efectivos. Reconoce formas derivadas como plurales y conjugaciones. Una frase conocida no hace válidas sus palabras sueltas fuera de esa frase. Los reemplazos respetan sus opciones de coincidencia y mayúsculas.

Se agrupan términos equivalentes en Unicode y mayúsculas, conservando acentos y variantes para mostrarlos. Se excluyen números puros, enlaces con esquema (como `https://` o `ftp://`) o prefijo `www.` y correos. Se conservan términos técnicos con letras y números, guiones y apóstrofos internos. Los resultados muestran frecuencia, variantes y contextos con tiempos; se ordenan por frecuencia y permiten filtrar, buscar y paginar. Pulsar un contexto lleva al bloque transcrito y posiciona el audio si está disponible, respetando el bloqueo durante otra captura del equipo.

«Sospechosa» significa **término no reconocido**, no un error confirmado. Los nombres, siglas y vocabulario especializado pueden necesitar aceptación manual. Una palabra válida usada equivocadamente en una frase puede pasar inadvertida: esta revisión no comprueba el significado de la conversación ni la certeza acústica del motor.

Acciones por término:

- **Agregar al vocabulario:** sumarlo al Vocabulario para todas tus reuniones; no modifica el repo ni crea un reemplazo. Se retira de los pendientes de esta sesión.
- **Ignorar en esta reunión:** retirarlo solo de los pendientes de esa sesión, con opción **Deshacer ignorar**. Puede volver a aparecer en otras reuniones.
- **Crear reemplazo:** abrir el editor de Reemplazos con el origen precargado. Debes indicar y guardar el destino expresamente; el reemplazo afecta a próximas grabaciones, sin reescribir esta transcripción. Solo se registra como atendido si la regla cubre todas las variantes del término en la sesión.

Los filtros **Pendientes** y **Revisadas** conservan las decisiones al reabrir la aplicación. Los términos aceptados se gestionan en **Diccionario → Vocabulario** («Ver vocabulario»). Si eliminas uno o retiras un reemplazo, puede volver a aparecer al buscar nuevamente. Las decisiones de ignorar permanecen propias de la reunión.

Los resultados y decisiones se guardan en `review.json` dentro de la carpeta `.session`; para un TXT antiguo, en un archivo vecino `.review.json`. No se modifican el TXT, el manifiesto ni el análisis. Si cambian el texto, los vocabularios o los reemplazos, aparece **Resultados desactualizados**; debes pulsar Buscar palabras para recalcular. Una búsqueda fallida conserva los resultados anteriores y muestra el error.

La búsqueda trabaja fuera de la interfaz y puede ejecutarse para una reunión anterior mientras el widget captura otra. La discreción también oculta esta pestaña y el vocabulario personal.

## Texto en vivo

Mientras alguien habla, la frase en curso se retranscribe cada ~0,6 s y se muestra en gris con un cursor (texto provisional). Al detectar una pausa, se reemplaza por la versión final: mejor contexto, diccionario aplicado y es la única que se guarda en el .md. Se activa o desactiva en **Ajustes › Captura y audio** → "Texto en vivo". Si el motor va lento (p. ej. Whisper en CPU), el provisional se pausa solo para no retrasar los finales.

## Whisper vs Parakeet

| | Whisper (large-v3-turbo) | Parakeet TDT v3 |
|---|---|---|
| Retraso | ~8–12 s | ~2–4 s |
| Idioma | se elige en la UI | autodetecta (25 idiomas europeos) |
| Precisión en español | la mejor | un poco menor |

El Parakeet de SpeechPulse (`models\parakeet_tdt`) se carga directo con `onnx-asr`; sin SpeechPulse se descarga de Hugging Face.

## Requisitos y equipos sin GPU

Medido en el PC de desarrollo forzando CPU (int8):

| Modelo | Núcleos | Velocidad | RAM |
|---|---|---|---|
| Whisper large-v3-turbo, bloques largos (~24 s) | 3 | ~2× tiempo real | ~1,9 GB |
| Whisper large-v3-turbo, bloques cortos (3–12 s) | 4 | ~1× (no alcanza) | ~1,9 GB |
| Parakeet TDT v3 | 4 | 14× tiempo real | ~0,8 GB |
| Parakeet TDT v3 | 2 | 10× tiempo real | ~0,8 GB |

Whisper siempre procesa una ventana de 30 s: en CPU tarda casi lo mismo con 3 s que con 24 s de audio. Por eso, **sin GPU, Whisper usa bloques largos (15–28 s) y no muestra texto en vivo**: así rinde ~2× tiempo real. El texto aparece por bloques, con unos 20–40 s de retraso; si se acumula trabajo, el estado muestra "con atraso" y se recupera en las pausas. Al terminar o cerrar, la app sigue hasta transcribir todo lo pendiente; si un bloque falla, lo señala expresamente en las notas.

Un portátil de hace varios años puede ser 2–3× más lento que el PC de las mediciones: con Turbo puede ir justo; sube "Uso del procesador" a Equilibrado o Máximo si se atrasa, o usa Parakeet, que va sobrado.

**Mínimo recomendado sin GPU:** CPU de 4 núcleos con AVX2 (Intel Core 6.ª gen. / Ryzen o posterior), **8 GB de RAM** para Turbo (Parakeet funciona con menos) y ~3 GB de disco.

**Para no trabar el equipo:** la app siempre corre con prioridad "por debajo de lo normal" (Windows atiende primero a Teams, navegador, etc.). Sin GPU usa por defecto la mitad de los núcleos (**Ajustes › Modelo e idioma** → "Uso del procesador": Ligero / Equilibrado / Máximo, o `--threads N`). En las pruebas: Turbo en CPU ~20 % del procesador de media; Parakeet ~9 %.

## Notas
- **[Otros]** es todo lo que suena por la salida elegida (Teams, Meet, Zoom…). **[Yo]** es el micrófono elegido.
- Con el micrófono activo, usa audífonos; si no, el mic capta a los demás y el texto sale duplicado.
- No distingue entre las distintas personas remotas: todas quedan como [Otros].

## Carpeta de guardado y sesiones

En **Ajustes › Captura y audio** → **Carpeta de transcripciones** puedes escribir una ruta o usar **Examinar…** en la ventana nativa. Al pulsar Enter o salir del campo se comprueba que se pueda escribir y se guarda; si no se puede, la fila dice por qué y se conserva la anterior. **Restablecer** vuelve a `transcripciones/`. En navegador se introduce la ruta manualmente. **Abrir** abre el destino configurado. Los cambios se aplican a la siguiente sesión: nunca trasladan el archivo actual.

- **Iniciar** crea un Markdown exclusivo. Si el nombre ya existe, añade un número sin sobrescribirlo.
- **Pausar** detiene la captura y procesa lo pendiente. Después, **Reanudar** continúa en el mismo Markdown; las marcas de tiempo excluyen la pausa. Ambas acciones quedan anotadas.
- **Terminar** procesa todo el audio pendiente y cierra el Markdown, también si estabas en pausa.
- **Nueva sesión** limpia la pantalla y restablece el título a «Reunión». Pulsa **Iniciar** para grabar en otro archivo sin cerrar el programa. El archivo anterior se conserva.

Durante el procesamiento se muestra «Pausando…» o «Terminando…» y se bloquean las acciones incompatibles. Modelo, idioma y uso del procesador se mantienen hasta terminar. La sesión finalizada permanece visible y se puede copiar o abrir su Markdown; las sesiones nuevas también se pueden reabrir desde su archivo `session.json` (ver abajo).

## Widget y gestor de sesiones

La aplicación tiene dos ventanas independientes:

- **Widget:** texto en vivo, fuentes, pausa/reanudación, terminar, marcar momento, modo discreto y acceso a la ventana principal (abre **Reuniones**). Mantiene sus ajustes locales de captura. Abrir o analizar otra conversación no modifica la grabación activa.
- **Ventana principal** (1100 × 760): una barra lateral con **Reuniones**, **Dictados**, **Diccionario** y **Ajustes**, y en su pie **Modo discreto** y **Mostrar widget**. Por debajo de 850 px de ancho la barra muestra solo iconos.
  - **Reuniones** lista las sesiones agrupadas por día (Hoy, Ayer, fecha), con búsqueda en el título y en el texto (las coincidencias del texto muestran el fragmento con la palabra resaltada), ↻ para actualizar y ⋯ → **Abrir archivo…**. La lista se recorre con ↑/↓, Inicio y Fin; Enter abre.
  - El detalle muestra fecha, hora, duración y estado, el título con un lápiz para renombrarlo y el menú ⋯ con **Renombrar…**, **Guardar como…** (Word .docx, Markdown .md o texto .txt; en el navegador se descarga), **Abrir carpeta**, **Abrir con la app predeterminada** y **Eliminar…**, y las pestañas **Transcripción**, **Marcadores**, **Análisis**, **Insights** y **Palabras sospechosas**.
  - Al terminar una reunión que conserva el título «Reunión», el widget pregunta su nombre; **Omitir** la deja como está.
  - Mientras se graba, la cabecera muestra el estado, el tiempo y el título de la reunión, con **Pausar/Reanudar** y **Terminar** (pide confirmación). Si no se graba, ofrece **Preparar sesión**.
  - Cada vista tiene su dirección: `#/reuniones/<id>/analisis`, `#/dictados/<id>`, `#/diccionario/reemplazos`, `#/ajustes`… Las cuatro son secciones; en modo discreto la tapa «Contenido oculto» cubre la que esté abierta.
  - En navegador se abre `/manager` en una pestaña con nombre para reutilizarla.

El listado consulta la carpeta configurada y las sesiones abiertas explícitamente. Mantiene compatibilidad con transcripciones TXT anteriores y Markdown sin manifiesto, sin audio ni contexto; interpreta sus marcas temporales cuando existen. Los manifiestos incompatibles y archivos ausentes generan avisos. No se migran ni reescriben conversaciones al listarlas o abrirlas.

### Preparar la próxima sesión

Desde el gestor, **Preparar sesión** permite establecer título, contexto, respaldo y formato de análisis, elegir las fuentes y comprobar el audio. Guarda la preparación e inicia desde el widget; preparar cada reunión no es obligatorio.

- **Probar audio:** muestra nombres, niveles y estados independientes (señal, silencio, apagado o error). El silencio no es un fallo. No carga modelos, transcribe ni guarda audio. Se detiene al cerrar la preparación, cambiar una fuente o iniciar, y termina automáticamente después de un minuto.
- **Contexto:** hasta 2.000 caracteres. El texto que exceda el límite permanece visible y bloquea el guardado. Whisper lo recibe junto con el contexto reciente y conserva las palabras del diccionario; Parakeet lo guarda como referencia. Se fija al iniciar, se consume una sola vez y no se añade como intervención al Markdown. Se puede consultar en el detalle de la sesión.
- **Guardar respaldo:** desactivado inicialmente; recuerda la última elección. Guarda las fuentes habilitadas, incluidos los silencios y excluyendo pausas. No se puede cambiar durante la grabación.
- **Formato:** Reunión, Entrevista o Clase. Empieza en Reunión, recuerda la elección y la fija con la sesión. Al regenerar el análisis puedes escoger otro formato.

Cada sesión nueva conserva una transcripción `.md` y una carpeta del mismo nombre con extensión `.session`. Contiene `session.json` (formato 2, compatible en lectura con formato 1) y, si activaste respaldo, el audio por partes. Durante la grabación se escribe `audio-0001.wav`, etc., en PCM de 16 kHz y 16 bits, con «Yo» en el canal izquierdo y «Otros» en el derecho; una fuente apagada ocupa silencio. Las partes duran hasta 30 minutos; una hora ocupa unos 230 MB mientras se graba.

Al terminar la sesión, cada parte se convierte en segundo plano a `audio-0001.ogg` (Opus a 24 kbps, unos 11 MB por hora según pruebas con audio sintético). El WAV se borra, sin pasar por la Papelera, solo después de comprobar el archivo comprimido; si algo falla, se conserva y la app avisa. A 24 kbps puede oírse muy bajo una voz en el canal de la otra si aíslas un canal. Mientras se comprime no se puede eliminar la sesión, y cambiar el título no renombra sus archivos.

Para las sesiones que ya tienes, usa **Ajustes › Captura y audio → Comprimir audio de sesiones antiguas**: muestra el espacio estimado, pide confirmación y omite lo ya convertido. Ese botón también termina una conversión interrumpida.

### Revisar texto, audio y marcadores

**Marcar momento** en el widget toma el tiempo de captura, aunque el motor lleve atraso. En el gestor puedes navegar, renombrar o eliminar marcadores; las anotaciones se reflejan también en el Markdown.

Al terminar, el reproductor permite escuchar, cambiar volumen y velocidad y recorrer las partes de audio. Pulsar un bloque o marcador lleva a su momento. La sincronización es por bloque, no por palabra; ambas fuentes pueden resaltarse simultáneamente. La reproducción se bloquea mientras otra sesión capture el audio del equipo, y se pausa al activar discreción o cambiar de pestaña de contenido.

**Abrir archivo** acepta `session.json`, Markdown y TXT: selector nativo en Windows y ruta manual en navegador. No cambia la sesión del widget. Para trasladar una sesión conserva juntos el Markdown y su carpeta `.session`. Si falta audio, el texto sigue disponible; si falla el respaldo se muestra como incompleto sin detener por sí mismo la transcripción.

### Abrir en Obsidian o VS Code Insiders

Junto al título de la sesión aparecen los logos de **Obsidian** y **VS Code Insiders**. En la pestaña Transcripción abren el documento `.md`; en Análisis abren el `.analysis.md`. Se ocultan en las demás pestañas y se deshabilitan cuando no existe el documento, se está cargando o el contenido está oculto. Los errores de apertura se muestran en la misma ventana.

Las aplicaciones deben estar instaladas en el equipo donde se ejecuta Transcriptor. Obsidian recibe la ruta del archivo y lo abre en su ubicación original: no se crea una bóveda ni se copia el documento. La apertura de archivos externos requiere Obsidian 1.14 y un instalador compatible; se comprobó con la aplicación local 1.14.5. Para Insiders se prioriza la instalación del perfil del usuario y después se busca en el PATH y las ubicaciones habituales. No se utiliza VS Code estable. **Abrir documento**, dentro de Análisis, conserva la apertura con la aplicación predeterminada de Windows.

### Convertir transcripciones TXT existentes

Las nuevas grabaciones usan solo `.md`. Convertir las anteriores es una operación explícita; listar o abrir sesiones no las convierte. Primero consulta la vista previa:

```powershell
python tools/convert_transcripts_to_md.py
```

Resuelve los conflictos señalados, termina los análisis pendientes y cierra Transcriptor desde **Salir** en la bandeja (ocultar la ventana no cierra la aplicación). Después ejecuta:

```powershell
python tools/convert_transcripts_to_md.py --apply
```

La herramienta conserva el contenido y los identificadores, actualiza las referencias del manifiesto, índice y cola, y traslada las ediciones asociadas de sesiones sin manifiesto. Mantiene el audio, análisis e historial. No sobrescribe un `.md` ni una carpeta de ediciones existentes; un conflicto impide empezar la conversión. La fecha de una sesión sin fecha guardada se fija usando el valor que el listado mostraba antes de convertir.

El registro local `state/transcript-md-migration.json` conserva las escrituras anteriores para recuperar una interrupción. Con la aplicación cerrada:

```powershell
python tools/convert_transcripts_to_md.py --recover
```

La recuperación revierte una operación pendiente y se detiene si algún archivo cambió externamente, conservándolo para revisión. Una conversión ya confirmada no se deshace con ese comando. El registro confirmado o revertido se conserva y bloquea una nueva conversión para evitar sobrescribir su evidencia. `--folder RUTA` y `--state RUTA` permiten indicar otras carpetas de transcripciones y estado; deben corresponder a la instalación que se está convirtiendo.

En esta instalación se convirtieron 10 transcripciones el 2026-11-03. Una sesión antigua no tenía fecha guardada: tras detectar el cambio de su fecha visible, el usuario eligió **2026-10-28 10:38:10** desde el nombre original. La decisión y su respaldo figuran en la bitácora de CHG-001 y en `state/transcript-md-date-adjustment.json`.

### Verificación del cambio Markdown y editores

`python -m unittest discover` ejecuta las regresiones con archivos temporales y proveedores sintéticos. `python tools/validate_session_ui.py --editors-only` verifica los botones en Edge, con aperturas simuladas, teclado y ventanas de 1100 × 760 y 760 × 500. `python tools/validate_session_ui.py` recorre también los flujos generales del gestor. Estas pruebas no convierten las sesiones personales ni abren editores reales; la apertura real se comprobó por separado con documentos sintéticos.

Limitación pendiente de otro cambio: la revisión de palabras de los Markdown sin manifiesto `.session` usa un `review.json` compartido en su carpeta. Las sesiones con `.session`, incluidas las 10 convertidas en esta instalación, mantienen su revisión por sesión. La validación general de interfaz se detuvo en la prueba de audio al recibir «Fuente actualizada. Repite la prueba.»; la validación específica de los botones sí pasó.

## Diagnóstico del equipo

En **Ajustes › Diagnóstico**, pulsa **Comprobar** para ver si en ese computador cargan las dependencias y los diccionarios, si se puede escribir en la carpeta de sesiones y si Windows permite guardar claves. Muestra la función afectada y qué hacer. Para probar, crea y borra un archivo y una credencial temporales; no envía nada ni muestra claves o contenido de sesiones.

## Análisis mediante una API compatible

En la ventana principal, abre **Ajustes › Análisis**, elige el **Proveedor** y guarda con **Guardar** el identificador del modelo y la clave. **OpenAI** (`gpt-4o-mini`), **OpenRouter** (`openrouter/auto`) y **Ollama (local)** (`llama3.1`, en `http://localhost:11434/v1`, sin clave: se guarda «ollama» como marcador) llenan la URL base y los límites técnicos y ocultan «Límites y tarifas»; **Personalizado** los muestra para escribir la URL y los límites reales de otro proveedor. Una configuración guardada que no coincide con un predefinido aparece como Personalizado. La clave se asocia a la URL y se almacena explícitamente mediante Windows Credential Manager; nunca se devuelve a la interfaz ni se escribe en JSON o registros. Dejar el campo vacío conserva la clave guardada para ese destino. El almacenamiento seguro requiere Windows; no se usa una alternativa en texto plano.

**Probar conexión guardada** envía una solicitud mínima y sintética, sin conversaciones, al endpoint `/chat/completions`. Esa prueba puede consumir cuota del proveedor. No verifica capacidades adicionales. Si tu modelo exige `max_completion_tokens` (OpenAI ya lo trae), selecciónalo en Personalizado; el contrato general utiliza `max_tokens`. Un rechazo de parámetros o una respuesta no compatible se muestra como error, sin reintentos automáticos.

**Analizar automáticamente las nuevas sesiones al terminar** está apagado inicialmente. Al activarlo autorizas enviar al proveedor configurado el texto, contexto y marcadores de las nuevas sesiones terminadas; el audio no se envía. No se analizan automáticamente reuniones anteriores. El acceso y cobro de la API son independientes de una suscripción a ChatGPT.

| Formato | Contenido |
|---|---|
| Reunión | Resumen, temas, decisiones, compromisos y asuntos pendientes |
| Entrevista | Temas, preguntas y respuestas relevantes, afirmaciones y puntos por aclarar |
| Clase | Resumen, conceptos, explicaciones, ejemplos y dudas |

Los prompts incluidos piden referencias temporales, separan hechos de inferencias, evitan inventar participantes, responsables o fechas y tratan la transcripción como material, no como instrucciones. El resultado sigue siendo un análisis generado que conviene revisar; no modifica el texto original ni ejecuta tareas externas.

El análisis se encola después de guardar todo el texto, no al pausar. Un único trabajador procesa la cola sin impedir otra grabación. Primero extrae notas compactas por secciones y después las consolida por niveles para producir una **Síntesis**. **Detalle por secciones** conserva las notas parciales, con referencias para ir al texto y al audio cuando exista. No recorta silenciosamente la transcripción ni acepta respuestas que el proveedor declare truncadas. Si un nivel no reduce las notas, intenta una compactación adicional acotada; si tampoco funciona, se detiene y conserva los avances.

En **Límites y tarifas opcionales**, configura los límites reales del proveedor. Los valores iniciales son una ventana de contexto de **8.192 tokens**, salida máxima de **2.000**, presupuestos de **384** para extracción y consolidación y **1.200** para síntesis final, tope adicional de **12.000 caracteres** por sección, **20 llamadas totales** y **120 segundos** por solicitud. No se deducen capacidades del nombre del modelo. El cálculo incluye instrucciones, contexto, marcadores y salida reservada, dejando un **15 % de margen**. El contexto que no cabe produce un error antes de enviar solicitudes; no se omite.

Por defecto se utiliza una **estimación conservadora UTF-8**, contando bytes como tokens más una reserva para el formato de mensajes. Puede producir más partes y llamadas que un conteo exacto. Opcionalmente puedes instalar `tiktoken` y preparar su caché de codificaciones, y seleccionar explícitamente `cl100k_base` u `o200k_base` solo si corresponde al modelo. La primera preparación de esa caché puede necesitar red; UTF-8 funciona sin esa dependencia. Ninguna estimación garantiza que un proveedor con formato o contabilidad propios acepte la solicitud.

Los límites locales opcionales de **solicitudes/minuto** y **tokens/minuto** se aplican en una ventana móvil de 60 segundos, compartida entre los trabajos. La aplicación reserva entrada y salida antes de transmitir y ajusta la reserva con el consumo informado. Mientras no haya cupo, muestra **Esperando cuota** con una espera aproximada. Un HTTP 429 detiene el trabajo sin repetirlo; si el proveedor indica `Retry-After`, se conserva esa espera para la continuación explícita. Las cuotas del proveedor siguen siendo la autoridad y pueden incluir límites adicionales.

Estados: **Pendiente**, **Analizando**, **Completado**, **Error** e **Interrumpido**, además de la fase **Esperando cuota**. **Continuar análisis** reutiliza las etapas compatibles del mismo trabajo, incluso después de reiniciar. Puedes aumentar el máximo total o ajustar cuotas sin repetir las partes completadas; las llamadas ya realizadas siguen contando para ese máximo. Cambiar los presupuestos de salida invalida únicamente las etapas cuyo contenido o salida solicitada cambien. Cambiar texto, plantilla, proveedor, modelo, instrucciones, contador o configuración de entrada exige regenerar. **Regenerar** comienza un trabajo nuevo; conserva el último resultado completo hasta que el nuevo termine.

El resultado se guarda en `analysis.json` dentro de `.session`; para un TXT antiguo, en un archivo vecino `.analysis.json`. Incluye fecha, modelo, versión del prompt, detalle por secciones y consumo comunicado por el proveedor. Solo se calcula una estimación en USD si introduces ambas tarifas por millón de tokens y todas las llamadas devuelven el consumo necesario. Si falta información de consumo, se señala como incompleta. Los análisis antiguos siguen siendo legibles, pero no ofrecen etapas que nunca se guardaron.

La cola y sus etapas versionadas se guardan atómicamente en `state/analysis-queue.json`; incluyen huellas de las entradas, dependencias, resultados y reservas de cuota. Los archivos abiertos explícitamente se registran en `state/session-index.json`; ambos están excluidos de Git. Los trabajos pendientes se recuperan al iniciar, incluso si cambiaste la carpeta de salida. Los que estaban en vuelo quedan interrumpidos: una solicitud enviada podría haber consumido cuota y no se repite automáticamente. Continuar una solicitud incierta requiere confirmar ese posible consumo duplicado. Cuando no se puede reconstruir el consumo reciente de un trabajo antiguo interrumpido, se reserva una espera conservadora de 60 segundos. Abrir una sesión o consultar sus resultados nunca inicia análisis.

Las APIs nuevas son `GET /analysis-jobs/{id}/stages` y `POST /analysis-jobs/{id}/continue` (con `acknowledge_uncertain` cuando corresponda). La configuración del perfil amplía `/analysis-settings`; los eventos de análisis incluyen etapa, progreso y espera. La prueba con un proveedor real sigue siendo necesaria para validar sus límites y compatibilidad; las regresiones usan únicamente servidores y conversaciones sintéticos.

## Bandeja y cierre

En Windows la bandeja ofrece **Mostrar widget**, **Abrir reuniones**, **Abrir dictados**, **Dictar (Ctrl+D)**, **Terminar reunión** (solo mientras se graba), estado del trabajo y **Salir**. Mientras se graba, su icono lleva un punto rojo. Cada ventana tiene una sola instancia. Cerrar el gestor lo oculta. Cerrar el widget sin reunión libera el audio y procesa lo pendiente; durante una reunión solo lo oculta y la grabación sigue (la bandeja avisa la primera vez). La aplicación queda funcionando para completar el análisis. Las notificaciones no incluyen contenido de la conversación.

**Salir** detiene la captura, guarda la transcripción pendiente y cierra el proceso. Conserva pendientes para la próxima ejecución y marca como interrumpida una solicitud sin resultado guardado. En navegador no hay bandeja: el backend trabaja mientras su proceso permanezca abierto.

## Discreción al compartir pantalla

El ojo de la cabecera del widget y **Modo discreto** de la ventana principal comparten estado: ocultan texto, título, contexto, marcadores, resultados, rutas y paneles en ambas ventanas. La captura, el guardado y el análisis continúan; la reproducción se pausa y se bloquea la copia desde la interfaz. El estado se conserva al reconectar, recargar o crear una sesión dentro de la misma ejecución.

La activación es manual. No detecta pantallas compartidas ni excluye las ventanas de capturas.

## Validación de desarrollo

`python -m unittest -v` ejecuta pruebas aisladas de captura, persistencia, consulta independiente, credenciales simuladas y análisis contra un proveedor HTTP local. No usa modelos, conversaciones ni claves reales.

`test_ui_static.py` (incluido en la suite) vigila el sistema de diseño de `docs/UI-DESIGN.md`:
- colores solo en `static/tokens.css`;
- tamaños de letra de la escala;
- iconos de `static/icons.js` con su `aria-label`;
- ningún `confirm()`, `prompt()` ni `alert()` nativo (se usa `static/ui-dialogs.js`);
- contraste AA de los textos.

Con Playwright y Edge instalados, `python tools/validate_session_ui.py` recorre widget y gestor en navegador. Fuera de Windows usa el Chromium de Playwright, o el de `CHROMIUM_PATH`; `TRANSCRIPTOR_UI_EVIDENCE` fija la carpeta de capturas. `python tools/validate_session_ui.py --native` comprueba las dos ventanas reales WebView2 y la bandeja de Windows. Ambas variantes usan dispositivos y proveedor sintéticos, con datos en carpetas temporales; al terminar informan la ubicación de las capturas de evidencia.

La compatibilidad con un proveedor y modelo reales queda pendiente hasta configurarlos y ejecutar expresamente la prueba de conexión. Ninguna validación de desarrollo envía conversaciones existentes.
