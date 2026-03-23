from typing import Dict, Any

from app.models import Draft
from app.store import DraftStore
from app.infra.mcp_client import MCPClient
from app.models import A2AMessage


class GatekeeperAgent:
    name = "gatekeeper"

    def __init__(self, store: DraftStore, mcp: MCPClient) -> None:
        self.store = store
        self.mcp = mcp

    def __call__(self, msg: A2AMessage) -> Dict[str, Any]:
        payload = msg.payload
        mode = payload["mode"]

        if mode == "save_draft":
            draft = Draft.new(
                draft_type=payload["draft_type"],
                title=payload["title"],
                body=payload["body"],
                source=payload["source"],
                repo=payload.get("repo"),
                head=payload.get("head"),
                base=payload.get("base"),
                review_result=payload.get("review"),
                reflection=payload.get("reflection"),
            )
            self.store.add(draft)
            return draft.to_dict()

        if mode == "approve":
            draft_id = payload["draft_id"]
            yes = payload["yes"]
            draft = self.store.get(draft_id)
            if not draft:
                raise ValueError(f"Draft '{draft_id}' not found")

            if not yes:
                self.store.update(draft_id, status="rejected")
                return {
                    "message": "Draft rejected. No changes made.",
                    "draft": self.store.get(draft_id),
                }

            reflection = draft.get("reflection") or {}
            if reflection.get("verdict") != "PASS":
                raise ValueError("Cannot create GitHub object because reflection verdict is not PASS")

            if draft["draft_type"] == "issue":
                created = self.mcp.call(
                    "github_create_issue",
                    {"title": draft["title"], "body": draft["body"]},
                )["result"]
            else:
                created = self.mcp.call(
                    "github_create_pr",
                    {
                        "title": draft["title"],
                        "body": draft["body"],
                        "base": draft.get("base"),
                        "head": draft.get("head"),
                    },
                )["result"]

            self.store.update(draft_id, status="created")
            return {
                "message": f"Created {draft['draft_type']} successfully.",
                "created": created,
                "draft": self.store.get(draft_id),
            }

        raise ValueError(f"Unknown gatekeeper mode: {mode}")