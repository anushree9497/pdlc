"""IDE integration — open repos and files in Visual Studio or VS Code."""

from __future__ import annotations

import logging
import platform
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


IDE_VSCODE = "vscode"
IDE_VISUAL_STUDIO = "visual-studio"


def _find_solution_file(repo_path: Path) -> Path | None:
    """Find the .sln file in a repo (for Visual Studio)."""
    sln_files = list(repo_path.glob("*.sln"))
    if sln_files:
        return sln_files[0]
    sln_files = list(repo_path.rglob("*.sln"))
    if sln_files:
        return sln_files[0]
    return None


def _find_devenv() -> str | None:
    """Locate devenv.exe on Windows."""
    if platform.system() != "Windows":
        return None

    common_paths = [
        r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\Common7\IDE\devenv.exe",
        r"C:\Program Files\Microsoft Visual Studio\2022\Professional\Common7\IDE\devenv.exe",
        r"C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\devenv.exe",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2022\Enterprise\Common7\IDE\devenv.exe",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2022\Professional\Common7\IDE\devenv.exe",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2022\Community\Common7\IDE\devenv.exe",
    ]
    for path in common_paths:
        if Path(path).exists():
            return path

    # Try PATH
    import shutil
    return shutil.which("devenv")


def open_in_visual_studio(
    repo_path: str | Path,
    files: list[str] | None = None,
) -> None:
    """Open a solution/project in Visual Studio."""
    repo_path = Path(repo_path)
    sln = _find_solution_file(repo_path)

    if platform.system() == "Windows":
        devenv = _find_devenv()
        if devenv and sln:
            cmd = [devenv, str(sln)]
            if files:
                cmd.extend(str(repo_path / f) for f in files)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            logger.info("Opened Visual Studio: %s", sln)
        elif sln:
            # Fallback: use 'start' to open .sln with default handler
            subprocess.Popen(
                ["cmd", "/c", "start", "", str(sln)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info("Opened .sln with default handler: %s", sln)
        else:
            logger.warning("No .sln found in %s — opening folder instead", repo_path)
            subprocess.Popen(
                ["cmd", "/c", "start", "", str(repo_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    elif platform.system() == "Darwin":
        # macOS — Visual Studio for Mac is discontinued, fall back to VS Code
        # or open .sln if Rider/other IDE is available
        if sln:
            subprocess.Popen(
                ["open", str(sln)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info("Opened .sln with default handler: %s", sln)
        else:
            subprocess.Popen(
                ["open", str(repo_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    else:
        # Linux — try xdg-open
        target = str(sln) if sln else str(repo_path)
        subprocess.Popen(
            ["xdg-open", target],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def open_in_vscode(
    repo_path: str | Path,
    files: list[str] | None = None,
) -> None:
    """Open a folder in VS Code."""
    repo_path = Path(repo_path)
    subprocess.Popen(
        ["code", "--new-window", str(repo_path)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if files:
        for f in files:
            subprocess.Popen(
                ["code", "--goto", f"{repo_path / f}:1"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    logger.info("Opened VS Code: %s", repo_path)


def open_repo(
    repo_path: str | Path,
    files: list[str] | None = None,
    ide: str = IDE_VISUAL_STUDIO,
) -> None:
    """Open a repo in the configured IDE.

    Args:
        repo_path: Path to the repo
        files: Optional list of files to open
        ide: "visual-studio" or "vscode"
    """
    if ide == IDE_VISUAL_STUDIO:
        open_in_visual_studio(repo_path, files)
    else:
        open_in_vscode(repo_path, files)
