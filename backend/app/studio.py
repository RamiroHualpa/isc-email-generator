"""Funciones de ISC Email Studio: clientes, inventario del tenant, lógica Velocity y
adaptaciones escritas desde Claude.

Las rutas viven en `studio_routes.py`; acá queda la lógica pura para poder probarla.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

from .lint import lint_template
from .paths import BACKEND_DIR, state_path
from .store import DATA_DIR, editable_content, safe_project_id, template_identity

RESOURCES_DIR = Path(__file__).resolve().parent / "resources"
CLIENT_PRESETS_DIR = BACKEND_DIR / "prompts" / "clients"
INVENTORY_DIR = state_path("data", "inventory", development_default=DATA_DIR / "inventory")

STATUS_LABELS = {
    "sin_personalizar": "Sin personalizar (texto por defecto de SailPoint)",
    "en_ingles": "Personalizada pero en inglés",
    "con_errores": "Personalizada con errores",
    "sin_diseno": "En español sin el diseño del cliente",
    "lista": "Personalizada con el diseño del cliente",
}
STATUS_ORDER = ["con_errores", "sin_personalizar", "en_ingles", "sin_diseno", "lista"]
PRIORITY_ORDER = {"Alta": 0, "Media": 1, "Baja": 2, "": 3}


@lru_cache(maxsize=1)
def catalog() -> dict[str, dict[str, str]]:
    data = json.loads((RESOURCES_DIR / "catalogo_plantillas.json").read_text(encoding="utf-8"))
    return data["plantillas"]


def catalog_entry(key: str) -> dict[str, str]:
    entry = catalog().get(key) or catalog().get(key.lower())
    if entry:
        return entry
    return {"nombre_es": "", "prioridad": "", "categoria": "Sin catalogar"}


# --------------------------------------------------------------------------- clientes


def list_client_presets() -> list[dict[str, Any]]:
    presets = []
    if CLIENT_PRESETS_DIR.exists():
        for folder in sorted(CLIENT_PRESETS_DIR.iterdir()):
            meta_path = folder / "cliente.json"
            if not folder.is_dir() or not meta_path.exists():
                continue
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            presets.append({
                "id": folder.name,
                "display_name": meta.get("display_name", folder.name),
                "description": meta.get("description", ""),
                "status": meta.get("status", ""),
                "pending_decisions": meta.get("pending_decisions", []),
            })
    return presets


def load_client_preset(preset_id: str) -> dict[str, Any]:
    folder = CLIENT_PRESETS_DIR / safe_project_id(preset_id)
    meta_path = folder / "cliente.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"No existe el cliente base «{preset_id}».")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    guide_path = folder / "guia.md"
    meta["guide"] = guide_path.read_text(encoding="utf-8") if guide_path.exists() else ""
    return meta


def list_projects() -> list[dict[str, Any]]:
    projects: dict[str, dict[str, Any]] = {}
    if DATA_DIR.exists():
        for path in sorted(DATA_DIR.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            project_id = data.get("project_id") or path.stem
            projects[project_id] = {
                "project_id": project_id,
                "display_name": data.get("display_name") or project_id,
                "preset": data.get("preset", ""),
                "templates": len(data.get("items", [])),
                "connections": len(data.get("isc_connections", [])),
            }
    projects.setdefault("default", {"project_id": "default", "display_name": "default", "preset": "", "templates": 0, "connections": 0})
    return sorted(projects.values(), key=lambda item: (item["project_id"] != "default", item["display_name"].casefold()))


# --------------------------------------------------------------------------- inventario


def _snapshot_path(project_id: str, source_id: str) -> Path:
    return INVENTORY_DIR / f"{safe_project_id(project_id)}__{safe_project_id(source_id)}.json"


def save_snapshot(project_id: str, source_id: str, source_label: str, standard: list[dict], custom: list[dict], origin: str) -> dict[str, Any]:
    def emails(templates: list[dict]) -> list[dict]:
        return [template for template in templates if str(template.get("medium", "")).casefold() == "email"]

    snapshot = {
        "source_id": source_id,
        "source_label": source_label,
        "origin": origin,
        "read_at": datetime.now(timezone.utc).isoformat(),
        "standard": emails(standard),
        "custom": emails(custom),
        "other_media": {
            "standard": len(standard) - len(emails(standard)),
            "custom": len(custom) - len(emails(custom)),
        },
    }
    INVENTORY_DIR.mkdir(parents=True, exist_ok=True)
    path = _snapshot_path(project_id, source_id)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    temporary.replace(path)
    return snapshot


def load_snapshot(project_id: str, source_id: str) -> dict[str, Any] | None:
    path = _snapshot_path(project_id, source_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def list_snapshots(project_id: str) -> list[dict[str, Any]]:
    prefix = f"{safe_project_id(project_id)}__"
    result = []
    if INVENTORY_DIR.exists():
        for path in sorted(INVENTORY_DIR.glob(f"{prefix}*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            result.append({
                "source_id": data.get("source_id", path.stem[len(prefix):]),
                "source_label": data.get("source_label", ""),
                "origin": data.get("origin", ""),
                "read_at": data.get("read_at", ""),
                "standard": len(data.get("standard", [])),
                "custom": len(data.get("custom", [])),
            })
    return result


def default_for(project_id: str, template: dict[str, Any]) -> dict[str, Any] | None:
    """Plantilla por defecto de ISC para la misma clave, según el último inventario."""
    identity = template_identity(template)
    key_only = identity[0]
    best = None
    if not INVENTORY_DIR.exists():
        return None
    for snapshot_path in sorted(INVENTORY_DIR.glob(f"{safe_project_id(project_id)}__*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            data = json.loads(snapshot_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for candidate in data.get("standard", []):
            candidate_identity = template_identity(candidate)
            if candidate_identity == identity:
                return candidate
            if best is None and candidate_identity[0] == key_only:
                best = candidate
        if best:
            return best
    return best


def design_markers(project: dict[str, Any]) -> list[str]:
    config = project.get("config", {})
    markers = [str(value) for value in project.get("design_markers", []) if str(value).strip()]
    if config.get("new_logo_url"):
        markers.append(str(config["new_logo_url"]))
    return markers


def _has_design(body: str, markers: list[str]) -> bool | None:
    if not markers:
        return None
    lowered = body.casefold()
    return all(marker.casefold() in lowered for marker in markers)


def _local_state(project: dict[str, Any]) -> dict[tuple[str, str, str], dict[str, Any]]:
    states: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in project.get("items", []):
        if item.get("local_copy"):
            continue
        validation = item.get("validation") or {}
        published = [
            record for record in item.get("publication_history") or []
            if str(record.get("status", "")).startswith("published")
        ]
        states[template_identity(item["original"])] = {
            "internal_id": item["internal_id"],
            "has_result": bool(item.get("result")),
            "suspicious": bool(validation.get("suspicious")),
            "published": bool(published),
            "base": (item.get("provenance") or {}).get("template_type", "archivo"),
        }
    return states


def build_inventory(project_id: str, project: dict[str, Any], snapshot: dict[str, Any], production: bool = False) -> dict[str, Any]:
    markers = design_markers(project)
    logo = str(project.get("config", {}).get("new_logo_url", ""))
    defaults = {template_identity(template): template for template in snapshot.get("standard", [])}
    customs = {template_identity(template): template for template in snapshot.get("custom", [])}
    local = _local_state(project)
    rows = []
    for identity in sorted(set(defaults) | set(customs)):
        default = defaults.get(identity)
        custom = customs.get(identity)
        reference = custom or default or {}
        key = str(reference.get("key", ""))
        entry = catalog_entry(key)
        row: dict[str, Any] = {
            "key": key,
            "medium": str(reference.get("medium", "")),
            "locale": str(reference.get("locale", "")),
            "name": str(reference.get("name", "")),
            "nombre_es": entry["nombre_es"],
            "prioridad": entry["prioridad"],
            "categoria": entry["categoria"],
            "customized": custom is not None,
            "has_default": default is not None,
            "modified": str((custom or {}).get("modified", "")),
            "local": local.get(identity),
        }
        if custom is not None:
            try:
                _, _, subject, body = editable_content(custom)
            except Exception:  # plantilla sin asunto o cuerpo
                subject, body = "", ""
            default_subject = default_body = None
            if default is not None:
                try:
                    _, _, default_subject, default_body = editable_content(default)
                except Exception:
                    pass
            report = lint_template(
                subject, body,
                default_subject=default_subject, default_body=default_body,
                expected_logo_url=logo, production=production,
            )
            has_design = _has_design(body, markers)
            if report["errors"]:
                status = "con_errores"
            elif report["language"] in ("en", "mixto"):
                status = "en_ingles"
            elif has_design is False:
                status = "sin_diseno"
            else:
                status = "lista"
            row.update(
                language=report["language"], treatment=report["treatment"], has_design=has_design,
                errors=report["errors"], warnings=report["warnings"], findings=report["findings"],
                subject=subject,
            )
        else:
            try:
                _, _, subject, _ = editable_content(default or {})
            except Exception:
                subject = ""
            status = "sin_personalizar"
            row.update(language="en", treatment="?", has_design=False, errors=0, warnings=0, findings=[], subject=subject)
        row["status"] = status
        row["status_label"] = STATUS_LABELS[status]
        rows.append(row)
    rows.sort(key=lambda row: (STATUS_ORDER.index(row["status"]), PRIORITY_ORDER.get(row["prioridad"], 3), row["name"].casefold()))
    totals: dict[str, int] = {status: 0 for status in STATUS_ORDER}
    for row in rows:
        totals[row["status"]] += 1
    return {
        "source_id": snapshot.get("source_id"),
        "source_label": snapshot.get("source_label"),
        "origin": snapshot.get("origin"),
        "read_at": snapshot.get("read_at"),
        "design_markers": markers,
        "totals": totals,
        "status_labels": STATUS_LABELS,
        "rows": rows,
        "other_media": snapshot.get("other_media", {}),
    }


def pick_templates(snapshot: dict[str, Any], keys: list[dict[str, str]], base: str) -> tuple[list[dict], list[dict], list[str]]:
    """Separa las plantillas a importar según la base elegida (auto, standard o custom)."""
    defaults = {template_identity(template): template for template in snapshot.get("standard", [])}
    customs = {template_identity(template): template for template in snapshot.get("custom", [])}
    by_key_default = {identity[0]: template for identity, template in defaults.items()}
    by_key_custom = {identity[0]: template for identity, template in customs.items()}
    chosen_standard: list[dict] = []
    chosen_custom: list[dict] = []
    missing: list[str] = []
    for requested in keys:
        key = str(requested.get("key", "")).casefold()
        locale = str(requested.get("locale", "")).casefold()
        identity = (key, "email", locale)
        custom = customs.get(identity) or (by_key_custom.get(key) if not locale else None)
        default = defaults.get(identity) or (by_key_default.get(key) if not locale else None)
        if base == "custom" or (base == "auto" and custom is not None):
            if custom is None:
                missing.append(f"{requested.get('key')} (no está personalizada)")
            else:
                chosen_custom.append(custom)
        else:
            if default is None:
                missing.append(f"{requested.get('key')} (sin plantilla por defecto)")
            else:
                chosen_standard.append(default)
    return chosen_standard, chosen_custom, missing


def sanitize_source_id(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-")[:60]
    return cleaned or "fuente"
