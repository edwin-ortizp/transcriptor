# UI-DESIGN · Lineamientos visuales
_Última actualización: 2026-12-09_

Este documento manda sobre el aspecto de las tres ventanas: el widget (`static/index.html`), la ventana principal (`static/manager.html`) y el aviso de dictado (`static/indicator.html`). Las ideas de estructura vienen de Hex (anomalyco/hex, MIT), pero no se copia ni su código ni su aspecto.

## 1. Tema
- Hay un solo tema, oscuro (`color-scheme: dark`). No hay tema claro.
- Todos los colores salen de `static/tokens.css`, que importan las tres ventanas. No se escriben colores hexadecimales fuera de ese archivo, salvo los logotipos de terceros (Obsidian, VS Code).

## 2. Tokens de color
| Token | Uso |
|---|---|
| `--bg` | Fondo de la ventana y de la barra lateral |
| `--surface` | Panel de contenido, listas |
| `--surface-raised` | Tarjetas de detalle, diálogos, menús |
| `--surface-hover` / `--surface-selected` | Fila con el puntero encima / fila seleccionada |
| `--line` | Separadores finos y bordes de campos |
| `--text` | Texto principal |
| `--muted` | Texto secundario y metadatos |
| `--faint` | Horas, contadores y marcadores de posición |
| `--accent` / `--accent-strong` | Botón primario, foco, interruptor encendido, enlaces |
| `--danger` | Acciones destructivas **y** grabación en vivo |
| `--ok` | Listo, guardado, copiado |
| `--warn` | Avisos que no bloquean (silencio, sin transcribir) |
| `--yo` / `--otros` | Las dos fuentes de audio, siempre con esos colores |

- El rojo solo se usa para borrar y para indicar que se está grabando. Para «Terminar sesión» no se usa rojo.
- El verde solo se usa para estados de listo y en vivo.
- Cualquier texto sobre `--bg` o `--surface` cumple WCAG AA (4,5:1). `--faint` solo vale para texto de 12 px o más que no sea imprescindible.

## 3. Tipografía
- Solo se usa Nunito (`/static/fonts/Nunito.ttf`), y monoespaciada solo en rutas y código.
- Hay **seis tamaños** (`--fs-headline` 22, `--fs-display` 18, `--fs-body` 14, `--fs-ui` 13, `--fs-desc` 12 y `--fs-meta` 11), y no se usan otros.
- La jerarquía se marca con un paso de tamaño o de color (`--text`, `--muted`, `--faint`), nunca con dos estilos distintos del mismo tamaño uno junto al otro.
- Los temporizadores, horas y contadores usan `font-variant-numeric: tabular-nums`.

## 4. Espaciado y radios
- Rejilla de 4 px. Solo se usan los valores 2, 4, 8, 12, 16, 24, 32 y 48.
- **Márgenes:** el borde de la página va a 16 px y el texto dentro de una tarjeta, a 24 px. Entre secciones van 24 px, y entre el rótulo de una sección y su tarjeta, 8 px.
- **Radios:** insignia 4, botón y campo 6, tarjeta 8, diálogo y menú 10, widget 14. Un elemento dentro de un contenedor redondeado lleva el radio exterior menos el margen interior.

## 5. Iconos
- Hay un solo conjunto de iconos SVG de línea (`static/icons.js`): caja de 24, trazo 1,5 y `currentColor`. Se muestran a 16 px en filas y botones y a 20 px en la barra lateral.
- No se usan emoji ni glifos Unicode como iconos (▤ ◉ 📌 ⚙ ⚑ 💾 🎙 🔊).
- Todo botón que solo tiene icono lleva `aria-label` y `title`.

## 6. Componentes
- **Botones:**
  - Primario (acento): **uno por pantalla**, como mucho.
  - Secundario: con borde.
  - Fantasma: solo icono, para las acciones de cabecera.
  - Peligro: solo dentro de un diálogo de confirmación.
- **Barra lateral:** filas de 32 px con icono y texto. La sección activa lleva `--surface-selected`. Por debajo de 850 px de ancho se muestran solo los iconos, con `title`.
- **Cabecera de sección:** 52 px de alto. Lleva el título, el selector de vista a su lado y, a la derecha, el estado de captura y las acciones. Debajo, una línea fina.
- **Fila de lista:** 52 px. En la primera línea, el texto (recortado con «…») y la hora a la derecha en `--faint`. En la segunda, el tipo y los metadatos en `--muted`.
  - La fila seleccionada lleva fondo; no hay borde de acento.
  - Se selecciona al pulsar y se recorre con ↑/↓.
- **Tarjeta de detalle:** primero la línea de metadatos («Zoom · Hoy 11:12 · 38 min»), después el título de 22 px y a la derecha de 1 a 3 iconos de acción y un menú ⋯.
- **Menú ⋯:** las acciones secundarias van aquí. La destructiva va la última, separada, y termina en «…».
- **Fila de ajuste:** icono de 16 px, título, descripción opcional de una frase sin punto final y control a la derecha. Mide 48 px, o 60 px con descripción. La fila no reacciona al puntero; solo lo hace su control.
- **Tabla de datos:** columna de rótulos de 120 px en `--muted` y valores en `--text`, con separadores finos.
- **Interruptor:** en `--accent` cuando está encendido, sin palabra de estado al lado.
- **Diálogo:** `<dialog>` con radio 10, título de 18 px y botones al pie a la derecha (Cancelar · Acción). No se usan `confirm()`, `prompt()` ni `alert()`: se usa `static/ui-dialogs.js`.
- **Aviso emergente (toast):** el `notify` existente, abajo y centrado, que se cierra solo a los 7 s.

## 7. Movimiento
- El cambio al pasar el puntero es inmediato, sin transición.
- Las transiciones de paneles duran 150 ms como máximo.
- Con `prefers-reduced-motion: reduce` se quitan las animaciones, salvo el pulso del punto de grabación, que pasa a ser fijo.

## 8. Ventanas
- **Ventana principal:** 1100×760 por defecto y mínimo 760×500. Debe verse bien a 1100×760 y a 760×500.
- **Widget:** 360×540, con un mínimo de 300×360; en modo discreto mide 320×64.
- **Aviso de dictado:** 380×78. Nunca toma el foco y siempre es oscuro.
