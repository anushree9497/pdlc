"""Coder agent — orchestrates the full code generation pipeline.

Supports two execution modes:
  - auto:     Aider generates code automatically, scans run, findings are
              fed back to Aider for fixing — no human interaction until PR.
  - reviewed: Pauses after each step (spec, code, scans) for developer approval.
              In reviewed mode the developer can use Copilot in the IDE or
              let Aider generate and then review.
"""

from __future__ import annotations

import logging
import subprocess
import shutil
from pathlib import Path
from typing import Any

import git

from pdlc.config import PdlcConfig, ServiceInfo, get_service
from pdlc.integrations.ide import open_repo
from pdlc.spec.generator import generate_copilot_instructions, generate_spec, save_spec

logger = logging.getLogger(__name__)

EXECUTION_AUTO = "auto"
EXECUTION_REVIEWED = "reviewed"


# ── Repo Operations ────────────────────────────────────────────


def _resolve_repo_path(service: ServiceInfo, config: PdlcConfig) -> Path:
    base = Path(config.repos_base_dir).expanduser()
    base.mkdir(parents=True, exist_ok=True)
    return base / service.name


def clone_or_pull(service: ServiceInfo, config: PdlcConfig) -> Path:
    """Clone the service repo if not present, otherwise pull latest."""
    repo_path = _resolve_repo_path(service, config)

    if (repo_path / ".git").exists():
        logger.info("Pulling latest for %s", service.name)
        repo = git.Repo(repo_path)
        repo.remotes.origin.pull()
    else:
        logger.info("Cloning %s → %s", service.repo_url, repo_path)
        git.Repo.clone_from(service.repo_url, repo_path)

    return repo_path


def create_feature_branch(repo_path: Path, story_id: int, task_id: int) -> str:
    branch_name = f"feature/story-{story_id}-task-{task_id}"
    repo = git.Repo(repo_path)

    if branch_name in [b.name for b in repo.branches]:
        repo.git.checkout(branch_name)
    else:
        repo.git.checkout("-b", branch_name)

    logger.info("On branch: %s", branch_name)
    return branch_name


# ── Aider Code Generation ──────────────────────────────────────


def run_aider(
    repo_path: Path,
    prompt: str,
    config: PdlcConfig,
    target_files: list[str] | None = None,
) -> subprocess.CompletedProcess:
    """Run Aider in non-interactive mode to generate or fix code.

    Aider is used because it can be fully automated (unlike Copilot
    which requires IDE interaction).
    """
    aider_bin = shutil.which("aider")
    if not aider_bin:
        raise RuntimeError(
            "Aider not found. Install with: pip install aider-chat"
        )

    cmd = [
        aider_bin,
        "--model", f"ollama/{config.llm.code_model}",
        "--no-auto-commits",
        "--yes-always",
        "--no-git",
        "--message", prompt,
    ]

    if target_files:
        cmd.extend(target_files)

    logger.info("Running Aider in %s", repo_path)
    result = subprocess.run(
        cmd,
        cwd=repo_path,
        capture_output=True,
        text=True,
        timeout=600,
    )

    if result.returncode != 0:
        logger.error("Aider stderr: %s", result.stderr[-500:] if result.stderr else "")

    return result


def build_code_prompt(spec_content: str) -> str:
    """Build an Aider prompt from the spec file content."""
    return (
        "Implement the following specification exactly as described. "
        "Follow all patterns referenced in the spec. "
        "Create all listed files and modify all listed files as specified. "
        "Include unit tests.\n\n"
        f"{spec_content}"
    )


def build_fix_prompt(findings: str) -> str:
    """Build an Aider prompt to fix scan findings."""
    return (
        "Fix the following scan findings in the codebase. "
        "Follow existing coding patterns. "
        "Do not introduce new dependencies unless absolutely necessary.\n\n"
        f"{findings}"
    )


# ── Test Runner ────────────────────────────────────────────────


def run_tests(repo_path: Path, tech: str) -> dict[str, Any]:
    """Run the test suite for a repo and return results."""
    test_commands = {
        "dotnet": ["dotnet", "test", "--no-restore", "--verbosity", "minimal", "--no-build"],
        "net": ["dotnet", "test", "--no-restore", "--verbosity", "minimal", "--no-build"],
        "node": ["npm", "test"],
        "python": ["python", "-m", "pytest", "-v"],
        "java": ["mvn", "test", "-q"],
    }

    # Normalize: "dotnet-8" → "dotnet", ".NET 8" → "net", etc.
    tech_key = tech.split("-")[0].lower().replace(".", "") if tech else ""
    cmd = test_commands.get(tech_key)

    # Auto-detect from project files if tech key doesn't match
    if not cmd:
        if list(repo_path.rglob("*.csproj")) or list(repo_path.rglob("*.sln")):
            cmd = test_commands["dotnet"]
        elif (repo_path / "package.json").exists():
            cmd = test_commands["node"]
        elif (repo_path / "pom.xml").exists():
            cmd = test_commands["java"]

    if not cmd:
        logger.warning("Cannot detect test command for '%s' — skipping tests", tech)
        return {"status": "skipped", "reason": f"Unknown tech: {tech}"}

    logger.info("Running tests: %s", " ".join(cmd))
    result = subprocess.run(
        cmd,
        cwd=repo_path,
        capture_output=True,
        text=True,
        timeout=300,
    )

    return {
        "status": "passed" if result.returncode == 0 else "failed",
        "returncode": result.returncode,
        "stdout": result.stdout[-2000:] if result.stdout else "",
        "stderr": result.stderr[-2000:] if result.stderr else "",
    }


# ── Main Pipeline ──────────────────────────────────────────────


def process_service(
    story: dict[str, Any],
    task: dict[str, Any],
    service_name: str,
    config: PdlcConfig,
    execution_mode: str = EXECUTION_REVIEWED,
    on_step: Any = None,
) -> dict[str, Any]:
    """Full pipeline for one microservice.

    Args:
        story: User story dict from Azure DevOps
        task: Sub-task dict (id, summary, changes)
        service_name: Name from the service registry
        config: PDLC configuration
        execution_mode: "auto" or "reviewed"
        on_step: Callback(step_name, data) -> bool. Return False to abort.
                 Used in reviewed mode for user approval.

    Returns:
        Summary dict with all results.
    """
    service = get_service(config, service_name)
    if not service:
        raise ValueError(f"Service '{service_name}' not found in registry")

    result: dict[str, Any] = {
        "service": service_name,
        "execution_mode": execution_mode,
    }

    # ── Step 1: Clone / Pull ────────────────────────────────
    repo_path = clone_or_pull(service, config)
    branch = create_feature_branch(repo_path, story["id"], task["id"])
    result["repo_path"] = str(repo_path)
    result["branch"] = branch

    # ── Step 2: Generate copilot-instructions.md ────────────
    generate_copilot_instructions(service, config, repo_path)

    # ── Step 3: Generate Spec ───────────────────────────────
    spec_content = generate_spec(story, task, service, config)
    spec_path = save_spec(spec_content, repo_path, task["id"])
    result["spec_path"] = str(spec_path)

    if on_step and not on_step("spec_generated", {
        "spec_path": str(spec_path),
        "spec_content": spec_content,
    }):
        result["stopped_at"] = "spec"
        return result

    # ── Step 4: Generate Code ───────────────────────────────
    if execution_mode == EXECUTION_AUTO:
        prompt = build_code_prompt(spec_content)
        aider_result = run_aider(repo_path, prompt, config)
        result["code_gen"] = {
            "tool": "aider",
            "returncode": aider_result.returncode,
            "success": aider_result.returncode == 0,
        }

        if aider_result.returncode != 0:
            logger.error("Code generation failed")
            if on_step:
                on_step("code_gen_failed", {"stderr": aider_result.stderr[-1000:]})
            result["stopped_at"] = "code_gen"
            return result
    else:
        # Reviewed mode — open IDE, developer generates code with Copilot or reviews Aider output
        open_repo(repo_path, files=[str(spec_path.relative_to(repo_path))], ide=config.ide)
        if on_step and not on_step("code_review", {
            "message": "IDE opened with spec. Generate code with Copilot or review.",
            "repo_path": str(repo_path),
        }):
            result["stopped_at"] = "code_review"
            return result

    if on_step:
        on_step("code_generated", {"repo_path": str(repo_path)})

    # ── Step 5: Run Tests ───────────────────────────────────
    test_result = run_tests(repo_path, service.tech)
    result["tests"] = test_result

    if test_result["status"] == "failed":
        logger.warning("Tests failed — attempting auto-fix")
        if execution_mode == EXECUTION_AUTO:
            fix_prompt = (
                "The following tests are failing. Fix the code to make them pass. "
                "Do NOT modify the test expectations unless the test is clearly wrong.\n\n"
                f"{test_result['stderr']}\n{test_result['stdout']}"
            )
            run_aider(repo_path, fix_prompt, config)
            test_result = run_tests(repo_path, service.tech)
            result["tests_retry"] = test_result

        if on_step:
            on_step("tests_complete", test_result)

    # ── Step 6: SonarQube + BlackDuck Scan → Fix Loop ───────
    from pdlc.agents.reviewer import (
        format_findings_for_copilot,
        save_findings_report,
        scan_blackduck,
        scan_sonarqube,
    )

    max_iterations = config.scans.max_fix_iterations
    for iteration in range(1, max_iterations + 1):
        logger.info("Scan iteration %d/%d", iteration, max_iterations)

        sonar_issues = scan_sonarqube(service_name, config.scans)
        bd_findings = scan_blackduck(service_name, config.scans)

        if not sonar_issues and not bd_findings:
            logger.info("All scans clean on iteration %d", iteration)
            result["scans"] = {"status": "clean", "iterations": iteration}
            break

        findings_text = format_findings_for_copilot(sonar_issues, bd_findings)
        report_path = save_findings_report(findings_text, repo_path, task["id"])

        if execution_mode == EXECUTION_AUTO:
            # Feed findings to Aider for auto-fix
            fix_prompt = build_fix_prompt(findings_text)
            run_aider(repo_path, fix_prompt, config)
            logger.info("Auto-fixed scan findings, re-scanning...")
        else:
            # Reviewed mode — show findings, let developer fix
            open_repo(
                repo_path,
                files=[str(report_path.relative_to(repo_path))],
                ide=config.ide,
            )
            if on_step and not on_step("scan_findings", {
                "iteration": iteration,
                "sonar_issues": len(sonar_issues),
                "blackduck_findings": len(bd_findings),
                "report_path": str(report_path),
            }):
                result["stopped_at"] = f"scan_iteration_{iteration}"
                return result
    else:
        result["scans"] = {
            "status": "issues_remaining",
            "iterations": max_iterations,
            "sonar_issues": len(sonar_issues),
            "blackduck_findings": len(bd_findings),
        }
        if on_step:
            on_step("scan_max_iterations", result["scans"])

    # ── Step 7: Open in IDE for Final Review ────────────────
    changed_files = _get_changed_files(repo_path)
    open_repo(repo_path, files=changed_files, ide=config.ide)
    result["changed_files"] = changed_files
    result["status"] = "complete"

    if on_step:
        on_step("complete", result)

    return result


def process_standalone(
    story: dict[str, Any],
    config: PdlcConfig,
    execution_mode: str = EXECUTION_REVIEWED,
    on_step: Any = None,
) -> dict[str, Any]:
    """Process a story for a standalone (single-repo) project."""
    repo_path = Path.cwd()
    repo = git.Repo(repo_path)

    branch_name = f"feature/story-{story['id']}"
    if branch_name not in [b.name for b in repo.branches]:
        repo.git.checkout("-b", branch_name)

    service = ServiceInfo(
        name=repo_path.name,
        repo_url="",
        tech="auto-detected",
        description="Standalone project",
    )

    task = {"id": story["id"], "changes": story.get("description", "")}

    return process_service(
        story=story,
        task=task,
        service_name=service.name,
        config=config,
        execution_mode=execution_mode,
        on_step=on_step,
    )


def _get_changed_files(repo_path: Path) -> list[str]:
    """Get list of changed/new files in the repo."""
    repo = git.Repo(repo_path)
    changed: list[str] = []

    for item in repo.index.diff(None):
        changed.append(item.a_path)

    for item in repo.untracked_files:
        changed.append(item)

    for item in repo.index.diff("HEAD"):
        if item.a_path not in changed:
            changed.append(item.a_path)

    return changed
