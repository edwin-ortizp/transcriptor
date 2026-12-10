# CHG-019 · Análisis con proveedores predefinidos
**Estado:** En verificación
**Nivel:** S
**Modelo sugerido:** estandar
<!-- Estados y nivel se cambian SOLO con node .claude/team.mjs. Modelo: un perfil de docs/TEAM_MODELS.md -->
**Creado:** 2026-12-10 · **Aprobado:** 2026-12-10 · **Cerrado:** —
**Relacionado:** —

## 0. En palabras simples
<!-- Para el usuario: sin jerga. Si no se entiende en 30 segundos, reescríbelo. -->
- Qué vas a ver distinto: en Ajustes › Análisis eliges el proveedor (OpenAI, OpenRouter, Ollama local o Personalizado) y los límites técnicos se llenan solos; solo ves los números en Personalizado.
- Cómo comprobarlo tú: elige OpenAI, pega la clave, Guardar y Probar conexión.

## 1. Resumen
<!-- Qué y por qué, 2-3 líneas. Agrega solo la sección del rol afectado (## 3. UX/UI, ## 4. Diseño técnico o ## 5. Pruebas) si hace falta. Si hay UI, §3 lleva un boceto ASCII de la zona que cambia. -->
Ajustes › Análisis pide URL base, parámetro de salida, ventana de contexto y nueve números más que casi nadie conoce. Un selector «Proveedor» con OpenAI, OpenRouter, Ollama (local) y Personalizado llena esos valores y oculta «Límites y tarifas»; solo Personalizado los muestra.

## 3. UX/UI
- Plantilla: Página de ajustes (grupo Análisis).
- Flujo: elegir proveedor → (modelo sugerido ya escrito) → pegar la clave → Guardar → Probar conexión. Con Ollama no hay clave: se guarda «ollama» como marcador.
- Una configuración guardada cuya URL y límites coinciden con un predefinido muestra ese proveedor; cualquier otra, Personalizado, con los límites visibles. Cambiar a un predefinido sobrescribe la URL y los límites, y el modelo solo si está vacío o era el sugerido de otro proveedor.
```
Análisis
Proveedor            [OpenAI                ▾]   OpenAI · OpenRouter · Ollama (local) · Personalizado
                     Usa la API de OpenAI. La clave se crea en platform.openai.com
URL base             [https://api.openai.com/v1]  (solo lectura salvo en Personalizado)
Identificador        [gpt-4o-mini              ]
Clave API            [••••••                   ]
[ ] Analizar automáticamente…
LÍMITES Y TARIFAS DEL PROVEEDOR   (solo en Personalizado)
```
- Textos: «Proveedor»; opciones «OpenAI», «OpenRouter», «Ollama (local)», «Personalizado»; ayudas: «Usa la API de OpenAI. La clave se crea en platform.openai.com», «Un solo acceso a modelos de varios proveedores. La clave se crea en openrouter.ai», «Modelos en tu equipo con Ollama; no envía la transcripción fuera ni pide clave», «Escribe la URL y los límites reales de tu proveedor»; clave de Ollama: «Ollama no usa clave; se guardará «ollama» como marcador».

## 4. Diseño técnico
- Solo `static/manager.html` (selector `#apiProvider`, ayuda `#providerHint`, contenedor `#providerLimits` alrededor de «Límites y tarifas») y `static/manager.js` (`PROVIDERS`, `providerOf(config)`, `applyProvider(name)`). Sin cambios en el backend: la configuración guardada es la misma.
- Valores: OpenAI `https://api.openai.com/v1`, `gpt-4o-mini`, `max_completion_tokens`, contexto 128000, salida 16000; OpenRouter `https://openrouter.ai/api/v1`, `openrouter/auto`, `max_tokens`, 32000/4000; Ollama `http://localhost:11434/v1`, `llama3.1`, `max_tokens`, 8192/2000, espera 300 s. Los tres: secciones 384/384/1200, 12000 caracteres, 20 llamadas, contador conservador, sin límites por minuto ni tarifas.

## 5. Pruebas
| Caso | Tipo | Nivel | Test |
|---|---|---|---|
| Selector, presets y detección de Personalizado en el código | estático | UI | `test_ui_static.test_analysis_providers` |
| Los valores de cada predefinido pasan `analysis.validate_config` | unit | backend | `test_ui_static.test_analysis_providers` |
| Elegir OpenAI oculta los límites; Personalizado los muestra; Guardar | e2e | navegador | `validate_settings_browser` |

## 7. Tareas
- [x] T1 · Elegir el proveedor llena la URL, el modelo y los límites — Resp: developer — Modelo: estandar — Archivos: static/manager.html, static/manager.js — Hecho cuando: elegir OpenAI deja una configuración válida sin tocar números
- [x] T2 · Pruebas y capturas — Resp: developer — Modelo: estandar — Archivos: test_ui_static.py, tools/validate_session_ui.py — Hecho cuando: §5 pasa
- [ ] T3 · Verificar en Windows con una clave real de OpenAI u Ollama local — Resp: qa-tester — Hecho cuando: Probar conexión responde
- [x] T4 · Documentación — Resp: tech-writer — Archivos: README.md, docs/UX-DESIGN.md — Hecho cuando: README y §5 de UX-DESIGN mencionan el selector

## 8. Bitácora de implementación (developer)

- 2026-12-10 · developer.
  - `static/manager.html`: selector `#apiProvider` con ayuda `#providerHint`; «Límites y tarifas» envuelto en `#providerLimits`.
  - `static/manager.js`: `PROVIDER_BASE`, `PROVIDERS`, `providerOf(config)` (coincide la URL y cada límite; si no, Personalizado), `showProvider()` (oculta límites y deja la URL de solo lectura fuera de Personalizado) y `applyProvider()` (llena valores; cambia el modelo solo si está vacío o era el sugerido de otro; Ollama escribe «ollama» como clave). Sin modelo guardado, la página parte de OpenAI. Sin cambios en el backend.
  - Pruebas: `test_ui_static.test_analysis_providers` (opciones, contenedor de límites y que los tres predefinidos pasan `analysis.validate_config`); validador: OpenAI por defecto, Ollama sin clave, Personalizado muestra límites y una URL propia guardada vuelve como Personalizado.
  - Resultados: `python -m unittest` OK (1 omitida); `node --check` y `git diff --check` limpios; el validador pasa lo nuevo y llega a la parada conocida.
  - Captura: `settings-provider.png`.

## 9. Preguntas abiertas, decisiones e historial
- 2026-12-10 — Creado en to-do/ (Borrador, nivel S)
- 2026-12-10 — Origen: análisis de usabilidad pedido por el usuario. Hallazgo UX-21.
- 2026-12-10 — Decisión de diseño: modelos sugeridos gpt-4o-mini (OpenAI), openrouter/auto (OpenRouter) y llama3.1 (Ollama); se pueden cambiar.
- 2026-12-10 — Aprobado por el usuario (Compuerta 2)
- 2026-12-10 — Movido a in-progress/ (En desarrollo)
- 2026-12-10 — Implementación terminada → En verificación
