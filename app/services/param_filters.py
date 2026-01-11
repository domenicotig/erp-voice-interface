from __future__ import annotations
import re

def prefill_from_regex_hints(user_text: str, hints: list[dict], params: dict) -> dict:
    out = dict(params)
    text = user_text.lower()
    for h in hints:
        if h.get("hint_type") == "regex":
            m = re.search(h["value"], text)
            if m and m.groups():
                out.setdefault(h["param_name"], m.group(1))
    return out

def apply_generic_blacklist(user_text: str, generic_param_values: dict, params: dict) -> dict:
    user_lc = user_text.lower()
    gp = generic_param_values or {}

    global_bad = set(x.lower() for x in gp.get("_global", []))
    require_in_text = set(gp.get("_require_in_text", []))

    cleaned = dict(params)
    for k, v in list(cleaned.items()):
        if v is None:
            continue
        v_str = str(v).strip()
        if not v_str:
            cleaned.pop(k, None)
            continue

        v_lc = v_str.lower()
        per_bad = set(x.lower() for x in gp.get(k, []))
        bad = global_bad | per_bad

        if v_lc in bad:
            cleaned.pop(k, None)
            continue

        if k in require_in_text and v_lc not in user_lc:
            cleaned.pop(k, None)

    return cleaned
