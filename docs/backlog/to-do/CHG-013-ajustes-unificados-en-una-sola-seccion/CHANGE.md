# CHG-013 · Ajustes unificados en una sola sección
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** Depende de CHG-010 · Relacionado: CHG-011, CHG-014

## 0. En palabras simples
- Qué vas a ver distinto:
  - Todos los ajustes en un solo lugar: la sección Ajustes, con grupos (Captura y audio, Modelo e idioma, Dictado, Análisis, Privacidad, Diagnóstico).
  - El ⚙ del widget abre esta sección en la ventana principal.
  - Ya no hay ajustes escondidos en Dictados ni en un modal de Configuración.
- Cómo comprobarlo tú:
  1. Pulsa ⚙ en el widget: se abre Ajustes.
  2. Cambia el idioma o el atajo de dictado: queda guardado sin pulsar Guardar.

## 1. Resumen
Hoy los ajustes están en tres sitios: `#settings` del widget, `#settingsDialog` (análisis, compresión, diagnóstico) y el `<details>` de Dictados. Se unifican en `#/ajustes/<grupo>` con filas icono+título+descripción+control (docs/UI-DESIGN §6) y guardado al cambiar, salvo Análisis (credenciales) que conserva Guardar y Probar conexión. El widget conserva solo la transparencia.

## 2. Producto (product-manager)
- Problema / usuario: El usuario no sabe dónde está cada ajuste; CHG-004 prometía los de dictado en Configuración y quedaron en el modal de Dictados.
- Incluye:
  - sección Ajustes con 6 grupos y rutas por grupo
  - migración de todos los campos de los 3 sitios sin perder ninguno
  - ⚙ del widget abre `#/ajustes`
  - guardado al cambiar
- No incluye:
  - nuevos ajustes
  - cambios en los endpoints salvo un agregador si hace falta
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado el inventario de campos de los 3 sitios actuales, cuando reviso Ajustes, entonces están todos.
  - Dado un cambio en un ajuste, cuando reinicio la app, entonces se conserva.
  - Dada la API key, cuando la escribo, entonces solo se guarda al pulsar Guardar.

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
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UX-4 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
