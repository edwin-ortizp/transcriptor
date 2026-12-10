# CHG-015 · Sugerir grabar al detectar una llamada
**Estado:** Borrador
**Nivel:** L
**Modelo sugerido:** razonamiento
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: cuando empieza una llamada en Teams, Zoom, Meet, Webex, Slack o Discord, aparece una ventanita abajo a la derecha: «Llamada de Teams detectada · ¿Grabar y transcribir la reunión?» con Grabar y Ahora no. Al terminar la llamada te pregunta si terminas la reunión.
- Cómo comprobarlo tú: abre una llamada de prueba en Teams o Meet; en unos segundos sale la sugerencia; Grabar abre el widget grabando con el título «Llamada de Teams».

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Idea tomada de Hex (anomalyco/hex, MIT; se toma la idea, no el código). Hoy hay que acordarse de abrir el widget y pulsar Iniciar; si se olvida, la reunión se pierde. Un hilo ligero mira qué app tiene el micrófono abierto (registro de privacidad de Windows `CapabilityAccessManager\ConsentStore\microphone`, `LastUsedTimeStop = 0`, leído con `winreg` cada 2–3 s) y, si es una app de llamadas conocida o un navegador con título de llamada (`EnumWindows`), ofrece grabar. Sin dependencias nuevas ni audio ni red.

## 2. Producto (product-manager)
- Problema / usuario: quien graba reuniones olvida iniciar la captura o pierde los primeros minutos.
- Incluye: detección local en Windows; ventanita de sugerencia sin robar el foco (Grabar, Ahora no, ⋯ No sugerir para <app>), oculta a los 30 s; sugerencia de terminar cuando la app suelta el micrófono 30 s (Terminar reunión / Seguir grabando); interruptor «Sugerir grabar al detectar una llamada» y lista de apps excluidas en Ajustes › Captura y audio; el detector se pausa mientras se graba o dicta y excluye al propio Transcriptor.
- No incluye: calendario, grabar automáticamente sin preguntar (pregunta abierta), macOS/Linux (el detector queda apagado), leer URLs del navegador.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado que Teams toma el micrófono durante 3 s, cuando no hay grabación, entonces aparece la sugerencia con «Llamada de Teams detectada».
  - Dado «Ahora no», cuando la misma app sigue con el micrófono, entonces no vuelve a sugerir hasta que lo suelte 60 s.
  - Dado «No sugerir para Teams», entonces Teams no vuelve a sugerir y aparece en la lista de excluidas de Ajustes.
  - Dado un navegador con el micrófono 20 s sin título reconocido, entonces sugiere «Llamada en Chrome detectada».
  - El detector no consume más de 0,1 % de CPU en reposo.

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
- 2026-12-10 — Creado en to-do/ (Borrador, nivel L)
- 2026-12-10 — Origen: análisis de Hex pedido por el usuario. Hallazgo UX-11 (docs/backlog/ux-designer.md).
- 2026-12-10 — Limitaciones conocidas: en el navegador solo se ve el título de la pestaña activa; una app conocida puede abrir el micrófono sin estar en llamada (se amortigua con la espera de 3 s y «Ahora no»).
- PREGUNTA: ¿la sugerencia viene activada por defecto?
- PREGUNTA: ¿se ofrece «Grabar siempre para <app>» (grabar sin preguntar), como Hex?
