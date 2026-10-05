from __future__ import annotations

import subprocess
import sys
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.common.utils import utc_now
from app.modules.reliability.enums import (
    IncidentStatus,
    ReliabilityAgentRunStatus,
    ReliabilityPRRunStatus,
    ReliabilitySeverity,
)
from app.modules.reliability.pr_automation import ReliabilityPRAutomationService


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeIncidentRepository:
    def __init__(self, incident) -> None:
        self.incident = incident

    async def get_by_id_or_raise(self, incident_id: UUID, organization_id: UUID | None = None):
        assert self.incident.id == incident_id
        assert organization_id is None or self.incident.organization_id == organization_id
        return self.incident


class FakeAgentRunRepository:
    def __init__(self, run) -> None:
        self.run = run

    async def get_by_id_or_raise(self, run_id: UUID, organization_id: UUID | None = None):
        assert self.run.id == run_id
        assert organization_id is None or self.run.organization_id == organization_id
        return self.run


class FakePRRunRepository:
    def __init__(self) -> None:
        self.runs = []

    async def create(self, **kwargs):
        run = SimpleNamespace(id=uuid4(), created_at=utc_now(), completed_at=None, **kwargs)
        self.runs.append(run)
        return run

    async def update(self, run, **kwargs):
        for key, value in kwargs.items():
            setattr(run, key, value)
        return run

    async def get_by_id_or_raise(self, run_id: UUID, organization_id: UUID | None = None):
        for run in self.runs:
            if run.id == run_id and (organization_id is None or run.organization_id == organization_id):
                return run
        raise AssertionError("run not found")

    async def get_by_incident(
        self,
        *,
        organization_id: UUID,
        incident_id: UUID,
        limit: int = 100,
        offset: int = 0,
    ):
        runs = [
            run
            for run in self.runs
            if run.organization_id == organization_id and run.incident_id == incident_id
        ]
        return runs[offset : offset + limit], len(runs)


def run_git(repo, *args):
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.mark.asyncio
async def test_pr_automation_prepares_branch_commit_and_review_body(tmp_path) -> None:
    repo = tmp_path / "repo"
    source_root = repo / "bizflow"
    source_root.mkdir(parents=True)
    (source_root / "README.md").write_text("fixture\n", encoding="utf-8")
    run_git(tmp_path, "init", "-b", "main", str(repo))
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")
    run_git(repo, "add", ".")
    run_git(repo, "commit", "-m", "initial")

    organization_id = uuid4()
    incident_id = uuid4()
    agent_run_id = uuid4()
    patch = "\n".join(
        [
            "--- /dev/null",
            "+++ tests/reliability/test_incident_regression.py",
            "@@ -0,0 +1,2 @@",
            "+def test_generated_regression():",
            "+    assert True",
            "",
        ]
    )
    incident = SimpleNamespace(
        id=incident_id,
        organization_id=organization_id,
        status=IncidentStatus.OPEN,
        severity=ReliabilitySeverity.ERROR,
        title="Payment capture failures",
    )
    agent_run = SimpleNamespace(
        id=agent_run_id,
        organization_id=organization_id,
        incident_id=incident_id,
        status=ReliabilityAgentRunStatus.COMPLETED,
        root_cause_hypotheses=[{"hypothesis": "Unhandled RuntimeError path.", "confidence": "high"}],
        source_correlations=[
            {
                "file_path": "app/services/payments.py",
                "line_number": 42,
                "signal_id": str(uuid4()),
            }
        ],
        patch_candidates=[{"unified_diff": patch}],
    )
    session = FakeSession()
    service = ReliabilityPRAutomationService(
        session,  # type: ignore[arg-type]
        repo_root=str(repo),
        source_root=str(source_root),
        workspace_root=str(tmp_path / "worktrees"),
        verification_commands=[[sys.executable, "-c", "print('verification ok')"]],
        push_enabled=False,
        open_enabled=False,
    )
    pr_repo = FakePRRunRepository()
    service._incident_repo = FakeIncidentRepository(incident)
    service._agent_run_repo = FakeAgentRunRepository(agent_run)
    service._pr_run_repo = pr_repo

    run = await service.prepare_pull_request(
        organization_id=organization_id,
        incident_id=incident_id,
        agent_run_id=agent_run_id,
        actor_id=uuid4(),
        open_pr=False,
    )

    assert run.status == ReliabilityPRRunStatus.PR_READY
    assert run.branch_name.startswith("reliability/incident-")
    assert run.commit_sha
    assert run.pr_url is None
    assert any(
        item["path"].endswith("tests/reliability/test_incident_regression.py")
        for item in run.files_changed
    ), run.files_changed
    assert run.verification_results[0]["passed"] is True
    for section in [
        "## Incident",
        "## Root Cause",
        "## Evidence",
        "## Files Changed",
        "## Reason for Change",
        "## Tests Executed",
        "## Results",
        "## Risk",
        "## Rollback Strategy",
    ]:
        assert section in run.pr_body
    assert run.metadata_["human_review_required"] is True
    assert session.commits == 1
