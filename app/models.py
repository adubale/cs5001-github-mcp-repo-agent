from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Literal, Optional
from datetime import datetime, UTC
import uuid


RiskLevel = Literal["low", "medium", "high"]
ActionType = Literal["issue", "pr", "none"]
DraftType = Literal["issue", "pr"]


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


@dataclass
class EvidenceItem:
    source: str
    snippet: str


@dataclass
class ReviewResult:
    category: str
    risk: RiskLevel
    action: ActionType
    summary: str
    findings: List[str]
    evidence: List[EvidenceItem]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PlanResult:
    scope_validated: bool
    action: ActionType
    rationale: str
    required_sections: List[str]
    revision_notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ReflectionArtifact:
    verdict: Literal["PASS", "FAIL"]
    unsupported_claims: List[str]
    missing_evidence: List[str]
    missing_tests: List[str]
    policy_violations: List[str]
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Draft:
    draft_id: str
    draft_type: DraftType
    title: str
    body: str
    status: Literal["draft", "approved", "rejected", "created"] = "draft"
    source: Literal["review", "instruction", "improve"] = "instruction"
    repo: Optional[str] = None
    head: Optional[str] = None
    base: Optional[str] = None
    review_result: Optional[Dict[str, Any]] = None
    reflection: Optional[Dict[str, Any]] = None
    created_at: str = field(default_factory=utc_now)

    @staticmethod
    def new(
        draft_type: DraftType,
        title: str,
        body: str,
        source: Literal["review", "instruction", "improve"],
        repo: Optional[str] = None,
        head: Optional[str] = None,
        base: Optional[str] = None,
        review_result: Optional[Dict[str, Any]] = None,
        reflection: Optional[Dict[str, Any]] = None,
    ) -> "Draft":
        return Draft(
            draft_id=str(uuid.uuid4())[:8],
            draft_type=draft_type,
            title=title,
            body=body,
            source=source,
            repo=repo,
            head=head,
            base=base,
            review_result=review_result,
            reflection=reflection,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class A2AMessage:
    msg_id: str
    from_agent: str
    to_agent: str
    kind: str
    payload: Dict[str, Any]
    created_at: str = field(default_factory=utc_now)

    @staticmethod
    def create(from_agent: str, to_agent: str, kind: str, payload: Dict[str, Any]) -> "A2AMessage":
        return A2AMessage(
            msg_id=str(uuid.uuid4()),
            from_agent=from_agent,
            to_agent=to_agent,
            kind=kind,
            payload=payload,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)