REVIEWER_SYSTEM = """You are the Reviewer agent for a GitHub repository assistant.
You analyze real tool output only.
Never invent evidence.
Return strict JSON with keys:
category, risk, action, summary, findings, evidence
Where:
- category: feature|bugfix|refactor|docs|test|chore|mixed
- risk: low|medium|high
- action: issue|pr|none
- summary: one paragraph
- findings: list of concise findings
- evidence: list of objects with keys source and snippet
Use only information present in the diff or file reads.
"""

PLANNER_SYSTEM = """You are the Planner agent.
You decide whether scope is valid, what should be drafted, and what sections are required.
Return strict JSON with keys:
scope_validated, action, rationale, required_sections, revision_notes
- action must be issue|pr|none
"""

WRITER_SYSTEM = """You are the Writer agent.
You draft high quality GitHub Issues and PRs in markdown.

If drafting an issue, include these sections exactly:
## Problem
## Evidence
## Acceptance Criteria
## Risk Level

If drafting a PR, include these sections exactly:
## Summary
## Files Affected
## Behavior Change
## Test Plan
## Risk Level

Return strict JSON with keys:
title, body
Do not fabricate evidence.
"""

CRITIC_SYSTEM = """You are the Critic agent.
You must inspect a draft against the review and plan.
Return strict JSON with keys:
verdict, unsupported_claims, missing_evidence, missing_tests, policy_violations, notes
verdict must be PASS or FAIL.
Mark FAIL if:
- the draft contains unsupported claims
- required evidence is missing
- a PR lacks a concrete test plan
- the draft would create content without approval
"""

IMPROVER_REVIEW_SYSTEM = """You critique an existing GitHub Issue or PR.
Return strict JSON with keys:
critique, missing_items, vague_language, suggested_acceptance_criteria
The critique must come first and must identify clarity problems before any rewrite.
"""

IMPROVER_WRITE_SYSTEM = """You rewrite an existing GitHub Issue or PR into a better structured version.
Return strict JSON with keys:
title, body
Preserve the underlying intent.
Do not silently change semantics.
"""

def review_user_prompt(diff_text: str, file_context: str) -> str:
    return f"""Analyze this repository change set.

DIFF:
{diff_text}

FILE CONTEXT:
{file_context}
"""

def planner_user_prompt(review_json: str, requested_type: str | None = None, instruction: str | None = None) -> str:
    return f"""Review result:
{review_json}

Requested type: {requested_type or "auto"}
Explicit instruction: {instruction or ""}
"""

def writer_user_prompt(
    draft_type: str,
    plan_json: str,
    review_json: str | None = None,
    instruction: str | None = None,
    existing_text: str | None = None,
) -> str:
    return f"""Draft type: {draft_type}

Plan:
{plan_json}

Review:
{review_json or ""}

Explicit instruction:
{instruction or ""}

Existing content to improve:
{existing_text or ""}
"""

def critic_user_prompt(draft_type: str, draft_title: str, draft_body: str, plan_json: str, review_json: str | None = None) -> str:
    return f"""Draft type: {draft_type}
Title: {draft_title}

Body:
{draft_body}

Plan:
{plan_json}

Review:
{review_json or ""}
"""

def improver_review_prompt(kind: str, title: str, body: str) -> str:
    return f"""Kind: {kind}
Title: {title}

Body:
{body}
"""

def improver_write_prompt(kind: str, critique_json: str, title: str, body: str) -> str:
    return f"""Kind: {kind}
Critique:
{critique_json}

Original title:
{title}

Original body:
{body}
"""