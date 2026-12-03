"""Árbol de lógica Velocity de una plantilla y vista previa por ramas.

No ejecuta Velocity: reconoce las directivas de control (`#if`, `#elseif`, `#else`,
`#foreach`, `#set`, `#macro`, `#define`, `#end`...) para mostrar qué ramas tiene la
plantilla y armar una vista previa con las ramas elegidas. Las expresiones de las
condiciones no se evalúan: el usuario elige la rama.

Los identificadores de cada condicional son ordinales en orden de aparición. Como la
adaptación debe conservar las directivas en el mismo orden, el condicional N del
original corresponde al condicional N de la adaptación.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Any

# Palabras clave que llevan argumentos entre paréntesis.
_ARG_KEYWORDS = ("elseif", "foreach", "if", "set", "macro", "define", "parse", "include", "evaluate")
# Palabras clave sin argumentos.
_BARE_KEYWORDS = ("else", "end", "break", "stop", "continue")
_KEYWORD_RE = re.compile(
    r"(?<![\\#])#(?:\{(?P<braced>[a-zA-Z]+)\}|(?P<plain>elseif|foreach|if|set|macro|define|parse|include|evaluate|else|end|break|stop|continue))",
)
_LINE_COMMENT_RE = re.compile(r"(?<![\\#])##[^\r\n]*")
_BLOCK_COMMENT_RE = re.compile(r"(?<!\\)#\*.*?\*#", re.DOTALL)
VARIABLE_RE = re.compile(
    r"(?<!\\)\$!?(?:\{[^}\r\n]+\}|[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*(?:\([^\r\n)]*\))?|\[[^\r\n\]]+\])*)"
)
_TAG_SPLIT_RE = re.compile(r"(<[^>]*>)")


@dataclass
class Token:
    kind: str  # text | directive
    raw: str
    start: int
    keyword: str = ""
    args: str = ""
    glued: bool = False  # `#else` o `#end` pegado a una letra: Velocity no lo reconoce


@dataclass
class Node:
    kind: str  # text | chain | foreach | set | hidden | other
    raw: str = ""
    children: list["Node"] = field(default_factory=list)
    branches: list[dict[str, Any]] = field(default_factory=list)  # chain: [{keyword, condition, children}]
    header: str = ""
    ordinal: int = 0


class VelocityStructureError(ValueError):
    pass


def _read_args(text: str, index: int) -> tuple[str, int] | None:
    """Lee `( ... )` balanceado desde index (saltando espacios). Devuelve (args, fin)."""
    position = index
    while position < len(text) and text[position] in " \t":
        position += 1
    if position >= len(text) or text[position] != "(":
        return None
    depth = 0
    quote = ""
    for cursor in range(position, len(text)):
        char = text[cursor]
        if quote:
            if char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[position : cursor + 1], cursor + 1
        elif char in "\r\n" and depth > 0 and cursor - position > 2000:
            return None
    return None


def tokenize(text: str) -> list[Token]:
    tokens: list[Token] = []
    cursor = 0
    for match in _KEYWORD_RE.finditer(text):
        if match.start() < cursor:
            continue
        keyword = (match.group("braced") or match.group("plain") or "").lower()
        if keyword not in _ARG_KEYWORDS and keyword not in _BARE_KEYWORDS:
            continue
        end = match.end()
        args = ""
        glued = False
        if keyword in _ARG_KEYWORDS:
            parsed = _read_args(text, end)
            if parsed is None:
                # `#if` sin paréntesis no es una directiva: Velocity lo deja como texto.
                continue
            args, end = parsed
        else:
            if match.group("plain") and end < len(text) and (text[end].isalnum() or text[end] == "_"):
                # `#elseTexto` o `#endTexto`: Velocity no lo toma como directiva.
                glued = True
        if match.start() > cursor:
            tokens.append(Token("text", text[cursor : match.start()], cursor))
        tokens.append(Token("directive", text[match.start() : end], match.start(), keyword, args, glued))
        cursor = end
    if cursor < len(text):
        tokens.append(Token("text", text[cursor:], cursor))
    return tokens


def strip_comments(text: str) -> str:
    return _LINE_COMMENT_RE.sub("", _BLOCK_COMMENT_RE.sub("", text))


def parse(text: str) -> list[Node]:
    """Arma el árbol. Las directivas pegadas (`#elseTexto`) quedan como texto, igual que en Velocity."""
    root: list[Node] = []
    stack: list[tuple[Node, list[Node]]] = []  # (nodo abierto, lista donde se agregan hijos)
    current = root
    chain_counter = 0
    loop_counter = 0
    for token in tokenize(strip_comments(text)):
        if token.kind == "text" or token.glued:
            current.append(Node("text", raw=token.raw))
            continue
        keyword = token.keyword
        if keyword == "if":
            chain_counter += 1
            node = Node("chain", raw=token.raw, ordinal=chain_counter)
            node.branches.append({"keyword": "if", "condition": token.args[1:-1].strip(), "directive": token.raw, "children": []})
            current.append(node)
            stack.append((node, current))
            current = node.branches[-1]["children"]
        elif keyword in ("elseif", "else"):
            if not stack or stack[-1][0].kind != "chain":
                raise VelocityStructureError(f"`{token.raw}` sin un #if abierto (posición {token.start}).")
            node = stack[-1][0]
            if node.branches[-1]["keyword"] == "else":
                raise VelocityStructureError(f"`{token.raw}` después de un #else en el mismo condicional (posición {token.start}).")
            node.branches.append({
                "keyword": keyword,
                "condition": token.args[1:-1].strip() if keyword == "elseif" else "",
                "directive": token.raw,
                "children": [],
            })
            current = node.branches[-1]["children"]
        elif keyword == "foreach":
            loop_counter += 1
            node = Node("foreach", raw=token.raw, header=token.args[1:-1].strip(), ordinal=loop_counter)
            current.append(node)
            stack.append((node, current))
            current = node.children
        elif keyword in ("macro", "define"):
            node = Node("hidden", raw=token.raw, header=token.args)
            current.append(node)
            stack.append((node, current))
            current = node.children
        elif keyword == "end":
            if not stack:
                raise VelocityStructureError(f"`{token.raw}` sin un bloque abierto (posición {token.start}).")
            _, parent = stack.pop()
            current = parent
        elif keyword == "set":
            current.append(Node("set", raw=token.raw, header=token.args))
        else:
            current.append(Node("other", raw=token.raw))
    if stack:
        opened = stack[-1][0]
        raise VelocityStructureError(f"Falta #end para `{opened.raw[:60]}`.")
    return root


def _describe(condition: str) -> str:
    return re.sub(r"\s+", " ", condition)[:160]


def outline(text: str) -> dict[str, Any]:
    """Estructura serializable: condicionales y bucles con su anidamiento."""
    try:
        nodes = parse(text)
    except VelocityStructureError as exc:
        return {"ok": False, "error": str(exc), "chains": [], "loops": []}
    chains: list[dict[str, Any]] = []
    loops: list[dict[str, Any]] = []

    def walk(items: list[Node], path: list[str]) -> None:
        for node in items:
            if node.kind == "chain":
                labels = []
                for index, branch in enumerate(node.branches):
                    if branch["keyword"] == "else":
                        label = "si no (#else)"
                    else:
                        label = ("si " if branch["keyword"] == "if" else "si no, si ") + _describe(branch["condition"])
                    labels.append({"index": index, "keyword": branch["keyword"], "condition": branch["condition"], "label": label})
                has_else = node.branches[-1]["keyword"] == "else"
                chains.append({
                    "id": node.ordinal,
                    "path": list(path),
                    "branches": labels,
                    "has_else": has_else,
                    "preview_text": _preview_text(node),
                })
                for index, branch in enumerate(node.branches):
                    walk(branch["children"], [*path, f"#{node.ordinal}.{index}"])
            elif node.kind == "foreach":
                loops.append({"id": node.ordinal, "header": _describe(node.header), "path": list(path)})
                walk(node.children, [*path, f"foreach{node.ordinal}"])
            elif node.kind == "hidden":
                continue

    walk(nodes, [])
    return {"ok": True, "error": "", "chains": chains, "loops": loops}


def _visible(raw_html: str) -> str:
    text = re.sub(r"(?is)<(style|script)\b.*?</\1>", " ", raw_html)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _preview_text(node: Node) -> list[str]:
    """Primeras palabras visibles de cada rama, para reconocerla en la lista."""
    previews = []
    for branch in node.branches:
        previews.append(_visible(_flatten(branch["children"]))[:90])
    return previews


def _flatten(nodes: list[Node]) -> str:
    parts: list[str] = []
    for node in nodes:
        if node.kind == "text":
            parts.append(node.raw)
        elif node.kind == "chain":
            parts.append(_flatten(node.branches[0]["children"]))
        elif node.kind == "foreach":
            parts.append(_flatten(node.children))
    return "".join(parts)


def render(
    text: str,
    choices: dict[int, int] | None = None,
    *,
    sample_values: dict[str, str] | None = None,
    loop_repeat: int = 1,
    mark_variables: bool = True,
) -> dict[str, Any]:
    """Devuelve el HTML con las ramas elegidas.

    choices: {ordinal del condicional: índice de rama}; -1 = ninguna rama (la condición
    del #if es falsa y no hay #else). Sin elección se toma la primera rama.
    sample_values: valores de ejemplo por referencia (`$requesterName` o `requesterName`).
    """
    choices = choices or {}
    samples = {key.lstrip("$!{").rstrip("}"): value for key, value in (sample_values or {}).items()}
    try:
        nodes = parse(text)
    except VelocityStructureError as exc:
        return {"ok": False, "error": str(exc), "html": ""}

    def emit(items: list[Node]) -> str:
        parts: list[str] = []
        for node in items:
            if node.kind == "text":
                parts.append(node.raw)
            elif node.kind == "chain":
                selected = choices.get(node.ordinal, 0)
                if 0 <= selected < len(node.branches):
                    parts.append(emit(node.branches[selected]["children"]))
            elif node.kind == "foreach":
                parts.append(emit(node.children) * max(1, min(loop_repeat, 5)))
        return "".join(parts)

    rendered = emit(nodes)

    def replace_reference(match: re.Match[str]) -> str:
        reference = match.group(0)
        name = reference.lstrip("$!").strip("{}")
        return samples.get(name, reference)

    if mark_variables:
        pieces = _TAG_SPLIT_RE.split(rendered)
        for index, piece in enumerate(pieces):
            if piece.startswith("<"):
                pieces[index] = VARIABLE_RE.sub(replace_reference, piece)
            else:
                pieces[index] = VARIABLE_RE.sub(
                    lambda m: (
                        f'<span style="background:#e8f0fe;color:#1a3d8f;border-radius:3px;padding:0 2px">{html.escape(replace_reference(m))}</span>'
                        if replace_reference(m) == m.group(0)
                        else html.escape(replace_reference(m))
                    ),
                    piece,
                )
        rendered = "".join(pieces)
    else:
        rendered = VARIABLE_RE.sub(replace_reference, rendered)
    return {"ok": True, "error": "", "html": rendered}


def compare_structure(original: str, adapted: str) -> dict[str, Any]:
    """Compara condicionales y bucles del original y la adaptación (cantidad, ramas y condiciones)."""
    left = outline(original)
    right = outline(adapted)
    differences: list[str] = []
    if not left["ok"] or not right["ok"]:
        if not right["ok"]:
            differences.append(f"La adaptación no tiene una estructura Velocity válida: {right['error']}")
        if not left["ok"]:
            differences.append(f"El original no tiene una estructura Velocity válida: {left['error']}")
        return {"equivalent": False, "differences": differences, "original": left, "adapted": right}
    if len(left["chains"]) != len(right["chains"]):
        differences.append(f"Condicionales: {len(left['chains'])} en el original y {len(right['chains'])} en la adaptación.")
    for a, b in zip(left["chains"], right["chains"]):
        conditions_a = [(branch["keyword"], re.sub(r"\s+", "", branch["condition"])) for branch in a["branches"]]
        conditions_b = [(branch["keyword"], re.sub(r"\s+", "", branch["condition"])) for branch in b["branches"]]
        if conditions_a != conditions_b:
            differences.append(f"El condicional {a['id']} cambió sus ramas o condiciones.")
        if a["path"] != b["path"]:
            differences.append(f"El condicional {a['id']} quedó anidado en otro lugar.")
    if len(left["loops"]) != len(right["loops"]):
        differences.append(f"Bucles #foreach: {len(left['loops'])} en el original y {len(right['loops'])} en la adaptación.")
    for a, b in zip(left["loops"], right["loops"]):
        if re.sub(r"\s+", "", a["header"]) != re.sub(r"\s+", "", b["header"]) or a["path"] != b["path"]:
            differences.append(f"El bucle {a['id']} cambió su encabezado o su ubicación.")
    return {"equivalent": not differences, "differences": differences, "original": left, "adapted": right}
