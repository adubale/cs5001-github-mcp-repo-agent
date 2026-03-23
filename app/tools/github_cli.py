import json
from typing import Optional, Dict, Any, List
from app.tools.shell import run


def gh_repo_view() -> Dict[str, Any]:
    out = run(["gh", "repo", "view", "--json", "nameWithOwner,url,defaultBranchRef"])
    return json.loads(out)


def gh_issue_view(number: int) -> Dict[str, Any]:
    out = run(["gh", "issue", "view", str(number), "--json", "number,title,body,url,state,labels"])
    return json.loads(out)


def gh_pr_view(number: int) -> Dict[str, Any]:
    out = run(["gh", "pr", "view", str(number), "--json", "number,title,body,url,state,files,baseRefName,headRefName"])
    return json.loads(out)


def gh_create_issue(title: str, body: str) -> Dict[str, Any]:
    out = run(["gh", "issue", "create", "--title", title, "--body", body, "--json", "url,number,title"])
    return json.loads(out)


def gh_create_pr(title: str, body: str, base: Optional[str], head: Optional[str]) -> Dict[str, Any]:
    cmd: List[str] = ["gh", "pr", "create", "--title", title, "--body", body]
    if base:
        cmd.extend(["--base", base])
    if head:
        cmd.extend(["--head", head])
    out = run(cmd + ["--json", "url,number,title"])
    return json.loads(out)