from typing import Dict, Any, List
import requests

from app.llm import OllamaClient
from app.prompts import REVIEWER_SYSTEM, review_user_prompt
from app.models import A2AMessage
from app.infra.mcp_client import MCPClient


class ReviewerAgent:
    name = "reviewer"

    def __init__(self, mcp: MCPClient, llm: OllamaClient) -> None:
        self.mcp = mcp
        self.llm = llm

    def __call__(self, msg: A2AMessage) -> Dict[str, Any]:
        payload = msg.payload

        diff = self.mcp.call(
            "git_diff",
            {"base": payload.get("base"), "commit_range": payload.get("commit_range")},
        )["result"]

        files: List[str] = self.mcp.call(
            "changed_files",
            {"base": payload.get("base"), "commit_range": payload.get("commit_range")},
        )["result"]

        context_parts = []
        for path in files[:8]:
            try:
                content = self.mcp.call("read_file", {"path": path})["result"]
                context_parts.append(f"FILE: {path}\n{content[:2500]}")
            except (requests.RequestException, KeyError, TypeError):
                continue

        result = self.llm.chat_json(
            REVIEWER_SYSTEM,
            review_user_prompt(
                diff_text=diff[:12000],
                file_context="\n\n".join(context_parts)[:12000],
            ),
            schema_hint={
                "category": "bugfix",
                "risk": "medium",
                "action": "issue",
                "summary": "string",
                "findings": ["string"],
                "evidence": [{"source": "path or diff", "snippet": "quoted snippet"}],
            },
        )
        return result