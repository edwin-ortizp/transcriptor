# CHG-022 · Arquitectura fase 1: app.py en routers por dominio
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: nada en la app. El archivo central `app.py` deja de tener 3.100 líneas: cada área (reuniones, dictados, diccionario, análisis, ajustes, ventanas) pasa a su propio archivo, como las rutas y controladores de Laravel.
- Cómo comprobarlo tú: usa la app como siempre (grabar, dictar, Diccionario, Ajustes, análisis). Todo debe funcionar igual.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Fase 1 de `docs/ARCHITECTURE.md`. `app.py` mezcla el arranque, unos 40 objetos globales, 37 modelos Pydantic y 120 rutas de 10 dominios. Se separa sin cambiar el comportamiento:
- el estado compartido pasa a `transcriptor/container.py`;
- los modelos de petición pasan a `transcriptor/api/schemas.py`;
- las rutas pasan a un `APIRouter` por dominio en `transcriptor/api/`.

`Session` y los módulos de dominio no se mueven en esta fase.

## 2. Producto (product-manager)
- Problema / usuario: el usuario (que también mantiene el código) quiere una organización tipo Laravel. Hoy cada cambio obliga a navegar un archivo enorme, y los cambios de distintas áreas chocan en el mismo archivo.
- Incluye: `container.py`, `events.py` (broadcast), `api/schemas.py` y routers por dominio (sessions, dictations, dictionary, analysis, insights, capture, settings, window, calls, system); `app.py` queda como arranque; las pruebas parchean `container.*`.
- No incluye: mover módulos de dominio (fase 2), mover pruebas (fase 3), cambios de rutas, textos o comportamiento.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el código antes y después, cuando se listan `app.routes` (método + ruta), entonces la lista es idéntica.
  - Dado `python -m unittest`, cuando corre, entonces pasan las mismas pruebas, más una prueba nueva de la lista de rutas.
  - Dado `app.py`, cuando se abre, entonces solo contiene argumentos, creación de la app, montaje de routers y ventanas (meta: < 400 líneas).

## 3. UX/UI
### 3.1 Experiencia (ux-designer)
- Flujo y cantidad de pasos: No aplica — no hay cambios de interfaz.
- Qué contiene cada pantalla y qué es lo más importante: No aplica — no hay cambios de interfaz.
- Estados (vacío / carga / error / éxito / validaciones): No aplica — mismos mensajes de error HTTP.
- Información necesaria y momento de presentación: No aplica.
- Accesibilidad de uso (teclado, foco, errores): No aplica.

### 3.2 Visual (ui-designer)
- Distribución: No aplica — sin cambios visuales.
- Componentes existentes a reutilizar (ruta): No aplica.
- Jerarquía, color, tipografía y espaciado (tokens): No aplica.
- Responsive y contraste: No aplica.

### 3.3 Escritura (ux-writer)
- Ubicación y estado: No aplica — los textos de error se mueven tal cual.
- Textos finales (variables y variantes): No aplica.
- Reglas de docs/UX-WRITING.md aplicadas: No aplica.
- Criterios de aceptación de los textos: los `detail` de los errores HTTP no cambian.

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar: `transcriptor/__init__.py`, `transcriptor/container.py`, `transcriptor/events.py`, `transcriptor/api/{schemas,sessions,dictations,dictionary,analysis,insights,capture,settings,window,calls,system}.py`; `app.py`; las pruebas que parchean `app.*`; `tools/validate_session_ui.py`.
- Enfoque y patrones a seguir:
  - Un router por PR interno: primero `dictionary`, que es pequeño, como plantilla; después el resto, con las pruebas en verde tras cada uno.
  - Los routers leen el estado con `from transcriptor import container as c` y `c.session`, `c.repository`…, nunca con `import app`.
  - `app.py` reexporta temporalmente los nombres que usan el validador y las pruebas, mientras se migran.
- Riesgos y mitigación:
  - (1) Doble carga de `app` como `__main__`: los routers no importan `app` (ver ARCHITECTURE §Trampa).
  - (2) Parches de prueba que dejan de surtir efecto: cada `patch('app.X')` pasa a `patch('transcriptor.container.X')`. Una prueba verifica que `app` ya no define rutas.
  - (3) El orden de registro de rutas importa con parámetros (`/sessions/search` antes de `/sessions/{sid}`). Se mitiga con la prueba de lista de rutas en orden.
- Qué NO tocar: `static/`, los módulos de dominio, `Session`, los formatos de archivo, las rutas y sus respuestas.

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Lista de rutas (método, ruta, orden) idéntica a la de referencia | unitaria | backend | `test_architecture.test_routes_unchanged` |
| `app.py` no define rutas y los routers no importan `app` | estático | backend | `test_architecture.test_layers` |
| Toda la suite y el validador | regresión | todos | `python -m unittest`, `tools/validate_session_ui.py` |
- Comando para verificar: `python -m unittest && python tools/validate_session_ui.py`
- Regresión a vigilar: WebSocket `/ws` y broadcast; el arranque con ventana nativa (`desktop`), que solo se ve en Windows.

## 6. Documentación (tech-writer)
- Docs a actualizar: `docs/ARCHITECTURE.md` (marcar la fase 1 hecha), README «Validación de desarrollo» si cambia algún comando.

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [ ] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [ ] T1 · Referencia de rutas y prueba de capas — Resp: developer — Modelo: estandar — Archivos: test_architecture.py — Hecho cuando: la lista actual queda guardada y la prueba pasa
- [ ] T2 · Estado compartido y eventos fuera de app.py — Resp: developer — Modelo: estandar — Archivos: transcriptor/container.py, transcriptor/events.py, app.py, test_*.py — Hecho cuando: las pruebas parchean container y pasan
- [ ] T3 · Modelos de petición y routers por dominio — Resp: developer — Modelo: estandar — Archivos: transcriptor/api/*.py, app.py — Hecho cuando: app.py solo arranca y la lista de rutas es idéntica
- [ ] T4 · Documentación — Resp: developer — Modelo: estandar — Archivos: docs/ARCHITECTURE.md — Hecho cuando: la fase 1 figura como hecha
- [ ] T5 · Verificar en Windows: grabar, dictar, Diccionario, Ajustes y análisis — Resp: qa-tester — Hecho cuando: todo funciona igual

## 8. Bitácora de implementación (developer)

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel M)
