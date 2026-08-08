"""PDLC CLI — Setup and management for SpecLoom + spec-kit-plus + MCP servers.

The AI-driven development happens via:
  - SpecLoom for structured specs, BRD/ARD/EDR, drift detection, CI gates
  - /sp.pdlc-* slash commands in Copilot Chat
  - Azure DevOps MCP (already connected by user)
  - pdlc-scans MCP server (SonarQube + BlackDuck)
  - pdlc-rag MCP server (code indexing + search)

This CLI handles one-time initialization, service discovery, and indexing.
"""

from __future__ import annotations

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
COMMANDS_DIR = TEMPLATES_DIR / "commands"


@click.group()
@click.version_option(version="0.5.0", prog_name="pdlc")
def cli():
    """AI-PDLC: SpecLoom + spec-kit-plus + MCP servers for .NET microservices."""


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
    """Initialize PDLC in the current directory.

    Creates .pdlc/ config and copies custom /sp.pdlc-* commands
    into the project's .specify/templates/commands/ directory.
    """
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

    _install_commands(cwd)
    _install_mcp_config(cwd)
    _init_specloom(cwd)

    console.print(Panel.fit(
        f"[bold green]PDLC initialized![/]\n\n"
        f"Project: {project}\n"
        f"Mode: {mode}\n"
        f"Config: .pdlc/config.yaml\n"
        f"Registry: .pdlc/service-registry.yaml\n"
        f"Commands: 17 slash commands in .specify/templates/commands/\n"
        f"MCP config: .mcp.json\n"
        f"SpecLoom: specs/ (BRD/ARD/EDR source of truth)\n\n"
        f"[yellow]Tools configured:[/]\n"
        f"  SpecLoom     — specs, BRD/ARD/EDR, drift detection\n"
        f"  azure-devops — already connected (your existing MCP)\n"
        f"  pdlc-scans   — SonarQube + BlackDuck\n"
        f"  pdlc-rag     — code indexing + RAG search\n\n"
        f"[yellow]Next steps:[/]\n"
        f"1. Discover: pdlc discover --auto\n"
        f"2. Open Copilot Chat in Agent mode\n"
        f"3. Enable pdlc-scans and pdlc-rag in the tool picker\n"
        f"4. Use /sp.pdlc-analyze to start",
        title="PDLC",
    ))


def _init_specloom(target_root: Path) -> None:
    """Initialize SpecLoom in the project for structured specs and drift detection."""
    if shutil.which("specloom") is None:
        console.print(
            "[yellow]SpecLoom not installed. Run: npm install -g specloom[/]\n"
            "[yellow]SpecLoom provides structured BRD/ARD/EDR, drift detection, and CI gates.[/]"
        )
        return

    specs_dir = target_root / "specs"
    if specs_dir.exists():
        console.print("[dim]SpecLoom already initialized (specs/ exists)[/]")
        return

    try:
        subprocess.run(
            ["specloom", "init"],
            cwd=target_root,
            check=True,
            capture_output=True,
            text=True,
        )
        # Adapt protocol files for Copilot
        subprocess.run(
            ["specloom", "adapt", "all"],
            cwd=target_root,
            check=True,
            capture_output=True,
            text=True,
        )
        console.print("[green]SpecLoom initialized — specs/, protocol files, ship command[/]")
    except subprocess.CalledProcessError as e:
        console.print(f"[yellow]SpecLoom init warning: {e.stderr or e.stdout}[/]")
    except FileNotFoundError:
        console.print("[yellow]SpecLoom not found. Install: npm install -g specloom[/]")


def _install_commands(target_root: Path) -> int:
    """Copy /sp.pdlc-* command files into the target project."""
    target_dir = target_root / ".specify" / "templates" / "commands"
    target_dir.mkdir(parents=True, exist_ok=True)

    if not COMMANDS_DIR.exists():
        console.print("[yellow]Warning: PDLC commands source not found. Skipping command install.[/]")
        return 0

    count = 0
    for cmd_file in COMMANDS_DIR.glob("pdlc-*.md"):
        dest = target_dir / cmd_file.name
        shutil.copy2(cmd_file, dest)
        count += 1

    if count:
        console.print(f"[green]Installed {count} custom /sp.pdlc-* commands[/]")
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


@cli.command()
def setup():
    """One-command setup: install all PDLC dependencies.

    Installs spec-kit-plus, SpecLoom, and pulls the Ollama embedding model.
    Run this once on a new machine.
    """
    steps = [
        ("spec-kit-plus", ["pip", "install", "specifyplus"], "pip"),
        ("SpecLoom", ["npm", "install", "-g", "specloom"], "npm"),
        ("Open Code Review", ["npm", "install", "-g", "@alibaba-group/open-code-review"], "npm"),
        ("Ollama embed model", ["ollama", "pull", "nomic-embed-text"], "ollama"),
    ]

    results: list[tuple[str, bool, str]] = []
    for name, cmd, required_bin in steps:
        if shutil.which(required_bin) is None:
            msg = f"{required_bin} not found — install it first"
            console.print(f"  [yellow]⚠ {name}: {msg}[/]")
            results.append((name, False, msg))
            continue

        console.print(f"  Installing {name}...")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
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


@cli.command("install-commands")
@click.argument("target_dir", default=".")
def install_commands(target_dir: str):
    """Copy PDLC slash commands into a service repo's .specify/templates/commands/.

    Run this inside each microservice repo so Copilot can use /sp.pdlc-* commands there.
    """
    target = Path(target_dir).resolve()
    count = _install_commands(target)
    if count:
        console.print(f"\n[bold]Available commands in Copilot Chat:[/]")
        _print_commands()
    else:
        console.print("[red]No commands installed.[/]")


@cli.command()
@click.option("--auto", "auto_discover", is_flag=True, help="Auto-discover repos from Azure DevOps")
def discover(auto_discover: bool):
    """Discover microservices from Azure DevOps repos."""
    config = load_config()
    if not config.azure_devops.pat:
        console.print("[red]Error: AZURE_DEVOPS_PAT not set.[/]")
        console.print("Run: export AZURE_DEVOPS_PAT=your_token")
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
        console.print("[yellow]Edit the registry to add descriptions, APIs, and patterns.[/]")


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
    """Index repository code into ChromaDB for RAG context retrieval."""
    config = load_config()

    if service:
        from pdlc.config import get_service
        svc = get_service(config, service)
        if not svc:
            console.print(f"[red]Service '{service}' not in registry.[/]")
            sys.exit(1)
        repo_dir = svc.local_path or "."
        collection = svc.name
    else:
        repo_dir = "."
        collection = Path.cwd().name

    from pdlc.rag.indexer import index_repo, reindex_repo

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
@click.option("--base-dir", default="", help="Base directory for cloning repos (default: from config)")
@click.option("--story-id", default="", help="Azure DevOps story ID (for pipeline state)")
@click.option("--task-id", default="", help="Azure DevOps task ID (for pipeline state)")
@click.option("--automate", is_flag=True, help="Mark service for automated pipeline mode")
def open_service(
    service_name: str, base_dir: str, story_id: str, task_id: str, automate: bool,
):
    """Clone (if needed), set up PDLC, copy specs, and open a service repo in Visual Studio.

    Sets up everything a service repo needs to run /sp.pdlc-ship --continue:
    - PDLC slash commands + MCP config + SpecLoom
    - BRD/ARD/EDR specs from orchestration repo
    - Service registry and coding patterns
    - Pipeline state (story ID, task ID, mode)
    """
    config = load_config()
    svc = get_service(config, service_name)
    if not svc:
        console.print(f"[red]Service '{service_name}' not in registry.[/]")
        console.print("Run `pdlc discover --auto` or `pdlc add-service` first.")
        sys.exit(1)

    repos_dir = Path(base_dir or config.repos_base_dir).expanduser().resolve()
    repos_dir.mkdir(parents=True, exist_ok=True)
    repo_path = repos_dir / svc.name

    # Clone if not already present
    if not repo_path.exists():
        console.print(f"[cyan]Cloning {svc.name}...[/]")
        try:
            subprocess.run(
                ["git", "clone", svc.repo_url, str(repo_path)],
                check=True,
                capture_output=True,
                text=True,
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

    # Install PDLC commands + MCP config + SpecLoom
    console.print(f"[cyan]Setting up PDLC in {svc.name}...[/]")
    _install_commands(repo_path)
    _install_mcp_config(repo_path)
    _init_specloom(repo_path)

    # Copy orchestration context
    orch_pdlc = Path.cwd() / ".pdlc"
    svc_pdlc = repo_path / ".pdlc"
    svc_pdlc.mkdir(exist_ok=True)
    for subdir in ["scans", "index", "docs"]:
        (svc_pdlc / subdir).mkdir(exist_ok=True)

    # Copy config and registry (NOT patterns — those come from the service's own code)
    for ctx_file in ["service-registry.yaml", "config.yaml"]:
        src = orch_pdlc / ctx_file
        if src.exists():
            shutil.copy2(src, svc_pdlc / ctx_file)

    # Copy BRD + ARD from orchestration story folder (NOT EDR — generated after seeing service code)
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

    # Save pipeline state for /sp.pdlc-ship --continue
    pipeline_state = {
        "story_id": story_id,
        "task_id": task_id,
        "service_name": service_name,
        "mode": "automated" if automate else "manual",
        "orchestration_repo": str(Path.cwd()),
        "stage": "ready_for_phase2",
    }
    with open(svc_pdlc / "pipeline-state.yaml", "w") as f:
        yaml.dump(pipeline_state, f, default_flow_style=False)

    # Open in Visual Studio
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
    next_cmd = (
        f'/sp.pdlc-ship {story_arg} --automate yes'
        if automate
        else '/sp.pdlc-index'
    )
    console.print(Panel.fit(
        f"[bold green]{svc.name} is ready![/]\n\n"
        f"Path: {repo_path}\n"
        f"Commands: {len(list((repo_path / '.specify' / 'templates' / 'commands').glob('pdlc-*.md')))} installed\n"
        f"MCP: .mcp.json configured\n"
        f"SpecLoom: {'specs/ exists' if svc_specs.exists() else 'initialized'}\n"
        f"Specs: BRD + ARD copied (EDR generated after indexing)\n"
        f"Patterns: extracted from this service's code (Phase 2.1)\n"
        f"Pipeline: {'automated' if automate else 'manual'}\n\n"
        f"[yellow]Open in Visual Studio, then in Copilot Chat:[/]\n"
        f"  {next_cmd}",
        title=f"Service: {svc.name}",
    ))


@cli.command()
def status():
    """Show PDLC configuration and status."""
    config = load_config()

    console.print(Panel.fit(
        f"[bold]Project:[/] {config.project_name}\n"
        f"[bold]Mode:[/] {config.mode}\n"
        f"[bold]Azure DevOps:[/] {config.azure_devops.org_url or 'Not configured'}\n"
        f"[bold]PAT:[/] {'Set' if config.azure_devops.pat else '[red]Not set[/]'}\n"
        f"[bold]SonarQube:[/] {config.scans.sonarqube_url or 'Not configured'}\n"
        f"[bold]BlackDuck:[/] {config.scans.blackduck_url or 'Not configured'}\n"
        f"[bold]Ollama:[/] {config.llm.ollama_host}\n"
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

    console.print("\n[bold]Slash Commands:[/]")
    _print_commands()


def _print_commands():
    console.print("\n  [bold green]Automated (story → PR in one command):[/]")
    console.print('  /sp.pdlc-ship      — Full pipeline: "Story #123 --automate yes"')
    console.print("\n  [bold cyan]Manual — Phase 1 (Analyze & Design — stops for review):[/]")
    console.print("  /sp.pdlc-analyze   — Identify affected services + start feature flow")
    console.print("  /sp.pdlc-tasks     — Create tasks in Azure DevOps + clone/open service")
    console.print("  /sp.pdlc-wiki      — Generate BRD/ARD/EDR drafts (per-story)")
    console.print("  /sp.pdlc-approve   — Review + approve docs → unlocks coding pipeline")
    console.print("\n  [bold cyan]Manual — Phase 2 (Develop):[/]")
    console.print("  /sp.pdlc-specify   — Define requirements (reads BRD, applies guardrails)")
    console.print("  /sp.pdlc-plan      — Technical plan (enforces ARD/EDR constraints)")
    console.print("  /sp.pdlc-implement — Generate code (follows patterns + adds spec anchors)")
    console.print("\n  [bold cyan]Manual — Phase 3 (Test, Review, Quality & Ship):[/]")
    console.print("  /sp.pdlc-test      — Generate tests from BRD criteria + EDR edge cases")
    console.print("  /sp.pdlc-review    — AI code review (Open Code Review) + auto-fix")
    console.print("  /sp.pdlc-loop      — Full quality loop (AI review + scans + drift)")
    console.print("  /sp.pdlc-verify    — Check spec drift (specloom verify)")
    console.print("  /sp.pdlc-pr        — Create PR (blocks if 7 gates fail)")
    console.print("\n  [bold cyan]Utilities:[/]")
    console.print("  /sp.pdlc-scan      — Run SonarQube + BlackDuck")
    console.print("  /sp.pdlc-fix       — Auto-fix scan findings")
    console.print("  /sp.pdlc-index     — Index code for RAG")
    console.print("  /sp.pdlc-patterns  — Extract coding patterns as guardrails")
    console.print("  /sp.pdlc-docs      — Generate code documentation")
    console.print("  /sp.pdlc-onboard   — New developer onboarding guide")
    console.print("  /sp.pdlc-registry  — View/update service registry")


if __name__ == "__main__":
    cli()
