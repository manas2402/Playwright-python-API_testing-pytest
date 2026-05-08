"""
AI Planner Agent
Responsible for planning test strategies, prioritizing test cases,
and generating execution plans based on API contract analysis.
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Any
from enum import Enum

logger = logging.getLogger(__name__)


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TestPriority(str, Enum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


@dataclass
class TestPlan:
    endpoint: str
    method: str
    priority: TestPriority
    risk_level: RiskLevel
    scenarios: list[str]
    security_checks: list[str]
    schema_validations: list[str]
    dependencies: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    estimated_duration_ms: int = 0


@dataclass
class ExecutionPlan:
    total_tests: int
    phases: list[dict]
    risk_summary: dict
    coverage_areas: list[str]
    plans: list[TestPlan]


class PlannerAgent:
    """
    AI Planner Agent: Analyzes API endpoints and creates intelligent test plans.
    Determines test priority, risk levels, and required coverage.
    """

    ENDPOINT_RISK_MAP = {
        "DELETE": RiskLevel.CRITICAL,
        "PUT":    RiskLevel.HIGH,
        "POST":   RiskLevel.HIGH,
        "PATCH":  RiskLevel.MEDIUM,
        "GET":    RiskLevel.LOW,
    }

    SECURITY_CHECKS_BY_METHOD = {
        "DELETE": [
            "unauthorized_access",
            "forbidden_resource",
            "sql_injection_in_id",
            "nonexistent_resource",
            "cascade_delete_protection",
        ],
        "POST": [
            "unauthorized_access",
            "missing_auth_header",
            "sql_injection_in_body",
            "xss_in_body",
            "oversized_payload",
            "duplicate_creation",
        ],
        "PUT": [
            "unauthorized_access",
            "forbidden_resource",
            "sql_injection_in_body",
            "mass_assignment",
            "nonexistent_resource",
        ],
        "GET": [
            "unauthorized_access",
            "idor_check",
            "sql_injection_in_params",
        ],
    }

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.plans: list[TestPlan] = []
        logger.info("[PlannerAgent] Initialized for base URL: %s", base_url)

    def analyze_endpoint(
        self,
        endpoint: str,
        method: str,
        schema: dict | None = None,
        tags: list[str] | None = None,
    ) -> TestPlan:
        """Analyze an endpoint and produce a TestPlan."""
        method = method.upper()
        risk = self.ENDPOINT_RISK_MAP.get(method, RiskLevel.MEDIUM)
        priority = self._assign_priority(method, risk)
        scenarios = self._generate_scenarios(method, endpoint)
        security = self.SECURITY_CHECKS_BY_METHOD.get(method, [])
        schema_vals = self._schema_validations(schema)

        plan = TestPlan(
            endpoint=endpoint,
            method=method,
            priority=priority,
            risk_level=risk,
            scenarios=scenarios,
            security_checks=security,
            schema_validations=schema_vals,
            tags=tags or [],
            estimated_duration_ms=self._estimate_duration(len(scenarios), len(security)),
        )
        self.plans.append(plan)
        logger.info(
            "[PlannerAgent] Plan created → %s %s | Risk: %s | Scenarios: %d",
            method, endpoint, risk.value, len(scenarios),
        )
        return plan

    def create_execution_plan(self) -> ExecutionPlan:
        """Organise all plans into a phased execution plan."""
        phases = [
            {
                "phase": 1,
                "name": "Smoke – Critical Paths",
                "tests": [p for p in self.plans if p.priority == TestPriority.P0],
            },
            {
                "phase": 2,
                "name": "Functional – Core CRUD",
                "tests": [p for p in self.plans if p.priority == TestPriority.P1],
            },
            {
                "phase": 3,
                "name": "Security & Edge Cases",
                "tests": [p for p in self.plans if p.priority in (TestPriority.P2, TestPriority.P3)],
            },
        ]
        risk_summary = {
            level.value: sum(1 for p in self.plans if p.risk_level == level)
            for level in RiskLevel
        }
        return ExecutionPlan(
            total_tests=sum(len(p.scenarios) for p in self.plans),
            phases=[{**ph, "tests": len(ph["tests"])} for ph in phases],
            risk_summary=risk_summary,
            coverage_areas=["CRUD", "Security", "Schema", "Error Handling", "Authentication"],
            plans=self.plans,
        )

    # ── private helpers ──────────────────────────────────────────────────────

    def _assign_priority(self, method: str, risk: RiskLevel) -> TestPriority:
        if method == "GET":
            return TestPriority.P1
        if risk == RiskLevel.CRITICAL:
            return TestPriority.P0
        if risk == RiskLevel.HIGH:
            return TestPriority.P1
        return TestPriority.P2

    def _generate_scenarios(self, method: str, endpoint: str) -> list[str]:
        base = {
            "GET":    ["happy_path", "not_found", "invalid_id", "unauthorized"],
            "POST":   ["happy_path", "missing_required_fields", "invalid_data_types",
                       "duplicate_entry", "unauthorized", "large_payload"],
            "PUT":    ["happy_path", "partial_update", "not_found", "invalid_data",
                       "unauthorized", "concurrent_update"],
            "DELETE": ["happy_path", "not_found", "already_deleted",
                       "unauthorized", "forbidden"],
        }
        return base.get(method, ["happy_path", "error_case"])

    def _schema_validations(self, schema: dict | None) -> list[str]:
        if not schema:
            return ["response_is_json", "status_code_valid", "content_type_header"]
        checks = ["response_is_json", "status_code_valid", "content_type_header",
                  "required_fields_present", "field_types_correct"]
        if "properties" in schema:
            checks.append("no_extra_fields_leaked")
        return checks

    def _estimate_duration(self, scenarios: int, security: int) -> int:
        return (scenarios * 200) + (security * 350)

    def report(self) -> str:
        plan = self.create_execution_plan()
        return json.dumps(
            {
                "agent": "PlannerAgent",
                "total_test_cases": plan.total_tests,
                "phases": plan.phases,
                "risk_summary": plan.risk_summary,
                "coverage_areas": plan.coverage_areas,
            },
            indent=2,
        )
