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
