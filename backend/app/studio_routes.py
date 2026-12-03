"""Rutas de ISC Email Studio (se registran en main.app).

Importa `main` de forma diferida para reutilizar sus helpers sin import circular.
"""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import studio
from .lint import lint_template
from .models import BrandingConfig
from .prompt_rules import PromptRulesError, save_style_guide
from .providers.base import AdaptationResult, ProviderError, TemplateContext
from .store import StoreError, editable_content, get_item, import_isc_templates, load_project, safe_project_id, save_project
from .velocity_tree import compare_structure, outline, render

router = APIRouter()
STUDIO_VERSION = "0.1.0"


def _core():
    from . import main  # import diferido: main registra este router al final

    return main


class ProjectCreate(BaseModel):
    project_id: str
    display_name: str = ""
    preset: str = ""


class SnapshotUpload(BaseModel):
    source_id: str
    source_label: str = ""
    standard: list[dict[str, Any]] = Field(default_factory=list)
    custom: list[dict[str, Any]] = Field(default_factory=list)
    origin: str = "externo"


class InventoryImport(BaseModel):
    keys: list[dict[str, str]]
    base: Literal["auto", "standard", "custom"] = "auto"
    duplicate_strategy: Literal["skip", "replace", "copy"] = "skip"


class PreviewRequest(BaseModel):
    source: Literal["original", "result", "default"] = "original"
    choices: dict[int, int] = Field(default_factory=dict)
    subject_choices: dict[int, int] = Field(default_factory=dict)
    sample_values: dict[str, str] = Field(default_factory=dict)
    loop_repeat: int = 1


class ExternalAdaptation(BaseModel):
    subject: str
    body: str
    changes: list[str] = Field(default_factory=list)
    author: str = "Claude (sesión)"


# --------------------------------------------------------------------------- clientes


@router.get("/api/studio")
def studio_info():
    return {
        "name": "ISC Email Studio",
        "version": STUDIO_VERSION,
        "presets": studio.list_client_presets(),
        "projects": studio.list_projects(),
    }


@router.get("/api/projects")
def projects():
    return {"projects": studio.list_projects(), "presets": studio.list_client_presets()}


@router.post("/api/projects")
def create_project(request: ProjectCreate):
    project_id = safe_project_id(request.project_id)
    existing = {item["project_id"] for item in studio.list_projects()}
    if project_id in existing and project_id != "default":
        raise HTTPException(status_code=409, detail=f"Ya existe el cliente «{project_id}».")
    project = load_project(project_id)
    project["display_name"] = request.display_name.strip() or project_id
    if request.preset:
        try:
            preset = studio.load_client_preset(request.preset)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        project["preset"] = request.preset
        project["config"] = BrandingConfig.model_validate(preset.get("branding", {})).model_dump()
        project["design_markers"] = preset.get("design_markers", [])
        if preset.get("guide"):
            try:
                save_style_guide(project_id, preset["guide"], f"{request.preset}.md")
            except PromptRulesError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
    save_project(project_id, project)
    return {"project": next(item for item in studio.list_projects() if item["project_id"] == project_id)}


@router.put("/api/projects/{project_id}/design-markers")
def update_design_markers(project_id: str, markers: list[str]):
    project = load_project(project_id)
    project["design_markers"] = [value.strip() for value in markers if value.strip()][:10]
    save_project(project_id, project)
    return {"design_markers": project["design_markers"]}


# --------------------------------------------------------------------------- inventario


@router.get("/api/projects/{project_id}/inventory")
def inventory_sources(project_id: str):
    return {"sources": studio.list_snapshots(project_id)}


@router.post("/api/projects/{project_id}/isc-connections/{connection_id}/inventory/refresh")
def refresh_inventory(project_id: str, connection_id: str):
    core = _core()
    project = load_project(project_id)
    connection = core.find_isc_connection(project, connection_id)
    standard = core.isc_client.list_templates(connection, "standard")
    custom = core.isc_client.list_templates(connection, "custom")
    snapshot = studio.save_snapshot(
        project_id, connection["id"], f"{connection['name']} ({connection['environment']})", standard, custom, "conexion"
    )
    return studio.build_inventory(project_id, project, snapshot, production=connection["environment"] == "production")


@router.post("/api/projects/{project_id}/inventory/snapshot")
def upload_snapshot(project_id: str, request: SnapshotUpload):
    """Carga un inventario leído por otra herramienta (p. ej. el ISC Auditor con isc_get)."""
    if not request.standard and not request.custom:
        raise HTTPException(status_code=400, detail="El inventario no trae plantillas.")
    project = load_project(project_id)
    source_id = studio.sanitize_source_id(request.source_id)
    snapshot = studio.save_snapshot(project_id, source_id, request.source_label or source_id, request.standard, request.custom, request.origin)
    return studio.build_inventory(project_id, project, snapshot)


@router.get("/api/projects/{project_id}/inventory/{source_id}")
def get_inventory(project_id: str, source_id: str, production: bool = False):
    snapshot = studio.load_snapshot(project_id, source_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="No hay inventario guardado para esa fuente. Actualizalo primero.")
    return studio.build_inventory(project_id, load_project(project_id), snapshot, production=production)


@router.post("/api/projects/{project_id}/inventory/{source_id}/import")
def import_from_inventory(project_id: str, source_id: str, request: InventoryImport):
    snapshot = studio.load_snapshot(project_id, source_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail="No hay inventario guardado para esa fuente.")
    standard, custom, missing = studio.pick_templates(snapshot, request.keys, request.base)
    project = load_project(project_id)
    connection = next((item for item in project.get("isc_connections", []) if item["id"] == source_id), None)
    provenance_base = {
        "connection_id": connection["id"] if connection else "",
        "connection_name": connection["name"] if connection else snapshot.get("source_label", source_id),
        "api_base_url": connection["api_base_url"] if connection else "",
        "environment": connection["environment"] if connection else "",
        "inventory_source": source_id,
    }
    results = []
    try:
        for template_type, templates in (("standard", standard), ("custom", custom)):
            if templates:
                results.append(import_isc_templates(project, templates, {**provenance_base, "template_type": template_type}, request.duplicate_strategy))
    except StoreError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    save_project(project_id, project)
    total = {"imported": 0, "skipped": 0, "replaced": 0, "copied": 0, "adaptations_removed": 0}
    imported_ids: list[str] = []
    for result in results:
        for field in total:
            value = result.get(field)
            total[field] += int(value or 0)
        imported_ids.extend(result.get("internal_ids", []))
    return {**total, "imported_ids": imported_ids, "missing": missing}


# --------------------------------------------------------------------------- lógica y revisión


def _texts(project_id: str, item: dict[str, Any], source: str) -> tuple[str, str]:
    if source == "result":
        if not item.get("result"):
            raise HTTPException(status_code=409, detail="La plantilla todavía no tiene adaptación.")
        _, _, subject, body = editable_content(item["result"])
    elif source == "default":
        default = studio.default_for(project_id, item["original"])
        if default is None:
            raise HTTPException(status_code=404, detail="No hay plantilla por defecto en el inventario para esta clave.")
        _, _, subject, body = editable_content(default)
    else:
        _, _, subject, body = editable_content(item["original"])
    return subject, body


@router.get("/api/projects/{project_id}/templates/{internal_id}/logic")
def template_logic(project_id: str, internal_id: str):
    project = load_project(project_id)
    item = get_item(project, internal_id)
    subject, body = _texts(project_id, item, "original")
    default = studio.default_for(project_id, item["original"])
    default_subject = default_body = None
    if default is not None:
        _, _, default_subject, default_body = editable_content(default)
    logo = str(project.get("config", {}).get("new_logo_url", ""))
    response: dict[str, Any] = {
        "original": {
            "subject_outline": outline(subject),
            "body_outline": outline(body),
            "lint": lint_template(subject, body, default_subject=default_subject, default_body=default_body),
        },
        "default_available": default is not None,
        "result": None,
        "comparison": None,
    }
    if item.get("result"):
        result_subject, result_body = _texts(project_id, item, "result")
        response["result"] = {
            "subject_outline": outline(result_subject),
            "body_outline": outline(result_body),
            "lint": lint_template(
                result_subject, result_body,
                default_subject=default_subject, default_body=default_body, expected_logo_url=logo,
            ),
        }
        response["comparison"] = {
            "subject": compare_structure(subject, result_subject),
            "body": compare_structure(body, result_body),
        }
    return response


@router.post("/api/projects/{project_id}/templates/{internal_id}/preview")
def template_preview(project_id: str, internal_id: str, request: PreviewRequest):
    project = load_project(project_id)
    item = get_item(project, internal_id)
    subject, body = _texts(project_id, item, request.source)
    rendered_body = render(body, request.choices, sample_values=request.sample_values, loop_repeat=request.loop_repeat)
    rendered_subject = render(subject, request.subject_choices, sample_values=request.sample_values, mark_variables=False)
    return {"subject": rendered_subject, "body": rendered_body, "outline": outline(body), "subject_outline": outline(subject)}


# --------------------------------------------------------------------------- adaptación desde Claude


@router.get("/api/projects/{project_id}/templates/{internal_id}/adaptation-request")
def adaptation_request(project_id: str, internal_id: str):
    """Devuelve el mismo prompt que reciben los proveedores de IA, para que lo resuelva Claude."""
    core = _core()
    from .providers.remote import adaptation_prompt

    project = load_project(project_id)
    item = get_item(project, internal_id)
    config = BrandingConfig.model_validate(project["config"])
    _, _, subject, body = editable_content(item["original"])
    if config.logo_source == "embedded" and config.embedded_logo_data_url:
        body = core.prepare_body_with_embedded_logo(body, config)
    context = TemplateContext(
        name=str(item["original"].get("name", item["original"].get("displayName", ""))),
        key=str(item["original"].get("key", "")),
        locale=str(item["original"].get("locale", "")),
        project_id=project_id,
    )
    try:
        prompt = adaptation_prompt(subject, body, config, context)
    except ProviderError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "internal_id": internal_id,
        "key": context.key,
        "name": context.name,
        "mode": config.mode,
        "prompt": prompt,
        "response_format": {"subject": "string", "body": "string", "changes": ["string"]},
        "submit_to": f"/api/projects/{project_id}/templates/{internal_id}/external-adaptation",
    }


@router.post("/api/projects/{project_id}/templates/{internal_id}/external-adaptation")
def external_adaptation(project_id: str, internal_id: str, request: ExternalAdaptation):
    """Guarda una adaptación escrita fuera de la app (Claude en la sesión) con la misma validación que la IA."""
    core = _core()
    project = load_project(project_id)
    item = get_item(project, internal_id)
    config = BrandingConfig.model_validate(project["config"])
    adaptation = AdaptationResult(subject=request.subject, body=request.body, changes=list(request.changes)[:30])
    validation = core.store_adaptation(
        project_id, project, item, config, adaptation,
        f"Autor: {request.author.strip()[:80] or 'externo'}",
        "La adaptación no se guardó porque no pasó la validación: ",
        ". Corregila y volvé a enviarla.",
    )
    _, _, original_subject, original_body = editable_content(item["original"])
    structure = {
        "subject": compare_structure(original_subject, request.subject),
        "body": compare_structure(original_body, request.body),
    }
    return {
        "template": core.get_template(project_id, internal_id),
        "validation": validation.model_dump(),
        "structure": structure,
        "lint": lint_template(request.subject, request.body, expected_logo_url=config.new_logo_url),
    }
