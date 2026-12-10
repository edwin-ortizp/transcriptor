# CHG-018 · Buscar en el texto, exportar y renombrar reuniones
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: la búsqueda de Reuniones encuentra palabras dentro del texto y muestra el fragmento; cada reunión tiene «Guardar como…» (.md, .txt, .docx), «Abrir carpeta» y un lápiz para renombrar; al terminar una reunión se pide su nombre.
- Cómo comprobarlo tú: busca una palabra que se dijo en una reunión; expórtala a .docx y ábrela en Word.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Hoy la búsqueda de reuniones solo mira el título y corre en el navegador (`manager.js`), exportar se limita a Obsidian, Insiders o copiar, y renombrar es doble clic en el título del widget, que también sirve para arrastrar.

## 2. Producto (product-manager)
- Problema / usuario: encontrar «la reunión donde se habló de X» y compartir el texto con otros.
- Incluye: búsqueda en el servidor sobre título y texto con fragmento resaltado (como Dictados); «Guardar como…» .md/.txt/.docx; «Abrir carpeta» y «Abrir con la app predeterminada»; lápiz de renombrar en el detalle; pedir nombre al terminar, con sugerencia del análisis si existe.
- No incluye: PDF, compartir por enlace.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado una reunión con «presupuesto» en el texto, cuando busco «presupuesto», entonces aparece con el fragmento resaltado.
  - Dado una reunión, cuando elijo Guardar como… .docx, entonces el archivo abre en Word con hablantes y horas.
  - Dado que termino una reunión, entonces se me pide un nombre y puedo omitirlo.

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
- 2026-12-10 — Origen: análisis de usabilidad pedido por el usuario. Hallazgos UX-18 a UX-20.
- PREGUNTA: ¿la búsqueda en el texto usa un índice (SQLite FTS) o lectura directa de los archivos?
