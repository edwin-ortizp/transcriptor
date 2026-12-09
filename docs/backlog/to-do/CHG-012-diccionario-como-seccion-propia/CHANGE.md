# CHG-012 · Diccionario como sección propia
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** Depende de CHG-010

## 0. En palabras simples
- Qué vas a ver distinto:
  - El Diccionario deja de ser una ventana emergente grande: es una sección con cuatro vistas (Sistema, Mis mappings, Mis términos, Reglas de insights).
  - «Crear mapping» desde la transcripción o desde una palabra sospechosa te lleva a la vista Mis mappings con el texto ya puesto.
- Cómo comprobarlo tú:
  1. Selecciona texto en una transcripción y pulsa «Crear mapping»: se abre Diccionario › Mis mappings con el formulario lleno.
  2. Vuelve atrás: regresas a la reunión donde estabas.

## 1. Resumen
El modal `#dictionaryDialog` (1040×820 con pestañas internas) pasa a la sección `#/diccionario/<vista>` con selector de vista en la cabecera. `window.openDictionary({view})` se sustituye por navegación a la ruta, conservando el prellenado. Se reutilizan los renderizadores de `dictionary.js`, `personal-terms.js` e `insight-rules.js`.

## 2. Producto (product-manager)
- Problema / usuario: El modal del diccionario tapa la reunión y no se puede volver al punto de origen; no se puede enlazar a una vista.
- Incluye:
  - sección con 4 vistas y rutas
  - enlaces profundos desde «Crear mapping» y tarjetas de revisión, con vuelta atrás
  - estado vacío por vista
- No incluye:
  - cambios en la lógica de mappings, términos o reglas
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado «Crear mapping» con texto seleccionado, cuando lo pulso, entonces se abre `#/diccionario/mappings` con el texto prellenado.
  - Dado que vengo de una reunión, cuando pulso Atrás, entonces vuelvo a esa reunión y pestaña.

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
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UX-3 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
