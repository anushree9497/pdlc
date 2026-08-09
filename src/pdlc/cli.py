"""PDLC CLI — Setup and management for AI-driven PDLC pipeline.

The AI-driven development happens via:
  - /pdlc-* prompt commands in GitHub Copilot Chat
  - Azure DevOps MCP (already connected by user)
  - pdlc-scans MCP server (SonarQube + BlackDuck)
  - pdlc-rag MCP server (code indexing + search) [optional]

This CLI handles one-time initialization, service discovery, and utilities.
"""

from __future__ import annotations

import datetime
import shutil
import subprocess
import sys
from pathlib import Path

import click
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pdlc.config import (
    AzureDevOpsConfig,
    PdlcConfig,
    ServiceInfo,
    get_service,
    load_config,
    save_config,
    save_service_registry,
)

console = Console()

TEMPLATES_DIR = Path(__file__).parent / "templates"
PROMPTS_DIR = TEMPLATES_DIR / "prompts"


@click.group()
@click.version_option(version="0.6.0", prog_name="pdlc")
def cli():
    """AI-PDLC: Automated product development lifecycle for .NET microservices."""


@cli.command()
@click.option("--project", prompt="Azure DevOps project name", help="Project name")
@click.option(
    "--org-url",
    prompt="Azure DevOps org URL (e.g. https://dev.azure.com/myorg)",
    help="Org URL",
)
@click.option(
    "--mode",
    type=click.Choice(["microservices", "standalone"]),
    default="microservices",
)
def init(project: str, org_url: str, mode: str):
    """Initialize PDLC in the current directory."""
    cwd = Path.cwd()
    pdlc_dir = cwd / ".pdlc"
    pdlc_dir.mkdir(exist_ok=True)
    (pdlc_dir / "scans").mkdir(exist_ok=True)
    (pdlc_dir / "index").mkdir(exist_ok=True)
    (pdlc_dir / "docs").mkdir(exist_ok=True)

    config = PdlcConfig(
        mode=mode,
        project_name=project,
        azure_devops=AzureDevOpsConfig(org_url=org_url, project=project),
    )
    save_config(config)

    init_registry = {"services": {}}
    with open(pdlc_dir / "service-registry.yaml", "w") as f:
        yaml.dump(init_registry, f, default_flow_style=False)

    # Create specs and plans directories
    (cwd / "specs" / "stories").mkdir(parents=True, exist_ok=True)
    (cwd / "plans").mkdir(exist_ok=True)
    (cwd / "docs").mkdir(exist_ok=True)

    prompt_count = _install_prompts(cwd)
    _install_mcp_config(cwd)
    _create_env_example(cwd)

    console.print(Panel.fit(
        f"[bold green]PDLC initialized![/]\n\n"
        f"Project: {project}\n"
        f"Mode: {mode}\n"
        f"Config: .pdlc/config.yaml\n"
        f"Registry: .pdlc/service-registry.yaml\n"
        f"Prompts: {prompt_count} commands in .github/prompts/\n"
        f"MCP config: .mcp.json\n"
        f"Specs: specs/stories/ (per-story BRD/ARD/EDR)\n\n"
        f"[yellow]Tools configured:[/]\n"
        f"  azure-devops — already connected (your existing MCP)\n"
        f"  pdlc-scans   — SonarQube + BlackDuck\n"
        f"  pdlc-rag     — code indexing + RAG search (optional)\n\n"
        f"[yellow]Next steps:[/]\n"
        f"1. Configure scans: pdlc configure-scans\n"
        f"2. Discover services: pdlc discover --auto\n"
        f"3. Open Copilot Chat → type / → see pdlc commands\n"
        f"4. Use /pdlc-analyze to start",
        title="PDLC",
    ))


def _install_prompts(target_root: Path) -> int:
    """Copy /pdlc-* prompt files into .github/prompts/."""
    target_dir = target_root / ".github" / "prompts"
    target_dir.mkdir(parents=True, exist_ok=True)

    if not PROMPTS_DIR.exists():
        console.print("[yellow]Warning: PDLC prompts source not found. Skipping.[/]")
        return 0

    count = 0
    for prompt_file in PROMPTS_DIR.glob("pdlc-*.prompt.md"):
        dest = target_dir / prompt_file.name
        shutil.copy2(prompt_file, dest)
        count += 1

    if count:
        console.print(f"[green]Installed {count} /pdlc-* commands in .github/prompts/[/]")
    return count


def _install_mcp_config(target_root: Path) -> None:
    """Copy .mcp.json with pdlc-scans and pdlc-rag server configs."""
    source = TEMPLATES_DIR / "mcp.json"
    dest = target_root / ".mcp.json"

    if source.exists():
        if dest.exists():
            import json
            with open(dest) as f:
                existing = json.load(f)
            with open(source) as f:
                pdlc_servers = json.load(f).get("servers", {})
            existing.setdefault("servers", {}).update(pdlc_servers)
            with open(dest, "w") as f:
                json.dump(existing, f, indent=2)
            console.print("[green]Merged pdlc-scans + pdlc-rag into existing .mcp.json[/]")
        else:
            shutil.copy2(source, dest)
            console.print("[green]Created .mcp.json with pdlc-scans + pdlc-rag servers[/]")


def _create_env_example(target_root: Path) -> None:
    """Create .env.example if it doesn't exist."""
    env_example = target_root / ".env.example"
    if not env_example.exists():
        env_example.write_text(
            "# SonarQube\n"
            "SONARQUBE_URL=\n"
            "SONARQUBE_TOKEN=\n\n"
            "# BlackDuck\n"
            "BLACKDUCK_URL=\n"
            "BLACKDUCK_TOKEN=\n\n"
            "# Azure DevOps (optional — Copilot MCP handles most operations)\n"
            "AZURE_DEVOPS_PAT=\n\n"
            "# Ollama (optional — only needed for RAG indexing)\n"
            "OLLAMA_HOST=http://localhost:11434\n"
        )
        console.print("[green]Created .env.example — copy to .env and fill in values[/]")


@cli.command()
def setup():
    """One-command setup: install all PDLC dependencies.

    Installs Open Code Review. Ollama is optional (for RAG indexing).
    Run this once on a new machine.
    """
    steps = [
        ("Open Code Review", ["npm", "install", "-g", "@alibaba-group/open-code-review"], "npm"),
        ("Ollama embed model", ["ollama", "pull", "nomic-embed-text"], "ollama"),
    ]

    results: list[tuple[str, bool, str]] = []
    for name, cmd, required_bin in steps:
        found_bin = shutil.which(required_bin) or shutil.which(required_bin + ".cmd")
        if found_bin is None:
            msg = f"{required_bin} not found — install it first"
            console.print(f"  [yellow]⚠ {name}: {msg}[/]")
            results.append((name, False, msg))
            continue

        console.print(f"  Installing {name}...")
        try:
            import platform
            use_shell = platform.system() == "Windows"
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, shell=use_shell)
            if proc.returncode == 0:
                console.print(f"  [green]✓ {name} installed[/]")
                results.append((name, True, ""))
            else:
                err = (proc.stderr or proc.stdout or "unknown error").strip().split("\n")[-1]
                console.print(f"  [red]✗ {name}: {err}[/]")
                results.append((name, False, err))
        except subprocess.TimeoutExpired:
            console.print(f"  [red]✗ {name}: timed out[/]")
            results.append((name, False, "timed out"))
        except FileNotFoundError:
            console.print(f"  [yellow]⚠ {name}: {required_bin} not found[/]")
            results.append((name, False, f"{required_bin} not found"))

    console.print()
    all_ok = all(ok for _, ok, _ in results)
    if all_ok:
        console.print(Panel.fit(
            "[bold green]All dependencies installed![/]\n\n"
            "Next: cd into your project and run:\n"
            "  pdlc init --project PROJECT --org-url https://dev.azure.com/ORG",
            title="PDLC Setup Complete",
        ))
    else:
        table = Table(title="Setup Results")
        table.add_column("Component")
        table.add_column("Status")
        table.add_column("Issue")
        for name, ok, err in results:
            status = "[green]✓[/]" if ok else "[red]✗[/]"
            table.add_row(name, status, err)
        console.print(table)
        console.print("\n[yellow]Fix the issues above, then re-run: pdlc setup[/]")
        console.print("[dim]Note: Ollama is optional — only needed for RAG code indexing[/]")


@cli.command("install-commands")
@click.argument("target_dir", default=".")
def install_commands(target_dir: str):
    """Copy PDLC prompt files into a project's .github/prompts/.

    Run this inside each microservice repo so Copilot can use /pdlc-* commands.
    """
    target = Path(target_dir).resolve()
    count = _install_prompts(target)
    if count:
        console.print(f"\n[bold]Available commands in Copilot Chat (type / to see):[/]")
        _print_commands()
    else:
        console.print("[red]No commands installed.[/]")


@cli.command("configure-scans")
@click.option("--sonarqube-url", default="", help="SonarQube server URL")
@click.option("--sonarqube-token", default="", help="SonarQube token")
@click.option("--blackduck-url", default="", help="BlackDuck server URL")
@click.option("--blackduck-token", default="", help="BlackDuck token")
def configure_scans(sonarqube_url: str, sonarqube_token: str, blackduck_url: str, blackduck_token: str):
    """Configure SonarQube and BlackDuck scan credentials.

    Saves to .env file (not committed to git). The pdlc-scans MCP
    server reads these values when Copilot runs scan commands.
    """
    cwd = Path.cwd()
    env_file = cwd / ".env"
    env_values: dict[str, str] = {}

    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env_values[k.strip()] = v.strip()

    if not sonarqube_url:
        sonarqube_url = click.prompt("SonarQube URL (or press Enter to skip)", default=env_values.get("SONARQUBE_URL", ""))
    if sonarqube_url and not sonarqube_token:
        sonarqube_token = click.prompt("SonarQube token", default=env_values.get("SONARQUBE_TOKEN", ""), hide_input=True)

    if not blackduck_url:
        blackduck_url = click.prompt("BlackDuck URL (or press Enter to skip)", default=env_values.get("BLACKDUCK_URL", ""))
    if blackduck_url and not blackduck_token:
        blackduck_token = click.prompt("BlackDuck token", default=env_values.get("BLACKDUCK_TOKEN", ""), hide_input=True)

    if sonarqube_url:
        env_values["SONARQUBE_URL"] = sonarqube_url
    if sonarqube_token:
        env_values["SONARQUBE_TOKEN"] = sonarqube_token
    if blackduck_url:
        env_values["BLACKDUCK_URL"] = blackduck_url
    if blackduck_token:
        env_values["BLACKDUCK_TOKEN"] = blackduck_token

    lines = []
    for k, v in env_values.items():
        lines.append(f"{k}={v}")
    env_file.write_text("\n".join(lines) + "\n")

    gitignore = cwd / ".gitignore"
    if gitignore.exists():
        content = gitignore.read_text()
        if ".env" not in content:
            with open(gitignore, "a") as f:
                f.write("\n.env\n")
    else:
        gitignore.write_text(".env\n")

    configured = []
    if sonarqube_url:
        configured.append("SonarQube")
    if blackduck_url:
        configured.append("BlackDuck")

    if configured:
        console.print(Panel.fit(
            f"[bold green]Scans configured![/]\n\n"
            f"Configured: {', '.join(configured)}\n"
            f"Credentials saved to: .env (git-ignored)\n\n"
            f"[yellow]The pdlc-scans MCP server reads from .env automatically.\n"
            f"Test with: /pdlc-scan in Copilot Chat[/]",
            title="Scan Configuration",
        ))
    else:
        console.print("[yellow]No scan tools configured. Run again with URLs to set up.[/]")


@cli.command()
def compile():
    """Compile story context into a compact summary for Copilot.

    Reads BRD/ARD/EDR from specs/stories/<id>/ and extracts key sections
    (acceptance criteria, constraints, design decisions) into a focused
    context file that reduces token usage.
    """
    cwd = Path.cwd()
    state_file = cwd / ".pdlc" / "pipeline-state.yaml"

    if not state_file.exists():
        console.print("[red]No pipeline state found. Run /pdlc-ship or /pdlc-wiki first.[/]")
        sys.exit(1)

    with open(state_file) as f:
        state = yaml.safe_load(f) or {}

    story_id = state.get("story_id", "")
    if not story_id:
        console.print("[red]No story_id in pipeline state.[/]")
        sys.exit(1)

    story_dir = cwd / "specs" / "stories" / story_id
    if not story_dir.exists():
        console.print(f"[red]Story folder not found: {story_dir}[/]")
        sys.exit(1)

    sections: list[str] = []
    sections.append(f"# Context for Story #{story_id}\n")

    for doc_file in sorted(story_dir.glob("*.md")):
        doc_type = doc_file.stem.split("-")[0].upper()
        content = doc_file.read_text()

        if doc_type == "BRD":
            sections.append(f"## BRD — Key Requirements\n")
            for line in content.splitlines():
                line_stripped = line.strip()
                if line_stripped.startswith(("A", "- A", "* A")) and any(c.isdigit() for c in line_stripped[:5]):
                    sections.append(f"  {line_stripped}")
                elif "acceptance" in line_stripped.lower() or "requirement" in line_stripped.lower():
                    sections.append(f"  {line_stripped}")
        elif doc_type == "ARD":
            sections.append(f"\n## ARD — Architecture Constraints\n")
            for line in content.splitlines():
                line_stripped = line.strip()
                if "decision" in line_stripped.lower() or "constraint" in line_stripped.lower() or line_stripped.startswith(("- ", "* ")):
                    sections.append(f"  {line_stripped}")
        elif doc_type == "EDR":
            sections.append(f"\n## EDR — Design\n")
            for line in content.splitlines():
                line_stripped = line.strip()
                if line_stripped.startswith(("#", "- ", "* ")) or "endpoint" in line_stripped.lower() or "model" in line_stripped.lower():
                    sections.append(f"  {line_stripped}")

    guardrails_file = cwd / ".pdlc" / "guardrails.yaml"
    if guardrails_file.exists():
        sections.append("\n## Guardrails\n")
        with open(guardrails_file) as f:
            guardrails = yaml.safe_load(f) or {}
        for category, rules in guardrails.items():
            if isinstance(rules, dict):
                for k, v in rules.items():
                    sections.append(f"  {category}.{k}: {v}")
            elif isinstance(rules, list):
                for r in rules:
                    sections.append(f"  - {r}")

    compiled = "\n".join(sections)
    out_file = cwd / ".pdlc" / "compiled-context.md"
    out_file.write_text(compiled)

    token_estimate = len(compiled.split()) * 1.3
    console.print(Panel.fit(
        f"[bold green]Context compiled![/]\n\n"
        f"Story: #{story_id}\n"
        f"Output: .pdlc/compiled-context.md\n"
        f"Size: ~{int(token_estimate)} tokens\n\n"
        f"[dim]Copilot can read this instead of full docs for lower token usage.[/]",
        title="Context Compiler",
    ))


@cli.command()
def verify():
    """Lightweight spec drift detection.

    Checks that @spec: anchors in code reference existing story documents,
    and that story documents have corresponding code anchors.
    """
    cwd = Path.cwd()
    stories_dir = cwd / "specs" / "stories"

    if not stories_dir.exists():
        console.print("[yellow]No specs/stories/ directory found.[/]")
        return

    spec_anchors: dict[str, list[str]] = {}
    code_extensions = {".cs", ".py", ".ts", ".js", ".java"}

    for code_file in cwd.rglob("*"):
        if code_file.suffix not in code_extensions:
            continue
        if any(excl in code_file.parts for excl in {"bin", "obj", "node_modules", ".git", "__pycache__"}):
            continue
        try:
            content = code_file.read_text(errors="ignore")
            for line in content.splitlines():
                if "@spec:" in line:
                    import re
                    matches = re.findall(r"@spec:([A-Za-z]+-\d+)", line)
                    for m in matches:
                        spec_anchors.setdefault(m, []).append(str(code_file.relative_to(cwd)))
        except Exception:
            continue

    spec_docs: set[str] = set()
    for story_dir in stories_dir.iterdir():
        if story_dir.is_dir():
            for doc in story_dir.glob("*.md"):
                doc_id = doc.stem
                spec_docs.add(doc_id)

    table = Table(title="Spec Drift Report")
    table.add_column("Finding", style="bold")
    table.add_column("Type")
    table.add_column("Details")

    stale = 0
    orphan = 0
    unbound = 0

    for anchor, files in spec_anchors.items():
        if anchor not in spec_docs:
            table.add_row(anchor, "[red]ORPHAN[/]", f"Code references non-existent doc ({files[0]})")
            orphan += 1

    for doc_id in spec_docs:
        if doc_id not in spec_anchors:
            table.add_row(doc_id, "[yellow]UNBOUND[/]", "Doc exists but no code references it")
            unbound += 1

    if orphan == 0 and unbound == 0:
        console.print("[bold green]✅ No spec drift detected![/]")
    else:
        console.print(table)
        console.print(f"\n[yellow]Orphan: {orphan} | Unbound: {unbound}[/]")
        if orphan:
            console.print("[red]Fix orphans: update @spec anchors or create missing docs[/]")


@cli.command("pipeline-status")
def pipeline_status():
    """Show current pipeline state for the active story."""
    cwd = Path.cwd()
    state_file = cwd / ".pdlc" / "pipeline-state.yaml"

    if not state_file.exists():
        console.print("[yellow]No active pipeline. Run /pdlc-ship to start.[/]")
        return

    with open(state_file) as f:
        state = yaml.safe_load(f) or {}

    story_id = state.get("story_id", "unknown")
    stage = state.get("stage", "unknown")
    mode = state.get("mode", "unknown")
    last = state.get("last_completed", "none")
    failure = state.get("failure_reason", "")
    docs_approved = state.get("docs_approved", False)
    pr_id = state.get("pr_id", "")

    phase_labels = {
        "ready_for_phase2": ("Phase 2 — Develop", "Ready to start"),
        "phase_1.2": ("Phase 1 — Analyze", "Analysis done, generating docs"),
        "phase_1.2_review": ("Phase 1 — Review", "⏸️ BRD/ARD awaiting review"),
        "phase_2.2_review": ("Phase 2 — Review", "⏸️ EDR awaiting review"),
        "phase_2.3": ("Phase 2 — Develop", "Specifying requirements"),
        "phase_2.4": ("Phase 2 — Develop", "Planning"),
        "phase_2.5": ("Phase 2 — Develop", "Implementing"),
        "phase_3.1": ("Phase 3 — Test", "Generating tests"),
        "phase_3.2": ("Phase 3 — Quality", "Quality loop"),
        "phase_4.1": ("Phase 4 — Ship", "Running gates"),
        "phase_4.2": ("Phase 4 — Ship", "Creating PR"),
        "completed": ("Done", f"PR #{pr_id}" if pr_id else "Complete"),
    }

    phase, description = phase_labels.get(stage, ("Unknown", stage))
    if "_failed" in stage:
        phase = "FAILED"
        description = failure or stage

    status_icon = "🔴" if "_failed" in stage else "⏸️" if "_review" in stage else "✅" if stage == "completed" else "🔵"

    console.print(Panel.fit(
        f"Story: #{story_id}\n"
        f"Mode: {mode}\n"
        f"Phase: {phase}\n"
        f"Status: {status_icon} {description}\n"
        f"Last completed: {last}\n"
        f"Docs approved: {'✅' if docs_approved else '❌'}\n"
        f"{'Failure: ' + failure if failure else ''}",
        title="Pipeline Status",
    ))

    if "_review" in stage:
        console.print("\n[yellow]Action needed: Review docs, then run /pdlc-approve[/]")
    elif "_failed" in stage:
        console.print("\n[red]Action needed: Fix the issue, then re-run /pdlc-ship[/]")


@cli.command()
@click.option("--auto", "auto_discover", is_flag=True, help="Auto-discover repos from Azure DevOps")
def discover(auto_discover: bool):
    """Discover microservices from Azure DevOps repos."""
    config = load_config()
    if not config.azure_devops.pat:
        console.print("[red]Error: AZURE_DEVOPS_PAT not set.[/]")
        console.print("Set in .env file or run: export AZURE_DEVOPS_PAT=your_token")
        sys.exit(1)

    from pdlc.integrations.azure_devops import AzureDevOpsClient

    client = AzureDevOpsClient(config.azure_devops)
    repos = client.list_repos()

    table = Table(title="Discovered Repositories")
    table.add_column("Name", style="cyan")
    table.add_column("URL")
    table.add_column("Default Branch")

    services: list[ServiceInfo] = list(config.services)
    existing_names = {s.name for s in services}

    for repo in repos:
        table.add_row(repo["name"], repo["url"], repo["default_branch"])
        if auto_discover and repo["name"] not in existing_names:
            services.append(ServiceInfo(
                name=repo["name"],
                repo_url=repo["url"],
                tech="dotnet",
                description="Auto-discovered from Azure DevOps",
            ))

    console.print(table)

    if auto_discover:
        save_service_registry(services)
        console.print(f"\n[green]{len(services)} services in .pdlc/service-registry.yaml[/]")


@cli.command("add-service")
@click.option("--name", required=True, help="Service name")
@click.option("--repo-url", required=True, help="Git repo URL")
@click.option("--tech", default="dotnet", help="Tech stack")
@click.option("--description", default="", help="Service description")
@click.option("--local-path", default="", help="Local clone path")
def add_service(name: str, repo_url: str, tech: str, description: str, local_path: str):
    """Register a microservice in the service registry."""
    config = load_config()

    for svc in config.services:
        if svc.name == name:
            console.print(f"[yellow]'{name}' already registered. Updating.[/]")
            svc.repo_url = repo_url
            svc.tech = tech
            svc.description = description or svc.description
            if local_path:
                svc.local_path = local_path
            save_service_registry(config.services)
            return

    config.services.append(ServiceInfo(
        name=name, repo_url=repo_url, tech=tech,
        description=description, local_path=local_path,
    ))
    save_service_registry(config.services)
    console.print(f"[green]Registered '{name}'[/]")


@cli.command()
@click.option("--service", default="", help="Index a specific service (default: current repo)")
@click.option("--reindex", is_flag=True, help="Drop and rebuild index")
def index(service: str, reindex: bool):
    """Index repository code into ChromaDB for RAG context retrieval.

    Requires: pip install pdlc-ai[rag] and Ollama running locally.
    """
    try:
        from pdlc.rag.indexer import index_repo, reindex_repo
    except ImportError:
        console.print("[red]RAG dependencies not installed.[/]")
        console.print("Install with: pip install pdlc-ai[rag]")
        console.print("Also requires Ollama running locally.")
        sys.exit(1)

    config = load_config()

    if service:
        svc = get_service(config, service)
        if not svc:
            console.print(f"[red]Service '{service}' not in registry.[/]")
            sys.exit(1)
        repo_dir = svc.local_path or "."
        collection = svc.name
    else:
        repo_dir = "."
        collection = Path.cwd().name

    try:
        with console.status(f"Indexing {collection}..."):
            fn = reindex_repo if reindex else index_repo
            fn(repo_dir, config.index_dir, collection, config.llm)
        console.print(f"[green]Indexed '{collection}' -> {config.index_dir}[/]")
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/]")
        sys.exit(1)


@cli.command("open-service")
@click.argument("service_name")
@click.option("--base-dir", default="", help="Base directory for cloning repos")
@click.option("--story-id", default="", help="Azure DevOps story ID")
@click.option("--task-id", default="", help="Azure DevOps task ID")
@click.option("--automate", is_flag=True, help="Mark for automated pipeline mode")
def open_service(
    service_name: str, base_dir: str, story_id: str, task_id: str, automate: bool,
):
    """Clone (if needed), set up PDLC, copy specs, and open a service repo."""
    config = load_config()
    svc = get_service(config, service_name)
    if not svc:
        console.print(f"[red]Service '{service_name}' not in registry.[/]")
        console.print("Run `pdlc discover --auto` or `pdlc add-service` first.")
        sys.exit(1)

    repos_dir = Path(base_dir or config.repos_base_dir).expanduser().resolve()
    repos_dir.mkdir(parents=True, exist_ok=True)
    repo_path = repos_dir / svc.name

    if not repo_path.exists():
        console.print(f"[cyan]Cloning {svc.name}...[/]")
        try:
            subprocess.run(
                ["git", "clone", svc.repo_url, str(repo_path)],
                check=True, capture_output=True, text=True,
            )
            console.print(f"[green]Cloned to {repo_path}[/]")
        except subprocess.CalledProcessError as e:
            console.print(f"[red]Clone failed: {e.stderr}[/]")
            sys.exit(1)
    else:
        console.print(f"[dim]Already cloned at {repo_path}[/]")
        subprocess.run(["git", "pull"], cwd=repo_path, capture_output=True)

    svc.local_path = str(repo_path)
    save_service_registry(config.services)

    console.print(f"[cyan]Setting up PDLC in {svc.name}...[/]")
    _install_prompts(repo_path)
    _install_mcp_config(repo_path)

    orch_pdlc = Path.cwd() / ".pdlc"
    svc_pdlc = repo_path / ".pdlc"
    svc_pdlc.mkdir(exist_ok=True)
    for subdir in ["scans", "index", "docs"]:
        (svc_pdlc / subdir).mkdir(exist_ok=True)

    for ctx_file in ["service-registry.yaml", "config.yaml", "guardrails.yaml"]:
        src = orch_pdlc / ctx_file
        if src.exists():
            shutil.copy2(src, svc_pdlc / ctx_file)

    copied_specs = 0
    if story_id:
        orch_story_dir = Path.cwd() / "specs" / "stories" / story_id
        svc_story_dir = repo_path / "specs" / "stories" / story_id
        if orch_story_dir.exists():
            svc_story_dir.mkdir(parents=True, exist_ok=True)
            for spec_file in orch_story_dir.glob("*.md"):
                name_lower = spec_file.name.lower()
                if name_lower.startswith(("brd", "ard")):
                    shutil.copy2(spec_file, svc_story_dir / spec_file.name)
                    copied_specs += 1
    if copied_specs:
        console.print(f"[green]Copied {copied_specs} spec files (BRD + ARD) to specs/stories/{story_id}/[/]")
        console.print("[dim]EDR will be generated after indexing the service code[/]")

    pipeline_state = {
        "story_id": story_id,
        "task_id": task_id,
        "service_name": service_name,
        "mode": "automated" if automate else "manual",
        "orchestration_repo": str(Path.cwd()),
        "stage": "ready_for_phase2",
        "docs_approved": False,
        "brd_approved": False,
        "ard_approved": False,
        "edr_approved": False,
    }
    with open(svc_pdlc / "pipeline-state.yaml", "w") as f:
        yaml.dump(pipeline_state, f, default_flow_style=False)

    sln_files = list(repo_path.glob("*.sln"))
    target = str(sln_files[0]) if sln_files else str(repo_path)

    console.print(f"[cyan]Opening in Visual Studio...[/]")
    import platform
    if platform.system() == "Windows":
        subprocess.Popen(["start", "devenv", target], shell=True)
    elif platform.system() == "Darwin":
        subprocess.Popen(["open", target])
    else:
        subprocess.Popen(["code", target])

    story_arg = f"Story #{story_id}" if story_id else ""
    console.print(Panel.fit(
        f"[bold green]{svc.name} is ready![/]\n\n"
        f"Path: {repo_path}\n"
        f"Prompts: .github/prompts/ installed\n"
        f"MCP: .mcp.json configured\n"
        f"Specs: BRD + ARD copied (EDR generated after indexing)\n\n"
        f"[yellow]In Copilot Chat, type / to see pdlc commands[/]",
        title=f"Service: {svc.name}",
    ))


@cli.command()
def status():
    """Show PDLC configuration and status."""
    config = load_config()

    cwd = Path.cwd()
    prompts_dir = cwd / ".github" / "prompts"
    prompt_count = len(list(prompts_dir.glob("pdlc-*.prompt.md"))) if prompts_dir.exists() else 0

    console.print(Panel.fit(
        f"[bold]Project:[/] {config.project_name}\n"
        f"[bold]Mode:[/] {config.mode}\n"
        f"[bold]Azure DevOps:[/] {config.azure_devops.org_url or 'Not configured'}\n"
        f"[bold]SonarQube:[/] {config.scans.sonarqube_url or 'Not configured'}\n"
        f"[bold]BlackDuck:[/] {config.scans.blackduck_url or 'Not configured'}\n"
        f"[bold]Prompts:[/] {prompt_count} in .github/prompts/\n"
        f"[bold]Services:[/] {len(config.services)} registered",
        title="PDLC Status",
    ))

    if config.services:
        table = Table(title="Service Registry")
        table.add_column("Service", style="cyan")
        table.add_column("Tech")
        table.add_column("Description")
        for svc in config.services:
            table.add_row(svc.name, svc.tech, svc.description[:60])
        console.print(table)

    state_file = cwd / ".pdlc" / "pipeline-state.yaml"
    if state_file.exists():
        with open(state_file) as f:
            state = yaml.safe_load(f) or {}
        console.print(f"\n[bold]Active Pipeline:[/] Story #{state.get('story_id', '?')} — {state.get('stage', '?')}")

    console.print("\n[bold]Commands:[/]")
    _print_commands()


def _print_commands():
    console.print("\n  [bold green]Automated (story → PR):[/]")
    console.print('  /pdlc-ship      — Full pipeline: "Story #123 --automate yes"')
    console.print("\n  [bold cyan]Phase 1 — Analyze & Design (stops for review):[/]")
    console.print("  /pdlc-analyze   — Identify affected services")
    console.print("  /pdlc-tasks     — Create tasks in Azure DevOps + open service")
    console.print("  /pdlc-wiki      — Generate BRD/ARD/EDR drafts (per-story)")
    console.print("  /pdlc-approve   — Review + approve docs → unlocks coding")
    console.print("  /pdlc-guardrails — Define coding rules and patterns")
    console.print("\n  [bold cyan]Phase 2 — Develop:[/]")
    console.print("  /pdlc-specify   — Define requirements from BRD")
    console.print("  /pdlc-plan      — Technical plan with guardrails")
    console.print("  /pdlc-implement — Generate code with spec anchors")
    console.print("\n  [bold cyan]Phase 3 — Test & Quality:[/]")
    console.print("  /pdlc-test      — Generate tests from BRD criteria")
    console.print("  /pdlc-review    — AI code review + auto-fix")
    console.print("  /pdlc-loop      — Full quality loop (review + scans + drift)")
    console.print("  /pdlc-verify    — Check spec drift")
    console.print("  /pdlc-pr        — Create PR (checks all gates)")
    console.print("\n  [bold cyan]Utilities:[/]")
    console.print("  /pdlc-scan      — Run SonarQube + BlackDuck")
    console.print("  /pdlc-fix       — Auto-fix scan findings")
    console.print("  /pdlc-index     — Index code for RAG (needs Ollama)")
    console.print("  /pdlc-patterns  — Extract coding patterns")
    console.print("  /pdlc-docs      — Generate code documentation")
    console.print("  /pdlc-onboard   — New developer onboarding guide")
    console.print("  /pdlc-registry  — View/update service registry")


if __name__ == "__main__":
    cli()
