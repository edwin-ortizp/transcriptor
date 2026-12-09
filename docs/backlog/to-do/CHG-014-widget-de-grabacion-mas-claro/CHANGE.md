# CHG-014 · Widget de grabación más claro
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** Depende de CHG-009 · Relacionado: CHG-013 (⚙ abre Ajustes), CHG-007

## 0. En palabras simples
- Qué vas a ver distinto:
  - La barra de arriba del widget queda con: título, YO/OT, un menú ⋯, minimizar y cerrar. Sesiones, Discreto y Fijar encima pasan al menú ⋯.
  - Abajo, el botón de Iniciar/Pausar es el único destacado; Terminar queda como botón secundario.
  - Iconos de línea en lugar de emoji.
- Cómo comprobarlo tú:
  1. Abre el menú ⋯ del widget: están Sesiones, Modo discreto, Fijar encima y Ajustes.
  2. Graba una reunión: el botón principal destaca y Terminar no es rojo.

## 1. Resumen
La cabecera del widget tiene 8 controles de un carácter y el pie mezcla jerarquías. Se reduce la cabecera a 5 elementos con menú ⋯, se ordena el pie (botón principal único, fuentes YO/OT como pastillas con nivel, Marcar y Respaldo como iconos, Terminar secundario) y se adapta el modo discreto. Sin cambios de tamaño de ventana salvo necesidad.

## 2. Producto (product-manager)
- Problema / usuario: En un widget de 360 px los controles compiten; lo frecuente (iniciar/pausar) no destaca sobre lo raro (fijar encima).
- Incluye:
  - cabecera con menú ⋯
  - jerarquía del pie
  - modo discreto con los nuevos controles
  - accesibilidad: aria-label en todos los iconos
- No incluye:
  - el aviso de dictado (solo tokens, en CHG-009)
  - cambios en la captura
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el widget a 360×540 y a 300×360, cuando lo abro, entonces la cabecera y el pie caben sin desbordes.
  - Dado el modo discreto (320×64), cuando lo activo, entonces se ve el estado y los controles de iniciar/pausar.
  - Dado el teclado, cuando recorro el widget con Tab, entonces llego a todos los controles con foco visible.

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
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UI-8, UI-9, UX-9 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
