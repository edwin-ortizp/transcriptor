# CHG-016 · Vocabulario y reemplazos por separado
**Estado:** Borrador
**Nivel:** M
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** — · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: el Diccionario separa «Vocabulario» (nombres y siglas que el modelo debe reconocer) de «Reemplazos» (cuando se transcriba X, escribir Y). Ya no hay una ruta de archivo en Ajustes, y puedes crear un reemplazo seleccionando una palabra en una reunión o un dictado.
- Cómo comprobarlo tú: agrega «Kubernetes» al vocabulario y «cubernetis → Kubernetes» a los reemplazos; dicta la palabra y mira que salga bien.

## 1. Resumen
<!-- Qué se cambia y por qué (3-5 líneas). Entendimiento aprobado por el usuario. -->
Hoy «Mis términos» no llega al modelo (solo evita palabras sospechosas en la revisión), mientras que el vocabulario que sí llega a Whisper se deduce en silencio de los destinos de los mappings que empiezan con mayúscula (`corrections.hotwords()`). El mismo archivo se gestiona en Ajustes › Modelo y en Diccionario › Mis mappings, el predeterminado es una ruta del autor (`corrections.py:7`) y las Reglas de insights viven en el Diccionario sin relación con el reconocimiento.

## 2. Producto (product-manager)
- Problema / usuario: no se entiende dónde enseñar palabras al modelo ni la diferencia entre términos y mappings.
- Incluye: vista Vocabulario (une Mis términos y los hotwords; se envía a Whisper; aviso cuando el modelo no lo usa, p. ej. Parakeet); vista Reemplazos con prueba en vivo y el archivo elegido ahí; predeterminado `%LOCALAPPDATA%\Transcriptor\mappings.tsv` creado al primer uso; «Diccionarios del sistema» como consulta secundaria; Reglas de insights pasan a Ajustes › Análisis; «Siempre escribir como…» desde una selección en reuniones y dictados; «mapping» → «reemplazo» en toda la UI.
- No incluye: cambiar el formato TSV, sincronización en la nube.
- Criterios de aceptación (Dado/Cuando/Entonces):
  - Dado un término en Vocabulario, cuando se transcribe con Whisper, entonces va en los hotwords aunque no exista un reemplazo.
  - Dado un usuario nuevo, cuando abre Reemplazos, entonces no ve una ruta inexistente: se crea su archivo personal al agregar el primero.
  - Dado que selecciono «cubernetis» en una reunión, cuando elijo «Siempre escribir como…» y escribo «Kubernetes», entonces queda un reemplazo nuevo.
  - Ajustes ya no tiene la fila «Diccionario de reemplazos».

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
- 2026-12-10 — Origen: análisis pedido por el usuario («los mappings son diferentes al diccionario»). Hallazgos UX-12 y UX-13.
- PREGUNTA: ¿los destinos con mayúscula de los reemplazos siguen entrando al vocabulario automáticamente, o solo lo que esté en Vocabulario?
- PREGUNTA: ¿se migra el archivo del autor (`dictate_mappings-tcl.tsv`) si existe, o se deja como archivo adicional?
