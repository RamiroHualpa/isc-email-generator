from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.lint import detect_language, detect_treatment, lint_template
from app.velocity_tree import compare_structure, outline, render


DECISION_BODY = (
    "<p>Hola $requesterName,</p>"
    "#if($approved)<p>Su solicitud fue <b>aprobada</b>.</p>"
    "#if($endDate)<p>Vence el $endDate</p>#end"
    "#else<p>Su solicitud fue rechazada.</p>"
    "#if($comment)<p>Comentario: $comment</p>#{else}<p>Consulte a su administrador.</p>#end"
    "#end"
    "<ul>#foreach($item in $items)<li>$item.name</li>#end</ul>"
)


# ----------------------------------------------------------------- árbol de ramas


def test_outline_lists_nested_conditionals_and_loops():
    tree = outline(DECISION_BODY)
    assert tree["ok"]
    assert [chain["id"] for chain in tree["chains"]] == [1, 2, 3]
    assert tree["chains"][0]["branches"][0]["condition"] == "$approved"
    assert tree["chains"][0]["has_else"]
    assert tree["chains"][1]["path"] == ["#1.0"]
    assert tree["chains"][2]["path"] == ["#1.1"]
    assert tree["loops"][0]["header"] == "$item in $items"


def test_render_shows_only_the_chosen_branch():
    approved = render(DECISION_BODY, {1: 0, 2: -1}, mark_variables=False)["html"]
    assert "aprobada" in approved and "rechazada" not in approved and "Vence" not in approved
    rejected = render(DECISION_BODY, {1: 1, 3: 1}, sample_values={"requesterName": "Ana"}, mark_variables=False)["html"]
    assert "rechazada" in rejected and "aprobada" not in rejected
    assert "Consulte a su administrador" in rejected and "Comentario" not in rejected
    assert "Hola Ana" in rejected


def test_render_marks_variables_only_outside_tags():
    body = '<a href="$url">Ir</a><p>$name</p>'
    html = render(body)["html"]
    assert 'href="$url"' in html
    assert "<span" in html and ">$name</span>" in html


def test_compare_structure_detects_merged_branches():
    adapted = DECISION_BODY.replace("#else<p>Su solicitud fue rechazada.</p>", "<p>Su solicitud fue rechazada.</p>")
    comparison = compare_structure(DECISION_BODY, adapted)
    assert not comparison["equivalent"]
    assert compare_structure(DECISION_BODY, DECISION_BODY.replace("Hola", "Buen día"))["equivalent"]


# ----------------------------------------------------------------- linter (casos reales)


def test_lint_detects_glued_else_like_the_reassignment_template():
    body = "<p>Se le reasignó una solicitud #if($isEntitlement)al entitlement #elseal perfil de acceso #end.</p>"
    report = lint_template("Reasignación", body)
    codes = [finding["code"] for finding in report["findings"]]
    assert "VEL001" in codes
    assert any("#{else}al" in finding["suggestion"] for finding in report["findings"])


def test_lint_detects_glued_else_in_password_expiration():
    body = "#if($days == 1)<p>Mañana vence.</p>#elseTe informamos que tu contraseña vence en $days días.#end"
    assert lint_template("", body)["errors"] >= 1


def test_lint_flags_variables_missing_from_the_default():
    default = '<p>Su cuenta fue desbloqueada. <a href="${__global.productUrl}">Ingresar</a></p>'
    custom = '<p>Tu cuenta fue desbloqueada. <a href="${identityNowUrl}">Acceder</a> $__global.productName</p>'
    report = lint_template("", custom, default_subject="", default_body=default)
    vel003 = [finding for finding in report["findings"] if finding["code"] == "VEL003"]
    assert len(vel003) == 1 and "identityNowUrl" in vel003[0]["message"]


def test_lint_flags_english_values_printed_as_is():
    body = "<p>Tipo: $requestedObjectType</p>#if($requestedObjectType == 'ROLE')rol#end"
    findings = [finding for finding in lint_template("", body)["findings"] if finding["code"] == "VEL004"]
    assert len(findings) == 1


def test_lint_unbalanced_blocks_and_images_without_alt():
    report = lint_template("", '#if($a)<img src="https://x.example/logo.png"><p>texto')
    codes = {finding["code"] for finding in report["findings"]}
    assert {"VEL002", "HTML001"} <= codes


def test_lint_sandbox_urls_are_errors_only_for_production():
    body = '<a href="https://bpp-sb.api.identitynow.com/logo.png">x</a>'
    assert lint_template("", body)["errors"] == 0
    assert lint_template("", body, production=True)["errors"] == 1


def test_treatment_ignores_the_it_acronym():
    body = "<p>Si usted no realizó esta solicitud, comuníquese con su administrador de TI.</p>"
    assert detect_treatment("Su código", body) == "usted"
    assert detect_treatment("", "<p>Esto es para ti. Comuníquese con usted.</p>") == "mixto"


def test_language_detection():
    assert detect_language("Your access request", "<p>Your request has been approved. Please click below.</p>") == "en"
    assert detect_language("Solicitud de acceso", "<p>Su solicitud de acceso fue aprobada por el equipo.</p>") == "es"


# ----------------------------------------------------------------- API


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from app import main, prompt_rules, store, studio

    monkeypatch.setattr(store, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(studio, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(studio, "INVENTORY_DIR", tmp_path / "data" / "inventory")
    monkeypatch.setattr(prompt_rules, "PROJECT_RULES_DIR", tmp_path / "guides")
    return TestClient(main.app)


DEFAULT = {
    "key": "access_request_decision", "medium": "EMAIL", "locale": "en", "name": "Access Request Decision",
    "subject": "Your access request was #if($approved)approved#{else}denied#end",
    "body": "<p>Hello $requesterName,</p>#if($approved)<p>Your request has been approved.</p>#else<p>Your request was denied.</p>#end",
}
CUSTOM_BROKEN = {
    "key": "cloud_user_unlocked", "medium": "EMAIL", "locale": "en", "name": "User Unlocked",
    "subject": "Cuenta desbloqueada",
    "body": '<p>Hola $name, tu cuenta fue desbloqueada. <a href="${identityNowUrl}">Acceder</a></p>',
}
DEFAULT_UNLOCKED = {
    "key": "cloud_user_unlocked", "medium": "EMAIL", "locale": "en", "name": "User Unlocked",
    "subject": "Your account was unlocked",
    "body": '<p>Hello $name, your account was unlocked. <a href="${__global.productUrl}">Sign in</a></p>',
}


def test_create_client_from_preset_loads_guide_and_branding(client):
    presets = client.get("/api/projects").json()["presets"]
    assert {"pichincha", "compartamos"} <= {preset["id"] for preset in presets}
    response = client.post("/api/projects", json={"project_id": "compartamos", "display_name": "Compartamos", "preset": "compartamos"})
    assert response.status_code == 200, response.text
    project = client.get("/api/projects/compartamos").json()
    assert project["config"]["mode"] == "guide"
    guide = client.get("/api/projects/compartamos/style-guide").json()
    assert "#ce0058" in guide["content"]
    assert client.post("/api/projects", json={"project_id": "compartamos", "preset": "compartamos"}).status_code == 409


def test_inventory_classifies_templates_and_imports_them(client):
    client.post("/api/projects", json={"project_id": "cmp", "preset": "compartamos"})
    response = client.post("/api/projects/cmp/inventory/snapshot", json={
        "source_id": "compartamos-sb", "source_label": "Compartamos sb (ISC Auditor)",
        "standard": [DEFAULT, DEFAULT_UNLOCKED, {**DEFAULT, "medium": "SLACK"}],
        "custom": [CUSTOM_BROKEN],
    })
    assert response.status_code == 200, response.text
    inventory = response.json()
    rows = {row["key"]: row for row in inventory["rows"]}
    assert rows["access_request_decision"]["status"] == "sin_personalizar"
    assert rows["access_request_decision"]["prioridad"] == "Alta"
    assert rows["access_request_decision"]["nombre_es"]
    assert rows["cloud_user_unlocked"]["customized"]
    assert any(finding["code"] == "VEL003" for finding in rows["cloud_user_unlocked"]["findings"])
    assert inventory["other_media"]["standard"] == 1

    imported = client.post("/api/projects/cmp/inventory/compartamos-sb/import", json={
        "keys": [{"key": "access_request_decision", "locale": "en"}, {"key": "cloud_user_unlocked", "locale": "en"}],
        "base": "auto",
    }).json()
    assert imported["imported"] == 2 and not imported["missing"]
    again = client.get("/api/projects/cmp/inventory/compartamos-sb").json()
    assert all(row["local"] for row in again["rows"])


def test_external_adaptation_is_validated_like_the_ai(client):
    client.post("/api/projects", json={"project_id": "ext", "preset": "compartamos"})
    client.post("/api/projects/ext/inventory/snapshot", json={"source_id": "s", "standard": [DEFAULT], "custom": []})
    imported = client.post("/api/projects/ext/inventory/s/import", json={"keys": [{"key": "access_request_decision", "locale": "en"}]}).json()
    internal_id = imported["imported_ids"][0]

    request = client.get(f"/api/projects/ext/templates/{internal_id}/adaptation-request").json()
    assert "CONTRATO TÉCNICO" in request["prompt"] and "#ce0058" in request["prompt"]

    broken = client.post(f"/api/projects/ext/templates/{internal_id}/external-adaptation", json={
        "subject": "Su solicitud de acceso fue #if($approved)aprobada#{else}rechazada#end",
        "body": "<p>Hola $requesterName,</p><p>Su solicitud fue aprobada.</p>",
        "changes": ["Traducción"],
    })
    assert broken.status_code == 422

    good = client.post(f"/api/projects/ext/templates/{internal_id}/external-adaptation", json={
        "subject": "Su solicitud de acceso fue #if($approved)aprobada#{else}rechazada#end",
        "body": "<p>Hola <strong>$requesterName</strong>,</p>#if($approved)<p>Su solicitud fue aprobada.</p>#else<p>Su solicitud fue rechazada.</p>#end",
        "changes": ["Traducción al español"],
    })
    assert good.status_code == 200, good.text
    payload = good.json()
    assert payload["structure"]["body"]["equivalent"]
    assert payload["template"]["result_body"].startswith("<p>Hola <strong>")

    logic = client.get(f"/api/projects/ext/templates/{internal_id}/logic").json()
    assert logic["comparison"]["body"]["equivalent"]
    preview = client.post(f"/api/projects/ext/templates/{internal_id}/preview", json={"source": "result", "choices": {"1": 1}}).json()
    assert "rechazada" in preview["body"]["html"] and "aprobada" not in preview["body"]["html"]
    with_subject = client.post(f"/api/projects/ext/templates/{internal_id}/preview", json={"source": "result", "choices": {"1": 1}, "subject_choices": {"1": 1}}).json()
    assert with_subject["subject"]["html"].endswith("rechazada")
    assert with_subject["subject_outline"]["chains"][0]["id"] == 1


def test_concurrent_external_adaptations_are_all_kept(client):
    from concurrent.futures import ThreadPoolExecutor

    client.post("/api/projects", json={"project_id": "par", "preset": "compartamos"})
    standard = [{**DEFAULT, "key": f"access_request_decision_{n}"} for n in range(8)]
    client.post("/api/projects/par/inventory/snapshot", json={"source_id": "s", "standard": standard, "custom": []})
    imported = client.post("/api/projects/par/inventory/s/import", json={
        "keys": [{"key": t["key"], "locale": "en"} for t in standard],
    }).json()
    ids = imported["imported_ids"]
    assert len(ids) == 8

    def submit(internal_id):
        return client.post(f"/api/projects/par/templates/{internal_id}/external-adaptation", json={
            "subject": "Su solicitud de acceso fue #if($approved)aprobada#{else}rechazada#end",
            "body": "<p>Hola <strong>$requesterName</strong>,</p>#if($approved)<p>Aprobada.</p>#else<p>Rechazada.</p>#end",
            "changes": ["Traducción"],
        }).status_code

    with client, ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(submit, ids)) == [200] * 8
    kept = [client.get(f"/api/projects/par/templates/{i}").json()["result_body"] for i in ids]
    assert all(kept), "una escritura simultánea pisó a otra"
