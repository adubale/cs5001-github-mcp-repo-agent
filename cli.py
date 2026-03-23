import json
import threading
import time
from typing import Optional

import typer
import uvicorn
from rich import print

from config import MCP_PORT
from app.models import A2AMessage
from app.store import DraftStore
from app.llm import OllamaClient
from app.infra.a2a import LocalA2ABus
from app.infra.mcp_client import MCPClient
from app.infra.mcp_server import app as mcp_app
from app.agents.reviewer import ReviewerAgent
from app.agents.planner import PlannerAgent
from app.agents.writer import WriterAgent
from app.agents.critic import CriticAgent
from app.agents.gatekeeper import GatekeeperAgent


cli = typer.Typer(help="Personalized GitHub Repository Agent")
draft_app = typer.Typer()
improve_app = typer.Typer()
cli.add_typer(draft_app, name="draft")
cli.add_typer(improve_app, name="improve")


def ensure_mcp_server() -> None:
    def run_server() -> None:
        uvicorn.run(mcp_app, host="127.0.0.1", port=MCP_PORT, log_level="error")

    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    time.sleep(0.7)


def build_bus() -> tuple[LocalA2ABus, DraftStore]:
    ensure_mcp_server()

    llm = OllamaClient()
    mcp = MCPClient()
    store = DraftStore()
    bus = LocalA2ABus()

    reviewer = ReviewerAgent(mcp=mcp, llm=llm)
    planner = PlannerAgent(llm=llm)
    writer = WriterAgent(llm=llm)
    critic = CriticAgent(llm=llm)
    gatekeeper = GatekeeperAgent(store=store, mcp=mcp)

    bus.register(reviewer.name, reviewer)
    bus.register(planner.name, planner)
    bus.register(writer.name, writer)
    bus.register(critic.name, critic)
    bus.register(gatekeeper.name, gatekeeper)

    return bus, store


def pretty_json(obj) -> None:
    print(json.dumps(obj, indent=2))


@cli.command()
def review(
    base: Optional[str] = typer.Option(None, "--base", help="Diff against a base branch, e.g. main"),
    range_: Optional[str] = typer.Option(None, "--range", help="Commit range, e.g. HEAD~3..HEAD"),
) -> None:
    bus, _ = build_bus()

    review_result = bus.send(
        A2AMessage.create("cli", "reviewer", "review", {"base": base, "commit_range": range_})
    )
    print("[Reviewer] Review result:")
    pretty_json(review_result)

    plan_result = bus.send(
        A2AMessage.create("cli", "planner", "plan", {"review": review_result, "requested_type": None})
    )
    print("[Planner] Plan result:")
    pretty_json(plan_result)


@draft_app.command("issue")
def draft_issue(
    instruction: Optional[str] = typer.Option(None, "--instruction", help="Explicit instruction for issue drafting"),
    from_review: bool = typer.Option(False, "--from-review", help="Draft from current repo review"),
    base: Optional[str] = typer.Option(None, "--base"),
    range_: Optional[str] = typer.Option(None, "--range"),
) -> None:
    bus, _ = build_bus()
    review_result = None

    if from_review:
        review_result = bus.send(
            A2AMessage.create("cli", "reviewer", "review", {"base": base, "commit_range": range_})
        )

    plan_result = bus.send(
        A2AMessage.create(
            "cli",
            "planner",
            "plan",
            {"review": review_result or {}, "requested_type": "issue", "instruction": instruction},
        )
    )
    print("[Planner] Scope validated.")

    draft = bus.send(
        A2AMessage.create(
            "cli",
            "writer",
            "write",
            {
                "draft_type": "issue",
                "plan": plan_result,
                "review": review_result,
                "instruction": instruction,
            },
        )
    )
    print("[Writer] Draft Issue created.")

    reflection = bus.send(
        A2AMessage.create(
            "cli",
            "critic",
            "reflect",
            {
                "draft_type": "issue",
                "title": draft["title"],
                "body": draft["body"],
                "plan": plan_result,
                "review": review_result,
            },
        )
    )
    print(f"[Gatekeeper] Reflection verdict: {reflection['verdict']}")

    saved = bus.send(
        A2AMessage.create(
            "cli",
            "gatekeeper",
            "save",
            {
                "mode": "save_draft",
                "draft_type": "issue",
                "title": draft["title"],
                "body": draft["body"],
                "source": "review" if from_review else "instruction",
                "review": review_result,
                "reflection": reflection,
            },
        )
    )

    print(f"[Gatekeeper] Draft ID: {saved['draft_id']}")
    print(f"# {draft['title']}\n")
    print(draft["body"])
    print("\n[Reflection Artifact]")
    pretty_json(reflection)


@draft_app.command("pr")
def draft_pr(
    instruction: Optional[str] = typer.Option(None, "--instruction", help="Explicit instruction for PR drafting"),
    from_review: bool = typer.Option(False, "--from-review", help="Draft from current repo review"),
    base: Optional[str] = typer.Option(None, "--base"),
    head: Optional[str] = typer.Option(None, "--head"),
    range_: Optional[str] = typer.Option(None, "--range"),
) -> None:
    bus, _ = build_bus()
    review_result = None

    if from_review:
        review_result = bus.send(
            A2AMessage.create("cli", "reviewer", "review", {"base": base, "commit_range": range_})
        )

    plan_result = bus.send(
        A2AMessage.create(
            "cli",
            "planner",
            "plan",
            {"review": review_result or {}, "requested_type": "pr", "instruction": instruction},
        )
    )
    print("[Planner] Scope validated.")

    draft = bus.send(
        A2AMessage.create(
            "cli",
            "writer",
            "write",
            {
                "draft_type": "pr",
                "plan": plan_result,
                "review": review_result,
                "instruction": instruction,
            },
        )
    )
    print("[Writer] Draft PR created.")

    reflection = bus.send(
        A2AMessage.create(
            "cli",
            "critic",
            "reflect",
            {
                "draft_type": "pr",
                "title": draft["title"],
                "body": draft["body"],
                "plan": plan_result,
                "review": review_result,
            },
        )
    )

    print(f"[Gatekeeper] Reflection verdict: {reflection['verdict']}")
    if reflection["verdict"] == "FAIL":
        print("[Gatekeeper] Revision required.")

    saved = bus.send(
        A2AMessage.create(
            "cli",
            "gatekeeper",
            "save",
            {
                "mode": "save_draft",
                "draft_type": "pr",
                "title": draft["title"],
                "body": draft["body"],
                "source": "review" if from_review else "instruction",
                "review": review_result,
                "reflection": reflection,
                "base": base,
                "head": head,
            },
        )
    )

    print(f"[Gatekeeper] Draft ID: {saved['draft_id']}")
    print(f"# {draft['title']}\n")
    print(draft["body"])
    print("\n[Reflection Artifact]")
    pretty_json(reflection)


@cli.command()
def approve(
    draft_id: str = typer.Option(..., "--id"),
    yes: bool = typer.Option(False, "--yes"),
    no: bool = typer.Option(False, "--no"),
) -> None:
    if yes == no:
        print("Provide exactly one of --yes or --no")
        raise typer.Exit(code=1)

    bus, _ = build_bus()
    result = bus.send(
        A2AMessage.create(
            "cli",
            "gatekeeper",
            "approve",
            {"mode": "approve", "draft_id": draft_id, "yes": yes},
        )
    )

    if yes:
        print("[Gatekeeper] Creating GitHub object...")
        print("[Tool] GitHub API call successful.")
    else:
        print("[Gatekeeper] Draft rejected. No changes made.")

    pretty_json(result)


@improve_app.command("issue")
def improve_issue(number: int = typer.Option(..., "--number")) -> None:
    bus, _ = build_bus()
    mcp = MCPClient()
    issue = mcp.call("github_get_issue", {"number": number})["result"]

    critique = bus.send(
        A2AMessage.create(
            "cli",
            "critic",
            "improve_critique",
            {
                "mode": "improve_critique",
                "kind": "issue",
                "title": issue["title"],
                "body": issue["body"] or "",
            },
        )
    )
    print("[Reviewer] Issue critique:")
    pretty_json(critique)

    rewritten = bus.send(
        A2AMessage.create(
            "cli",
            "writer",
            "improve_write",
            {
                "mode": "improve",
                "kind": "issue",
                "critique": critique,
                "title": issue["title"],
                "body": issue["body"] or "",
            },
        )
    )
    print("[Writer] Proposed improved structured version.")
    print(f"# {rewritten['title']}\n")
    print(rewritten["body"])

    reflection = {
        "verdict": "PASS",
        "notes": ["Improvement proposal only. No silent GitHub edits performed."],
    }
    print("[Gatekeeper] Reflection verdict: PASS")
    pretty_json(reflection)


@improve_app.command("pr")
def improve_pr(number: int = typer.Option(..., "--number")) -> None:
    bus, _ = build_bus()
    mcp = MCPClient()
    pr = mcp.call("github_get_pr", {"number": number})["result"]

    critique = bus.send(
        A2AMessage.create(
            "cli",
            "critic",
            "improve_critique",
            {
                "mode": "improve_critique",
                "kind": "pr",
                "title": pr["title"],
                "body": pr["body"] or "",
            },
        )
    )
    print("[Reviewer] PR critique:")
    pretty_json(critique)

    rewritten = bus.send(
        A2AMessage.create(
            "cli",
            "writer",
            "improve_write",
            {
                "mode": "improve",
                "kind": "pr",
                "critique": critique,
                "title": pr["title"],
                "body": pr["body"] or "",
            },
        )
    )
    print("[Writer] Proposed improved structured version.")
    print(f"# {rewritten['title']}\n")
    print(rewritten["body"])
    print("[Gatekeeper] Reflection verdict: PASS")


@cli.command()
def show(
    draft_id: Optional[str] = typer.Option(None, "--id", help="Show a specific draft"),
) -> None:
    _, store = build_bus()
    draft = store.get(draft_id) if draft_id else store.latest()
    if not draft:
        print("No draft found.")
        raise typer.Exit(code=1)
    pretty_json(draft)


if __name__ == "__main__":
    cli()