from __future__ import annotations
from typing import Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Conversation, Message, LLMCall, ActionRun
from app.actions.base import Action
from app.core.config import settings

class Orchestrator:
    def __init__(self, llm, actions: dict[str, Action]):
        self.llm = llm
        self.actions = actions

    async def _get_or_create_conversation(self, db: AsyncSession, conversation_id):
        if conversation_id is None:
            c = Conversation(state=None)
            db.add(c)
            await db.commit()
            await db.refresh(c)
            return c
        c = await db.get(Conversation, conversation_id)
        if c is None:
            c = Conversation(id=conversation_id, state=None)
            db.add(c)
            await db.commit()
            await db.refresh(c)
        return c

    def _slot_view(self, action: Action, slots: dict[str, Any]):
        req = [{"name": k, "desc": v, "value": slots.get(k)} for k, v in action.spec.required_params.items()]
        opt = [{"name": k, "desc": v, "value": slots.get(k)} for k, v in action.spec.optional_params.items()]
        return {"required": req, "optional": opt}

    async def _save_message(self, db: AsyncSession, conv_id, role: str, content: str, meta: dict | None = None):
        db.add(Message(conversation_id=conv_id, role=role, content=content, meta=meta))
        await db.commit()

    async def _save_llm_call(self, db: AsyncSession, conv_id, purpose: str, prompt: dict, raw: str, parsed: dict | None):
        db.add(LLMCall(
            conversation_id=conv_id,
            provider=getattr(self.llm, "provider_name", "unknown"),
            model=getattr(__import__("app.core.config").core.config, "settings").settings.ollama_model
                 if getattr(self.llm, "provider_name", "") == "ollama" else "mock",
            purpose=purpose,
            prompt=prompt,
            raw_response=raw,
            parsed=parsed,
            ok=1 if parsed is not None else 0
        ))
        await db.commit()

    async def handle_message(self, db: AsyncSession, conversation_id, user_text: str) -> dict[str, Any]:
        conv = await self._get_or_create_conversation(db, conversation_id)

        await self._save_message(db, conv.id, "user", user_text)

        state = conv.state or {}
        phase = state.get("phase")
        action_name = state.get("action")
        slots = state.get("slots") or {}

        # ========== PHASE: confirm_optional ==========
        if phase == "confirm_optional" and action_name in self.actions:
            t = user_text.lower().strip()
            action = self.actions[action_name]

            if any(x in t for x in ["sì", "si", "ok", "certo", "aggiungi", "inserisci"]):
                # l'utente vuole inserire opzionali -> chiediamo quali mancano
                missing_opt = [k for k in action.spec.optional_params.keys() if not slots.get(k)]
                if missing_opt:
                    conv.state = {"action": action_name, "slots": slots, "phase": "collecting_optional"}
                    await db.commit()
                    text = "Va bene. Vuoi aggiungere uno di questi campi opzionali?\n" + "\n".join([f"- {m}" for m in missing_opt])
                    await self._save_message(db, conv.id, "assistant", text, meta={"type": "question"})
                    return {
                        "conversation_id": str(conv.id),
                        "type": "question",
                        "text": text,
                        "action": action_name,
                        "slots": self._slot_view(action, slots),
                        "state": "collecting_optional",
                    }

            # default: procede senza opzionali
            result = await self._execute_action(db, conv, action, slots)
            return result

        # ========== PHASE: collecting_optional ==========
        if phase == "collecting_optional" and action_name in self.actions:
            action = self.actions[action_name]
            # estrai solo opzionali dalla nuova frase
            action_specs = [self._action_spec_dict(action)]
            llm_prompt = {"purpose": "extract_optional", "actions": action_specs, "user_text": user_text}
            raw = await self.llm._call(llm_prompt) if hasattr(self.llm, "_call") else ""
            parsed = None
            if raw:
                from app.services.llm import _extract_first_json_object  # evita duplicare
                parsed = _extract_first_json_object(raw)
            # fallback: se provider non espone _call, usa interpret normale
            if parsed is None:
                parsed = await self.llm.interpret(user_text, action_specs)

            new_params = (parsed or {}).get("parameters", {}) or {}
            for k, v in new_params.items():
                if v is not None and v != "":
                    slots[k] = v

            # chiedi ancora se manca qualcosa oppure esegui
            missing_opt = [k for k in action.spec.optional_params.keys() if not slots.get(k)]
            if missing_opt:
                conv.state = {"action": action_name, "slots": slots, "phase": "collecting_optional"}
                await db.commit()
                text = "Perfetto. Se vuoi, puoi aggiungere anche:\n" + "\n".join([f"- {m}" for m in missing_opt]) + "\nOppure dimmi: “procedi”."
                await self._save_message(db, conv.id, "assistant", text, meta={"type": "question"})
                return {
                    "conversation_id": str(conv.id),
                    "type": "question",
                    "text": text,
                    "action": action_name,
                    "slots": self._slot_view(action, slots),
                    "state": "collecting_optional",
                }

            result = await self._execute_action(db, conv, action, slots)
            return result

        # ========== PHASE: collecting_required ==========
        if phase == "collecting_required" and action_name in self.actions:
            action = self.actions[action_name]

            llm_res = await self._interpret_and_log(db, conv.id, user_text, [self._action_spec_dict(action)], purpose="extract_required")
            new_params = (llm_res.get("parameters") or {})
            slots.update({k: v for k, v in new_params.items() if v is not None and v != ""})

            ok, missing, normalized = action.validate(slots)
            slots = normalized

            if not ok:
                conv.state = {"action": action_name, "slots": slots, "phase": "collecting_required"}
                await db.commit()
                text = "Mi servono ancora questi dati:\n" + "\n".join([f"- {m}" for m in missing])
                await self._save_message(db, conv.id, "assistant", text, meta={"type": "question"})
                return {
                    "conversation_id": str(conv.id),
                    "type": "question",
                    "text": text,
                    "action": action_name,
                    "slots": self._slot_view(action, slots),
                    "state": "collecting_required",
                }

            # tutti i required ok -> conferma opzionali se esistono
            if action.spec.optional_params:
                conv.state = {"action": action_name, "slots": slots, "phase": "confirm_optional"}
                await db.commit()
                text = "Ho tutto per procedere. Vuoi aggiungere campi opzionali prima di eseguire? (sì/no)"
                await self._save_message(db, conv.id, "assistant", text, meta={"type": "question"})
                return {
                    "conversation_id": str(conv.id),
                    "type": "question",
                    "text": text,
                    "action": action_name,
                    "slots": self._slot_view(action, slots),
                    "state": "confirm_optional",
                }

            result = await self._execute_action(db, conv, action, slots)
            return result

        # ========== NEW INTENT ==========
        llm_res = await self._interpret_and_log(
            db, conv.id, user_text,
            [self._action_spec_dict(a) for a in self.actions.values()],
            purpose="interpret"
        )

        action_name = llm_res.get("action")
        confidence = float(llm_res.get("confidence") or 0.0)
        params = llm_res.get("parameters") or {}
        if action_name == "project.create":
            proposed = (params.get("name") or "").strip()
            user_lc = user_text.lower()

            generic_names = {"nuovo progetto", "new project", "progetto nuovo", "progetto"}
            proposed_lc = proposed.lower()

            # se è generico oppure non appare nel testo, scartalo
            if proposed and (
                    proposed_lc in generic_names
                    or proposed_lc not in user_lc
            ):
                params.pop("name", None)

        if (not action_name) or (action_name not in self.actions) or confidence < 0.45:
            text = (
                "Non sono sicuro. Puoi chiedermi una di queste cose?\n"
                "- Crea un progetto (es: Crea progetto \"Sito nuovo\")\n"
                "- Aggiungi task a progetto (es: Aggiungi task \"Analisi\" al progetto 3)\n"
                "- Lista progetti (es: Mostra lista progetti)"
            )
            await self._save_message(db, conv.id, "assistant", text, meta={"type": "clarify"})
            return {"conversation_id": str(conv.id), "type": "clarify", "text": text, "action": None, "slots": None, "state": "needs_clarification"}

        action = self.actions[action_name]
        slots = dict(params)
        ok, missing, normalized = action.validate(slots)
        slots = normalized

        if not ok:
            conv.state = {"action": action_name, "slots": slots, "phase": "collecting_required"}
            await db.commit()
            text = "Per farlo mi servono:\n" + "\n".join([f"- {m}" for m in missing])
            await self._save_message(db, conv.id, "assistant", text, meta={"type": "question", "action": action_name})
            return {
                "conversation_id": str(conv.id),
                "type": "question",
                "text": text,
                "action": action_name,
                "slots": self._slot_view(action, slots),
                "state": "collecting_required",
            }

        if action.spec.optional_params:
            conv.state = {"action": action_name, "slots": slots, "phase": "confirm_optional"}
            await db.commit()
            text = "Ho tutto per procedere. Vuoi aggiungere campi opzionali prima di eseguire? (sì/no)"
            await self._save_message(db, conv.id, "assistant", text, meta={"type": "question"})
            return {
                "conversation_id": str(conv.id),
                "type": "question",
                "text": text,
                "action": action_name,
                "slots": self._slot_view(action, slots),
                "state": "confirm_optional",
            }

        return await self._execute_action(db, conv, action, slots)

    def _action_spec_dict(self, action: Action) -> dict[str, Any]:
        s = action.spec
        return {
            "name": s.name,
            "description": s.description,
            "required_params": s.required_params,
            "optional_params": s.optional_params,
        }

    async def _interpret_and_log(self, db: AsyncSession, conv_id, user_text: str, action_specs: list[dict], purpose: str):
        # chiama provider
        llm_res = await self.llm.interpret(user_text=user_text, action_specs=action_specs)

        # logga come LLMCall (prompt minimale)
        db.add(LLMCall(
            conversation_id=conv_id,
            provider=getattr(self.llm, "provider_name", "unknown"),
            model=settings.ollama_model if getattr(self.llm, "provider_name", "") == "ollama" else "mock",
            purpose=purpose,
            prompt={"user_text": user_text, "action_specs": action_specs},
            raw_response=str(llm_res),
            parsed=llm_res,
            ok=1
        ))
        await db.commit()
        return llm_res

    async def _execute_action(self, db: AsyncSession, conv: Conversation, action: Action, slots: dict[str, Any]) -> dict[str, Any]:
        # esegui e traccia run
        run = ActionRun(conversation_id=conv.id, action=action.spec.name, params=slots, status="pending", result=None)
        db.add(run)
        await db.commit()
        await db.refresh(run)

        result = await action.execute(slots)
        run.result = result
        run.status = "success" if result.get("ok") else "failed"

        # reset state conversazione
        conv.state = None
        await db.commit()

        if not result.get("ok"):
            text = f"Operazione fallita: {result.get('error','errore sconosciuto')}"
            await self._save_message(db, conv.id, "assistant", text, meta={"type": "error"})
            return {"conversation_id": str(conv.id), "type": "error", "text": text, "action": action.spec.name, "slots": self._slot_view(action, slots), "state": "completed"}

        # formatting semplice
        if action.spec.name == "project.create":
            p = result["project"]
            text = f"✅ Progetto creato: ID {p['id']} — {p['name']}"
        elif action.spec.name == "project.list":
            items = result.get("projects", [])
            text = "Non ci sono progetti." if not items else "Ecco i progetti:\n" + "\n".join([f"- {p['id']}: {p['name']}" for p in items])
        elif action.spec.name == "project.task.add":
            t = result["task"]
            text = f"✅ Task creato: ID {t['id']} nel progetto {t['project_id']} — {t['name']}"
        else:
            text = f"✅ Operazione `{action.spec.name}` completata."

        await self._save_message(db, conv.id, "assistant", text, meta={"type": "result", "action": action.spec.name})
        return {"conversation_id": str(conv.id), "type": "result", "text": text, "action": action.spec.name, "slots": self._slot_view(action, slots), "state": "completed", "result": result}
