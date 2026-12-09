# CHG-010 · Ventana principal con barra lateral y estado de captura
**Estado:** Borrador
**Nivel:** L
**Modelo sugerido:** razonamiento
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-09 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** Depende de CHG-009 · Base de CHG-011, CHG-012, CHG-013

## 0. En palabras simples
- Qué vas a ver distinto:
  - La ventana «Sesiones» pasa a ser la ventana principal, con una barra a la izquierda: Reuniones, Dictados, Diccionario y Ajustes.
  - Desaparece la fila de botones de arriba (Widget, Dictados, Diccionario, Ocultar, Configuración).
  - Mientras grabas, arriba a la derecha de cualquier sección ves el punto rojo, el tiempo y los botones Pausar y Terminar.
  - En el detalle de una reunión, las acciones poco usadas (Renombrar, Insiders, Eliminar…) van en un menú ⋯.
- Cómo comprobarlo tú:
  1. Abre la ventana: ves la barra lateral con las cuatro secciones.
  2. Inicia una reunión desde el widget y cambia de sección en la ventana: el tiempo sigue visible y Pausar funciona.
  3. En la bandeja, «Abrir sesiones» abre directamente Reuniones.

## 1. Resumen
La ventana de Sesiones solo piensa en reuniones y usa una botonera de botones de texto para abrir modales. Se reestructura como ventana principal con barra lateral, enrutado por hash (`#/reuniones/<id>`…), cabecera de sección de 52 px con estado de captura accionable, y el detalle de reunión con metadatos, título grande, 1-3 iconos y menú ⋯. En este CHG las secciones Dictados, Diccionario y Ajustes pueden seguir abriendo los modales actuales; CHG-011/012/013 los convierten. Reglas en docs/UX-DESIGN.md §2-3.

## 2. Producto (product-manager)
- Problema / usuario: Navegar a Dictados, Diccionario o ajustes exige abrir modales; no hay rutas para que el widget o la bandeja abran algo concreto; para pausar hay que ir al widget.
- Incluye:
  - barra lateral (solo iconos por debajo de 850 px) con pie: modo discreto, Mostrar widget, versión
  - enrutado por hash y `POST /show-manager {route}`
  - cabecera de sección con estado de captura, Pausar y Terminar
  - lista de reuniones agrupada por día y navegable con ↑/↓
  - detalle de reunión con menú ⋯
- No incluye:
  - convertir Dictados, Diccionario y Ajustes en secciones (CHG-011/012/013)
  - cambios en las pestañas internas de la reunión más allá de su estilo
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dada la ventana a 1100×760 y a 760×500, cuando la abro, entonces veo la barra lateral y la lista de reuniones sin desbordes.
  - Dada una reunión en curso, cuando estoy en cualquier sección, entonces veo el tiempo y puedo pausar y terminar.
  - Dado `#/reuniones/<id>` en la URL, cuando recargo, entonces se abre esa reunión.
  - Dado el modo discreto, cuando lo activo desde la barra lateral, entonces se oculta el contenido en ambas ventanas como hoy.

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
- 2026-12-09 — Creado en to-do/ (Borrador, nivel L)
- 2026-12-09 — Origen: plan de rediseño de UI con Hex (anomalyco/hex, MIT) como referente; se toman ideas, no código ni aspecto. Hallazgos: UI-6, UI-7, UX-1, UX-5, UX-6, UX-8 (docs/backlog/ui-designer.md, ux-designer.md). Pendiente especificar §3-§7 con la skill team.
