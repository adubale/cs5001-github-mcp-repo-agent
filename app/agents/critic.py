from typing import Dict, Any

from app.llm import OllamaClient
from app.prompts import (
    CRITIC_SYSTEM,
    IMPROVER_REVIEW_SYSTEM,
    critic_user_prompt,
    improver_review_prompt,
)
from app.models import A2AMessage


class CriticAgent:
    name = "critic"

    def __init__(self, llm: OllamaClient) -> None:
        self.llm = llm

    def __call__(self, msg: A2AMessage) -> Dict[str, Any]:
        payload = msg.payload

        if payload.get("mode") == "improve_critique":
            return self.llm.chat_json(
                IMPROVER_REVIEW_SYSTEM,
                improver_review_prompt(payload["kind"], payload["title"], payload["body"]),
                schema_hint={
                    "critique": ["Missing acceptance criteria"],
                    "missing_items": ["Concrete scope"],
                    "vague_language": ["handle this better"],
                    "suggested_acceptance_criteria": ["Given X, when Y, then Z"],
                },
            )

        return self.llm.chat_json(
            CRITIC_SYSTEM,
            critic_user_prompt(
                draft_type=payload["draft_type"],
                draft_title=payload["title"],
                draft_body=payload["body"],
                plan_json=__import__("json").dumps(payload["plan"], indent=2),
                review_json=__import__("json").dumps(payload.get("review", {}), indent=2) if payload.get("review") else None,
            ),
            schema_hint={
                "verdict": "PASS",
                "unsupported_claims": [],
                "missing_evidence": [],
                "missing_tests": [],
                "policy_violations": [],
                "notes": [],
            },
        )