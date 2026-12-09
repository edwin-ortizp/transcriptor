# Hallazgos · ui-designer
_Auditoría del 2026-12-09, con Hex (anomalyco/hex) como referente: se toman ideas, no aspecto._

| # | Hallazgo | Dónde | Propuesta | CHG |
|---|---|---|---|---|
| UI-1 | Hay dos juegos de colores oscuros distintos (widget y Sesiones), y el aviso tiene otro más | `index.html:14-17`, `manager.css:2`, `indicator.html` | Usar un solo `static/tokens.css` (ver UI-DESIGN §2) | CHG-009 |
| UI-2 | Hay más de 15 colores fijos en `manager.css` (`#123d58`, `#7a3036`, `#233442`…) y el token `var(--border)` está suelto, sin definir | `manager.css` | Pasarlos todos a tokens | CHG-009 |
| UI-3 | La escala de tamaños no sigue ninguna regla (10–25 px) y hay 8 radios distintos | `manager.css`, `index.html` | 6 tamaños y una escala de radios fija | CHG-009 |
| UI-4 | Se usan emoji y glifos como iconos (▤ ◉ 📌 ⚙ ⚑ 💾 🎙 🔊): se ven distintos en cada sistema y no se pueden recolorear | widget, Sesiones | Un conjunto de iconos SVG de línea en `static/icons.js` | CHG-009 |
| UI-5 | `manager.css` está casi entero en reglas minificadas de una línea con parches añadidos al final | `manager.css` | Reescribirlo por componentes al migrar a tokens | CHG-009/010 |
| UI-6 | La botonera superior de Sesiones es una fila de botones de texto todos iguales, sin jerarquía | `manager.html:9-11` | Sustituirla por una barra lateral con secciones | CHG-010 |
| UI-7 | La cabecera de la sesión tiene 5 botones de texto (Obsidian, Insiders, Renombrar, Eliminar…) | `manager.html:23-28` | De 1 a 3 iconos de acción y un menú ⋯; Eliminar al final | CHG-010 |
| UI-8 | La cabecera del widget tiene 8 controles de 1 carácter | `index.html:167-183` | Arrastre, título, YO/OT, ⋯, – y ✕ | CHG-014 |
| UI-9 | En el pie del widget, Terminar compite con el botón principal | `index.html:291-309` | Botón principal único; Terminar pasa a secundario | CHG-014 |
| UI-10 | `prefers-reduced-motion` solo está en el aviso | todas las ventanas | Aplicarlo en todas | CHG-009 |
