"""Azure DevOps integration: Boards (work items), Wiki, and Git repos."""

from __future__ import annotations

import logging
from typing import Any

from azure.devops.connection import Connection
from azure.devops.v7_1.work_item_tracking.models import JsonPatchOperation, Wiql
from msrest.authentication import BasicAuthentication

from pdlc.config import AzureDevOpsConfig

logger = logging.getLogger(__name__)


class AzureDevOpsClient:
    """Client for Azure DevOps Boards, Wiki, and Git APIs."""

    def __init__(self, config: AzureDevOpsConfig):
        self.org_url = config.org_url
        self.project = config.project
        credentials = BasicAuthentication("", config.pat)
        self._conn = Connection(base_url=config.org_url, creds=credentials)
        self._wit = self._conn.clients.get_work_item_tracking_client()
        self._git = self._conn.clients.get_git_client()

    # ── Work Items ──────────────────────────────────────────────

    def get_story(self, story_id: int) -> dict[str, Any]:
        """Fetch a user story / work item by ID."""
        item = self._wit.get_work_item(story_id, expand="All")
        fields = item.fields
        return {
            "id": item.id,
            "title": fields.get("System.Title", ""),
            "description": fields.get("System.Description", ""),
            "acceptance_criteria": fields.get(
                "Microsoft.VSTS.Common.AcceptanceCriteria", ""
            ),
            "state": fields.get("System.State", ""),
            "type": fields.get("System.WorkItemType", ""),
            "area_path": fields.get("System.AreaPath", ""),
            "tags": fields.get("System.Tags", ""),
            "url": item.url,
        }

    def create_subtask(
        self, parent_id: int, title: str, description: str
    ) -> dict[str, Any]:
        """Create a Task linked to a parent work item."""
        patch = [
            JsonPatchOperation(
                op="add", path="/fields/System.Title", value=title
            ),
            JsonPatchOperation(
                op="add",
                path="/fields/System.Description",
                value=description,
            ),
            JsonPatchOperation(
                op="add",
                path="/relations/-",
                value={
                    "rel": "System.LinkTypes.Hierarchy-Reverse",
                    "url": (
                        f"{self.org_url}/{self.project}"
                        f"/_apis/wit/workItems/{parent_id}"
                    ),
                },
            ),
        ]
        item = self._wit.create_work_item(
            document=patch, project=self.project, type="Task"
        )
        logger.info("Created sub-task #%s: %s", item.id, title)
        return {"id": item.id, "title": title, "url": item.url}

    def update_work_item_state(self, item_id: int, state: str) -> None:
        """Update the state of a work item (e.g. Active, Closed)."""
        patch = [
            JsonPatchOperation(
                op="add", path="/fields/System.State", value=state
            ),
        ]
        self._wit.update_work_item(
            document=patch, id=item_id, project=self.project
        )

    def add_comment(self, item_id: int, text: str) -> None:
        """Add a discussion comment to a work item."""
        patch = [
            JsonPatchOperation(
                op="add", path="/fields/System.History", value=text
            ),
        ]
        self._wit.update_work_item(
            document=patch, id=item_id, project=self.project
        )

    # ── Wiki ────────────────────────────────────────────────────

    def upsert_wiki_page(
        self, wiki_name: str, page_path: str, content: str
    ) -> dict[str, Any]:
        """Create or update a Wiki page."""
        wiki_client = self._conn.clients_v7_1.get_wiki_client()
        from azure.devops.v7_1.wiki.models import WikiPageCreateOrUpdateParameters

        params = WikiPageCreateOrUpdateParameters(content=content)
        try:
            result = wiki_client.create_or_update_page(
                parameters=params,
                project=self.project,
                wiki_identifier=wiki_name,
                path=page_path,
                version=None,
            )
            logger.info("Wiki page upserted: %s/%s", wiki_name, page_path)
            return {"path": page_path, "url": getattr(result, "remote_url", "")}
        except Exception as exc:
            logger.error("Failed to upsert wiki page %s: %s", page_path, exc)
            raise

    # ── Git / Pull Requests ─────────────────────────────────────

    def list_repos(self) -> list[dict[str, str]]:
        """List all Git repos in the project."""
        repos = self._git.get_repositories(project=self.project)
        return [
            {
                "name": r.name,
                "url": r.remote_url,
                "default_branch": r.default_branch,
            }
            for r in repos
        ]

    def create_pull_request(
        self,
        repo_name: str,
        source_branch: str,
        target_branch: str,
        title: str,
        description: str,
        work_item_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        """Create a pull request in an Azure DevOps Git repo."""
        from azure.devops.v7_1.git.models import (
            GitPullRequest,
            ResourceRef,
        )

        source = (
            source_branch
            if source_branch.startswith("refs/")
            else f"refs/heads/{source_branch}"
        )
        target = (
            target_branch
            if target_branch.startswith("refs/")
            else f"refs/heads/{target_branch}"
        )

        pr = GitPullRequest(
            source_ref_name=source,
            target_ref_name=target,
            title=title,
            description=description,
        )
        if work_item_ids:
            pr.work_item_refs = [
                ResourceRef(id=str(wid)) for wid in work_item_ids
            ]

        result = self._git.create_pull_request(
            git_pull_request_to_create=pr,
            repository_id=repo_name,
            project=self.project,
        )
        pr_url = (
            f"{self.org_url}/{self.project}/_git/{repo_name}"
            f"/pullrequest/{result.pull_request_id}"
        )
        logger.info("PR created: %s", pr_url)
        return {
            "id": result.pull_request_id,
            "url": pr_url,
            "title": title,
        }
