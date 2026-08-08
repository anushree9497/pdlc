"""Configuration management for PDLC CLI."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


PDLC_DIR = ".pdlc"
CONFIG_FILE = "config.yaml"
REGISTRY_FILE = "service-registry.yaml"
GUARDRAILS_FILE = "guardrails.yaml"


class LlmConfig(BaseModel):
    reasoning_model: str = "llama3:8b"
    code_model: str = "deepseek-coder-v2:16b"
    embed_model: str = "nomic-embed-text"
    ollama_host: str = "http://localhost:11434"
    request_timeout: int = 300


class AzureDevOpsConfig(BaseModel):
    org_url: str = ""
    project: str = ""
    pat: str = ""


class ScanConfig(BaseModel):
    sonarqube_url: str = ""
    sonarqube_token: str = ""
    blackduck_url: str = ""
    blackduck_token: str = ""
    max_fix_iterations: int = 3


class ServiceInfo(BaseModel):
    name: str
    repo_url: str
    tech: str
    description: str = ""
    framework: str = ""
    patterns: dict[str, str] = Field(default_factory=dict)
    exposes: list[str] = Field(default_factory=list)
    consumes: list[str] = Field(default_factory=list)
    database: str = ""
    local_path: str = ""


class PdlcConfig(BaseModel):
    mode: str = "microservices"  # "microservices" or "standalone"
    project_name: str = ""
    ide: str = "visual-studio"  # "visual-studio" or "vscode"
    llm: LlmConfig = Field(default_factory=LlmConfig)
    azure_devops: AzureDevOpsConfig = Field(default_factory=AzureDevOpsConfig)
    scans: ScanConfig = Field(default_factory=ScanConfig)
    services: list[ServiceInfo] = Field(default_factory=list)
    repos_base_dir: str = "~/pdlc-repos"
    index_dir: str = ".pdlc/index"


class EnvSettings(BaseSettings):
    """Reads from environment variables — overrides YAML config."""

    azure_devops_org: str = ""
    azure_devops_project: str = ""
    azure_devops_pat: str = ""
    ollama_host: str = "http://localhost:11434"
    pdlc_code_model: str = "deepseek-coder-v2:16b"
    pdlc_reasoning_model: str = "llama3:8b"
    pdlc_embed_model: str = "nomic-embed-text"
    sonarqube_url: str = ""
    sonarqube_token: str = ""
    blackduck_url: str = ""
    blackduck_token: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


def find_pdlc_root() -> Path | None:
    """Walk up from cwd to find the nearest .pdlc directory."""
    current = Path.cwd()
    for parent in [current, *current.parents]:
        if (parent / PDLC_DIR).is_dir():
            return parent
    return None


def load_config() -> PdlcConfig:
    """Load configuration from .pdlc/config.yaml merged with env vars."""
    root = find_pdlc_root()
    config = PdlcConfig()

    if root:
        config_path = root / PDLC_DIR / CONFIG_FILE
        if config_path.exists():
            with open(config_path) as f:
                data = yaml.safe_load(f) or {}
            config = PdlcConfig(**data)

        registry_path = root / PDLC_DIR / REGISTRY_FILE
        if registry_path.exists():
            with open(registry_path) as f:
                registry_data = yaml.safe_load(f) or {}
            services_raw = registry_data.get("services", {})
            config.services = [
                ServiceInfo(name=name, **info)
                for name, info in services_raw.items()
            ]

    env = EnvSettings()
    if env.azure_devops_org:
        config.azure_devops.org_url = env.azure_devops_org
    if env.azure_devops_project:
        config.azure_devops.project = env.azure_devops_project
    if env.azure_devops_pat:
        config.azure_devops.pat = env.azure_devops_pat
    if env.ollama_host:
        config.llm.ollama_host = env.ollama_host
    if env.pdlc_code_model:
        config.llm.code_model = env.pdlc_code_model
    if env.pdlc_reasoning_model:
        config.llm.reasoning_model = env.pdlc_reasoning_model
    if env.pdlc_embed_model:
        config.llm.embed_model = env.pdlc_embed_model
    if env.sonarqube_url:
        config.scans.sonarqube_url = env.sonarqube_url
    if env.sonarqube_token:
        config.scans.sonarqube_token = env.sonarqube_token
    if env.blackduck_url:
        config.scans.blackduck_url = env.blackduck_url
    if env.blackduck_token:
        config.scans.blackduck_token = env.blackduck_token

    return config


def save_config(config: PdlcConfig, root: Path | None = None) -> None:
    """Save configuration to .pdlc/config.yaml."""
    root = root or find_pdlc_root() or Path.cwd()
    pdlc_dir = root / PDLC_DIR
    pdlc_dir.mkdir(exist_ok=True)

    config_data = config.model_dump(exclude={"services"})
    with open(pdlc_dir / CONFIG_FILE, "w") as f:
        yaml.dump(config_data, f, default_flow_style=False, sort_keys=False)


def save_service_registry(services: list[ServiceInfo], root: Path | None = None) -> None:
    """Save the service registry to .pdlc/service-registry.yaml."""
    root = root or find_pdlc_root() or Path.cwd()
    pdlc_dir = root / PDLC_DIR
    pdlc_dir.mkdir(exist_ok=True)

    registry = {
        "services": {
            svc.name: svc.model_dump(exclude={"name"})
            for svc in services
        }
    }
    with open(pdlc_dir / REGISTRY_FILE, "w") as f:
        yaml.dump(registry, f, default_flow_style=False, sort_keys=False)


def get_service(config: PdlcConfig, name: str) -> ServiceInfo | None:
    """Look up a service by name."""
    for svc in config.services:
        if svc.name == name:
            return svc
    return None
