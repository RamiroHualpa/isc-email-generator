"""Revisión de una plantilla de correo de ISC por sí sola (sin compararla con otra).

Complementa `velocity.validate_velocity`, que compara la adaptación contra su original.
Este linter detecta los errores que aparecieron al cargar a mano las plantillas de un
cliente: directivas pegadas al texto (`#elseTexto`), bloques sin cerrar, variables que
la plantilla por defecto de ISC no envía, valores que ISC manda en inglés y se imprimen
tal cual, imágenes sin texto alternativo, URLs de sandbox y trato mezclado.

Cada hallazgo: {code, severity (error|warning|info), message, excerpt, suggestion}.
"""

from __future__ import annotations

import html
import re
from collections import Counter
from typing import Any

from .velocity_tree import VARIABLE_RE, VelocityStructureError, parse, strip_comments, tokenize

# Variables que ISC agrega a todas las plantillas (no aparecen necesariamente en el default).
GLOBAL_PREFIXES = ("__global", "__dateTool", "__esc", "__util", "__contentHelper", "__dateFormatter", "__numberTool")
# Propiedades que ISC envía con valores en inglés (Role, AccessProfile, Approved, create...).
ENGLISH_VALUE_NAMES = {
    "requestedObjectType", "objectType", "accessType", "itemType", "requestedItemType",
    "status", "approvalStatus", "decision", "operation", "requestType", "type",
    "state", "result", "action", "approvalAction",
}
ENGLISH_VALUE_HINT = (
    '#if($requestedObjectType == "ROLE" || $requestedObjectType == "Role")rol'
    '#elseif($requestedObjectType == "ACCESS_PROFILE" || $requestedObjectType == "AccessProfile")perfil de acceso'
    "#{else}entitlement#end"
)
_EN_WORDS = {
    "the", "your", "you", "has", "have", "been", "please", "request", "requested", "for", "to", "of",
    "and", "is", "was", "will", "this", "with", "access", "account", "click", "below", "following",
    "regards", "hello", "hi", "thank", "thanks", "if", "are", "not", "on", "by", "from",
}
_ES_WORDS = {
    "el", "la", "de", "que", "su", "para", "con", "los", "las", "una", "un", "por", "se", "ha", "sido",
    "solicitud", "acceso", "usted", "cuenta", "hola", "saludos", "si", "le", "del", "al", "es", "fue",
    "contraseña", "aprobada", "rechazada", "estimado", "equipo",
}
# «ti» solo en minúscula o al inicio de oración: «TI» es la sigla de Tecnologías de la Información.
_TU_RE = re.compile(r"(?i:\b(?:tú|tu|tus|te|puedes|debes|tienes|has|recibiste|solicitaste|ingresa|haz|comunícate|contáctate)\b)|\b[tT]i\b")
_USTED_RE = re.compile(r"(?i)\b(usted|ustedes|puede|debe|tiene|ha|recibió|solicitó|ingrese|haga|comuníquese|contáctese)\b")
_IMG_RE = re.compile(r"(?is)<img\b[^>]*>")
_URL_HOST_RE = re.compile(r"(?i)https?://([a-z0-9.-]+)")
_UNCLOSED_BRACE_RE = re.compile(r"\$!?\{(?![^}\r\n]*\})")


def _finding(code: str, severity: str, message: str, excerpt: str = "", suggestion: str = "") -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message, "excerpt": excerpt[:200], "suggestion": suggestion}


def _context(text: str, start: int, end: int, margin: int = 40) -> str:
    return re.sub(r"\s+", " ", text[max(0, start - margin) : min(len(text), end + margin)]).strip()


def visible_text(body: str) -> str:
    """Texto visible aproximado: sin etiquetas, directivas ni referencias."""
    text = re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", strip_comments(body))
    text = re.sub(r"<[^>]+>", " ", text)
    pieces = [token.raw if token.kind == "text" else " " for token in tokenize(text)]
    text = VARIABLE_RE.sub(" ", "".join(pieces))
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def detect_language(subject: str, body: str) -> str:
    words = re.findall(r"[a-záéíóúñü]+", (subject + " " + visible_text(body)).lower())
    if not words:
        return "?"
    english = sum(word in _EN_WORDS for word in words)
    spanish = sum(word in _ES_WORDS for word in words)
    if english + spanish < 3:
        return "?"
    ratio = spanish / (english + spanish)
    if ratio >= 0.75:
        return "es"
    if ratio <= 0.25:
        return "en"
    return "mixto"


def detect_treatment(subject: str, body: str) -> str:
    text = subject + " " + visible_text(body)
    tu = len(_TU_RE.findall(text))
    usted = len(_USTED_RE.findall(text))
    if tu and usted:
        return "mixto"
    if tu:
        return "tú"
    if usted:
        return "usted"
    return "?"


def reference_names(text: str) -> list[str]:
    """Nombres raíz de las referencias (`$a.b.c` → `a`), sin `$`, `!` ni llaves."""
    names = []
    for reference in VARIABLE_RE.findall(text):
        name = reference.lstrip("$!").strip("{}")
        names.append(re.split(r"[.\[(|]", name, maxsplit=1)[0])
    return names


def _locally_defined(text: str) -> set[str]:
    defined: set[str] = set()
    for token in tokenize(text):
        if token.kind != "directive":
            continue
        if token.keyword == "set":
            match = re.match(r"\(\s*\$!?\{?([A-Za-z_]\w*)", token.args)
            if match:
                defined.add(match.group(1))
        elif token.keyword == "foreach":
            match = re.match(r"\(\s*\$!?\{?([A-Za-z_]\w*)", token.args)
            if match:
                defined.add(match.group(1))
        elif token.keyword == "macro":
            defined.update(re.findall(r"\$([A-Za-z_]\w*)", token.args))
    defined.add("velocityCount")
    defined.add("foreach")
    return defined


def lint_template(
    subject: str,
    body: str,
    *,
    default_subject: str | None = None,
    default_body: str | None = None,
    expected_logo_url: str = "",
    production: bool = False,
) -> dict[str, Any]:
    findings: list[dict[str, str]] = []
    text = subject + "\n" + body

    # VEL001: #else / #end pegados a texto.
    for token in tokenize(text):
        if token.kind == "directive" and token.glued:
            after = text[token.start + len(token.raw) : token.start + len(token.raw) + 20]
            findings.append(_finding(
                "VEL001", "error",
                f"`{token.raw}` está pegado al texto que sigue: Velocity no lo reconoce como directiva y lo imprime.",
                _context(text, token.start, token.start + len(token.raw)),
                f"Escribir `#{{{token.keyword}}}{after.split()[0] if after.split() else ''}` (con llaves).",
            ))

    # VEL002: estructura de bloques.
    try:
        parse(text)
    except VelocityStructureError as exc:
        findings.append(_finding("VEL002", "error", f"Bloques Velocity desbalanceados: {exc}", "", "Revisar que cada #if/#foreach tenga su #end."))

    # VEL006: `${` sin cerrar.
    for match in _UNCLOSED_BRACE_RE.finditer(text):
        findings.append(_finding("VEL006", "error", "Referencia `${` sin la llave de cierre.", _context(text, match.start(), match.end())))

    # VEL003: variables que el default de ISC no usa.
    if default_body is not None:
        allowed = set(reference_names((default_subject or "") + "\n" + default_body))
        allowed |= _locally_defined((default_subject or "") + "\n" + default_body)
        local = _locally_defined(text)
        unknown = Counter(
            name for name in reference_names(text)
            if name not in allowed and name not in local and not name.startswith(GLOBAL_PREFIXES)
        )
        for name, count in sorted(unknown.items()):
            index = text.find(name)
            findings.append(_finding(
                "VEL003", "warning",
                f"`${name}` no aparece en la plantilla por defecto de ISC para esta clave ({count} uso/s): puede que ISC no la envíe y el correo muestre el texto literal.",
                _context(text, index, index + len(name)) if index >= 0 else "",
                "Usar la variable de la plantilla por defecto o probar el envío real.",
            ))

    # VEL004: valores que ISC envía en inglés impresos tal cual.
    printed = Counter()
    for token in tokenize(text):
        if token.kind != "text":
            continue
        for reference in VARIABLE_RE.findall(token.raw):
            name = reference.lstrip("$!").strip("{}")
            last = re.split(r"[.\[(]", name)[-1] if "." in name else name
            if last in ENGLISH_VALUE_NAMES or name in ENGLISH_VALUE_NAMES:
                printed[reference] += 1
    for reference, count in sorted(printed.items()):
        findings.append(_finding(
            "VEL004", "warning",
            f"`{reference}` se imprime tal cual ({count} vez/veces): ISC envía ese valor en inglés (p. ej. Role, Approved, create).",
            reference,
            "Traducirlo con un condicional, por ejemplo: " + ENGLISH_VALUE_HINT,
        ))

    # HTML001: imágenes sin alt. HTML003: logo esperado.
    images = _IMG_RE.findall(body)
    for image in images:
        if not re.search(r"(?i)\balt\s*=\s*([\"'])\s*\S", image):
            findings.append(_finding("HTML001", "warning", "Imagen sin texto alternativo (alt): si el cliente de correo bloquea imágenes no se ve nada.", image, 'Agregar alt="Logo <cliente>".'))
    if expected_logo_url and expected_logo_url not in body:
        findings.append(_finding("HTML003", "info", "La plantilla no usa el logo configurado para el cliente.", "", "Aplicar el diseño del cliente."))

    # HTML002: URLs de sandbox o demo.
    for match in _URL_HOST_RE.finditer(text):
        host = match.group(1).lower()
        if re.search(r"-sb\.|\.identitynow-demo\.|sandbox", host):
            findings.append(_finding(
                "HTML002", "error" if production else "info",
                f"URL fija a un tenant de sandbox o demo ({host}).",
                _context(text, match.start(), match.end()),
                "Antes de pasar a producción, cambiarla o usar una variable de ISC (p. ej. ${__global.productUrl}).",
            ))

    language = detect_language(subject, body)
    treatment = detect_treatment(subject, body) if language in ("es", "mixto") else "?"
    if language in ("en", "mixto"):
        findings.append(_finding("LANG001", "info", "La plantilla está en inglés." if language == "en" else "La plantilla mezcla inglés y español."))
    if treatment == "mixto":
        findings.append(_finding("LANG002", "info", "Mezcla trato de «tú» y de «usted».", "", "Unificar según la guía del cliente."))

    counts = Counter(finding["severity"] for finding in findings)
    return {
        "findings": findings,
        "errors": counts.get("error", 0),
        "warnings": counts.get("warning", 0),
        "infos": counts.get("info", 0),
        "language": language,
        "treatment": treatment,
        "has_logo_image": bool(images),
    }
