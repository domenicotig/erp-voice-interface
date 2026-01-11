from __future__ import annotations
from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services.json_parse import extract_json

router = APIRouter(tags=["routing"])

class RouteIn(BaseModel):
    text: str

@router.post("/route")
async def route(payload: RouteIn, request: Request):
    registry = request.app.state.registry
    llm = request.app.state.ollama

    # ----- 1) DOMAINS disponibili dal registry -----
    domains = sorted({a.spec.domain for a in registry.values()})

    # ===== Stage 1: route domain =====
    domain_prompt = (
        "Sei un router per un ERP.\n"
        "Devi scegliere ESATTAMENTE un dominio tra quelli elencati.\n"
        "Se non sei sicuro, rispondi domain=null.\n"
        "Rispondi SOLO JSON valido.\n"
        'Schema: {"domain": string|null, "confidence": number}\n\n'
        f"Domini disponibili: {domains}\n\n"
        f"Testo utente: {payload.text}\n"
    )

    raw1 = await llm.generate(domain_prompt)
    j1 = extract_json(raw1) or {"domain": None, "confidence": 0.0}
    chosen_domain = j1.get("domain")
    conf_domain = float(j1.get("confidence") or 0.0)

    # WHITELIST dura sul dominio
    if chosen_domain not in domains:
        chosen_domain = None
        conf_domain = 0.0

    if not chosen_domain or conf_domain < 0.45:
        return {
            "domain": None,
            "action": None,
            "confidence": conf_domain,
            "reason": "domain not confident / not whitelisted",
            "raw": {"domain_stage": raw1},
        }

    # ----- 2) Azioni disponibili SOLO di quel dominio -----
    actions = sorted([name for name, act in registry.items() if act.spec.domain == chosen_domain])

    # ===== Stage 2: route action =====
    action_prompt = (
        "Sei un router per un ERP.\n"
        "Devi scegliere ESATTAMENTE una action tra quelle elencate.\n"
        "Se non sei sicuro, rispondi action=null.\n"
        "Rispondi SOLO JSON valido.\n"
        'Schema: {"action": string|null, "confidence": number}\n\n'
        f"Dominio scelto: {chosen_domain}\n"
        f"Azioni disponibili: {actions}\n\n"
        f"Testo utente: {payload.text}\n"
    )

    raw2 = await llm.generate(action_prompt)
    j2 = extract_json(raw2) or {"action": None, "confidence": 0.0}
    chosen_action = j2.get("action")
    conf_action = float(j2.get("confidence") or 0.0)

    # WHITELIST dura sull’azione
    if chosen_action not in actions:
        chosen_action = None
        conf_action = 0.0

    if not chosen_action or conf_action < 0.45:
        return {
            "domain": chosen_domain,
            "action": None,
            "confidence": conf_action,
            "reason": "action not confident / not whitelisted",
            "raw": {"domain_stage": raw1, "action_stage": raw2},
        }

    return {
        "domain": chosen_domain,
        "action": chosen_action,
        "confidence": min(conf_domain, conf_action),
        "raw": {"domain_stage": raw1, "action_stage": raw2},
    }
