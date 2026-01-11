from __future__ import annotations

ALLOWED_PLACEHOLDERS = {"ACTIONS", "USER_TEXT", "HINTS", "RULES"}

def render_template(template: str, mapping: dict[str, str]) -> str:
    """
    Sostituisce SOLO placeholder del tipo {KEY} presenti in mapping.
    Non interpreta altre graffe, quindi JSON con {} è OK.
    """
    out = template
    for k, v in mapping.items():
        out = out.replace("{" + k + "}", v)
    return out

def validate_template_placeholders(template: str) -> list[str]:
    """
    Trova placeholder del tipo {SOMETHING} e segnala quelli non supportati.
    (non è perfetto per tutti i casi, ma funziona bene per template “umani”)
    """
    import re
    found = set(re.findall(r"\{([A-Z_]+)\}", template))
    unknown = sorted(list(found - ALLOWED_PLACEHOLDERS))
    return unknown
