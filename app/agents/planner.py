import json
from typing import Dict, Any

from app.llm import OllamaClient
from app.prompts import PLANNER_SYSTEM, planner_user_prompt
from app.models import A2AMessage


class PlannerAgent:
    name = "planner"

    def __init__(self, llm: OllamaClient) -> None:
        self.llm = llm

    def __call__(self, msg: A2AMessage) -> Dict[str, Any]:
        payload = msg.payload
        result = self.llm.chat_json(
            PLANNER_SYSTEM,
            planner_user_prompt(
                review_json=json.dumps(payload.get("review", {}), indent=2),
                requested_type=payload.get("requested_type"),
                instruction=payload.get("instruction"),
            ),
            schema_hint={
                "scope_validated": True,
                "action": "issue",
                "rationale": "string",
                "required_sections": ["Problem", "Evidence", "Acceptance Criteria", "Risk Level"],
                "revision_notes": [],
            },
        )
        return result