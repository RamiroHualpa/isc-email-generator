"""Servidor MCP de ISC Email Studio (stdio).

Le da a Claude las mismas operaciones que la interfaz, hablando con la app local
(http://127.0.0.1:8000 por defecto, o ISC_EMAIL_STUDIO_URL). Todo lo que Claude hace por
acá aparece en la app: el usuario revisa y publica desde la interfaz.

Por diseño NO hay herramienta de publicación en ISC: publicar exige la confirmación
explícita del usuario en la app (con respaldo y verificación).

Registro en Claude Code:
    claude mcp add isc-email-studio -- "<ruta>\\backend\\.venv\\Scripts\\python.exe" "<ruta>\\backend\\mcp_server.py"
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BASE_URL = os.getenv("ISC_EMAIL_STUDIO_URL", "http://127.0.0.1:8000").rstrip("/")
PREVIEW_DIR = Path(os.getenv("ISC_EMAIL_STUDIO_PREVIEWS", Path(__file__).resolve().parent / "data" / "previews"))

INSTRUCTIONS = """ISC Email Studio: diseño y migración de plantillas de correo de SailPoint ISC por cliente.
- Cada cliente (proyecto) tiene guía de estilo, branding y conexiones ISC. Empezá por studio_status y list_clients.
- Inventario: refresh_inventory (con la conexión ISC del cliente) o load_inventory_snapshot (plantillas leídas por
  otra herramienta, p. ej. el ISC Auditor). get_inventory clasifica cada clave: sin_personalizar, en_ingles,
  con_errores, sin_diseno, lista.
- Para diseñar: import_for_design trae las plantillas al cliente; get_adaptation_request devuelve el contrato y la
  guía completos; escribí la adaptación siguiendo ese contrato y guardala con submit_adaptation (misma validación
  que la IA de la app: si rompe Velocity, correos o URLs, se rechaza y no se guarda).
- template_logic y render_preview muestran condicionales y ramas (aprobado/rechazado, listas) para verificar que la
  lógica se conserva.
- No se publica en ISC desde acá: el usuario revisa y publica desde la app."""

mcp = MCPServer(name="isc-email-studio", instructions=INSTRUCTIONS, version="0.1.0")


class StudioError(ToolError):
    """Error con mensaje legible que el SDK entrega tal cual a Claude."""


def _call(method: str, path: str, **kwargs: Any) -> Any:
    try:
        response = httpx.request(method, BASE_URL + path, timeout=180.0, **kwargs)
    except httpx.ConnectError as exc:
        raise StudioError(
            f"ISC Email Studio no responde en {BASE_URL}. Iniciá la app con «Iniciar app.cmd» y reintentá."
        ) from exc
    if response.is_error:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = response.text[:500]
        raise StudioError(f"HTTP {response.status_code}: {detail}")
    return response.json()


def _client_id(client: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_-]", "-", client).strip("-")
    if not value:
        raise StudioError("Indicá el cliente (project_id).")
    return value


@mcp.tool()
def studio_status() -> dict[str, Any]:
    """Estado de la app: versión, clientes, clientes base (presets) disponibles y URL de la interfaz."""
    data = _call("GET", "/api/studio")
    data["ui_url"] = BASE_URL
    return data


@mcp.tool()
def list_clients() -> dict[str, Any]:
    """Clientes (proyectos) existentes y clientes base para crear uno nuevo."""
    return _call("GET", "/api/projects")


@mcp.tool()
def create_client(project_id: str, display_name: str = "", preset: str = "") -> dict[str, Any]:
    """Crea un cliente. preset (p. ej. 'compartamos' o 'pichincha') precarga guía de estilo y branding."""
    return _call("POST", "/api/projects", json={"project_id": project_id, "display_name": display_name, "preset": preset})


@mcp.tool()
def get_client(client: str) -> dict[str, Any]:
    """Configuración del cliente, conexiones ISC (sin secretos) y plantillas cargadas con su estado."""
    project_id = _client_id(client)
    project = _call("GET", f"/api/projects/{project_id}")
    connections = _call("GET", f"/api/projects/{project_id}/isc-connections")["connections"]
    guide = _call("GET", f"/api/projects/{project_id}/style-guide")
    return {
        "project_id": project_id,
        "config": project["config"],
        "provider": project.get("provider"),
        "connections": connections,
        "style_guide": {"configured": guide.get("configured"), "filename": guide.get("filename"), "length": len(guide.get("content") or "")},
        "templates": project["templates"],
    }


@mcp.tool()
def get_style_guide(client: str) -> dict[str, Any]:
    """Guía de estilo Markdown del cliente (texto completo)."""
    return _call("GET", f"/api/projects/{_client_id(client)}/style-guide")


@mcp.tool()
def refresh_inventory(client: str, connection_id: str, production: bool = False) -> dict[str, Any]:
    """Lee del tenant (con la conexión ISC guardada en la app) todas las plantillas estándar y personalizadas
    y devuelve el resumen del inventario. Solo lectura."""
    inventory = _call("POST", f"/api/projects/{_client_id(client)}/isc-connections/{connection_id}/inventory/refresh")
    return _compact_inventory(inventory, include_rows=False)


@mcp.tool()
def load_inventory_snapshot(
    client: str,
    source_id: str,
    source_label: str = "",
    standard_file: str = "",
    custom_file: str = "",
    standard: list[dict[str, Any]] | None = None,
    custom: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Carga un inventario leído por otra herramienta (p. ej. el ISC Auditor):
    standard = GET /v2025/notification-template-defaults y custom = GET /v2025/notification-templates.
    Se pueden pasar como listas o como rutas a archivos JSON (un array o {"items": [...]})."""

    def read(path: str) -> list[dict[str, Any]]:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("items") or data.get("data") or data.get("result") or []
        if not isinstance(data, list):
            raise StudioError(f"{path} no contiene un array de plantillas.")
        return data

    payload = {
        "source_id": source_id,
        "source_label": source_label or source_id,
        "standard": (standard or []) + (read(standard_file) if standard_file else []),
        "custom": (custom or []) + (read(custom_file) if custom_file else []),
        "origin": "mcp",
    }
    inventory = _call("POST", f"/api/projects/{_client_id(client)}/inventory/snapshot", json=payload)
    return _compact_inventory(inventory, include_rows=False)


def _compact_inventory(inventory: dict[str, Any], include_rows: bool = True, statuses: list[str] | None = None,
                       priority: str = "", include_findings: bool = False) -> dict[str, Any]:
    rows = inventory.get("rows", [])
    if statuses:
        rows = [row for row in rows if row["status"] in statuses]
    if priority:
        rows = [row for row in rows if row.get("prioridad") == priority]
    result = {
        "source_id": inventory.get("source_id"),
        "source_label": inventory.get("source_label"),
        "read_at": inventory.get("read_at"),
        "totals": inventory.get("totals"),
        "status_labels": inventory.get("status_labels"),
        "design_markers": inventory.get("design_markers"),
        "other_media": inventory.get("other_media"),
    }
    if include_rows:
        compact = []
        for row in rows:
            entry = {
                "key": row["key"], "locale": row["locale"], "name": row["name"], "nombre_es": row.get("nombre_es"),
                "prioridad": row.get("prioridad"), "categoria": row.get("categoria"), "status": row["status"],
                "language": row.get("language"), "treatment": row.get("treatment"),
                "errors": row.get("errors"), "warnings": row.get("warnings"), "local": row.get("local"),
            }
            if include_findings:
                entry["findings"] = row.get("findings", [])
            compact.append(entry)
        result["rows"] = compact
        result["shown"] = len(compact)
    return result


@mcp.tool()
def get_inventory(
    client: str,
    source_id: str,
    statuses: list[str] | None = None,
    priority: str = "",
    include_findings: bool = False,
    production: bool = False,
) -> dict[str, Any]:
    """Inventario guardado de una fuente. Filtros: statuses (sin_personalizar, en_ingles, con_errores, sin_diseno,
    lista) y priority (Alta, Media, Baja). include_findings agrega los hallazgos del linter por plantilla.
    production=True trata las URLs de sandbox como error."""
    inventory = _call("GET", f"/api/projects/{_client_id(client)}/inventory/{source_id}", params={"production": str(production).lower()})
    return _compact_inventory(inventory, True, statuses, priority, include_findings)


@mcp.tool()
def import_for_design(client: str, source_id: str, keys: list[str], base: str = "auto", duplicate_strategy: str = "skip") -> dict[str, Any]:
    """Trae plantillas del inventario al cliente para diseñarlas. keys: claves ISC (o 'clave|locale').
    base: auto (la personalizada si existe, si no la estándar), standard o custom.
    duplicate_strategy: skip, replace (descarta la adaptación existente) o copy."""
    requested = []
    for value in keys:
        key, _, locale = value.partition("|")
        requested.append({"key": key.strip(), "locale": locale.strip()})
    return _call("POST", f"/api/projects/{_client_id(client)}/inventory/{source_id}/import",
                 json={"keys": requested, "base": base, "duplicate_strategy": duplicate_strategy})


@mcp.tool()
def get_adaptation_request(client: str, internal_id: str) -> dict[str, Any]:
    """Contrato técnico + configuración + guía del cliente + plantilla original: exactamente lo que recibe la IA de la
    app. Responder con submit_adaptation (subject, body, changes)."""
    return _call("GET", f"/api/projects/{_client_id(client)}/templates/{internal_id}/adaptation-request")


@mcp.tool()
def submit_adaptation(client: str, internal_id: str, subject: str, body: str, changes: list[str] | None = None,
                      author: str = "Claude (sesión)") -> dict[str, Any]:
    """Guarda la adaptación en la app con la misma validación que la IA (Velocity, correos, URLs y logo).
    Si se rechaza, no se guarda nada y el error explica qué corregir."""
    data = _call("POST", f"/api/projects/{_client_id(client)}/templates/{internal_id}/external-adaptation",
                 json={"subject": subject, "body": body, "changes": changes or [], "author": author})
    validation = data["validation"]
    return {
        "saved": True,
        "suspicious": validation.get("suspicious"),
        "repeated_variables": validation.get("repeated_variables"),
        "pending_old_client_references": validation.get("pending_old_client_references"),
        "structure_equivalent": {part: data["structure"][part]["equivalent"] for part in ("subject", "body")},
        "structure_differences": data["structure"]["subject"]["differences"] + data["structure"]["body"]["differences"],
        "lint": {key: data["lint"][key] for key in ("errors", "warnings", "language", "treatment")},
        "lint_findings": data["lint"]["findings"],
        "ui": f"{BASE_URL} → cliente {client} → plantilla {internal_id}",
    }


@mcp.tool()
def get_template(client: str, internal_id: str) -> dict[str, Any]:
    """Original y adaptación actual (asunto y cuerpo), validación, acciones y publicaciones."""
    data = _call("GET", f"/api/projects/{_client_id(client)}/templates/{internal_id}")
    return {key: data.get(key) for key in (
        "internal_id", "original_subject", "original_body", "result_subject", "result_body", "validation",
        "actions", "provenance", "config_outdated", "publication_history",
    )}


@mcp.tool()
def template_logic(client: str, internal_id: str) -> dict[str, Any]:
    """Condicionales (#if/#elseif/#else) y bucles del original y de la adaptación, si la estructura es equivalente,
    y los hallazgos del linter (directivas pegadas, variables que ISC no envía, valores en inglés...)."""
    return _call("GET", f"/api/projects/{_client_id(client)}/templates/{internal_id}/logic")


@mcp.tool()
def render_preview(client: str, internal_id: str, source: str = "result", choices: dict[str, int] | None = None,
                   sample_values: dict[str, str] | None = None, loop_repeat: int = 1,
                   subject_choices: dict[str, int] | None = None) -> dict[str, Any]:
    """Arma la vista previa con la rama elegida de cada condicional del cuerpo (choices: {'1': 0, '2': -1}; -1 = ninguna)
    y del asunto (subject_choices, p. ej. rechazado {'1': 1}), y la guarda como HTML. source: original, result o
    default. Devuelve la ruta del archivo y el asunto."""
    data = _call("POST", f"/api/projects/{_client_id(client)}/templates/{internal_id}/preview", json={
        "source": source, "choices": {str(k): int(v) for k, v in (choices or {}).items()},
        "subject_choices": {str(k): int(v) for k, v in (subject_choices or {}).items()},
        "sample_values": sample_values or {}, "loop_repeat": loop_repeat,
    })
    if not data["body"]["ok"]:
        return {"ok": False, "error": data["body"]["error"]}
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    suffix = "-".join(f"{k}_{v}" for k, v in sorted((choices or {}).items())) or "primera"
    if subject_choices:
        suffix += "-asunto-" + "-".join(f"{k}_{v}" for k, v in sorted(subject_choices.items()))
    path = PREVIEW_DIR / f"{_client_id(client)}-{internal_id}-{source}-{suffix}.html"
    path.write_text(f"<!doctype html><meta charset='utf-8'><title>{internal_id}</title>{data['body']['html']}", encoding="utf-8")
    return {"ok": True, "subject": data["subject"]["html"], "file": str(path), "chains": len(data["outline"]["chains"])}


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
