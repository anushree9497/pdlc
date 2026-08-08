"""PDLC Scans MCP Server — exposes SonarQube and BlackDuck tools to Copilot.

Runs as a stdio MCP server. Copilot calls these tools directly from chat.
Configure in .mcp.json:
  {
    "servers": {
      "pdlc-scans": {
        "command": "python",
        "args": ["-m", "pdlc.mcp.scans_server"]
      }
    }
  }
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP(
    "pdlc-scans",
    description="SonarQube and BlackDuck code quality & security scanning tools",
)


def _load_scan_config() -> dict:
    """Load scan configuration from .pdlc/config.yaml or environment."""
    import os
    import yaml

    config = {
        "sonarqube_url": os.getenv("SONARQUBE_URL", ""),
        "sonarqube_token": os.getenv("SONARQUBE_TOKEN", ""),
        "blackduck_url": os.getenv("BLACKDUCK_URL", ""),
        "blackduck_token": os.getenv("BLACKDUCK_TOKEN", ""),
    }

    config_path = Path(".pdlc/config.yaml")
    if config_path.exists():
        with open(config_path) as f:
            data = yaml.safe_load(f) or {}
        scans = data.get("scans", {})
        for key in config:
            if not config[key] and key in scans:
                config[key] = scans[key]

    return config


@mcp.tool()
def sonarqube_scan(project_key: str = "") -> str:
    """Run a SonarQube scan and return code quality issues.

    Args:
        project_key: SonarQube project key. Auto-detected from folder name if empty.

    Returns:
        JSON array of issues with file, line, message, severity, type, and rule.
    """
    import httpx

    config = _load_scan_config()
    if not config["sonarqube_url"]:
        return json.dumps({"error": "SonarQube not configured. Set SONARQUBE_URL and SONARQUBE_TOKEN."})

    if not project_key:
        project_key = Path.cwd().name

    base = config["sonarqube_url"].rstrip("/")
    headers = {"Authorization": f"Bearer {config['sonarqube_token']}"}

    try:
        resp = httpx.get(
            f"{base}/api/issues/search",
            params={"componentKeys": project_key, "statuses": "OPEN", "ps": 100},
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

        out_path = Path(".pdlc/scans/sonarqube-results.json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(issues, indent=2))

        logger.info("SonarQube: %d issues for %s", len(issues), project_key)
        return json.dumps({"project_key": project_key, "issue_count": len(issues), "issues": issues})

    except Exception as exc:
        logger.error("SonarQube scan failed: %s", exc)
        return json.dumps({"error": f"SonarQube scan failed: {exc}"})


@mcp.tool()
def blackduck_scan(project_name: str = "") -> str:
    """Run a BlackDuck scan and return security/license findings.

    Args:
        project_name: BlackDuck project name. Auto-detected from folder name if empty.

    Returns:
        JSON array of findings with component, version, severity, description.
    """
    import httpx

    config = _load_scan_config()
    if not config["blackduck_url"]:
        return json.dumps({"error": "BlackDuck not configured. Set BLACKDUCK_URL and BLACKDUCK_TOKEN."})

    if not project_name:
        project_name = Path.cwd().name

    base = config["blackduck_url"].rstrip("/")
    headers = {"Authorization": f"Bearer {config['blackduck_token']}"}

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
            return json.dumps({"project_name": project_name, "finding_count": 0, "findings": [], "note": "Project not found in BlackDuck"})

        project_url = projects[0]["_meta"]["href"]
        versions_resp = httpx.get(f"{project_url}/versions", headers=headers, timeout=60)
        versions_resp.raise_for_status()
        versions = versions_resp.json().get("items", [])

        if not versions:
            return json.dumps({"project_name": project_name, "finding_count": 0, "findings": []})

        latest = versions[0]
        vuln_resp = httpx.get(
            f"{latest['_meta']['href']}/vulnerable-bom-components",
            headers=headers,
            timeout=60,
        )
        vuln_resp.raise_for_status()

        findings = []
        for vuln in vuln_resp.json().get("items", []):
            remediation = vuln.get("vulnerabilityWithRemediation", {})
            findings.append({
                "component": vuln.get("componentName", ""),
                "version": vuln.get("componentVersionName", ""),
                "severity": remediation.get("severity", ""),
                "description": remediation.get("description", ""),
                "remediation_status": remediation.get("remediationStatus", ""),
            })

        out_path = Path(".pdlc/scans/blackduck-results.json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(findings, indent=2))

        logger.info("BlackDuck: %d findings for %s", len(findings), project_name)
        return json.dumps({"project_name": project_name, "finding_count": len(findings), "findings": findings})

    except Exception as exc:
        logger.error("BlackDuck scan failed: %s", exc)
        return json.dumps({"error": f"BlackDuck scan failed: {exc}"})


@mcp.tool()
def scan_all(project_key: str = "") -> str:
    """Run both SonarQube and BlackDuck scans and return combined results.

    Args:
        project_key: Project identifier. Auto-detected from folder name if empty.

    Returns:
        Combined JSON with sonarqube and blackduck results.
    """
    sonar_result = json.loads(sonarqube_scan(project_key))
    bd_result = json.loads(blackduck_scan(project_key))

    total = sonar_result.get("issue_count", 0) + bd_result.get("finding_count", 0)

    return json.dumps({
        "total_findings": total,
        "sonarqube": sonar_result,
        "blackduck": bd_result,
    })


if __name__ == "__main__":
    mcp.run()
