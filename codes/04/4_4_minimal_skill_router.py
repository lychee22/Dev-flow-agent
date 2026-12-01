from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    keywords: tuple[str, ...]
    required_inputs: tuple[str, ...]
    workflow: tuple[str, ...]
    boundaries: tuple[str, ...]
    output_fields: tuple[str, ...]


SKILLS: tuple[Skill, ...] = (
    Skill(
        name="pr-risk-review",
        description="Review whether a pull request is safe to merge.",
        keywords=("pr", "pull request", "review", "merge", "risk", "diff"),
        required_inputs=("pr_description", "diff_summary", "issue_context", "ci_status"),
        workflow=(
            "Clarify the PR goal and the linked issue.",
            "Check whether the diff scope matches the goal.",
            "Inspect test and CI evidence before giving a merge opinion.",
            "Separate blockers from non-blocking suggestions.",
        ),
        boundaries=(
            "Do not merge the PR automatically.",
            "Do not invent evidence when PR, diff, issue, or CI data is missing.",
            "Only produce a review recommendation and next steps.",
        ),
        output_fields=("summary", "risks", "blockers", "evidence", "next_steps"),
    ),
    Skill(
        name="ci-debug",
        description="Debug why an automated CI run failed.",
        keywords=("ci", "pipeline", "failed", "failure", "log", "test", "build"),
        required_inputs=("ci_status", "failed_job", "log_excerpt", "recent_changes"),
        workflow=(
            "Identify the failed stage and failed job.",
            "Read the most relevant log excerpt first.",
            "Compare the failure with recent code or environment changes.",
            "Propose the smallest next diagnostic step.",
        ),
        boundaries=(
            "Do not rerun or change CI unless a human approves it.",
            "Do not claim a root cause without log evidence.",
            "Prefer a narrow reproduction step over broad guessing.",
        ),
        output_fields=("summary", "likely_cause", "evidence", "next_steps"),
    ),
)


DEFAULT_CONTEXT: dict[str, Any] = {
    "pr_description": "Fix expired token handling in the GitHub integration.",
    "diff_summary": "Touches auth middleware, error mapping, and two regression tests.",
    "issue_context": "Issue #18 reports that expired tokens return a vague 500 error.",
    "ci_status": "failed: regression tests for token expiry are red",
    "failed_job": "backend-tests",
    "log_excerpt": "test_expired_token_maps_to_401 failed: expected 401, got 500",
    "recent_changes": "The PR changed auth middleware and exception mapping.",
}


def score_skill(request: str, skill: Skill) -> int:
    text = request.lower()
    return sum(1 for keyword in skill.keywords if keyword in text)


def select_skill(request: str, skills: tuple[Skill, ...]) -> Skill:
    ranked = sorted(skills, key=lambda skill: score_skill(request, skill), reverse=True)
    winner = ranked[0]
    if score_skill(request, winner) == 0:
        raise ValueError("No skill matched this request. Ask for more context or use a general workflow.")
    return winner


def missing_inputs(skill: Skill, context: dict[str, Any]) -> list[str]:
    return [name for name in skill.required_inputs if not context.get(name)]


def run_skill(request: str, context: dict[str, Any]) -> dict[str, Any]:
    skill = select_skill(request, SKILLS)
    gaps = missing_inputs(skill, context)

    result: dict[str, Any] = {
        "selected_skill": skill.name,
        "why_this_skill": skill.description,
        "workflow_steps": list(skill.workflow),
        "boundaries_checked": list(skill.boundaries),
        "missing_inputs": gaps,
    }

    if gaps:
        result["status"] = "needs_more_evidence"
        result["output_contract"] = {field: None for field in skill.output_fields}
        result["next_action"] = f"Collect missing inputs first: {', '.join(gaps)}"
        return result

    if skill.name == "pr-risk-review":
        result["status"] = "blocked"
        result["output_contract"] = {
            "summary": "The PR targets the right issue, but current CI evidence blocks merge.",
            "risks": [
                "Auth error mapping changed in a sensitive path.",
                "Regression tests still report 500 instead of 401.",
            ],
            "blockers": ["CI is failing on the token-expiry regression test."],
            "evidence": [
                context["issue_context"],
                context["diff_summary"],
                context["ci_status"],
            ],
            "next_steps": [
                "Fix the exception mapping so expired tokens return 401.",
                "Rerun backend tests after the fix.",
                "Only merge after CI is green and a human confirms the write action.",
            ],
        }
        return result

    result["status"] = "investigating"
    result["output_contract"] = {
        "summary": "The failing CI job points to token-expiry error mapping.",
        "likely_cause": "The middleware still maps expired-token exceptions to a generic 500.",
        "evidence": [
            context["failed_job"],
            context["log_excerpt"],
            context["recent_changes"],
        ],
        "next_steps": [
            "Reproduce the failing token-expiry test locally.",
            "Patch the exception mapping.",
            "Ask for approval before rerunning CI or pushing changes.",
        ],
    }
    return result


def main() -> None:
    request = " ".join(sys.argv[1:]) or "Please review PR #18 and tell me whether it is safe to merge."
    result = run_skill(request, DEFAULT_CONTEXT)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
