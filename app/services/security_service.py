"""Security scanning service: runs Bandit and Semgrep via subprocess."""

import asyncio
import json
import logging
import shutil

logger = logging.getLogger(__name__)

_SEMGREP_TIMEOUT = 60  # seconds


class SecurityService:
    """Runs external security scanners and returns structured findings."""

    async def run_bandit(self, files: list[str], repo_path: str) -> list[dict]:
        """Run Bandit on Python files and return findings.

        Returns empty list if bandit is not installed or no Python files.
        """
        if not shutil.which("bandit"):
            logger.warning("bandit not installed, skipping Bandit scan")
            return []

        py_files = [f for f in files if f.endswith(".py")]
        if not py_files:
            return []

        # Build absolute paths
        abs_files = [f"{repo_path}/{f}" for f in py_files]

        try:
            proc = await asyncio.create_subprocess_exec(
                "bandit", "-f", "json", "--", *abs_files,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=repo_path,
            )
            stdout, stderr = await proc.communicate()

            if not stdout:
                return []

            data = json.loads(stdout.decode())
            findings = []
            for result in data.get("results", []):
                findings.append({
                    "tool": "bandit",
                    "path": _relative_path(result.get("filename", ""), repo_path),
                    "line": result.get("line_number", 0),
                    "rule_id": result.get("test_id", ""),
                    "message": result.get("issue_text", ""),
                    "severity": result.get("issue_severity", "").lower(),
                })
            return findings

        except Exception as exc:
            logger.warning("Bandit scan failed: %s", exc)
            return []

    async def run_semgrep(self, files: list[str], repo_path: str) -> list[dict]:
        """Run Semgrep on files and return findings.

        Returns empty list if semgrep is not installed or times out.
        """
        if not shutil.which("semgrep"):
            logger.warning("semgrep not installed, skipping Semgrep scan")
            return []

        abs_files = [f"{repo_path}/{f}" for f in files]

        try:
            proc = await asyncio.create_subprocess_exec(
                "semgrep", "--json", "--", *abs_files,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=repo_path,
            )
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=_SEMGREP_TIMEOUT
            )

            if not stdout:
                return []

            data = json.loads(stdout.decode())
            findings = []
            for result in data.get("results", []):
                findings.append({
                    "tool": "semgrep",
                    "path": _relative_path(result.get("path", ""), repo_path),
                    "line": result.get("start", {}).get("line", 0),
                    "rule_id": result.get("check_id", ""),
                    "message": result.get("extra", {}).get("message", ""),
                    "severity": result.get("extra", {}).get("severity", "").lower(),
                })
            return findings

        except asyncio.TimeoutError:
            logger.warning("Semgrep scan timed out after %ds", _SEMGREP_TIMEOUT)
            try:
                proc.kill()
            except ProcessLookupError:
                pass
            return []
        except Exception as exc:
            logger.warning("Semgrep scan failed: %s", exc)
            return []

    async def scan_files(self, changed_files: list[str], repo_path: str) -> list[dict]:
        """Run Bandit and Semgrep concurrently, merge results."""
        bandit_results, semgrep_results = await asyncio.gather(
            self.run_bandit(changed_files, repo_path),
            self.run_semgrep(changed_files, repo_path),
        )
        return bandit_results + semgrep_results


def _relative_path(abs_path: str, repo_path: str) -> str:
    """Convert absolute path to relative path from repo root."""
    if abs_path.startswith(repo_path):
        rel = abs_path[len(repo_path):]
        return rel.lstrip("/")
    return abs_path
