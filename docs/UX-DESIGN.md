# UX-DESIGN · Lineamientos de experiencia
_Última actualización: 2026-12-09_

## 1. Superficies
| Superficie | Para qué | No es para |
|---|---|---|
| **Widget** | Controlar una reunión en vivo: iniciar, pausar, fuentes, marcar, ver el texto en vivo | Configurar, revisar sesiones pasadas |
| **Ventana principal** | Revisar, buscar y trabajar sobre reuniones, dictados y diccionario; todos los ajustes | Controles finos de captura (solo el estado y Pausar/Terminar) |
| **Aviso de dictado** | Mostrar que se está dictando, el nivel y el texto parcial | Cualquier interacción: nunca toma el foco |
| **Bandeja** | Acceso rápido: mostrar el widget, abrir una sección, dictar, salir | Ajustes |

## 2. Navegación de la ventana principal
- La **barra lateral** tiene secciones fijas: Reuniones, Dictados, Diccionario y Ajustes. En el pie van el modo discreto, «Mostrar widget» y la versión.
- **Rutas por hash**, que se pueden enlazar desde el widget, la bandeja y otras secciones:
  - `#/reuniones`, `#/reuniones/<id>`, `#/reuniones/<id>/analisis`
  - `#/dictados`, `#/dictados/<id>`
  - `#/diccionario/sistema`, `#/diccionario/mappings`, `#/diccionario/terminos`, `#/diccionario/reglas`
  - `#/ajustes`, `#/ajustes/<grupo>`
- Al volver a una sección se recupera la última selección.
- El **estado de captura** (punto, tiempo, Pausar y Terminar) aparece en la cabecera de todas las secciones mientras hay una reunión en curso.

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

- Por debajo de 850 px, la barra lateral mide 56 px y muestra solo iconos, y la lista mide 240 px.
- Una sección sin lista (Ajustes) usa todo el ancho después de la barra lateral, con una columna de contenido de 640 px como máximo.
- La cabecera de sección lleva como mucho un botón primario. Mientras se graba, no lleva ninguno: Pausar y Terminar son secundarios.

## 3. Patrón lista→detalle
- Reuniones y Dictados usan este patrón: búsqueda arriba de la lista, filas agrupadas por día (Hoy, Ayer, fecha) y detalle a la derecha.
- Sin selección, el detalle muestra un estado vacío: «Elige un dictado / Su texto y sus datos aparecen aquí».
- Por debajo de 850 px, la lista y el detalle se apilan, con un botón para volver.

## 4. Cuándo usar un diálogo
Un diálogo solo se usa para:
1. Una decisión con varios campos que se confirma de una vez (Preparar sesión, Formato de análisis).
2. Confirmar algo destructivo o difícil de deshacer (Eliminar…, Borrar todo…). El foco empieza en Cancelar.
3. La vista previa de un cambio masivo (Reaplicar mappings).

Las secciones de la app no van en diálogos. Los diálogos no se anidan.

## 5. Ajustes
- Todos los ajustes viven en **Ajustes**, en una sola página con grupos titulados: Captura y audio, Modelo e idioma, Dictado, Análisis, Privacidad y Diagnóstico.
- No hay pliegue de «Avanzado»: cada ajuste va bajo un grupo con título.
- Un cambio se guarda al hacerlo. Solo los grupos con credenciales (Análisis) llevan un botón Guardar y «Probar conexión».
- Si la interfaz muestra una elección, esa elección se guarda en el momento de hacerla (lección de CHG-007).

## 6. Estados
- **Vacío:** columna de 280 px con icono, título, una línea y, como mucho, un botón primario.
- **Cargando:** un esqueleto o el texto «Cargando…» en `--muted`. No hay spinners a pantalla completa.
- **Error:** se explica qué pasó y qué hacer, junto al elemento afectado. Solo los errores globales van en un aviso emergente.
- **Modo discreto:** oculta el texto de reuniones y dictados en todas las ventanas y bloquea copiar y reproducir. La navegación sigue funcionando.

## 7. Teclado y accesibilidad
- Todo se puede usar con teclado. Tab recorre la barra lateral, la lista y el detalle, en ese orden. ↑/↓ mueven la selección en las listas. Esc cierra los menús y diálogos.
- El foco siempre es visible (anillo de 2 px en `--accent`).
- Los mensajes de estado usan `aria-live="polite"`.
- Los objetivos táctiles miden al menos 28×28 px.
