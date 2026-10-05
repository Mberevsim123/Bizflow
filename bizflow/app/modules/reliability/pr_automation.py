"""Reliability Agent PR automation workflow."""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from uuid import UUID

from app.common.utils import utc_now
from app.core.config import settings
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.modules.reliability.enums import ReliabilityAgentRunStatus, ReliabilityPRRunStatus
from app.modules.reliability.models import ReliabilityPRAutomationRun
from app.modules.reliability.repository import (
    ReliabilityAgentRunRepository,
    ReliabilityIncidentRepository,
    ReliabilityPRAutomationRunRepository,
)

logger = get_logger(__name__)

BRANCH_SAFE_RE = re.compile(r"^[A-Za-z0-9._/\-]+$")


@dataclass(frozen=True)
class CommandResult:
    command: list[str]
    cwd: str
    returncode: int
    stdout: str
    stderr: str


class SubprocessCommandRunner:
    """Small subprocess boundary that never invokes a shell."""

    def run(
        self,
        command: Sequence[str],
        *,
        cwd: Path,
        input_text: str | None = None,
        timeout: int = 300,
    ) -> CommandResult:
        completed = subprocess.run(
            list(command),
            cwd=str(cwd),
            input=input_text,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        return CommandResult(
            command=list(command),
            cwd=str(cwd),
            returncode=completed.returncode,
            stdout=completed.stdout[-4000:],
            stderr=completed.stderr[-4000:],
        )


class ReliabilityPRAutomationService:
    """Create review-ready draft PRs from validated Reliability Agent output."""

    def __init__(
        self,
        session,
        *,
        command_runner: SubprocessCommandRunner | None = None,
        repo_root: str | None = None,
        source_root: str | None = None,
        workspace_root: str | None = None,
        verification_commands: list[list[str]] | None = None,
        push_enabled: bool | None = None,
        open_enabled: bool | None = None,
    ) -> None:
        self._session = session
        self._incident_repo = ReliabilityIncidentRepository(session)
        self._agent_run_repo = ReliabilityAgentRunRepository(session)
        self._pr_run_repo = ReliabilityPRAutomationRunRepository(session)
        self._runner = command_runner or SubprocessCommandRunner()
        self._repo_root = self._resolve_repo_root(repo_root or settings.reliability_repo_root)
        self._source_root = self._resolve_source_root(source_root or settings.reliability_source_root)
        self._workspace_root = Path(workspace_root or settings.reliability_pr_workspace_root)
        self._verification_commands = verification_commands or self._default_verification_commands()
        self._push_enabled = settings.reliability_pr_push_enabled if push_enabled is None else push_enabled
        self._open_enabled = settings.reliability_pr_open_enabled if open_enabled is None else open_enabled

    @staticmethod
    def _resolve_repo_root(raw: str) -> Path:
        root = Path(raw).expanduser()
        if not root.is_absolute():
            root = (Path.cwd() / root).resolve()
            if not (root / ".git").exists() and (Path.cwd() / "bizflow").exists():
                root = (Path.cwd()).resolve()
        return root.resolve()

    def _resolve_source_root(self, raw: str) -> Path:
        root = Path(raw).expanduser()
        if not root.is_absolute():
            candidate = (Path.cwd() / root).resolve()
            if not (candidate / "app").exists() and (Path.cwd() / "bizflow").exists():
                candidate = (Path.cwd() / "bizflow" / root).resolve()
            return candidate
        return root.resolve()

    @staticmethod
    def _safe_id(value: UUID) -> str:
        return str(value).replace("-", "")[:12]

    @staticmethod
    def _validate_branch_name(branch_name: str) -> str:
        branch_name = branch_name.strip()
        if not branch_name or ".." in branch_name or branch_name.startswith(("-", "/")):
            raise ValidationError("Invalid branch name for PR automation.")
        if not BRANCH_SAFE_RE.match(branch_name):
            raise ValidationError("Invalid branch name for PR automation.")
        return branch_name

    def _default_branch_name(self, incident_id: UUID) -> str:
        return f"reliability/incident-{self._safe_id(incident_id)}"

    def _default_verification_commands(self) -> list[list[str]]:
        return [
            [sys.executable, "-m", "pytest", "-o", "addopts=''"],
        ]

    def _source_subdir(self) -> Path:
        try:
            return self._source_root.relative_to(self._repo_root)
        except ValueError:
            return Path(".")

    def _run_or_raise(self, command: Sequence[str], *, cwd: Path, input_text: str | None = None, timeout: int = 300) -> CommandResult:
        result = self._runner.run(command, cwd=cwd, input_text=input_text, timeout=timeout)
        if result.returncode != 0:
            raise ValidationError(f"Command failed: {' '.join(command)}", details={"stderr": result.stderr})
        return result

    def _prepare_worktree(self, *, branch_name: str, base_branch: str) -> Path:
        self._workspace_root.mkdir(parents=True, exist_ok=True)
        worktree = Path(tempfile.mkdtemp(prefix="pr-", dir=str(self._workspace_root)))
        self._run_or_raise(
            ["git", "-C", str(self._repo_root), "worktree", "add", "-B", branch_name, str(worktree), base_branch],
            cwd=self._repo_root,
            timeout=120,
        )
        return worktree

    def _apply_patches(self, *, worktree: Path, patch_candidates: list[dict]) -> None:
        source_cwd = worktree / self._source_subdir()
        for patch in patch_candidates:
            diff = patch.get("unified_diff")
            if not isinstance(diff, str) or not diff.strip():
                continue
            self._run_or_raise(["git", "apply", "-p0", "--whitespace=nowarn", "-"], cwd=source_cwd, input_text=diff, timeout=120)

    def _verification(self, *, worktree: Path) -> list[dict]:
        results = []
        source_cwd = worktree / self._source_subdir()
        for command in self._verification_commands:
            result = self._runner.run(command, cwd=source_cwd, timeout=900)
            results.append(
                {
                    "command": result.command,
                    "cwd": result.cwd,
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "passed": result.returncode == 0,
                }
            )
        return results

    def _files_changed(self, *, worktree: Path) -> list[dict]:
        result = self._runner.run(
            ["git", "status", "--short", "--untracked-files=all"],
            cwd=worktree,
            timeout=60,
        )
        files = []
        for line in result.stdout.splitlines():
            if len(line) < 4:
                continue
            files.append({"status": line[:2].strip(), "path": line[3:].strip()})
        return files

    def _commit(self, *, worktree: Path, incident_title: str) -> str:
        self._run_or_raise(["git", "add", "-A"], cwd=worktree, timeout=120)
        self._run_or_raise(
            [
                "git",
                "-c",
                "user.name=BizFlow Reliability Agent",
                "-c",
                "user.email=reliability-agent@bizflow.local",
                "commit",
                "-m",
                f"Reliability remediation: {incident_title[:72]}",
            ],
            cwd=worktree,
            timeout=120,
        )
        result = self._run_or_raise(["git", "rev-parse", "HEAD"], cwd=worktree, timeout=60)
        return result.stdout.strip()

    def _pr_text(self, *, incident, agent_run, files_changed: list[dict], verification_results: list[dict]) -> tuple[str, str]:
        hypothesis = (agent_run.root_cause_hypotheses or [{}])[0]
        evidence = []
        for correlation in agent_run.source_correlations or []:
            evidence.append(f"- `{correlation.get('file_path')}` line {correlation.get('line_number')} from signal `{correlation.get('signal_id')}`")
        if not evidence:
            evidence.append("- No direct source correlation was available; patch remains draft and review-heavy.")
        tests = [
            f"- `{' '.join(item['command'])}`: {'passed' if item['passed'] else 'failed'}"
            for item in verification_results
        ]
        changed = [f"- `{item['path']}` ({item['status']})" for item in files_changed] or ["- No files changed"]
        risk = "Draft Reliability Agent patch. Human review remains required before merge or deployment."
        rollback = "Revert this PR commit or close the draft PR without merge; no production state is changed by this workflow."
        title = f"Reliability remediation: {incident.title[:180]}"
        body = "\n".join(
            [
                "## Incident",
                f"{incident.title}",
                "",
                "## Root Cause",
                str(hypothesis.get("hypothesis", "No confident root-cause hypothesis generated.")),
                "",
                "## Evidence",
                *evidence,
                "",
                "## Files Changed",
                *changed,
                "",
                "## Reason for Change",
                "Apply validated Reliability Agent candidate output for developer review.",
                "",
                "## Tests Executed",
                *tests,
                "",
                "## Results",
                "All configured verification commands passed." if all(item["passed"] for item in verification_results) else "One or more verification commands failed.",
                "",
                "## Risk",
                risk,
                "",
                "## Rollback Strategy",
                rollback,
                "",
                "Human review remains required.",
            ]
        )
        return title, body

    def _open_pr(self, *, worktree: Path, branch_name: str, base_branch: str, title: str, body: str) -> str | None:
        remote = settings.reliability_pr_remote
        if self._push_enabled:
            self._run_or_raise(["git", "push", "-u", remote, branch_name], cwd=worktree, timeout=300)
        if not self._open_enabled:
            return None
        result = self._run_or_raise(
            ["gh", "pr", "create", "--draft", "--base", base_branch, "--head", branch_name, "--title", title, "--body", body],
            cwd=worktree,
            timeout=120,
        )
        return result.stdout.strip().splitlines()[-1] if result.stdout.strip() else None

    async def prepare_pull_request(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        agent_run_id: UUID,
        actor_id: UUID | None,
        base_branch: str | None = None,
        branch_name: str | None = None,
        open_pr: bool = False,
    ) -> ReliabilityPRAutomationRun:
        incident = await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)
        agent_run = await self._agent_run_repo.get_by_id_or_raise(agent_run_id, organization_id)
        if agent_run.incident_id != incident_id:
            raise ValidationError("Reliability Agent run does not belong to the incident.")
        if agent_run.status != ReliabilityAgentRunStatus.COMPLETED:
            raise ValidationError("Reliability Agent run must be completed before PR automation.")
        if not agent_run.patch_candidates:
            raise ValidationError("Reliability Agent run has no patch candidates.")

        resolved_base = self._validate_branch_name(base_branch or settings.reliability_pr_base_branch)
        resolved_branch = self._validate_branch_name(branch_name or self._default_branch_name(incident_id))
        title, body = self._pr_text(incident=incident, agent_run=agent_run, files_changed=[], verification_results=[])
        run = await self._pr_run_repo.create(
            organization_id=organization_id,
            incident_id=incident_id,
            agent_run_id=agent_run_id,
            requested_by_user_id=actor_id,
            status=ReliabilityPRRunStatus.PREPARING,
            branch_name=resolved_branch,
            base_branch=resolved_base,
            pr_title=title,
            pr_body=body,
            files_changed=[],
            verification_results=[],
        )
        try:
            worktree = self._prepare_worktree(branch_name=resolved_branch, base_branch=resolved_base)
            self._apply_patches(worktree=worktree, patch_candidates=agent_run.patch_candidates)
            verification = self._verification(worktree=worktree)
            files_changed = self._files_changed(worktree=worktree)
            title, body = self._pr_text(
                incident=incident,
                agent_run=agent_run,
                files_changed=files_changed,
                verification_results=verification,
            )
            if not all(item["passed"] for item in verification):
                await self._pr_run_repo.update(
                    run,
                    status=ReliabilityPRRunStatus.VERIFICATION_FAILED,
                    worktree_path=str(worktree),
                    pr_title=title,
                    pr_body=body,
                    files_changed=files_changed,
                    verification_results=verification,
                    completed_at=utc_now(),
                )
                await self._session.commit()
                return run
            commit_sha = self._commit(worktree=worktree, incident_title=incident.title)
            pr_url = self._open_pr(
                worktree=worktree,
                branch_name=resolved_branch,
                base_branch=resolved_base,
                title=title,
                body=body,
            ) if open_pr else None
            await self._pr_run_repo.update(
                run,
                status=ReliabilityPRRunStatus.PR_OPENED if pr_url else ReliabilityPRRunStatus.PR_READY,
                worktree_path=str(worktree),
                commit_sha=commit_sha,
                pr_url=pr_url,
                pr_title=title,
                pr_body=body,
                files_changed=files_changed,
                verification_results=verification,
                completed_at=utc_now(),
                metadata_={
                    "human_review_required": True,
                    "open_pr_requested": open_pr,
                    "push_enabled": self._push_enabled,
                    "open_enabled": self._open_enabled,
                },
            )
            await self._session.commit()
            return run
        except Exception as exc:
            logger.exception("reliability_pr_automation_failed", incident_id=str(incident_id))
            await self._pr_run_repo.update(
                run,
                status=ReliabilityPRRunStatus.FAILED,
                error=str(exc),
                completed_at=utc_now(),
            )
            await self._session.commit()
            raise

    async def get_pr_run(self, run_id: UUID, organization_id: UUID) -> ReliabilityPRAutomationRun:
        return await self._pr_run_repo.get_by_id_or_raise(run_id, organization_id)

    async def get_pr_runs(
        self,
        *,
        incident_id: UUID,
        organization_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[ReliabilityPRAutomationRun], int]:
        await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)
        return await self._pr_run_repo.get_by_incident(
            organization_id=organization_id,
            incident_id=incident_id,
            limit=limit,
            offset=offset,
        )
