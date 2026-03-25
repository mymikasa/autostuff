"""Build prompts for single-file LLM code review."""

# Maximum characters of file content to include in prompt.
# Roughly ~3k tokens for a ~12k char budget, leaving room for diff + instructions.
_MAX_CONTENT_CHARS = 12_000


def build_file_review_prompt(
    file_path: str,
    file_content: str,
    diff: str,
    review_rules: str = "",
    security_findings: list[dict] | None = None,
) -> str:
    """Construct a prompt that asks the LLM to review a single file.

    Returns a string prompt. The LLM is instructed to output a JSON array of
    comment objects with keys: path, line, category, severity, body.
    """
    # Truncate large files, keeping the first portion
    if len(file_content) > _MAX_CONTENT_CHARS:
        file_content = file_content[:_MAX_CONTENT_CHARS] + "\n... [truncated]"

    sections: list[str] = []

    sections.append(
        "You are an expert code reviewer. Review the following file change "
        "and produce a JSON array of review comments.\n"
        "Each comment object MUST have exactly these keys:\n"
        '- "path": the file path (string)\n'
        '- "line": the line number in the NEW version of the file (integer)\n'
        '- "category": one of "bug", "security", "style", "performance"\n'
        '- "severity": one of "critical", "warning", "suggestion"\n'
        '- "body": your review comment (string)\n\n'
        "Review dimensions: code quality/bugs, security vulnerabilities, "
        "code style, and performance.\n"
        "If there are no issues, return an empty array: []\n"
        "Output ONLY the JSON array, no other text."
    )

    if review_rules:
        sections.append(f"## Project Review Rules\n\n{review_rules}")

    if security_findings:
        findings_text = "\n".join(
            f"- [{f.get('tool', '?')}] {f.get('message', '')} "
            f"(line {f.get('line', '?')}, severity: {f.get('severity', '?')})"
            for f in security_findings
        )
        sections.append(
            f"## Security Scanner Findings for This File\n\n{findings_text}\n\n"
            "Consider these findings in your review."
        )

    sections.append(f"## File: {file_path}\n\n```\n{file_content}\n```")
    sections.append(f"## Diff\n\n```diff\n{diff}\n```")

    return "\n\n".join(sections)
