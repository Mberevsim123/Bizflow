"""Reliability Agent diagnosis and draft patch generation."""
from __future__ import annotations

import difflib
import hashlib
import re
import tempfile
from pathlib import Path
from typing import Any
from uuid import UUID

from app.common.utils import utc_now
from app.core.config import settings
from app.core.logging import get_logger
from app.modules.reliability.enums import ReliabilityAgentRunStatus, ReliabilitySeverity, ReliabilitySignalType
from app.modules.reliability.models import ReliabilityAgentRun, ReliabilityIncident, ReliabilitySignal
from app.modules.reliability.repository import (
    ReliabilityAgentRunRepository,
    ReliabilityIncidentRepository,
)

logger = get_logger(__name__)

STACK_FILE_RE = re.compile(r'File "([^"]+)", line (\d+)(?:, in ([\w_<>]+))?')
PATH_LINE_RE = re.compile(r"(?P<path>(?:[\w.\-/]+/)?[\w.\-]+\.py):(?P<line>\d+)")
JS_STACK_RE = re.compile(r"\((?P<path>[^():]+\.(?:ts|tsx|js|jsx)):(?P<line>\d+):(?P<column>\d+)\)")

SEVERITY_WEIGHT = {
    ReliabilitySeverity.INFO: 0,
    ReliabilitySeverity.WARNING: 1,
    ReliabilitySeverity.ERROR: 2,
    ReliabilitySeverity.CRITICAL: 3,
}


class ReliabilityAgentService:
    """Generate diagnosis, hypotheses, tests, and isolated patch candidates."""

    def __init__(
        self,
        session,
        *,
        source_root: str | None = None,
        workspace_root: str | None = None,
    ) -> None:
        self._session = session
        self._incident_repo = ReliabilityIncidentRepository(session)
        self._run_repo = ReliabilityAgentRunRepository(session)
        self._source_root = self._resolve_source_root(source_root or settings.reliability_source_root)
        self._workspace_root = Path(workspace_root or settings.reliability_agent_workspace_root)

    @staticmethod
    def _resolve_source_root(raw: str) -> Path:
        root = Path(raw).expanduser()
        if not root.is_absolute():
            cwd = Path.cwd()
            candidate = (cwd / root).resolve()
            if not (candidate / "app").exists() and (cwd / "bizflow").exists():
                candidate = (cwd / "bizflow" / root).resolve()
            return candidate
        return root.resolve()

    @staticmethod
    def _safe_id(value: UUID) -> str:
        return str(value).replace("-", "")[:12]

    def _safe_relative_path(self, raw_path: str) -> str | None:
        raw = raw_path.strip().replace("\\", "/")
        if not raw:
            return None
        markers = ("bizflow/", "app/", "tests/", "bizflow-ui/")
        for marker in markers:
            idx = raw.find(marker)
            if idx >= 0:
                raw = raw[idx + (len("bizflow/") if marker == "bizflow/" else 0):]
                break
        path = Path(raw)
        if path.is_absolute():
            try:
                return str(path.resolve().relative_to(self._source_root))
            except ValueError:
                return None
        normalized = Path(*[part for part in path.parts if part not in {"", "."}])
        if any(part == ".." for part in normalized.parts):
            return None
        return str(normalized)

    def _source_snippet(self, relative_path: str, line_number: int, radius: int = 4) -> dict[str, Any] | None:
        path = (self._source_root / relative_path).resolve()
        try:
            path.relative_to(self._source_root)
        except ValueError:
            return None
        if not path.exists() or not path.is_file():
            return None
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return None
        start = max(1, line_number - radius)
        end = min(len(lines), line_number + radius)
        snippet = [
            {"line": idx, "content": lines[idx - 1]}
            for idx in range(start, end + 1)
        ]
        return {
            "file_path": relative_path,
            "line_number": line_number,
            "exists": True,
            "snippet": snippet,
            "content_hash": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16],
        }

    def _extract_source_correlations(self, incident: ReliabilityIncident) -> list[dict[str, Any]]:
        correlations: list[dict[str, Any]] = []
        seen: set[tuple[str, int]] = set()
        for signal in incident.signals:
            blobs = [signal.message or ""]
            payload = signal.payload or {}
            stack_trace = payload.get("stack_trace")
            if isinstance(stack_trace, str):
                blobs.append(stack_trace)
            for blob in blobs:
                for match in STACK_FILE_RE.finditer(blob):
                    self._append_correlation(correlations, seen, signal, match.group(1), int(match.group(2)), match.group(3))
                for match in PATH_LINE_RE.finditer(blob):
                    self._append_correlation(correlations, seen, signal, match.group("path"), int(match.group("line")), None)
                for match in JS_STACK_RE.finditer(blob):
                    self._append_correlation(correlations, seen, signal, match.group("path"), int(match.group("line")), None)
        return correlations[:10]

    def _append_correlation(
        self,
        correlations: list[dict[str, Any]],
        seen: set[tuple[str, int]],
        signal: ReliabilitySignal,
        raw_path: str,
        line_number: int,
        symbol: str | None,
    ) -> None:
        relative_path = self._safe_relative_path(raw_path)
        if not relative_path or line_number < 1:
            return
        key = (relative_path, line_number)
        if key in seen:
            return
        seen.add(key)
        snippet = self._source_snippet(relative_path, line_number)
        correlations.append(
            {
                "signal_id": str(signal.id),
                "signal_type": signal.signal_type.value,
                "source": signal.source,
                "file_path": relative_path,
                "line_number": line_number,
                "symbol": symbol,
                "exists": snippet is not None,
                "snippet": snippet["snippet"] if snippet else [],
                "content_hash": snippet["content_hash"] if snippet else None,
                "confidence": "high" if snippet else "medium",
            }
        )

    @staticmethod
    def _diagnose(incident: ReliabilityIncident) -> dict[str, Any]:
        signals = incident.signals
        signal_types: dict[str, int] = {}
        sources: dict[str, int] = {}
        max_severity = incident.severity
        for signal in signals:
            signal_types[signal.signal_type.value] = signal_types.get(signal.signal_type.value, 0) + 1
            sources[signal.source] = sources.get(signal.source, 0) + 1
            if SEVERITY_WEIGHT[signal.severity] > SEVERITY_WEIGHT[max_severity]:
                max_severity = signal.severity
        return {
            "incident_title": incident.title,
            "incident_status": incident.status.value,
            "severity": max_severity.value,
            "service_name": incident.service_name,
            "environment": incident.environment,
            "signal_count": len(signals) or incident.signal_count,
            "signal_types": signal_types,
            "sources": sources,
            "first_seen_at": incident.first_seen_at.isoformat(),
            "last_seen_at": incident.last_seen_at.isoformat(),
            "summary": incident.summary,
        }

    @staticmethod
    def _hypotheses(incident: ReliabilityIncident, correlations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        hypotheses: list[dict[str, Any]] = []
        exception_types = sorted({s.exception_type for s in incident.signals if s.exception_type})
        failed_jobs = sorted({s.job_name or s.job_id for s in incident.signals if s.signal_type == ReliabilitySignalType.FAILED_JOB and (s.job_name or s.job_id)})
        metric_names = sorted({s.metric_name for s in incident.signals if s.metric_name})
        if exception_types:
            hypotheses.append(
                {
                    "rank": 1,
                    "hypothesis": f"Unhandled {', '.join(exception_types)} path in {incident.service_name or 'affected service'}.",
                    "evidence": ["Exception telemetry is present.", "Stack/source correlations were found." if correlations else "No source location was supplied."],
                    "confidence": "high" if correlations else "medium",
                }
            )
        if failed_jobs:
            hypotheses.append(
                {
                    "rank": len(hypotheses) + 1,
                    "hypothesis": f"Background job failure in {', '.join(failed_jobs)}.",
                    "evidence": ["Failed job observability signal is attached to the incident."],
                    "confidence": "medium",
                }
            )
        if metric_names:
            hypotheses.append(
                {
                    "rank": len(hypotheses) + 1,
                    "hypothesis": f"Metric threshold regression affecting {', '.join(metric_names)}.",
                    "evidence": ["Metric anomaly signals are attached to the incident."],
                    "confidence": "medium",
                }
            )
        if not hypotheses:
            hypotheses.append(
                {
                    "rank": 1,
                    "hypothesis": "Insufficient telemetry for a confident root-cause hypothesis.",
                    "evidence": ["Incident contains low-detail observability signals."],
                    "confidence": "low",
                }
            )
        return hypotheses

    @staticmethod
    def _remediations(correlations: list[dict[str, Any]], hypotheses: list[dict[str, Any]]) -> list[dict[str, Any]]:
        remediations = [
            {
                "rank": 1,
                "title": "Add a regression test that reproduces the incident path.",
                "rationale": "The agent should prove the failure before proposing a production code change.",
                "risk": "low",
            }
        ]
        if correlations:
            first = correlations[0]
            remediations.append(
                {
                    "rank": 2,
                    "title": f"Inspect and harden {first['file_path']} around line {first['line_number']}.",
                    "rationale": hypotheses[0]["hypothesis"],
                    "risk": "medium",
                }
            )
        else:
            remediations.append(
                {
                    "rank": 2,
                    "title": "Improve telemetry with stack traces, trace IDs, and request identifiers.",
                    "rationale": "Source-code remediation is unsafe without stronger evidence.",
                    "risk": "low",
                }
            )
        return remediations

    def _generated_tests(self, incident: ReliabilityIncident, correlations: list[dict[str, Any]]) -> list[dict[str, Any]]:
        test_name = f"test_incident_{self._safe_id(incident.id)}_regression.py"
        target = correlations[0]["file_path"] if correlations else None
        content = "\n".join(
            [
                '"""Generated draft regression test for a Reliability Agent incident.',
                "",
                "This file is intentionally skipped until an engineer fills in the",
                "domain-specific arrange/act/assert steps from the incident evidence.",
                '"""',
                "import pytest",
                "",
                f'pytestmark = pytest.mark.skip(reason="Draft generated for incident {incident.id}; complete before enabling.")',
                "",
                "",
                f"def test_incident_{self._safe_id(incident.id)}_regression():",
                f'    """Reproduce: {incident.title}"""',
                f"    target_source = {target!r}",
                "    assert target_source is None or isinstance(target_source, str)",
                "",
            ]
        )
        return [
            {
                "file_path": f"tests/reliability/{test_name}",
                "framework": "pytest",
                "status": "draft",
                "content": content,
                "target_source": target,
            }
        ]

    def _patch_candidates(
        self,
        incident: ReliabilityIncident,
        generated_tests: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], str]:
        self._workspace_root.mkdir(parents=True, exist_ok=True)
        workspace = Path(
            tempfile.mkdtemp(
                prefix=f"incident-{self._safe_id(incident.id)}-",
                dir=str(self._workspace_root),
            )
        )
        patches: list[dict[str, Any]] = []
        for test in generated_tests:
            file_path = test["file_path"]
            target = workspace / file_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(test["content"], encoding="utf-8")
            new_lines = test["content"].splitlines(keepends=True)
            diff = "".join(
                difflib.unified_diff(
                    [],
                    new_lines,
                    fromfile="/dev/null",
                    tofile=file_path,
                )
            )
            patches.append(
                {
                    "kind": "test",
                    "status": "draft",
                    "file_path": file_path,
                    "unified_diff": diff,
                    "isolated_workspace": str(workspace),
                    "applies_to_live_workspace": False,
                    "requires_human_completion": True,
                }
            )
        plan = workspace / "PATCH_PLAN.md"
        plan.write_text(
            "\n".join(
                [
                    f"# Reliability Agent Patch Plan: {incident.title}",
                    "",
                    "This workspace is isolated from the live source tree.",
                    "Generated patches are draft candidates and are not applied automatically.",
                    "",
                    "## Files",
                    *[f"- {patch['file_path']}" for patch in patches],
                    "",
                ]
            ),
            encoding="utf-8",
        )
        return patches, str(workspace)

    async def analyze_incident(
        self,
        *,
        incident_id: UUID,
        organization_id: UUID,
        actor_id: UUID | None,
    ) -> ReliabilityAgentRun:
        incident = await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)
        run = await self._run_repo.create(
            organization_id=organization_id,
            incident_id=incident_id,
            requested_by_user_id=actor_id,
            status=ReliabilityAgentRunStatus.RUNNING,
            diagnosis={},
            root_cause_hypotheses=[],
            source_correlations=[],
            candidate_remediations=[],
            generated_tests=[],
            patch_candidates=[],
        )
        try:
            correlations = self._extract_source_correlations(incident)
            diagnosis = self._diagnose(incident)
            hypotheses = self._hypotheses(incident, correlations)
            remediations = self._remediations(correlations, hypotheses)
            generated_tests = self._generated_tests(incident, correlations)
            patch_candidates, workspace = self._patch_candidates(incident, generated_tests)
            await self._run_repo.update(
                run,
                status=ReliabilityAgentRunStatus.COMPLETED,
                diagnosis=diagnosis,
                root_cause_hypotheses=hypotheses,
                source_correlations=correlations,
                candidate_remediations=remediations,
                generated_tests=generated_tests,
                patch_candidates=patch_candidates,
                isolated_workspace=workspace,
                completed_at=utc_now(),
                metadata_={
                    "source_root": str(self._source_root),
                    "automatic_code_modification": False,
                    "patch_isolation": "temporary_workspace",
                },
            )
            await self._session.commit()
            return run
        except Exception as exc:
            logger.exception("reliability_agent_run_failed", incident_id=str(incident_id))
            await self._run_repo.update(
                run,
                status=ReliabilityAgentRunStatus.FAILED,
                error=str(exc),
                completed_at=utc_now(),
            )
            await self._session.commit()
            raise

    async def get_agent_run(self, run_id: UUID, organization_id: UUID) -> ReliabilityAgentRun:
        return await self._run_repo.get_by_id_or_raise(run_id, organization_id)

    async def get_agent_runs(
        self,
        *,
        incident_id: UUID,
        organization_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[ReliabilityAgentRun], int]:
        await self._incident_repo.get_by_id_or_raise(incident_id, organization_id)
        return await self._run_repo.get_by_incident(
            organization_id=organization_id,
            incident_id=incident_id,
            limit=limit,
            offset=offset,
        )
