# Arquitectura

_Última revisión: 2026-12-10 · Estado: fase 1 hecha (CHG-022, en verificación). Fases 2 y 3: CHG-023 y CHG-024._

Aplicación de escritorio local para Windows: un servidor FastAPI en `127.0.0.1` y dos ventanas pywebview (widget y ventana principal) que hablan con él por HTTP y por un WebSocket `/ws`. No hay base de datos: todo son archivos en la carpeta de guardado y en `%LOCALAPPDATA%\Transcriptor`.

## 1. Cómo estaba antes de la fase 1

```
Ventanas (pywebview / navegador)          static/*.html + *.js (scripts clásicos, sin build)
        │  HTTP JSON  ·  /ws (broadcast)
        ▼
app.py  (3.100 líneas)                     arranque + 120 rutas + estado global + clase Session (770 líneas)
        │  llamadas directas
        ▼
Módulos de dominio (raíz del repo)         sin FastAPI: se prueban solos
  captura y motor   audio, recording, transcriber, speech_detection, probe, models, download
  dictado           dictation, dictation_store, hotkey, paste
  reuniones         session_repository, session_edits, session_export, audio_compress, trash
  diccionario       corrections, mapping_store, personal_terms, vocabulary, review
  análisis          analysis, analysis_pipeline, analysis_templates, insights, insight_rules
  escritorio        desktop, call_detector, diagnostics
  preferencias      settings
        │
        ▼
Archivos: settings.json, sesiones (.md/.json/.opus), dictados/, mappings.tsv, terms.tsv
```

**Lo que ya está bien (y hay que conservar):**
- La lógica vive en módulos sin FastAPI, y cada uno tiene sus pruebas. Equivale a los *services* y *repositories* de Laravel.
- Los escritos de archivos son atómicos, con revisión y respaldo (`mapping_store`, `session_edits`, `settings`).
- La interfaz no tiene build: `static/` se sirve tal cual.

**Lo que duele:**
1. **`app.py` hace todo.** Concentra el arranque, la configuración (`argparse`), ~40 objetos globales (`session`, `dictation`, `fixes`, `repository`…), 37 modelos Pydantic, 120 rutas de 10 dominios y la clase `Session`. Un cambio pequeño en Diccionario obliga a abrir un archivo de 3.100 líneas.
2. **Las pruebas dependen de esos globales.** Parchean `app.broadcast`, `app.repository`, `app.fixes`… (unas 40 rutas de parche). Cualquier separación tiene que mover esos parches con cuidado.
3. **Raíz plana.** Hay 31 módulos y 22 archivos de prueba mezclados en la raíz. No se ve qué es dominio, qué es Windows y qué es HTTP.
4. **No hay versión del código en ejecución.** Se resolvió en CHG-021 (`/info.stale`).

## 1b. Cómo está ahora (tras la fase 1)

```
app.py (≈110 líneas)          arranque: crea FastAPI, middleware de caché, monta static y los routers, abre ventanas
transcriptor/
  container.py (≈1.570)       configuración (argumentos), estado compartido, broadcast, helpers y la clase Session
  api/__init__.py             ROUTERS, en el orden en que se montan
  api/schemas.py              los 37 modelos de petición
  api/capture.py  sessions.py  analysis.py  insights.py  dictionary.py
  api/dictations.py  calls.py  window.py  preferences.py  system.py      (36–250 líneas cada uno)
test_architecture.py          las 120 rutas no cambiaron (y gana la misma donde dos podrían responder);
                              app.py no define rutas; nada en transcriptor/ importa app
```

- Los routers leen el estado como `c.session`, `c.repository`, etc. (`from transcriptor import container as c`), así que una prueba lo reemplaza con `patch('transcriptor.container.X')` o `patch.object(container, 'X')`.
- `container.py` todavía es grande: tiene `Session` (≈770 líneas) y los helpers que usan varias rutas. Algunos lanzan `HTTPException`. La fase 2 los reparte por dominio y deja `container.py` solo como lugar de armado.
- `events.py` no se creó todavía: `broadcast` y `/ws` siguen en `container.py` y `api/system.py`.
- FastAPI 0.16x envuelve cada router incluido (`_IncludedRouter`); `test_architecture` lo recorre para comparar las rutas.

## 2. Hacia dónde vamos

Inspirado en Laravel (rutas y controladores delgados, servicios, repositorios, un contenedor que arma todo), pero con lo idiomático de Python y FastAPI. No usaremos un framework nuevo ni reescribiremos nada.

```
app.py                  arranque: argumentos, crea la app, monta routers, abre ventanas   (≈ public/index.php + bootstrap/)
transcriptor/
  container.py          crea y guarda los servicios compartidos (session, dictation, repository…)  (≈ service container)
  events.py             broadcast a /ws                                                    (≈ events / broadcasting)
  api/                  un APIRouter por dominio; solo validan, llaman y responden         (≈ routes/ + Controllers + FormRequests)
    sessions.py  dictations.py  dictionary.py  analysis.py  insights.py
    capture.py   settings.py    window.py      calls.py     system.py
    schemas.py          modelos Pydantic de petición
  capture/              Session (controlador de la grabación), audio, recording, transcriber, speech_detection, probe
  dictation/            dictation, store, hotkey, paste
  meetings/             repository, edits, export, compression, trash
  dictionary/           corrections, mapping_store, personal_terms, vocabulary, review
  analysis/             queue, pipeline, templates, insights, insight_rules
  platform/             desktop, call_detector, diagnostics  (todo lo que es solo Windows)
  settings.py
static/                 sin cambios
tests/                  las pruebas, con la misma forma de carpetas
tools/                  sin cambios
```

### Reglas
1. **Un router no toca archivos ni hilos.** Valida la entrada (Pydantic), llama a un servicio y traduce sus errores a HTTP (`KeyError`→404, conflicto→409, `ValueError`→400).
2. **Los servicios no importan FastAPI.** Esto ya se cumple hoy; se mantiene.
3. **El estado compartido vive en `container.py`.** Los routers lo leen de ahí, no de globales sueltos. Una prueba lo reemplaza en un solo lugar.
4. **Las dependencias apuntan hacia abajo:** `api` → dominio → `settings`/archivos. Un módulo de dominio nunca importa `api` ni `app`.
5. **Lo que es solo Windows va en `platform/`.** Así se ve qué partes se pueden probar en Linux.
6. **Cada fase deja todo igual para la persona.** Mismas rutas HTTP, mismos archivos, mismas pruebas en verde y validador hasta su parada conocida. Una fase no mezcla cambios de comportamiento.

### Trampa conocida
`python app.py` carga el archivo como `__main__`, no como `app`. Si un router hace `import app`, Python carga una **segunda copia** con su propio estado. Por eso el estado va a `transcriptor/container.py` y los routers nunca importan `app`.

## 3. Fases

| Fase | CHG | Qué se mueve | Riesgo | Cómo se comprueba |
|---|---|---|---|---|
| 1 ✔ | CHG-022 | Los modelos Pydantic de `app.py` pasan a `api/schemas.py`; el estado a `container.py`; las rutas a un `APIRouter` por dominio. `Session` aún no se mueve. Las pruebas parchean `container.*` en vez de `app.*`. | Medio: muchas líneas, ninguna lógica nueva | `python -m unittest`, validador, y la lista de rutas (`app.routes`) idéntica antes y después |
| 2 | CHG-023 | Los módulos de dominio pasan a paquetes (`transcriptor/dictionary/…`), con `Session` en `capture/`. Durante una versión, un archivo de reexportación en la raíz mantiene los imports viejos. | Bajo: solo imports | Pruebas, más un `import` de cada nombre viejo |
| 3 | CHG-024 | Las pruebas pasan a `tests/` y se quitan las reexportaciones. Se ajustan `transcriptor.bat`, el validador y el README. | Bajo | `python -m unittest discover tests`, más arrancar con `transcriptor.bat` en Windows |

Cada fase es un CHG aparte, se aprueba por separado y se puede detener sin dejar el código a medias. Una lista de rutas idéntica en la fase 1 garantiza que las ventanas no notan nada.

## 4. Qué no se cambia
- La interfaz en `static/`: scripts clásicos, sin build ni framework de JS.
- Los formatos de archivo: sesiones, dictados, TSV y `settings.json`.
- FastAPI, pywebview y el arranque por `transcriptor.bat`.
