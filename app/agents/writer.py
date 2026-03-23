import json
from typing import Dict, Any

from app.llm import OllamaClient
from app.prompts import (
    WRITER_SYSTEM,
    IMPROVER_WRITE_SYSTEM,
    writer_user_prompt,
    improver_write_prompt,
)
from app.models import A2AMessage


class WriterAgent:
    name = "writer"

    def __init__(self, llm: OllamaClient) -> None:
        self.llm = llm

    def __call__(self, msg: A2AMessage) -> Dict[str, Any]:
        payload = msg.payload

        if payload.get("mode") == "improve":
            return self.llm.chat_json(
                IMPROVER_WRITE_SYSTEM,
                improver_write_prompt(
                    kind=payload["kind"],
                    critique_json=json.dumps(payload["critique"], indent=2),
                    title=payload["title"],
                    body=payload["body"],
                ),
                schema_hint={"title": "string", "body": "markdown"},
            )

        return self.llm.chat_json(
            WRITER_SYSTEM,
            writer_user_prompt(
                draft_type=payload["draft_type"],
                plan_json=json.dumps(payload["plan"], indent=2),
                review_json=json.dumps(payload.get("review", {}), indent=2) if payload.get("review") else None,
                instruction=payload.get("instruction"),
                existing_text=payload.get("existing_text"),
            ),
            schema_hint={"title": "string", "body": "markdown"},
        )