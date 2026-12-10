# Hallazgos · ux-designer
_Auditoría del 2026-12-09, con Hex (anomalyco/hex) como referente: se toman ideas, no aspecto._

| # | Hallazgo | Dónde | Propuesta | CHG |
|---|---|---|---|---|
| UX-1 | La ventana «Sesiones» solo piensa en reuniones: Dictados, Diccionario y Configuración son modales que se abren desde la botonera | `manager.html` | Ventana principal con barra lateral: Reuniones, Dictados, Diccionario y Ajustes | CHG-010 |
| UX-2 | Dictados va en un modal con tarjetas, «Cargar más» y los ajustes en un `<details>` al final; no se puede tener abierto mientras se trabaja en otra cosa | `manager.html:169-191`, `dictations.js` | Sección propia lista→detalle, con datos del dictado y menú de retención | CHG-011 |
| UX-3 | El Diccionario es un modal de 1040×820 con pestañas internas y se abre desde otros sitios con `openDictionary({view})` | `manager.html:104-157` | Sección con selector de vista y rutas `#/diccionario/<vista>` | CHG-012 |
| UX-4 | Los ajustes están repartidos en 3 sitios: ⚙ del widget, el modal «Configurar análisis» y el `<details>` de Dictados. CHG-004 decía que los de dictado irían en Configuración | `index.html:209-288`, `manager.html:71-103`, `manager.html:169-191` | Una sola sección Ajustes con grupos | CHG-013 |
| UX-5 | No hay rutas: ni la bandeja ni el widget pueden abrir una sección concreta | `desktop.py:105-117`, `session.js:24-33` | Rutas por hash y `POST /show-manager {route}` | CHG-010 |
| UX-6 | El estado de captura en Sesiones es solo una insignia: para pausar o terminar hay que ir al widget | `manager.html` `#captureState` | Estado en la cabecera de cada sección, con Pausar y Terminar | CHG-010 |
| UX-7 | Quedan `confirm()` y `prompt()` nativos: renombrar marcadores, continuar el análisis, compresión, borrar dictados, borrar reglas, «Abrir archivo» en el navegador y cerrar el widget | varios | Diálogo propio reutilizable `ui-dialogs.js` | CHG-009 |
| UX-8 | Las listas no se recorren con el teclado (↑/↓) ni agrupan por día | `manager.js`, `dictations.js` | Patrón lista→detalle de UX-DESIGN §3 | CHG-010/011 |
| UX-9 | En el widget, las funciones de uso poco frecuente (fijar encima, Sesiones, discreto) ocupan la cabecera | `index.html:177-180` | Moverlas a un menú ⋯ | CHG-014 |
| UX-10 | El detalle de un dictado no dice con qué micrófono, modelo o idioma se hizo | `dictations.js` | Tabla de datos en el detalle (idea de Hex) | CHG-011 |

_Segunda auditoría del 2026-12-10, tras CHG-009 a CHG-014: idea de Hex de sugerir grabar y revisión de usabilidad._

| # | Hallazgo | Dónde | Propuesta | CHG |
|---|---|---|---|---|
| UX-11 | Hay que acordarse de iniciar la captura; si se olvida, la reunión se pierde | widget | Sugerir grabar al detectar que una app de llamadas abre el micrófono (registro de privacidad de Windows, sin dependencias) | CHG-015 |
| UX-12 | «Mis términos» no llega al modelo; el vocabulario de Whisper sale en silencio de los destinos con mayúscula de los mappings | `personal_terms.py`, `corrections.hotwords()` | Vista Vocabulario explícita, separada de Reemplazos | CHG-016 |
| UX-13 | El archivo de mappings se gestiona en dos sitios (Ajustes › Modelo y Diccionario) y el predeterminado es una ruta del autor; Reglas de insights viven en el Diccionario | `settings.js`, `corrections.py:7`, `manager.html` | Archivo solo en Reemplazos, predeterminado personal; reglas a Ajustes › Análisis; «mapping» → «reemplazo» | CHG-016 |
| UX-14 | El micrófono viene apagado por defecto: la voz propia no se graba | `settings.py` | Encendido por defecto o elección en la bienvenida | CHG-017 |
| UX-15 | Sin modelo, Iniciar solo dice «Descarga el modelo en Ajustes»; no hay primer uso | `index.html` | Bienvenida y descarga con progreso desde el widget | CHG-017 |
| UX-16 | ✕ en el widget termina la reunión sin preguntar | `app.py` `/close`, `desktop.py` | Durante una reunión, ✕ oculta y la grabación sigue | CHG-017 |
| UX-17 | La bandeja no muestra que se graba; quedan textos «Sesiones» | `desktop.py`, `index.html`, `app.py` notify | Ícono con estado, Terminar en el menú, textos «Reuniones» | CHG-017 |
| UX-18 | La búsqueda de reuniones solo mira el título | `manager.js` | Búsqueda en el texto con fragmento | CHG-018 |
| UX-19 | Exportar se limita a Obsidian, Insiders o copiar | `manager.html` | Guardar como .md/.txt/.docx, abrir carpeta | CHG-018 |
| UX-20 | Renombrar es doble clic en un título que también arrastra | `index.html` | Lápiz visible y nombre al terminar | CHG-018 |
| UX-21 | Análisis expone tokens, RPM/TPM y encoding a todos | `manager.html` Análisis | Proveedores predefinidos; detalle solo en Personalizado | CHG-019 |
| UX-22 | Las reuniones no se relacionan con el calendario (título, aviso previo) | — | Idea para después: exige permisos y cuentas | — |
