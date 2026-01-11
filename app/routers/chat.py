from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, Request, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models import Conversation, Message
from app.services.action_config_service import ActionConfigService
from app.services.param_filters import prefill_from_regex_hints, apply_generic_blacklist
from app.services.json_parse import extract_json

router = APIRouter(tags=["chat"])

class ChatIn(BaseModel):
    conversation_id: str | None = None
    text: str
    assist_mode: bool = True

@router.post("/chat")
async def chat(payload: ChatIn, request: Request, db: AsyncSession = Depends(get_db)):
    registry = request.app.state.registry
    llm = request.app.state.ollama
    cfg_service = ActionConfigService()

    # 1) get or create conversation
    if payload.conversation_id:
        try:
            cid = uuid.UUID(payload.conversation_id)
        except ValueError:
            raise HTTPException(400, "conversation_id non valido")
        conv = await db.get(Conversation, cid)
        if not conv:
            raise HTTPException(404, "Conversation non trovata")
    else:
        conv = Conversation(state={})
        db.add(conv)
        await db.commit()
        await db.refresh(conv)

    # salva messaggio utente
    db.add(Message(conversation_id=conv.id, role="user", content=payload.text, meta={"assist_mode": payload.assist_mode}))
    await db.commit()

    state = conv.state or {}
    state["assist_mode"] = payload.assist_mode

    # 2) se non abbiamo ancora domain/action, usiamo /route logic inline (riusiamo i prompt)
    if not state.get("domain") or not state.get("action"):
        # domini
        domains = sorted({a.spec.domain for a in registry.values()})
        domain_prompt = (
            "Scegli ESATTAMENTE un dominio tra quelli elencati. Se non sei sicuro domain=null.\n"
            'Rispondi SOLO JSON: {"domain": string|null, "confidence": number}\n'
            f"Domini: {domains}\n"
            f"Testo: {payload.text}\n"
        )
        raw1 = await llm.generate(domain_prompt)
        j1 = extract_json(raw1) or {"domain": None, "confidence": 0.0}
        domain = j1.get("domain")
        conf_domain = float(j1.get("confidence") or 0.0)
        if domain not in domains or conf_domain < 0.45:
            return {"conversation_id": str(conv.id), "type": "clarify", "text": "Non ho capito il dominio. Puoi riformulare?", "state": state}

        actions = sorted([name for name, act in registry.items() if act.spec.domain == domain])
        action_prompt = (
            "Scegli ESATTAMENTE una action tra quelle elencate. Se non sei sicuro action=null.\n"
            'Rispondi SOLO JSON: {"action": string|null, "confidence": number}\n'
            f"Azioni: {actions}\n"
            f"Testo: {payload.text}\n"
        )
        raw2 = await llm.generate(action_prompt)
        j2 = extract_json(raw2) or {"action": None, "confidence": 0.0}
        action = j2.get("action")
        conf_action = float(j2.get("confidence") or 0.0)
        if action not in actions or conf_action < 0.45:
            return {"conversation_id": str(conv.id), "type": "clarify", "text": "Non ho capito l'azione. Puoi riformulare?", "state": state}

        state["domain"] = domain
        state["action"] = action
        state["slots"] = {}
        state["phase"] = "collect_required"

    # 3) estrazione parametri per l’azione scelta
    action_name = state["action"]
    action_obj = registry[action_name]
    spec = action_obj.spec

    # carica config + hints dal DB
    cfg = await cfg_service.get_config(db, action_name)
    hints = await cfg_service.get_hints(db, action_name)

    # prompt estrazione: schema chiuso
    required = [{"name": p.name, "description": p.description} for p in spec.required_params]
    optional = [{"name": p.name, "description": p.description} for p in spec.optional_params]

    extract_prompt = (
        "Estrai parametri dal testo per questa azione ERP.\n"
        "NON inventare valori. Inserisci un parametro SOLO se presente nel testo.\n"
        "Rispondi SOLO JSON valido.\n"
        'Schema: {"parameters": object}\n\n'
        f"Azione: {action_name}\n"
        f"Required: {required}\n"
        f"Optional: {optional}\n"
        f"Hints: {hints}\n"
        f"Blacklist: {cfg.get('generic_param_values', {})}\n"
        f"Testo: {payload.text}\n"
    )

    raw = await llm.generate(extract_prompt)
    j = extract_json(raw) or {"parameters": {}}
    new_params = j.get("parameters") or {}

    # prefill regex + blacklist (sempre blacklist, regex solo se assist_mode)
    if payload.assist_mode:
        new_params = prefill_from_regex_hints(payload.text, hints, new_params)
    new_params = apply_generic_blacklist(payload.text, cfg.get("generic_param_values", {}), new_params)

    # aggiorna slots
    slots = state.get("slots") or {}
    for k, v in new_params.items():
        if v is not None and (not isinstance(v, str) or v.strip()):
            slots[k] = v
    state["slots"] = slots

    # 4) validazione hard
    ok, missing, normalized = action_obj.validate(slots)
    state["slots"] = normalized

    conv.state = state
    await db.commit()

    # 5) risposta
    if not ok:
        text = "Mi mancano questi dati:\n" + "\n".join([f"- {m}" for m in missing])
        db.add(Message(conversation_id=conv.id, role="assistant", content=text, meta={"type": "question"}))
        await db.commit()
        return {
            "conversation_id": str(conv.id),
            "type": "question",
            "text": text,
            "domain": state["domain"],
            "action": action_name,
            "slots": state["slots"],
            "missing": missing,
            "phase": state["phase"],
        }

    text = "Ok, ho i parametri obbligatori. Vuoi aggiungere parametri opzionali o procedo?"
    db.add(Message(conversation_id=conv.id, role="assistant", content=text, meta={"type": "ready"}))
    await db.commit()
    state["phase"] = "confirm_optional"
    conv.state = state
    await db.commit()

    return {
        "conversation_id": str(conv.id),
        "type": "ready",
        "text": text,
        "domain": state["domain"],
        "action": action_name,
        "slots": state["slots"],
        "optional": [p.name for p in spec.optional_params],
        "phase": state["phase"],
    }
