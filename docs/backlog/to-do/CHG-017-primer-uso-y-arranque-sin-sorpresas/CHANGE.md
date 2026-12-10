# CHG-017 · Primer uso y arranque sin sorpresas
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: la primera vez, una bienvenida corta te deja descargar el modelo, elegir micrófono y atajo de dictado. Tu micrófono queda encendido. Cerrar el widget con ✕ durante una reunión ya no la termina, y la bandeja muestra un punto rojo mientras grabas.
- Cómo comprobarlo tú: borra `settings.json`, abre la app y sigue la bienvenida; inicia una reunión, pulsa ✕ y mira que siga grabando en la bandeja.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Arreglos que molestan a diario: el micrófono viene apagado por defecto (`settings.py`), sin modelo Iniciar solo dice «Descarga el modelo en Ajustes», ✕ termina la grabación (`/close` → `session.stop()`), el ícono de la bandeja no cambia al grabar y quedan textos que dicen «Sesiones» (`index.html`, `app.py` notify).

## 2. Producto (product-manager)
- Problema / usuario: la primera reunión sale sin la voz propia o no arranca; un clic en ✕ corta una reunión.
- Incluye: bienvenida de primer uso (modelo con progreso, micrófono, atajo); micrófono encendido por defecto; «Descargar modelo» con progreso dentro del widget cuando falta; ✕ en reunión oculta el widget y la grabación sigue (aviso en la bandeja); ícono de bandeja con estado de grabación y «Terminar reunión» en su menú; «Sesiones» → «Reuniones» en los textos restantes.
- No incluye: detección de llamadas (CHG-015).
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un primer uso sin modelo, cuando abro la app, entonces la bienvenida permite descargarlo sin ir a Ajustes.
  - Dado una reunión grabando, cuando pulso ✕, entonces el widget se oculta, la grabación sigue y la bandeja lo indica.
  - Dado una grabación, entonces el ícono de la bandeja cambia y su menú ofrece Terminar reunión.
  - Ningún texto visible dice «Sesiones».

## 3. UX/UI
<!-- Sin pantallas: escribe "No aplica — motivo" en cada parte. Con UI, approve exige un boceto ASCII en un bloque de código. Si hay flujo, agrega un diagrama en un bloque mermaid. -->
### 3.1 Experiencia (ux-designer)
- Flujo y cantidad de pasos:
- Qué contiene cada pantalla y qué es lo más importante:
- Estados (vacío / carga / error / éxito / validaciones):
- Información necesaria y momento de presentación:
- Accesibilidad de uso (teclado, foco, errores):

### 3.2 Visual (ui-designer)
- Distribución:
- Componentes existentes a reutilizar (ruta):
- Jerarquía, color, tipografía y espaciado (tokens):
- Responsive y contraste:

### 3.3 Escritura (ux-writer)
- Ubicación y estado:
- Textos finales (variables y variantes):
- Reglas de docs/UX-WRITING.md aplicadas:
- Criterios de aceptación de los textos:

## 4. Diseño técnico (software-architect)
- Archivos a crear / modificar:
- Enfoque y patrones a seguir:
- Riesgos y mitigación:
- Qué NO tocar:

## 5. Pruebas (qa-tester)
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
- Comando para verificar:
- Regresión a vigilar:

## 6. Documentación (tech-writer)
- Docs a actualizar:

## 7. Tareas
<!-- Primero lo que cambia para el usuario; el detalle técnico después. Formato:
- [ ] T1 · qué cambia (en simple) — Resp: developer — Modelo: perfil — Archivos: … — Hecho cuando: … -->

## 8. Bitácora de implementación (developer)

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-10 — Origen: análisis de usabilidad pedido por el usuario. Hallazgos UX-14 a UX-17.
- PREGUNTA: ¿micrófono encendido por defecto o elección en la bienvenida?
