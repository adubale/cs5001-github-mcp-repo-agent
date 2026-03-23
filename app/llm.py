import json
from typing import Any, Dict, Optional
import requests

from config import OLLAMA_HOST, OLLAMA_MODEL


class OllamaClient:
    def __init__(self, host: str = OLLAMA_HOST, model: str = OLLAMA_MODEL) -> None:
        self.host = host.rstrip("/")
        self.model = model

    def chat_json(self, system: str, user: str, schema_hint: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        prompt = (
            f"{system}\n\n"
            "You must output valid JSON only. No markdown fences. No prose before or after.\n"
        )
        if schema_hint:
            prompt += f"Target JSON shape example:\n{json.dumps(schema_hint, indent=2)}\n\n"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "format": "json",
        }

        resp = requests.post(f"{self.host}/api/chat", json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        content = data["message"]["content"].strip()

        # strip ```json ... ``` if present
        if content.startswith("```"):
            content = content.strip("`")
            content = content.replace("json", "", 1).strip()

        return json.loads(content)

