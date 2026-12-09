# CHG-004 · Dictado con atajo global
**Estado:** Cerrado
**Nivel:** L
**Modelo sugerido:** razonamiento
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** 2026-12-09 · **Cerrado:** 2026-12-09
**Relacionado:** CHG-005 (se implementa después y depende de este)

## 0. En palabras simples
- Qué vas a ver distinto:
  - Desde cualquier aplicación pulsas **Ctrl+D**, hablas y vuelves a pulsar la misma combinación. El texto aparece donde está el cursor: Outlook, Teams, el navegador o el Bloc de notas.
  - Mientras hablas puedes cambiar de ventana con Alt+Tab y el dictado sigue grabando. El texto se pega en la ventana que tengas activa cuando terminas.
  - Un aviso pequeño, siempre encima de todo, muestra «Dictando 0:12». No le quita el foco a la app donde escribes.
  - **Esc** cancela el dictado y **Ctrl+Alt+V** vuelve a pegar el último.
  - En la ventana de sesiones hay una sección nueva, **Dictados**, con todo lo que has dictado. Puedes buscar, copiar y borrar.
- Cómo comprobarlo tú:
  1. Abre el Bloc de notas y pulsa Ctrl+D.
  2. Di una frase, cambia a Outlook con Alt+Tab y pulsa Ctrl+D otra vez: la frase aparece en Outlook.
  3. Abre Sesiones → Dictados: la frase está ahí.

```mermaid
flowchart LR
  A[Ctrl+D] --> B[Grabando · aviso flotante]:::nuevo
  B -- Alt+Tab libre --> B
  B -- Esc --> X[Cancelado, no se guarda]:::nuevo
  B -- Ctrl+D --> C[Transcribiendo con el modelo local]:::nuevo
  C --> D[Copiar al portapapeles y guardar en Dictados]:::nuevo
  D --> E{¿Se puede pegar en la ventana activa?}:::nuevo
  E -- Sí --> F[Texto en el cursor]:::nuevo
  E -- No --> G[Aviso: Copiado, pega con Ctrl+V]:::nuevo
  classDef nuevo stroke-width:3px
```

## 1. Resumen
Hoy Transcriptor solo graba reuniones. Para dictar textos cortos el usuario depende de apps de terceros que no puede instalar en el equipo corporativo. Este cambio añade un dictado activado con un atajo global, que se pulsa una vez para empezar y otra para terminar. Usa el mismo modelo local, el diccionario y los mappings que ya tiene la app. El texto se pega en el cursor de la app activa, queda en el portapapeles y se guarda en un historial. La idea viene de Hex (anomalyco/hex, MIT), pero se evita su limitación: allí hay que mantener una tecla presionada y Alt+Tab corta el dictado. No se copia código ni aspecto de Hex.

## 2. Producto (product-manager)
- Problema / usuario: quien escribe correos, chats y notas a diario y quiere hacerlo con la voz, sin instalar nada fuera del Transcriptor y sin que la voz salga del equipo.
- Incluye:
  - Atajo global alterno, configurable. Por defecto es Ctrl+D.
  - Esc para cancelar, solo mientras se graba.
  - Ctrl+Alt+V para volver a pegar el último dictado.
  - Pegado en la ventana activa al terminar, con el portapapeles como alternativa.
  - Indicador flotante con el tiempo transcurrido.
  - Sonidos opcionales al empezar y al terminar.
  - Historial de texto con búsqueda, copiar y borrar.
  - Ajustes en ⚙: atajo, modo de pegado («En el cursor» o «Solo portapapeles»), sonidos e idioma del dictado.
  - Funciona con o sin una reunión en curso.
- No incluye:
  - El modo mantener presionado.
  - Guardar el audio de los dictados; eso va en CHG-005.
  - Reescribir el texto con IA.
  - Texto en vivo mientras se habla.
  - Soporte fuera de Windows: allí la función se desactiva sin error.
  - Migrar la app a Rust o Tauri.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dada la app abierta en la bandeja, cuando pulso el atajo en cualquier aplicación, entonces empieza a grabar el micrófono elegido y aparece el aviso «Dictando».
  - Dado un dictado en curso, cuando cambio de ventana con Alt+Tab o con el mouse, entonces la grabación continúa.
  - Dado un dictado en curso, cuando pulso de nuevo el atajo, entonces el texto transcrito, con los mappings aplicados, se pega en la ventana activa en ese momento, queda en el portapapeles y se guarda en Dictados.
  - Dado un dictado en curso, cuando pulso Esc, entonces se descarta sin transcribir ni guardar y Esc vuelve a funcionar normalmente en las demás apps.
  - Dado que la ventana activa no acepta el pegado, por ejemplo una app que corre como administrador o el propio Transcriptor, cuando termina el dictado, entonces el texto queda en el portapapeles y aparece «Copiado; pega con Ctrl+V».
  - Dado el modo «Solo portapapeles», cuando termina el dictado, entonces no se simula ninguna tecla.
  - Dado un dictado de 10 minutos, cuando se alcanza ese límite, entonces se termina solo y se procesa como si hubiera pulsado el atajo.
  - Dado un dictado sin voz o con un resultado vacío, cuando termina, entonces no se pega nada, no se guarda y aparece «No se detectó voz».
  - Dada una reunión grabando, cuando dicto, entonces la reunión no se interrumpe y el dictado no aparece en su transcripción.
  - Dado que otra aplicación usa ya el atajo, cuando abro la app o guardo el ajuste, entonces aparece un aviso con el atajo ocupado y puedo elegir otro.
  - Dado el historial, cuando busco una palabra, entonces veo solo los dictados que la contienen, del más reciente al más antiguo.

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Flujo y cantidad de pasos: atajo, hablar y atajo, es decir dos pulsaciones. No hace falta abrir ninguna ventana del Transcriptor.
- Qué contiene cada pantalla y qué es lo más importante:
  - Indicador flotante: muestra el estado y el tiempo; lo más importante es saber que está grabando.
  - Sección Dictados: buscador y lista de tarjetas. Cada tarjeta tiene fecha y hora, duración, el texto (los primeros 3 renglones, con «Ver más») y las acciones Copiar y Borrar.
  - Ajustes: un bloque «Dictado» dentro del diálogo de Configuración.
- Estados:
  - Indicador:
    - Grabando: punto rojo y tiempo.
    - Transcribiendo: animación discreta.
    - Pegado: «Listo» durante 1,5 s y luego se oculta.
    - Copiado sin pegar: aviso durante 4 s.
    - Error: mensaje durante 5 s.
    - Cargando modelo: «Cargando modelo…». Si el modelo estaba liberado, el audio se graba igual mientras carga.
  - Historial vacío: «Aún no tienes dictados. Pulsa Ctrl+D en cualquier aplicación para empezar».
  - Búsqueda sin resultados: «Ningún dictado contiene “{q}”».
  - Borrar: pide confirmación y el dictado va a la papelera como las sesiones (`trash.py`).
- Información necesaria y momento de presentación: el atajo vigente se muestra en el estado vacío del historial, en el menú de la bandeja y en Ajustes.
- Accesibilidad de uso: el indicador no recibe foco, así que no interrumpe la escritura. Su texto también se refleja en el tooltip de la bandeja. El historial se maneja con teclado: Tab entre tarjetas y Enter para copiar. Los avisos usan `aria-live="polite"`.

### 3.2 Visual (ui-designer)
- Distribución:

```
Indicador flotante (240×48, abajo al centro de la pantalla activa)
┌──────────────────────────────────┐
│ ●  Dictando 0:12    Esc cancela  │
└──────────────────────────────────┘

Sesiones → Dictados
┌──────────────────────────────────────────────────────────┐
│ [ Buscar en dictados…                               ]    │
├──────────────────────────────────────────────────────────┤
│ Hoy 10:42 · 0:18                        [Copiar] [🗑]    │
│ Hola Juan, te confirmo que la reunión del jueves se      │
│ mueve a las 3 de la tarde…                    Ver más    │
├──────────────────────────────────────────────────────────┤
│ Ayer 17:05 · 0:07                       [Copiar] [🗑]    │
│ Revisar el informe de Siigo antes del viernes.           │
└──────────────────────────────────────────────────────────┘

Dictados → Ajustes de dictado
  Atajo para dictar      [ Ctrl+D ] (pulsa la combinación)
  Al terminar            (•) Pegar en el cursor  ( ) Solo copiar
  Sonidos                [x] Al empezar y al terminar
  Idioma                 [ Igual que las sesiones ▾ ]
```

- Componentes existentes a reutilizar (ruta):
  - `notify` y el patrón de lista y búsqueda de sesiones en `static/manager.js`.
  - El diálogo de Configuración en `static/manager.html`.
  - Los colores y la fuente Nunito de `static/manager.css` y `static/index.html`.
- Jerarquía, color, tipografía y espaciado:
  - Indicador: fondo `#1c1f24`, el mismo del widget, y radio 24 px.
  - Punto rojo `#e5534b` con pulso de 1 s, que se desactiva con `prefers-reduced-motion`.
  - Texto Nunito de 14 px.
- Responsive y contraste: el indicador se ubica en el área de trabajo del monitor donde está la ventana activa. El texto blanco sobre `#1c1f24` cumple AA.

### 3.3 Escritura (ux-writer)
- Ubicación y estado: indicador, avisos (`notify`), menú de la bandeja, Ajustes e historial.
- Textos finales:
  - Indicador:
    - «Dictando {m:ss} · Esc cancela»
    - «Transcribiendo…»
    - «Cargando modelo…»
    - «Listo»
    - «Copiado; pega con Ctrl+V»
    - «No se detectó voz»
    - «Dictado cancelado»
    - «Se alcanzó el límite de 10 minutos»
  - Errores:
    - «No se pudo abrir el micrófono: {detalle}»
    - «No se pudo transcribir el dictado: {detalle}» (solo si falla el motor; desde CHG-005 añade «el audio quedó guardado en Dictados»)
    - «El atajo {atajo} está en uso por otra aplicación; elige otro en Dictados → Ajustes de dictado»
  - Bandeja: «Dictar ({atajo})».
  - Historial: «Aún no tienes dictados. Pulsa {atajo} en cualquier aplicación para empezar» y «Ningún dictado contiene “{q}”».
  - Confirmación al borrar: «¿Borrar este dictado? Irá a la papelera».
- Reglas de docs/UX-WRITING.md aplicadas: el archivo aún no existe. Se siguen las convenciones de CHG-003: frases cortas, en segunda persona, sin jerga técnica y diciendo siempre qué pasó con el texto.
- Criterios de aceptación de los textos: todos los mensajes nombran el atajo vigente, no el de fábrica, y ningún error deja dudas sobre si el texto se perdió.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar:
  - Crear: `dictation.py`, `hotkey.py`, `paste.py`, `dictation_store.py`, `static/indicator.html`, `test_dictation.py`, `test_hotkey.py`.
  - Modificar: `settings.py`, `app.py`, `desktop.py`, `static/manager.html`, `static/manager.js`, `static/manager.css`, `README.md`.
- Enfoque y patrones a seguir:
  - **`dictation.py` · `DictationController`.** Es una máquina de estados `idle → recording → transcribing → pasting → idle`, más `cancel`. Recibe sus dependencias por constructor, para poder probarla con dobles: `open_mic`, `get_engine`, `gpu_lock`, `corrections`, `store`, `paste`, `notify`.
    - La grabación corre en un hilo propio. Usa `audio.mic(settings['mic_id'])` y `device.recorder(samplerate=48000)`, y convierte con `audio._to_16k_mono`, ambos de `audio.py`.
    - Acumula el audio en memoria (unos 2 MB por minuto). A los 600 s se detiene solo.
    - Al terminar, divide el audio en bloques de `engine.chunk[1]` segundos como máximo (28 s con Whisper en CPU, 12 s con Parakeet), cortando con `audio._quietest_cut`.
    - Transcribe cada bloque con `engine.transcribe(..., language)`, dentro de `session.gpu`, y concatena el resultado.
    - Aplica `current_corrections()` (`app.py:171`). Los hotwords ya vienen asignados al motor (`app.py:752`).
  - **Motor compartido.** Se usa `Session.get_model(settings['model'])` (`app.py:472`), así que dictado y reunión comparten el mismo modelo en memoria y no se carga un segundo. `get_model` libera los demás modelos si cambia la clave, y por eso el dictado usa siempre el modelo de los ajustes. `unload_if_idle` (`app.py:488`) no debe liberar el modelo mientras el dictado esté en `recording` o en `transcribing`. Se añade la comprobación `dictation.busy()`.
  - **Reunión simultánea.** WASAPI en modo compartido permite un segundo lector del mismo micrófono. Si hay una reunión, el dictado espera su turno en `session.gpu`. Aunque la reunión tenga activa la fuente «Yo», el dictado no se inyecta en su transcripción.
  - **`hotkey.py` · `HotkeyService`.** Usa `ctypes.windll.user32`: `RegisterHotKey` con `MOD_NOREPEAT`, en un hilo propio con bucle `GetMessageW`.
    - Registrar y anular se piden al hilo con `PostThreadMessageW`, porque Win32 exige hacerlo desde el hilo que registró.
    - Atajos: el de dictar (configurable), Ctrl+Alt+V para volver a pegar y Esc. Esc se registra al empezar a grabar y se anula al terminar.
    - Incluye un parser de texto: `"ctrl+d"` se convierte en `(MOD_CONTROL, ord("D"))`. Rechaza combinaciones sin modificador, salvo Esc interno.
    - Fuera de Windows, `available()` devuelve False.
  - **`paste.py`.**
    1. Escribe el texto como `CF_UNICODETEXT` con `OpenClipboard`, `EmptyClipboard` y `SetClipboardData`, con 5 reintentos de 50 ms si el portapapeles está ocupado. El texto queda en el portapapeles.
    2. Lee la ventana activa con `GetForegroundWindow` y su PID.
    3. Si la ventana es del propio proceso, devuelve `copied`.
    4. Espera hasta 1 s a que se suelten Ctrl, Alt y Win (`GetAsyncKeyState`) y envía Ctrl+V con `SendInput`.
    5. Si `SendInput` devuelve menos eventos de los esperados, devuelve `copied`.
    - Las estructuras ctypes (`INPUT`, `KEYBDINPUT`) quedan aisladas en este archivo.
  - **`dictation_store.py`.**
    - Guarda cada dictado en `<output_dir>/dictados/AAAA-MM-DD_HHMMSS-<ms>.json`. Los campos son `id`, `created_at`, `duration`, `text`, `model`, `language`, `target_app` (el nombre del ejecutable) y `pasted` (`cursor`, `copied` o `clipboard`). Usa `recording.atomic_json`.
    - `list(q)` busca sin distinguir mayúsculas ni acentos, ordena por fecha descendente y pagina de 50 en 50.
    - `delete(id)` usa `trash.py`.
    - El último dictado se guarda en memoria para Ctrl+Alt+V.
  - **`app.py`.**
    - Crea `dictation = DictationController(...)` y `HotkeyService` en `lifespan` y en el arranque del escritorio (`app.py:2606`).
    - Rutas:
      - `GET /dictations?q=&page=`
      - `DELETE /dictations/{id}`
      - `GET /dictation-settings`
      - `POST /dictation-settings`, que valida y re-registra el atajo y responde 409 con el mensaje si está ocupado
      - `POST /dictation/toggle`, para la bandeja y para las pruebas
    - Emite `{"type":"dictation","state":…,"seconds":…,"message":…}` por `broadcast` (`app.py:186`).
  - **`desktop.py`.** Añade una tercera ventana pywebview `indicator`: `frameless=True`, `on_top=True`, `focus=False`, `hidden=True`, 240×48, con `static/indicator.html`, que escucha `/ws`.
    - Se muestra o se oculta según el estado del dictado y se ubica en el monitor de la ventana activa.
    - Se añade el elemento «Dictar ({atajo})» al menú de pystray.
    - Los sonidos usan `winsound.MessageBeep`, sin archivos de audio nuevos.
  - **`settings.py` (`DEFAULTS`).** Se añaden `dictation_enabled: True`, `dictation_hotkey: "ctrl+d"`, `dictation_paste: "cursor"`, `dictation_sounds: True` y `dictation_language: ""`. El idioma vacío usa el de `language`.
  - No se añaden dependencias a `requirements.txt`.
- Riesgos y mitigación:
  - **Atajo ocupado por otra app.** Se muestra un aviso y se puede cambiar en Ajustes; la app sigue funcionando.
  - **Ctrl+D es un atajo común** (navegadores, Outlook, Excel). Un atajo global lo captura en todo Windows mientras la app esté abierta. Es aceptado por el usuario y documentado en el README, y basta con cambiarlo en Ajustes.
  - **Si otra app ya registró Ctrl+D como atajo global**, por ejemplo la otra app del usuario, falla el registro y se muestra el aviso. No se pueden usar las dos a la vez con el mismo atajo.
  - **Pegar en el lugar equivocado.** El destino es la ventana activa al terminar, como se decidió con el usuario. El texto siempre queda también en el portapapeles y en el historial, así que no se pierde.
  - **Modificadores aún presionados** que convertirían Ctrl+V en Ctrl+Alt+V. Se espera a que se suelten antes de enviar.
  - **Pisar el portapapeles del usuario.** Es aceptado y documentado: el dictado queda en el portapapeles.
  - **Apps que corren como administrador.** UIPI bloquea `SendInput`; se detecta y se avisa «Copiado».
  - **Políticas corporativas o antivirus** que miren `SendInput` con recelo. Existe el modo «Solo portapapeles».
  - **Latencia con Whisper en CPU** en dictados largos. Se muestra «Transcribiendo…». En T7 se medirá cuánto tarda un dictado de 30 s; si supera 10 s se sugerirá Parakeet en el README.
  - **Bloqueo de `session.gpu` durante una reunión.** Los bloques son cortos y el dictado espera; no se interrumpe la reunión.
  - **El modelo puede estar liberado.** Se carga al empezar a grabar, en paralelo con la grabación, para ganar tiempo.
- Qué NO tocar:
  - La captura de reuniones (`audio.SourceCapture`, `Session` y su flujo).
  - `recording.py`, `audio_compress.py` y el formato de `session.json`.
  - La lógica de modelos y descargas (`models.py`, `download.py`).

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Máquina de estados: alternar, cancelar, terminar a los 600 s y no aceptar otro inicio mientras transcribe | Unitaria | Alta | `test_dictation.py` |
| Bloques ≤ `engine.chunk[1]`, sin perder muestras, y mappings aplicados | Unitaria | Alta | `test_dictation.py` |
| Resultado vacío: no pega ni guarda y avisa | Unitaria | Alta | `test_dictation.py` |
| Fallo del micrófono o del motor: aviso y vuelta a `idle` | Unitaria | Alta | `test_dictation.py` |
| Modo portapapeles no llama a `SendInput`; ventana propia → `copied` | Unitaria | Alta | `test_dictation.py` (doble de `paste`) |
| `unload_if_idle` no libera durante el dictado | Unitaria | Alta | `test_reliability.py` |
| Dictado con sesión de reunión activa (dobles) no altera su historial | Integración | Alta | `test_dictation.py` |
| Parser de atajos válido/inválido; registro ocupado → error legible; fuera de Windows `available()` es False | Unitaria | Alta | `test_hotkey.py` |
| Historial: guardar, buscar sin acentos ni mayúsculas, paginar, borrar a la papelera | Unitaria | Alta | `test_dictation.py` |
| Rutas `/dictations` y `/dictation-settings` (409 si el atajo está ocupado) | Integración | Media | `test_dictation.py` |
| Windows real: los 7 pasos de abajo | Manual | Alta | §0 y lista de abajo |

Prueba manual en Windows:
1. En el Bloc de notas, dictar con Alt+Tab hacia Outlook: el texto se pega en Outlook.
2. Esc cancela y luego funciona normal en la app.
3. Ctrl+Alt+V vuelve a pegar el último dictado.
4. Con una reunión grabando con «Yo», dictar no la interrumpe.
5. Con el atajo ocupado (asignarlo antes en otra app), aparece el aviso.
6. Pegar en una app abierta como administrador muestra «Copiado».
7. En el historial se busca, se copia y se borra.

- Comando para verificar: `python -m unittest discover -p "test_*.py"`
- Regresión a vigilar: `test_reliability.py` (liberación de modelos y CUDA), `test_sessions.py`, `test_desktop.py` (ventanas y bandeja), `test_recording.py`.

## 6. Documentación (tech-writer)
- Docs a actualizar:
  - `README.md`: una sección nueva «Dictado» con el atajo, Esc, Ctrl+Alt+V, los modos de pegado, el historial y sus límites (apps elevadas, el portapapeles, 10 minutos). Debe avisar que Ctrl+D deja de llegar a las demás apps mientras el Transcriptor está abierto, y cómo cambiarlo.
  - Una mención en «Ventana» de la tercera ventana (el indicador).

## 7. Tareas
- [x] T1 · Grabar y transcribir un dictado con el modelo local, de principio a fin, sin pegar todavía — Resp: developer — Modelo: razonamiento — Archivos: dictation.py, settings.py, test_dictation.py — Hecho cuando: los casos de estados, bloques, vacío y fallos de §5 pasan con dobles
- [x] T2 · Guardar y buscar el historial de dictados — Resp: developer — Modelo: estandar — Archivos: dictation_store.py, test_dictation.py — Hecho cuando: guardar, buscar, paginar y borrar pasan
- [x] T3 · Atajo global alterno, Esc y Ctrl+Alt+V — Resp: developer — Modelo: razonamiento — Archivos: hotkey.py, test_hotkey.py — Hecho cuando: el parser y el manejo de atajo ocupado pasan; en Linux se desactiva sin error
- [x] T4 · Pegar en el cursor con el portapapeles como respaldo — Resp: developer — Modelo: razonamiento — Archivos: paste.py, test_dictation.py — Hecho cuando: la lógica de decisión (`cursor`, `copied`, `clipboard`) pasa con dobles de Win32
- [x] T5 · Conectar el dictado a la app: rutas, eventos, liberación de modelos, bandeja e indicador flotante — Resp: developer — Modelo: razonamiento — Archivos: app.py, desktop.py, static/indicator.html, test_dictation.py, test_reliability.py, test_desktop.py — Hecho cuando: la suite completa pasa y `/dictation/toggle` completa un ciclo con dobles
- [x] T6 · Sección Dictados y ajustes en la ventana de sesiones — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/manager.js, static/manager.css — Hecho cuando: la lista, la búsqueda, copiar, borrar y los ajustes funcionan en el navegador (`python app.py --browser`)
- [x] T7 · Verificar en Windows con los 7 pasos de §5 y medir cuánto tarda un dictado de 30 s en CPU y en GPU — Resp: qa-tester — Hecho cuando: todos los criterios de §2 pasan y los tiempos quedan en §8
- [x] T8 · Actualizar documentación — Resp: tech-writer — Archivos: README.md — Hecho cuando: §6 está al día

## 8. Bitácora de implementación (developer)
- 2026-12-09 — Inicio. Base: 224 tests en verde (1 omitido, previo). Entorno Linux con venv, PulseAudio local para importar `soundcard` y `websockets` solo para la prueba visual; nada de esto entra al repo.
- 2026-12-09 — T1: `dictation.py` (`DictationController`, `split`). Usa el motor compartido (`Session.get_model`) dentro de `session.gpu`; fuerza `vad_filter=True` y los hotwords del diccionario solo durante cada bloque y restaura los valores de la reunión. Ajustes nuevos en `settings.py`. Tests con micrófono, motor y reloj falsos.
- 2026-12-09 — T2: `dictation_store.py`: un `.json` por dictado en `dictados/`, búsqueda sin tildes ni mayúsculas, paginación de 50, borrado a la Papelera con validación de id.
- 2026-12-09 — T3: `hotkey.py`: `RegisterHotKey` con `MOD_NOREPEAT` en un hilo propio; registros pedidos por `PostThreadMessageW`. Un atajo ocupado conserva el anterior. Fuera de Windows es inerte. Probado con un `user32` falso; el bucle real de mensajes no se pudo ejecutar aquí.
- 2026-12-09 — T4: `paste.py`: portapapeles `CF_UNICODETEXT` + Ctrl+V con `SendInput`, espera a que se suelten los modificadores (máx. 1 s), detecta ventana propia y `SendInput` bloqueado (UIPI). Lógica probada con dobles; las llamadas Win32 reales no se ejecutaron (Linux).
- 2026-12-09 — T5: integración en `app.py` (rutas, `register_hotkeys`, Esc solo mientras se graba, `unload_if_idle` respeta el dictado, sonidos con `winsound`), `desktop.py` (indicador `focus=False`, entrada «Dictar (Ctrl+D)» en la bandeja) y `static/indicator.html`. Suite 262 OK.
- 2026-12-09 — T6: diálogo «Dictados» (`static/dictations.js`, `manager.html`, `manager.css`) con buscador, tarjetas, «Ver más», Copiar, Borrar y ajustes (captura del atajo pulsando la combinación). Probado en Chromium con `python app.py --no-browser`: lista, búsqueda, vacío de búsqueda, guardado de ajustes y captura de atajo OK. Borrar devolvió el error esperado en Linux (sin Papelera); en Windows queda para T7. Corregido el estilo de los radios.
- 2026-12-09 — T8: README con la sección «Dictado», la bandeja y el indicador.
- 2026-12-09 — Suite final: 268 tests OK (1 omitido, previo). `node --check` OK en `manager.js` y `dictations.js`.
- Pendiente de comprobar en Windows (T7): que el indicador con `focus=False` no robe el foco al mostrarse; pegado real en Outlook/Teams; Esc y Ctrl+Alt+V reales; atajo ocupado; app elevada; tiempos de un dictado de 30 s en CPU y GPU.
- Desvíos de la especificación: los ajustes viven en Dictados → Ajustes de dictado (el diálogo Configuración es el formulario del análisis); el estado «Cargando modelo…» no se muestra en el indicador (la carga ocurre en paralelo mientras grabas y el widget ya anuncia «Cargando …»); el sonido usa `MessageBeep`.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-09 — Creado en to-do/ (Borrador, nivel L)
- 2026-12-09 — Origen: revisión de Hex (anomalyco/hex, Rust, MIT). Se toman ideas de flujo (atajo, pegar en el cursor, volver a pegar, historial, indicador), no código ni aspecto.
- 2026-12-09 — Decisiones del usuario:
  - El texto se pega en el cursor y queda en el portapapeles y en el historial.
  - El atajo es alterno y persistente (pulsar para empezar y para terminar), para que Alt+Tab no corte el dictado.
  - Se sigue en Python, sin migrar a Rust.
  - El audio se guarda en Opus con retención (va en CHG-005).
- 2026-12-09 — Decisión de diseño: el destino del pegado es la ventana activa **al terminar**, no la del inicio, para permitir navegar mientras se dicta.
- 2026-12-09 — Decisión del usuario: atajo por defecto **Ctrl+D**, el mismo que usa en otra de sus apps. Consecuencia aceptada: mientras el Transcriptor esté abierto, Ctrl+D deja de llegar a las demás apps (marcador en navegadores, borrar en Outlook, rellenar hacia abajo en Excel). Se puede cambiar en Dictados → Ajustes de dictado.
- 2026-12-09 — Decisión del usuario: CHG-004 se mantiene en un solo cambio de nivel L.
- Nota: los lineamientos `docs/PRODUCT.md`, `docs/UX-WRITING.md` y los demás aún no existen. Los roles los cubre la misma sesión, como en CHG-003.
- 2026-12-09 — Se mantiene en nivel L (aviso de `validate`): el audio ya se separó en CHG-005. Si al aprobar se prefiere dividir más, el corte natural es T1–T5 (motor, atajo y pegado) y T6 (interfaz del historial).
- 2026-12-09 — Aprobado por el usuario (Compuerta 2)
- 2026-12-09 — Movido a in-progress/ (En desarrollo)
- 2026-12-09 — Decisión de implementación: los ajustes de dictado se ubican en Dictados → Ajustes de dictado y no en Configuración, porque Configuración es el formulario del análisis con campos obligatorios.
- 2026-12-09 — Implementación terminada → En verificación
- 2026-12-09 — Verificación en Windows por el usuario: «Ya lo probé en Windows, funciona bien». No se anotaron los tiempos de un dictado de 30 s en CPU/GPU.
- 2026-12-09 — Cerrado por el usuario (Compuerta 3) → done/
- 2026-12-09 — LECCIÓN(developer): en static/manager.css la regla global `input{width:100%}` estira radios y casillas; en formularios nuevos hay que fijar su ancho.
- 2026-12-09 — LECCIÓN(developer): un atajo global con RegisterHotKey + MOD_NOREPEAT en modo pulsar-pulsar sobrevive Alt+Tab; mantener una tecla presionada no.
