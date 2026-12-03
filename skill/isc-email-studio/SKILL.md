---
name: isc-email-studio
description: Diseña y migra las plantillas de correo de SailPoint ISC de un cliente con la app local ISC Email Studio (MCP isc-email-studio) - inventario del tenant (sin personalizar, en inglés, con errores, sin el diseño del cliente), traducción y diseño con la guía del cliente conservando la lógica Velocity (ramas aprobado/rechazado, listas, fechas), revisión de ramas y carga en la app para que el equipo revise y publique. Usala cuando se pida revisar, traducir, personalizar, diseñar, migrar o auditar las plantillas de correo o notificaciones de ISC de un cliente (Compartamos, Pichincha u otro), ver cuáles faltan, ponerles el logo o la guía de estilo, o pasar un diseño de un cliente a otro, aunque no se nombre la app.
---

# ISC Email Studio

App local (FastAPI + React) en `C:\Python Scripts\isc-email-generator` (fork de `gimenasierra/isc-email-generator`, rama `studio`). La interfaz corre en `http://127.0.0.1:8000` («Iniciar app.cmd»). El MCP `isc-email-studio` habla con esa app: todo lo que Claude guarda aparece en la interfaz.

## Reglas

- **Nunca publicar en ISC desde Claude.** La publicación se hace en la app, con confirmación del usuario, respaldo y verificación. El MCP no tiene herramienta de publicación a propósito.
- **La lógica Velocity es intocable**: mismas variables, directivas, ramas y orden. Solo cambia el texto visible y el HTML de presentación. `submit_adaptation` rechaza lo que rompa la lógica; si rechaza, corregir y reenviar, nunca «simplificar» ramas.
- La guía del cliente define presentación; el original es la única fuente de contenido funcional. No inventar variables, URLs, correos ni políticas.
- Los hallazgos del linter (`VEL001` directiva pegada, `VEL003` variable que ISC no envía, `VEL004` valor en inglés) se informan al usuario; corregir `VEL001`/`VEL002` es seguro, `VEL003`/`VEL004` cambian lógica: proponer y esperar el sí.
- Datos del tenant del cliente: no copiarlos a otros clientes ni a servicios externos.

## Flujo

1. `studio_status` → si no responde, pedir que inicien la app («Iniciar app.cmd»).
2. Cliente: `list_clients`; si no existe, `create_client(project_id, display_name, preset)` con el cliente base más parecido (`compartamos`, `pichincha`). Mostrar las **decisiones pendientes** del preset (trato, pie, firma, URL del logo) y pedirlas antes de diseñar en serie.
3. Inventario del tenant (solo lectura):
   - Preferido: conexión ISC del cliente en la app (Conexiones ISC; PAT con `sp:scopes:all` cargado por el usuario en la interfaz) → `refresh_inventory(client, connection_id)`.
   - Alternativa con el **ISC Auditor**: `isc_get` sobre `/v2025/notification-template-defaults` y `/v2025/notification-templates` (paginate) con un alias que tenga acceso a notificaciones; guardar cada respuesta como JSON y pasarla con `load_inventory_snapshot(standard_file=..., custom_file=...)`. Si el alias de solo lectura da 403 (no hay scope granular para notificaciones), avisar al usuario en vez de cambiar de alias por cuenta propia.
4. `get_inventory(client, source, statuses=[...], priority="Alta")` → presentar totales y la lista priorizada (Alta primero). Estados: `con_errores`, `sin_personalizar`, `en_ingles`, `sin_diseno`, `lista`.
5. `import_for_design(client, source, keys, base="auto")` (auto = la personalizada si existe, así no se pierde lo que el cliente ya cambió; si no, la estándar).
6. Por cada plantilla: `get_adaptation_request` → escribir asunto y cuerpo siguiendo **todo** el contrato y la guía → `submit_adaptation`. Revisar `structure_equivalent`, `structure_differences` y `lint_findings`; si algo falla, corregir y reenviar.
7. Verificar ramas con `template_logic` y `render_preview(choices=..., subject_choices=...)` (p. ej. aprobado `{ "1": 0 }` y rechazado `{ "1": 1 }`; el asunto tiene sus propios condicionales); abrir el HTML generado si hace falta mostrarlo.
8. Cerrar con un resumen: cuántas se diseñaron, cuáles quedaron con advertencias y qué decide el usuario. Recordar que la revisión final y la publicación se hacen en la app (pestañas Lógica, Validación y Publicar en ISC).

## Tandas grandes

Para muchas plantillas, ir por prioridad y en tandas de 5-10; después de cada tanda informar avance. Si se usan subagentes, cada uno recibe la lista de `internal_id`, usa solo `get_adaptation_request` / `submit_adaptation` / `template_logic` y devuelve los rechazos sin forzarlos.

## Cliente nuevo a partir de otro

Copiar el preset más cercano (`backend/prompts/clients/<id>/`): `cliente.json` (branding, marcadores de diseño = colores que identifican el diseño, decisiones pendientes) y `guia.md`. Cambiar identidad, paleta, cabecera, botón, pie y trato; mantener los componentes y las reglas de lógica. Ver `docs/ESTUDIO.md` del repo.
