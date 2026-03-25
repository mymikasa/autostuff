"""Build the summary prompt that synthesizes all per-file review comments."""

import json


def build_summary_prompt(
    all_comments: list[dict],
    pr_title: str = "",
    pr_body: str = "",
) -> str:
    """Construct a prompt for generating an overall PR review summary.

    The LLM is asked to return a JSON object with:
    - "summary": a human-readable overall assessment
    - "event": one of APPROVE / REQUEST_CHANGES / COMMENT
    """
    comments_json = json.dumps(all_comments, ensure_ascii=False, indent=2)

    return (
        "You are an expert code reviewer. Based on the per-file review comments "
        "below, write a concise overall summary of this pull request.\n\n"
        "Output a JSON object with exactly two keys:\n"
        '- "summary": A concise overall assessment of the PR (string, 2-5 sentences). '
        "Mention critical issues prominently.\n"
        '- "event": One of "APPROVE", "REQUEST_CHANGES", or "COMMENT".\n'
        "  Rules for event:\n"
        '  - Any comment with severity "critical" → "REQUEST_CHANGES"\n'
        '  - Any "warning" but no "critical" → "COMMENT"\n'
        '  - Only "suggestion" or no comments → "APPROVE"\n\n'
        "Output ONLY the JSON object, no other text.\n\n"
        f"## PR Title\n{pr_title}\n\n"
        f"## PR Description\n{pr_body}\n\n"
        f"## All Review Comments\n```json\n{comments_json}\n```"
    )
