# CHG-023 · Arquitectura fase 2: módulos de dominio en paquetes
**Estado:** Borrador
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: nada en la app. Los archivos del código se ordenan en carpetas por tema (captura, dictado, reuniones, diccionario, análisis, Windows) en vez de estar todos sueltos en la raíz.
- Cómo comprobarlo tú: usa la app como siempre; todo debe funcionar igual.

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
Fase 2 de `docs/ARCHITECTURE.md`, después de CHG-022. Los 30 módulos de dominio de la raíz pasan a paquetes dentro de `transcriptor/` (capture, dictation, meetings, dictionary, analysis, platform); `Session` sale de `app.py` hacia `transcriptor/capture/session.py`. Solo cambian los imports.

## 4. Diseño técnico
- Archivos: los módulos de la raíz → `transcriptor/<paquete>/`; en la raíz queda, durante una versión, un archivo de una línea por módulo que reexporta el nuevo (`from transcriptor.dictionary.corrections import *`), para no romper imports de herramientas.
- Se usa `git mv` para conservar el historial de cada archivo.
- Riesgo: parches `patch('modulo.X')` en pruebas → se actualizan a la ruta nueva.
- No tocar: `static/`, rutas HTTP, formatos de archivo, comportamiento.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Toda la suite y el validador | regresión | todos | `python -m unittest`, `tools/validate_session_ui.py` |
| Cada nombre viejo sigue importando | unitaria | backend | `test_architecture.test_old_imports` |
| Ningún módulo de dominio importa `fastapi` ni `transcriptor.api` | estático | backend | `test_architecture.test_layers` |

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [ ] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->
- [ ] T1 · Mover los módulos a paquetes con reexportaciones — Resp: developer — Modelo: estandar — Archivos: transcriptor/**, *.py de la raíz — Hecho cuando: la suite pasa
- [ ] T2 · Session a transcriptor/capture/session.py — Resp: developer — Modelo: estandar — Archivos: app.py, transcriptor/capture/session.py — Hecho cuando: la suite y el validador pasan
- [ ] T3 · Documentación — Resp: developer — Modelo: estandar — Archivos: docs/ARCHITECTURE.md — Hecho cuando: la fase 2 figura como hecha
- [ ] T4 · Verificar en Windows: grabar, dictar y abrir Diccionario — Resp: qa-tester — Hecho cuando: todo funciona igual

## 8. Bitácora de implementación (developer)

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel S)
