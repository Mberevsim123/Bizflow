from __future__ import annotations

from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest

from app.common.utils import utc_now
from app.modules.reliability.agent import ReliabilityAgentService
from app.modules.reliability.enums import (
    IncidentStatus,
    ReliabilityAgentRunStatus,
    ReliabilitySeverity,
    ReliabilitySignalType,
)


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


class FakeRunRepository:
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


def make_signal(**overrides):
    values = {
        "id": uuid4(),
        "signal_type": ReliabilitySignalType.EXCEPTION,
        "severity": ReliabilitySeverity.ERROR,
        "source": "pytest",
        "message": None,
        "payload": {},
        "exception_type": "RuntimeError",
        "job_name": None,
        "job_id": None,
        "metric_name": None,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def make_incident(*signals, **overrides):
    values = {
        "id": uuid4(),
        "organization_id": uuid4(),
        "status": IncidentStatus.OPEN,
        "severity": ReliabilitySeverity.ERROR,
        "title": "Payment capture failures",
        "summary": "RuntimeError while capturing payment",
        "service_name": "api",
        "environment": "test",
        "signal_count": len(signals),
        "first_seen_at": utc_now(),
        "last_seen_at": utc_now(),
        "signals": list(signals),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def build_agent(incident, source_root, workspace_root):
    session = FakeSession()
    service = ReliabilityAgentService(
        session,  # type: ignore[arg-type]
        source_root=str(source_root),
        workspace_root=str(workspace_root),
    )
    run_repo = FakeRunRepository()
    service._incident_repo = FakeIncidentRepository(incident)
    service._run_repo = run_repo
    return service, run_repo, session


@pytest.mark.asyncio
async def test_agent_correlates_source_and_generates_isolated_patch(tmp_path) -> None:
    source_root = tmp_path / "src"
    workspace_root = tmp_path / "agent-workspaces"
    source_file = source_root / "app" / "services" / "payments.py"
    source_file.parent.mkdir(parents=True)
    source_file.write_text(
        "\n".join(
            [
                "def capture_payment(order):",
                "    gateway = order.gateway",
                "    return gateway.capture(order.total)",
                "",
            ]
        ),
        encoding="utf-8",
    )
    stack_trace = f'Traceback\\n  File "{source_file}", line 3, in capture_payment\\nRuntimeError: boom'
    incident = make_incident(make_signal(payload={"stack_trace": stack_trace}))
    service, run_repo, session = build_agent(incident, source_root, workspace_root)

    run = await service.analyze_incident(
        incident_id=incident.id,
        organization_id=incident.organization_id,
        actor_id=uuid4(),
    )

    assert run.status == ReliabilityAgentRunStatus.COMPLETED
    assert run.source_correlations[0]["file_path"] == "app/services/payments.py"
    assert run.source_correlations[0]["line_number"] == 3
    assert run.source_correlations[0]["snippet"]
    assert run.root_cause_hypotheses[0]["confidence"] == "high"
    assert run.generated_tests[0]["file_path"].startswith("tests/reliability/")
    assert run.patch_candidates[0]["isolated_workspace"].startswith(str(workspace_root))
    assert "pytest.mark.skip" in run.patch_candidates[0]["unified_diff"]
    assert not (source_root / run.generated_tests[0]["file_path"]).exists()
    assert run_repo.runs == [run]
    assert session.commits == 1


@pytest.mark.asyncio
async def test_agent_without_source_evidence_generates_safe_telemetry_remediation(tmp_path) -> None:
    incident = make_incident(
        make_signal(
            signal_type=ReliabilitySignalType.LOG,
            exception_type=None,
            message="error without stack trace",
            payload={},
        )
    )
    service, _, _ = build_agent(incident, tmp_path / "src", tmp_path / "work")

    run = await service.analyze_incident(
        incident_id=incident.id,
        organization_id=incident.organization_id,
        actor_id=None,
    )

    assert run.status == ReliabilityAgentRunStatus.COMPLETED
    assert run.source_correlations == []
    assert any("Improve telemetry" in item["title"] for item in run.candidate_remediations)
    assert run.patch_candidates[0]["requires_human_completion"] is True
    assert run.metadata_["automatic_code_modification"] is False
