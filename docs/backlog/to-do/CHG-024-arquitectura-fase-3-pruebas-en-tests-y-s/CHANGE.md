# CHG-024 · Arquitectura fase 3: pruebas en tests/ y sin reexportaciones
**Estado:** Borrador
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: nada en la app. Las pruebas pasan a la carpeta `tests/` y la raíz del repositorio queda con muy pocos archivos.
- Cómo comprobarlo tú: abre la app con `transcriptor.bat` como siempre; y si corres pruebas, el comando es `python -m unittest discover tests`.

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
Fase 3 de `docs/ARCHITECTURE.md`, después de CHG-023. Las 22 pruebas pasan a `tests/` con la misma forma de carpetas que `transcriptor/`, y se quitan los archivos de reexportación de la fase 2.

## 4. Diseño técnico
- Archivos: `test_*.py` → `tests/`; se borran los reexportadores de la raíz; se ajustan `tools/validate_session_ui.py`, `transcriptor.bat` (si hace falta), README «Validación de desarrollo» y docs/TESTING si existe.
- Riesgo: herramientas que importaban nombres viejos → se buscan con `grep` antes de borrar.
- No tocar: comportamiento, `static/`.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Toda la suite desde tests/ y el validador | regresión | todos | `python -m unittest discover tests`, `tools/validate_session_ui.py` |

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [ ] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [ ] T1 · Pruebas a tests/ y sin reexportaciones — Resp: developer — Modelo: estandar — Archivos: tests/**, raíz — Hecho cuando: la suite pasa desde tests/
- [ ] T2 · Documentación y comandos — Resp: developer — Modelo: estandar — Archivos: README.md, docs/ARCHITECTURE.md — Hecho cuando: los comandos del README funcionan
- [ ] T3 · Verificar en Windows con transcriptor.bat — Resp: qa-tester — Hecho cuando: la app abre y graba

## 8. Bitácora de implementación (developer)

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel S)
