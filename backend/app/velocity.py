from __future__ import annotations

import re
from collections import Counter
from html import unescape

from .models import ValidationReport


VARIABLE_RE = re.compile(
    r"(?<!\\)\$(?:!\{[^}\r\n]+\}|\{[^}\r\n]+\}|!?[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*(?:\([^\r\n)]*\))?|\[[^\r\n\]]+\])*)"
)
# Argumentos de una directiva: hasta tres niveles de paréntesis, con cadenas entre comillas
# en los dos primeros (p. ej. `getObjectByJsonPath($json, "$.items[?(@.status == 'X')]")`).
# Los cuantificadores son posesivos: cada alternativa empieza con un carácter distinto, así que
# no hace falta retroceder, y sin ellos un argumento que no cierra provoca backtracking
# exponencial (colgaba el servidor con el `#set` de non_employee_approval_required).
_STRING = r"'[^'\r\n]*+'|\"[^\"\r\n]*+\""
_ARGS = (
    r"\((?:[^()'\"\r\n]++|" + _STRING
    + r"|\((?:[^()'\"\r\n]++|" + _STRING + r"|\([^()\r\n]*+\))*+\))*+\)"
)
DIRECTIVE_RE = re.compile(
    r"(?<!#)#\{(?:if|elseif|foreach|set|macro|parse|include|evaluate|define|stop)\}\s*" + _ARGS
    + r"|(?<!#)#\{(?:else|end|break|continue)\}"
    r"|(?<!#)#(?:if|elseif|foreach|set|macro|parse|include|evaluate|define|stop)\s*" + _ARGS
    + r"|(?<!#)#(?:else|end|break|continue)\b",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"(?i)(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])")
URL_RE = re.compile(r"(?i)https?://[^\s\"'<>]+")
MAILTO_ANCHOR_RE = re.compile(
    r"(?is)<a\b[^>]*\bhref\s*=\s*([\"'])mailto:([^\"'?#\s>]+)(?:\?[^\"']*)?\1[^>]*>(.*?)</a\s*>"
)
HTML_TAG_RE = re.compile(r"(?is)<[^>]+>")


def extract_velocity(text: str) -> tuple[list[str], list[str]]:
    return VARIABLE_RE.findall(text), DIRECTIVE_RE.findall(text)


def extract_literal_destinations(text: str) -> tuple[list[str], list[str]]:
    normalized = unescape(text)
    # Un enlace mailto cuyo texto visible repite la misma dirección representa
    # un único contacto funcional, no dos apariciones independientes.
    def collapse_mailto_anchor(match: re.Match[str]) -> str:
        href_email = match.group(2)
        visible_text = HTML_TAG_RE.sub("", match.group(3)).strip()
        if visible_text.casefold() == href_email.casefold():
            return f" {href_email} "
        return match.group(0)

    semantic_text = MAILTO_ANCHOR_RE.sub(collapse_mailto_anchor, normalized)
    return EMAIL_RE.findall(semantic_text), URL_RE.findall(normalized)


def unexpected_literal_emails(
    original: str,
    result: str,
    email_mappings: list[tuple[str, str]] | tuple[tuple[str, str], ...] = (),
) -> list[str]:
    original_emails, _ = extract_literal_destinations(original)
    result_emails, _ = extract_literal_destinations(result)
    email_targets = {
        source.casefold(): target.casefold()
        for source, target in email_mappings
        if source.strip() and target.strip()
    }
    expected = Counter(
        email_targets.get(value.casefold(), value.casefold())
        for value in original_emails
    )
    actual = Counter(value.casefold() for value in result_emails)
    return sorted(
        value
        for value, count in (actual - expected).items()
        for _ in range(count)
    )


def missing_literal_destinations(
    original: str,
    result: str,
    email_mappings: list[tuple[str, str]] | tuple[tuple[str, str], ...] = (),
    url_mappings: list[tuple[str, str]] | tuple[tuple[str, str], ...] = (),
    ignored_urls: list[str] | tuple[str, ...] = (),
) -> tuple[list[str], list[str]]:
    original_emails, original_urls = extract_literal_destinations(original)
    result_emails, result_urls = extract_literal_destinations(result)
    result_email_counts = Counter(value.casefold() for value in result_emails)
    result_url_counts = Counter(result_urls)
    email_targets = {
        source.casefold(): target.casefold()
        for source, target in email_mappings
        if source.strip() and target.strip()
    }
    url_targets = {
        source: target
        for source, target in url_mappings
        if source.strip() and target.strip()
    }
    ignored = {value for value in ignored_urls if value}

    expected_emails = Counter(
        email_targets.get(value.casefold(), value.casefold())
        for value in original_emails
    )
    def mapped_url(value: str) -> str:
        for source, target in url_targets.items():
            if value == source or value.startswith(source):
                return target + value[len(source) :]
        return value

    expected_urls = Counter(mapped_url(value) for value in original_urls if value not in ignored)
    missing_emails = sorted(
        value
        for value, count in (expected_emails - result_email_counts).items()
        for _ in range(count)
    )
    missing_urls = sorted(
        value
        for value, count in (expected_urls - result_url_counts).items()
        for _ in range(count)
    )
    return missing_emails, missing_urls


def _counter_diff(left: list[str], right: list[str]) -> list[str]:
    difference = Counter(left) - Counter(right)
    return sorted(item for item, count in difference.items() for _ in range(count))


def validate_velocity(
    original: str,
    result: str,
    old_client_name: str = "",
    protected_blocks: list[str] | tuple[str, ...] | None = None,
) -> ValidationReport:
    original_variables, original_directives = extract_velocity(original)
    result_variables, result_directives = extract_velocity(result)
    pending: list[str] = []
    if old_client_name:
        for line_number, line in enumerate(result.splitlines(), start=1):
            if old_client_name.casefold() in line.casefold():
                pending.append(f"Línea {line_number}: {line.strip()[:180]}")

    missing_variables = _counter_diff(original_variables, result_variables)
    extra_variables = _counter_diff(result_variables, original_variables)
    original_variable_names = set(original_variables)
    added_variables = [value for value in extra_variables if value not in original_variable_names]
    repeated_variables = [value for value in extra_variables if value in original_variable_names]
    missing_directives = _counter_diff(original_directives, result_directives)
    added_directives = _counter_diff(result_directives, original_directives)
    directive_order_changed = not missing_directives and not added_directives and original_directives != result_directives
    modified_protected_blocks = [
        f"Bloque de traducción determinista {index}"
        for index, block in enumerate(protected_blocks or (), start=1)
        if block not in result
    ]
    return ValidationReport(
        original_variables=original_variables,
        result_variables=result_variables,
        missing_variables=missing_variables,
        added_variables=added_variables,
        repeated_variables=repeated_variables,
        original_directives=original_directives,
        result_directives=result_directives,
        missing_directives=missing_directives,
        added_directives=added_directives,
        directive_order_changed=directive_order_changed,
        modified_protected_blocks=modified_protected_blocks,
        pending_old_client_references=pending,
        suspicious=bool(
            missing_variables
            or added_variables
            or repeated_variables
            or missing_directives
            or added_directives
            or directive_order_changed
            or modified_protected_blocks
            or pending
        ),
    )

