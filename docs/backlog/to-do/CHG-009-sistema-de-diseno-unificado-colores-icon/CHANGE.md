# CHG-009 · Sistema de diseño unificado: colores, iconos y diálogos propios
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** CHG-010, CHG-011, CHG-012, CHG-013, CHG-014 (dependen de este)

## 0. En palabras simples
- Qué vas a ver distinto:
  - Las tres ventanas (widget, Sesiones y aviso de dictado) usan los mismos colores, tamaños de letra y esquinas.
  - Los emoji de los botones (▤ ◉ 📌 ⚙ ⚑ 💾 🎙 🔊) se cambian por iconos de línea iguales en todas partes.
  - Las confirmaciones y preguntas («¿Borrar?», «Nuevo nombre») salen en un diálogo de la app, no en la ventanita gris del sistema.
- Cómo comprobarlo tú:
  1. Abre el widget y Sesiones lado a lado: el fondo, el azul y el texto gris coinciden.
  2. Borra un dictado o renombra un marcador: aparece un diálogo con el estilo de la app.

## 1. Resumen
Hoy hay tres juegos de colores (widget, Sesiones, aviso) y más de 15 colores fijos en `manager.css`, emoji como iconos y `confirm()`/`prompt()` nativos. Se crea `static/tokens.css` (tema oscuro único), `static/icons.js` (iconos SVG de línea) y `static/ui-dialogs.js` (confirmar/pedir texto), y se migran las tres ventanas a ellos. Es la base de CHG-010 a CHG-014. Reglas en docs/UI-DESIGN.md.

## 2. Producto (product-manager)
- Problema / usuario: El aspecto es incoherente entre ventanas y cada cambio de UI añade colores y tamaños sueltos; los diálogos nativos rompen el estilo y no siguen el modo discreto.
- Incluye:
  - tokens de color, tipografía (6 tamaños), espaciado y radios
  - conjunto de iconos SVG y sustitución de todos los emoji/glifos
  - diálogo propio que reemplaza todos los confirm()/prompt()/alert()
  - prefers-reduced-motion en las tres ventanas
- No incluye:
  - cambiar la estructura o navegación de las ventanas (CHG-010 en adelante)
  - tema claro
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el repo, cuando busco colores hexadecimales en `static/` fuera de `tokens.css` y de los logotipos, entonces no hay ninguno.
  - Dado el código, cuando busco `confirm(`, `prompt(` o `alert(` en `static/`, entonces no aparece ninguno.
  - Dadas las capturas de Playwright a 1100×760 y 760×500 y del widget, cuando las comparo con las anteriores, entonces la disposición es la misma y solo cambian colores, iconos y tipografía.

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
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UI-1, UI-2, UI-3, UI-4, UI-5, UI-10, UX-7 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
