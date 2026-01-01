from __future__ import annotations
from typing import Any
import json
import re
import httpx
from app.core.config import settings
from app.actions.base import ActionSpec

class LLMResult(dict):
    """
    expected keys:
    - action: str | null
    - parameters: dict
    - confidence: float (0..1)
    - rationale: str (breve)
    """

class LLMProvider:
    async def interpret(self, user_text: str, action_specs: list[ActionSpec]) -> LLMResult:
        raise NotImplementedError

class MockLLMProvider(LLMProvider):
    """
    Regole minime per iniziare a testare tutta la parte conversazionale.
    Poi lo sostituisci con Ollama/LLama.
    """
    async def interpret(self, user_text: str, action_specs: list[ActionSpec]) -> LLMResult:
        t = user_text.lower().strip()

        # list projects
        if any(k in t for k in ["lista progetti", "elenca progetti", "mostra progetti", "progetti esistenti"]):
            return {"action": "project.list", "parameters": {}, "confidence": 0.95, "rationale": "Richiesta lista progetti"}

        # create project
        if any(k in t for k in ["crea progetto", "nuovo progetto", "creare un progetto"]):
            # prova a estrarre nome tra virgolette o dopo 'chiamato'
            name = None
            m = re.search(r'"([^"]+)"', user_text)
            if m:
                name = m.group(1)
            m2 = re.search(r"chiamat[oa]\s+(.+)$", user_text, re.IGNORECASE)
            if not name and m2:
                name = m2.group(1).strip()

            params = {"name": name} if name else {}
            return {"action": "project.create", "parameters": params, "confidence": 0.80 if name else 0.60, "rationale": "Creazione progetto"}

        # add task
        if any(k in t for k in ["aggiungi task", "nuovo task", "aggiungi un task", "crea task"]):
            pid = None
            m = re.search(r"progetto\s+(\d+)", t)
            if m:
                pid = m.group(1)

            # nome task tra virgolette oppure dopo 'task'
            task_name = None
            m2 = re.search(r'"([^"]+)"', user_text)
            if m2:
                task_name = m2.group(1)
            m3 = re.search(r"task\s+(.+)$", user_text, re.IGNORECASE)
            if not task_name and m3:
                task_name = m3.group(1).strip()

            params = {}
            if pid: params["project_id"] = pid
            if task_name: params["task_name"] = task_name

            return {"action": "project.task.add", "parameters": params, "confidence": 0.75, "rationale": "Aggiunta task"}

        return {"action": None, "parameters": {}, "confidence": 0.20, "rationale": "Intento non chiaro"}

def _extract_first_json_object(text: str) -> dict | None:
    text = text.strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None

class OllamaLLMProvider(LLMProvider):
    provider_name = "ollama"

    async def _call(self, payload: dict) -> str:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": json.dumps(payload, ensure_ascii=False),
                    "stream": False,
                },
            )
            r.raise_for_status()
            return (r.json().get("response") or "").strip()

    async def interpret(self, user_text: str, action_specs: list[dict[str, Any]]) -> dict[str, Any]:
        system = (
            "Sei un router di comandi per un ERP.\n"
            "Scegli UNA azione tra quelle fornite e estrai i parametri dal testo dell'utente.\n"
            "Rispondi ESCLUSIVAMENTE con JSON valido.\n"
            "Formato:\n"
            "{"
            "\"action\": string|null, "
            "\"parameters\": object, "
            "\"confidence\": number, "
            "\"rationale\": string"
            "}\n"
            "REGOLE IMPORTANTI:\n"
            "- NON INVENTARE MAI valori.\n"
            "- Inserisci un parametro in 'parameters' SOLO se è esplicitamente presente nel testo.\n"
            "- Se un parametro non è nel testo, NON inserirlo (non usare placeholder tipo 'Nuovo Progetto').\n"
            "- Se manca un required, lascia semplicemente quel campo assente.\n"
        )

        payload = {"task": "interpret", "system": system, "actions": action_specs, "user_text": user_text}
        raw = await self._call(payload)
        parsed = _extract_first_json_object(raw)

        if parsed is not None:
            return parsed

        # REPAIR STEP
        repair_system = (
            "Trasforma il testo seguente in un JSON valido che rispetti esattamente questo schema:\n"
            "{"
            "\"action\": string|null, "
            "\"parameters\": object, "
            "\"confidence\": number, "
            "\"rationale\": string"
            "}\n"
            "Rispondi SOLO con JSON valido."
        )
        repair_payload = {"task": "repair_json", "system": repair_system, "text": raw}
        raw2 = await self._call(repair_payload)
        parsed2 = _extract_first_json_object(raw2)

        return parsed2 or {"action": None, "parameters": {}, "confidence": 0.10, "rationale": "LLM output non parsabile"}

def build_llm() -> LLMProvider:
    if settings.llm_provider.lower() == "ollama":
        return OllamaLLMProvider()
    return MockLLMProvider()
