"""Reviewer agent — triggers SonarQube and BlackDuck scans, reports findings.

Findings are formatted for the developer to paste into Copilot Chat
for assisted fixing.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import httpx

from pdlc.config import ScanConfig

logger = logging.getLogger(__name__)


def scan_sonarqube(
    project_key: str,
    scan_config: ScanConfig,
) -> list[dict[str, Any]]:
    """Trigger a SonarQube scan and retrieve findings.

    Returns a list of issues with file, line, message, and severity.
    """
    if not scan_config.sonarqube_url:
        logger.info("SonarQube not configured — skipping")
        return []

    base = scan_config.sonarqube_url.rstrip("/")
    headers = {"Authorization": f"Bearer {scan_config.sonarqube_token}"}

    try:
        resp = httpx.get(
            f"{base}/api/issues/search",
            params={
                "componentKeys": project_key,
                "statuses": "OPEN",
                "ps": 100,
            },
            headers=headers,
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()

        issues = []
        for issue in data.get("issues", []):
            issues.append({
                "file": issue.get("component", "").split(":")[-1],
                "line": issue.get("line", 0),
                "message": issue.get("message", ""),
                "severity": issue.get("severity", ""),
                "type": issue.get("type", ""),
                "rule": issue.get("rule", ""),
            })

        logger.info("SonarQube: %d issues found for %s", len(issues), project_key)
        return issues

    except Exception as exc:
        logger.error("SonarQube scan failed: %s", exc)
        return []


def scan_blackduck(
    project_name: str,
    scan_config: ScanConfig,
) -> list[dict[str, Any]]:
    """Retrieve BlackDuck vulnerability findings for a project.

    Returns a list of vulnerabilities with component, severity, and description.
    """
    if not scan_config.blackduck_url:
        logger.info("BlackDuck not configured — skipping")
        return []

    base = scan_config.blackduck_url.rstrip("/")
    headers = {"Authorization": f"Bearer {scan_config.blackduck_token}"}

    try:
        resp = httpx.get(
            f"{base}/api/projects",
            params={"q": f"name:{project_name}"},
            headers=headers,
            timeout=60,
        )
        resp.raise_for_status()
        projects = resp.json().get("items", [])

        if not projects:
            logger.warning("BlackDuck: project '%s' not found", project_name)
            return []

        project_url = projects[0]["_meta"]["href"]
        versions_resp = httpx.get(
            f"{project_url}/versions",
            headers=headers,
            timeout=60,
        )
        versions_resp.raise_for_status()
        versions = versions_resp.json().get("items", [])

        if not versions:
            return []

        latest = versions[0]
        vuln_resp = httpx.get(
            f"{latest['_meta']['href']}/vulnerable-bom-components",
            headers=headers,
            timeout=60,
        )
        vuln_resp.raise_for_status()

        findings = []
        for vuln in vuln_resp.json().get("items", []):
            findings.append({
                "component": vuln.get("componentName", ""),
                "version": vuln.get("componentVersionName", ""),
                "severity": vuln.get("vulnerabilityWithRemediation", {}).get(
                    "severity", ""
                ),
                "description": vuln.get("vulnerabilityWithRemediation", {}).get(
                    "description", ""
                ),
                "remediation": vuln.get("vulnerabilityWithRemediation", {}).get(
                    "remediationStatus", ""
                ),
            })

        logger.info("BlackDuck: %d vulnerabilities for %s", len(findings), project_name)
        return findings

    except Exception as exc:
        logger.error("BlackDuck scan failed: %s", exc)
        return []


def format_findings_for_copilot(
    sonar_issues: list[dict[str, Any]],
    blackduck_findings: list[dict[str, Any]],
) -> str:
    """Format scan findings as a prompt the developer can paste into Copilot Chat."""
    parts: list[str] = []

    if sonar_issues:
        parts.append("## SonarQube Issues\n")
        parts.append("Fix these code quality issues:\n")
        for issue in sonar_issues:
            parts.append(
                f"- **{issue['file']}:{issue['line']}** [{issue['severity']}] "
                f"{issue['message']} (rule: {issue['rule']})"
            )

    if blackduck_findings:
        parts.append("\n## BlackDuck Vulnerabilities\n")
        parts.append("Address these dependency vulnerabilities:\n")
        for vuln in blackduck_findings:
            parts.append(
                f"- **{vuln['component']} {vuln['version']}** [{vuln['severity']}] "
                f"{vuln['description']}"
            )

    if not parts:
        return "All scans passed — no issues found."

    header = (
        "# Scan Findings — Paste this into Copilot Chat\n\n"
        "Copy everything below into GitHub Copilot Chat and ask:\n"
        '"@workspace Fix these scan findings following our coding patterns"\n\n'
    )
    return header + "\n".join(parts)


def save_findings_report(
    findings_text: str,
    repo_path: str | Path,
    task_id: int | str,
) -> Path:
    """Save scan findings to .pdlc/scans/ for developer reference."""
    repo_path = Path(repo_path)
    scans_dir = repo_path / ".pdlc" / "scans"
    scans_dir.mkdir(parents=True, exist_ok=True)

    report_path = scans_dir / f"task-{task_id}-findings.md"
    report_path.write_text(findings_text, encoding="utf-8")

    logger.info("Findings report saved: %s", report_path)
    return report_path
