from typing import Any, Dict, List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.tools.shell import run, read_file
from app.tools.github_cli import gh_issue_view, gh_pr_view, gh_create_issue, gh_create_pr, gh_repo_view


app = FastAPI(title="repo-agent-mcp")


class CallRequest(BaseModel):
    tool: str
    args: Dict[str, Any]


def get_diff(base: Optional[str] = None, commit_range: Optional[str] = None) -> str:
    if commit_range:
        return run(["git", "diff", commit_range])
    if base:
        return run(["git", "diff", f"{base}...HEAD"])
    return run(["git", "diff"])


def changed_files(base: Optional[str] = None, commit_range: Optional[str] = None) -> List[str]:
    if commit_range:
        out = run(["git", "diff", "--name-only", commit_range])
    elif base:
        out = run(["git", "diff", "--name-only", f"{base}...HEAD"])
    else:
        out = run(["git", "diff", "--name-only"])
    return [x for x in out.splitlines() if x.strip()]


@app.get("/mcp/tools")
def list_tools() -> Dict[str, Any]:
    return {
        "tools": [
            {"name": "git_diff", "args": ["base", "commit_range"]},
            {"name": "changed_files", "args": ["base", "commit_range"]},
            {"name": "read_file", "args": ["path"]},
            {"name": "repo_info", "args": []},
            {"name": "github_get_issue", "args": ["number"]},
            {"name": "github_get_pr", "args": ["number"]},
            {"name": "github_create_issue", "args": ["title", "body"]},
            {"name": "github_create_pr", "args": ["title", "body", "base", "head"]},
        ]
    }


@app.post("/mcp/call")
def call_tool(req: CallRequest) -> Dict[str, Any]:
    try:
        if req.tool == "git_diff":
            return {"ok": True, "result": get_diff(req.args.get("base"), req.args.get("commit_range"))}
        if req.tool == "changed_files":
            return {"ok": True, "result": changed_files(req.args.get("base"), req.args.get("commit_range"))}
        if req.tool == "read_file":
            return {"ok": True, "result": read_file(req.args["path"])}
        if req.tool == "repo_info":
            return {"ok": True, "result": gh_repo_view()}
        if req.tool == "github_get_issue":
            return {"ok": True, "result": gh_issue_view(int(req.args["number"]))}
        if req.tool == "github_get_pr":
            return {"ok": True, "result": gh_pr_view(int(req.args["number"]))}
        if req.tool == "github_create_issue":
            return {"ok": True, "result": gh_create_issue(req.args["title"], req.args["body"])}
        if req.tool == "github_create_pr":
            return {
                "ok": True,
                "result": gh_create_pr(
                    req.args["title"],
                    req.args["body"],
                    req.args.get("base"),
                    req.args.get("head"),
                ),
            }
        raise HTTPException(status_code=404, detail=f"Unknown tool: {req.tool}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))