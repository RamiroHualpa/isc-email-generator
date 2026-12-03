# ISC Email Studio — análisis del generador y mejoras

Fecha: 03/12/2026. Fork de `gimenasierra/isc-email-generator` (rama `studio`).

## 1. Qué tenía el generador

Una app local sólida para adaptar **de a una** plantillas de correo de ISC:

- Importa desde JSON o desde ISC (`/notification-template-defaults/v1` y `/notification-templates/v1`, solo lectura, OAuth `client_credentials`).
- Adapta asunto y cuerpo con IA (Gemini, Groq, Anthropic, OpenAI o servidor local) o con reemplazos directos, guiada por un **contrato técnico** (`backend/prompts/adaptation_rules.md`) y una **guía de estilo** Markdown por proyecto (la incluida es la de Banco Pichincha, Diseño 5).
- Valida que la adaptación conserve variables, directivas y su orden, correos y URLs; rechaza lo que la IA rompa.
- Edición visual protegida (las variables y directivas quedan bloqueadas), traducción determinista de fechas y publicación confirmada con respaldo, re-lectura previa y verificación posterior.

## 2. Qué le faltaba para migrar un tenant completo

Contrastado con la carga real de Pichincha (124 plantillas de `bpp-sb`, revisión del 24/11/2026) y con la lectura del tenant que hace el ISC Auditor:

| Necesidad | Situación en el generador | Mejora en el Studio |
|---|---|---|
| Ver qué falta en el tenant | Lista plana de plantillas para importar | **Inventario por clave**: sin personalizar, personalizada en inglés, con errores, sin el diseño del cliente, lista; con nombre en español, prioridad y categoría (catálogo de 124 claves) |
| Varios clientes | Un único proyecto `default` | **Clientes** con guía, branding y conexiones propias; **clientes base** (Pichincha validado, Compartamos borrador) |
| Errores de la carga manual | La validación compara contra el original: si el original ya está roto, no lo ve | **Linter** de la plantilla por sí sola: `#elseTexto` pegado (`VEL001`, 3 casos reales en Pichincha), bloques sin cerrar (`VEL002`), variables que el default no envía como `${identityNowUrl}` (`VEL003`), valores que ISC manda en inglés como «Role» o «Approved» (`VEL004`), imágenes sin `alt`, URLs de sandbox (error al revisar como producción), idioma y trato tú/usted mezclado |
| Ver la lógica | Vista previa única, sin ejecutar Velocity | **Árbol de condicionales** y vista previa eligiendo la rama de cada `#if` (aprobado/rechazado, con o sin comentario, listas repetidas), original y adaptación lado a lado con las mismas elecciones; comparación de estructura (mismas ramas, condiciones y anidamiento) |
| Usar Claude sin API key | Solo proveedores por API | **Adaptación escrita desde la sesión de Claude** con exactamente la misma validación que la IA (`/adaptation-request` + `/external-adaptation`), **servidor MCP** y **skill** |
| ISC Auditor | — | El auditor puede leer las plantillas con `isc_get` y cargarlas como inventario (`load_inventory_snapshot`); el Studio reutiliza el mismo tipo de hallazgos de la revisión de Pichincha |
| Python de la PC | Fijado a pydantic 2.10 (no instala en 3.14) | Dependencias actualizadas; 167 tests en verde con Python 3.14 |

## 3. Cómo se usa

1. «Preparar entorno.cmd» (primera vez) e «Iniciar app.cmd».
2. Elegir o crear el cliente (cliente base Compartamos o Pichincha).
3. Conexiones ISC → crear la conexión del tenant (PAT con `sp:scopes:all`; las APIs de notificaciones no tienen scope granular).
4. Inventario → «Leer del tenant», filtrar (p. ej. prioridad Alta, sin personalizar o en inglés), seleccionar e «Importar para diseñar».
5. Diseñar: generar con la IA configurada o pedírselo a Claude (skill `isc-email-studio`). Revisar en Lógica (ramas), Validación y Comparar.
6. Publicar en ISC desde la app (confirmación, respaldo, verificación). Claude nunca publica.

Con Claude:

```
claude mcp add isc-email-studio -- "C:\Python Scripts\isc-email-generator\backend\.venv\Scripts\python.exe" "C:\Python Scripts\isc-email-generator\backend\mcp_server.py"
```

Herramientas: `studio_status`, `list_clients`, `create_client`, `get_client`, `get_style_guide`, `refresh_inventory`, `load_inventory_snapshot`, `get_inventory`, `import_for_design`, `get_adaptation_request`, `submit_adaptation`, `get_template`, `template_logic`, `render_preview`.

## 4. Compartamos

Cliente base `backend/prompts/clients/compartamos/` derivado de la guía de Pichincha (mismos componentes y reglas de lógica) con la paleta del logo oficial: magenta `#ce0058` (títulos, enlaces, tabla, botón y pie) y naranja `#ffa300` (franja superior). Cabecera blanca porque el logo es a color.

Decisiones a confirmar con el banco antes de diseñar en serie: trato («usted» propuesto), texto del pie automático, firma del equipo, URL HTTPS pública del logo (subirlo al branding del tenant) y títulos de la plantilla de bienvenida.

## 5. Pendiente / siguientes pasos

- Leer el inventario real de `compartamospe-sb`: el PAT de solo lectura del auditor no tiene acceso a notificaciones (403); hace falta una conexión con `sp:scopes:all` cargada en la app.
- Plantillas de correo dentro de **workflows** (pasos «Send Email») y notificaciones de **NERM**: hoy fuera del inventario.
- Herramienta de lectura de plantillas en el ISC Auditor (para no depender de `isc_get` paginado).
- Regenerar el ZIP portable (`requirements-portable-win-x64.txt` sigue fijado a las versiones anteriores, Python 3.12).
- Publicación a GitHub Pages u otro hosting: más adelante (la app necesita el backend para leer el tenant y validar; una versión estática solo serviría para ver diseños).
