# UX-DESIGN · Lineamientos de experiencia
_Última actualización: 2026-12-09_

## 1. Superficies
| Superficie | Para qué | No es para |
|---|---|---|
| **Widget** | Controlar una reunión en vivo: iniciar, pausar, fuentes, marcar, ver el texto en vivo | Configurar, revisar sesiones pasadas |
| **Ventana principal** | Revisar, buscar y trabajar sobre reuniones, dictados y diccionario; todos los ajustes | Controles finos de captura (solo el estado y Pausar/Terminar) |
| **Aviso de dictado** | Mostrar que se está dictando, el nivel y el texto parcial | Cualquier interacción: nunca toma el foco |
| **Sugerencia de llamada** | Ofrecer grabar cuando una app de llamadas usa el micrófono (Grabar, Ahora no, No sugerir para…) y preguntar al terminar la llamada | Configurar; nunca toma el foco ni graba sin un clic (CHG-015) |
| **Bandeja** | Acceso rápido: mostrar el widget, abrir una sección, dictar, salir | Ajustes |

## 2. Navegación de la ventana principal
- La **barra lateral** tiene secciones fijas: Reuniones, Dictados, Diccionario y Ajustes. En el pie van el modo discreto y «Mostrar widget» (la versión no va en la barra: CHG-010).
- **Rutas por hash**, que se pueden enlazar desde el widget, la bandeja y otras secciones:
  - `#/reuniones`, `#/reuniones/<id>`, `#/reuniones/<id>/<pestaña>` (`transcripcion`, `marcadores`, `analisis`, `insights`, `palabras`)
  - `#/dictados`, `#/dictados/<id>`
  - `#/diccionario/vocabulario`, `#/diccionario/reemplazos`, `#/diccionario/sistema` (CHG-016; `terminos` y `mappings` redirigen, `reglas` lleva a `#/ajustes/analisis`)
  - `#/ajustes`, `#/ajustes/<grupo>`
- Al volver a una sección se recupera la última selección.
- Una ruta desconocida lleva a Reuniones. Si la reunión de la ruta ya no existe, se avisa «Esa reunión ya no existe» y se abre la primera.
- Seleccionar una reunión o una pestaña reescribe la ruta sin crear una entrada de historial; los clics en la barra lateral sí la crean.
- Las cuatro son secciones: Reuniones, Dictados (`#/dictados/<id>`, CHG-011), Diccionario (`#/diccionario/<vista>`, CHG-012) y Ajustes (`#/ajustes/<grupo>`, CHG-013). Ninguna se abre como diálogo; los diálogos quedan para las decisiones de §4.
- Los enlaces que llevan de una sección a otra («Crear reemplazo», «Ver vocabulario», «Ajustes de dictado…») crean historial: Atrás vuelve al punto de origen. Cambiar de vista o de elemento dentro de una sección solo reescribe la ruta.
- En modo discreto, la tapa «Contenido oculto» cubre la sección visible y se puede seguir navegando entre secciones; ninguna queda deshabilitada.
- Las herramientas propias de una sección van en su cabecera junto al título (en Dictados, «Audio: 30 días ▾» y ⋯ «Ajustes de dictado…»). «Preparar sesión» solo aparece en Reuniones.
- El **estado de captura** (punto, tiempo, título, Pausar/Reanudar y Terminar) aparece en la cabecera de todas las secciones mientras hay una reunión en curso. Terminar pide confirmación: «¿Terminar la reunión? / Se guardará y dejará de grabar». El título lleva a esa reunión.

## Anatomía
Toda pantalla de la ventana principal tiene la misma estructura (definida en CHG-010):

```
┌ barra lateral 200 ┬ cabecera de sección 52 px: título · [vista] ········ estado de captura / acción ┐
│ secciones         ├ lista 300 px (búsqueda ↻ ⋯, grupos por día) ┬ detalle: metadatos · título 22 · ⋯ │
│ ─────             │                                             │ contenido (pestañas, tablas…)      │
│ Modo discreto     │                                             │                                    │
│ Mostrar widget    │                                             │                                    │
└───────────────────┴─────────────────────────────────────────────┴────────────────────────────────────┘
```

**Plantillas de página** (cada CHG con UI nombra una en §3.1):
- **Lista y detalle:** barra lateral, cabecera de sección, lista y detalle. Para Reuniones y Dictados. El Diccionario usa su **variante de tabla**: la lista es una tabla a todo el ancho que se edita en su sitio, sin columna de detalle, y el selector de vista va en la cabecera.
- **Página de ajustes:** barra lateral, cabecera de sección y una sola columna de contenido de 640 px como máximo. Para Ajustes.
- **Diálogo:** las decisiones y confirmaciones de §4, sobre cualquier plantilla.
- **Widget:** la ventana flotante de captura, con cabecera, contenido en vivo y pie de controles. Tiene su propia estructura.

Por debajo de 850 px, la barra lateral mide 56 px y muestra solo iconos, y la lista mide 240 px.
- La cabecera de sección lleva como mucho un botón primario. Mientras se graba, no lleva ninguno: Pausar y Terminar son secundarios.

## 3. Patrón lista→detalle
- Reuniones y Dictados usan este patrón: búsqueda arriba de la lista, filas agrupadas por día (Hoy, Ayer, fecha) y detalle a la derecha.
- Sin selección, el detalle muestra un estado vacío: «Elige un dictado / Su texto y sus datos aparecen aquí».
- Fila de 52 px: título y hora; debajo, duración y estado del análisis (o «Grabando»/«En pausa» con el punto rojo). La reunión en curso va primero.
- La búsqueda de Reuniones filtra por título al instante y, 250 ms después, por el texto: esas filas crecen con un fragmento de 2 líneas y la coincidencia en `<mark>` (CHG-018).
- Estados vacíos de la lista: «Aún no hay reuniones / Prepara una sesión o inicia una desde el widget» y «No hay reuniones que coincidan / Prueba con otra búsqueda».
- Por debajo de 850 px la lista mide 240 px; por debajo de 620 px la lista y el detalle se apilan.

## 4. Cuándo usar un diálogo
Un diálogo solo se usa para:
1. Una decisión con varios campos que se confirma de una vez (Preparar sesión, Formato de análisis).
2. Confirmar algo destructivo o difícil de deshacer (Eliminar…, Borrar todo…). El foco empieza en Cancelar.
3. La vista previa de un cambio masivo (Reaplicar reemplazos). En un dictado, que es corto, basta una confirmación sin vista previa: «¿Aplicarlo también a este dictado?» con **Aplicar** (CHG-020).
4. Elegir entre pocas opciones excluyentes con `ui.choose` (Guardar como…: un botón por formato) o pedir un dato con `ui.prompt` (el nombre al terminar una reunión), CHG-018.

Las secciones de la app no van en diálogos. Los diálogos no se anidan; sí pueden ir uno tras otro (el siguiente abre cuando el anterior ya cerró).

## 5. Ajustes
- Todos los ajustes viven en **Ajustes**, en una sola página con grupos titulados (`#/ajustes/<grupo>` desplaza hasta el grupo):
  - **Captura y audio** (`captura`): carpeta de transcripciones, texto en vivo, detectar voz, comprimir audio de sesiones antiguas.
  - **Modelo e idioma** (`modelo`): modelo con descarga e importación, fuente de descarga, idioma, uso del procesador (sin GPU), liberar modelos sin uso. Los archivos de reemplazos están en Diccionario › Reemplazos (CHG-016).
  - **Dictado** (`dictado`): atajo, al terminar, sonidos, idioma, días de audio, dictado activado.
  - **Análisis** (`analisis`): proveedor (OpenAI, OpenRouter, Ollama local o Personalizado, CHG-019), modelo, clave, análisis automático y, solo en Personalizado, límites y tarifas con su subtítulo; después, las reglas de insights (CHG-016).
  - **Privacidad** (`privacidad`): modo discreto e insights en vivo (decide si se envía texto a la IA).
  - **Diagnóstico** (`diagnostico`): Comprobar.
- No hay pliegue de «Avanzado»: cada ajuste va bajo un grupo con título.
- Un cambio se guarda al hacerlo. Los campos de texto (rutas, días) se guardan al confirmar (Enter o al salir del campo), no en cada tecla; si el servidor rechaza un valor, la fila dice por qué y vuelve al guardado. Solo los grupos con credenciales (Análisis) llevan un botón Guardar y «Probar conexión», y una recarga no pisa lo que se está escribiendo.
- Mientras hay una reunión en curso, lo que la reunión ya usa (modelo, idioma, uso del procesador) queda desactivado con «Termina la reunión para cambiarlo».
- El widget no repite ajustes: su menú ⋯ tiene «Ajustes…», que abre esta sección. La transparencia del widget está en Captura y audio y se aplica al instante (CHG-014).
- Anatomía del widget (CHG-014): cabecera con título, fuentes YO/OT, ojo (modo discreto con un clic, `aria-pressed`, CHG-021), ⋯ (Abrir reuniones, Copiar texto, Abrir .txt · Fijar encima · Ajustes…), — y ✕; pie con las fuentes (el nivel las llena por dentro), marcar, respaldo, Terminar (secundario, nunca rojo) e Iniciar/Pausar (el único relleno). En modo discreto: estado, ojo «Mostrar contenido», Terminar y el botón principal.
- Si la interfaz muestra una elección, esa elección se guarda en el momento de hacerla (lección de CHG-007).

## 6. Estados
- **Vacío:** columna de 280 px con icono, título, una línea y, como mucho, un botón primario.
- **Cargando:** un esqueleto o el texto «Cargando…» en `--muted`. No hay spinners a pantalla completa.
- **Error:** se explica qué pasó y qué hacer, junto al elemento afectado. Solo los errores globales van en un aviso emergente.
- **Falta el modelo (widget):** en lugar de «Pulsa Iniciar…», una tarjeta con el modelo, su tamaño y «Descargar modelo», con barra de progreso; Iniciar espera a que termine (CHG-017).
- **Primer uso:** la ventana principal abre la «Bienvenida», un diálogo de una pantalla (modelo, mi micrófono, dictado). «Empezar» y «Ahora no» la marcan como vista; no vuelve a salir (CHG-017).
- **Cerrar durante una reunión:** ✕ oculta el widget y la grabación sigue; la bandeja muestra el punto rojo y «Terminar reunión» (CHG-017).
- **Modo discreto:** oculta el texto de reuniones y dictados en todas las ventanas y bloquea copiar y reproducir. La navegación sigue funcionando. Es una acción de uso diario: siempre a un clic (el ojo del widget, «Modo discreto» en la barra lateral), nunca dentro de un menú.
- **App actualizada con ella abierta:** aviso persistente «Se actualizó la app · Sal desde la bandeja y vuelve a abrirla» en la barra lateral y en el widget (CHG-021).

## 7. Teclado y accesibilidad
- Todo se puede usar con teclado. Tab recorre la barra lateral, la lista y el detalle, en ese orden. Cada lista es una sola parada de Tab: ↑/↓, Inicio y Fin mueven el foco dentro de ella y Enter abre el elemento. Esc cierra los menús y diálogos.
- El foco siempre es visible (anillo de 2 px en `--accent`).
- Los mensajes de estado usan `aria-live="polite"`.
- Los objetivos táctiles miden al menos 28×28 px.
