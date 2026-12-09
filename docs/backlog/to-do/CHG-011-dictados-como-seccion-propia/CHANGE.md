# CHG-011 · Dictados como sección propia
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** Depende de CHG-010 · Relacionado: CHG-004, CHG-005

## 0. En palabras simples
- Qué vas a ver distinto:
  - Dictados deja de ser una ventana emergente: es una sección de la barra lateral.
  - A la izquierda, la lista de dictados por día con la primera línea y la hora; a la derecha, el dictado elegido completo.
  - En el detalle ves con qué micrófono, modelo e idioma se hizo, el audio para escucharlo y botones de Copiar y Borrar.
  - Arriba a la derecha, «Se guardan 30 días ▾» para cambiar la retención.
- Cómo comprobarlo tú:
  1. Dicta algo con Ctrl+D: aparece arriba en la lista sin recargar.
  2. Elige un dictado: ves el texto, el audio y sus datos; Copiar lo pone en el portapapeles.

## 1. Resumen
El modal `#dictationsDialog` (tarjetas, «Cargar más» y ajustes en `<details>`) se convierte en la sección `#/dictados` con patrón lista→detalle, tabla de datos (duración, micrófono, modelo, idioma) y menú de retención en la cabecera. Los ajustes de dictado se mueven a Ajustes › Dictado (CHG-013); mientras tanto quedan en un enlace «Ajustes de dictado» de la cabecera. Se reutilizan los cargadores de `dictations.js`.

## 2. Producto (product-manager)
- Problema / usuario: Revisar y reutilizar dictados obliga a abrir un modal que tapa todo; no se sabe con qué micrófono o modelo salió un dictado.
- Incluye:
  - sección lista→detalle con búsqueda y agrupación por día
  - detalle con audio, Copiar, menú ⋯ (Volver a transcribir, Borrar…) y tabla de datos
  - menú de retención
  - actualización en vivo por `/ws`
- No incluye:
  - cambios en el flujo de dictado, el atajo o el aviso
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un dictado nuevo, cuando termina, entonces aparece arriba en la lista sin recargar.
  - Dado el modo discreto, cuando abro Dictados, entonces el texto está oculto y no puedo copiar ni reproducir.
  - Dado que el dictado no guarda micrófono o modelo (dictados viejos), cuando lo abro, entonces la fila muestra «—».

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
- 2026-12-09 — Creado en to-do/ (Borrador, nivel M)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UX-2, UX-8, UX-10 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
