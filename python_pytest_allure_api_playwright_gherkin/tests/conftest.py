"""
conftest.py — shared pytest fixtures for the API test suite.
Wires together Playwright, AI Agents, Schema Validator, and Security Checker.
"""

import logging
import pytest
from playwright.sync_api import Playwright, APIRequestContext

from agents.planner_agent   import PlannerAgent
from agents.generator_agent import GeneratorAgent
from agents.healer_agent    import HealerAgent
from schemas.validators     import SchemaValidator
from utils.api_client       import APIClient
from utils.security_checker import SecurityChecker

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)

BASE_URL = "https://jsonplaceholder.typicode.com"


# ── Session-scoped agent fixtures ────────────────────────────────────────────

@pytest.fixture(scope="session")
def planner() -> PlannerAgent:
    agent = PlannerAgent(base_url=BASE_URL)
    # Register all endpoints we test
    agent.analyze_endpoint("/users",      "GET",    tags=["users", "smoke"])
    agent.analyze_endpoint("/users",      "POST",   tags=["users", "crud"])
    agent.analyze_endpoint("/users/{id}", "PUT",    tags=["users", "crud"])
    agent.analyze_endpoint("/users/{id}", "DELETE", tags=["users", "crud"])
    agent.analyze_endpoint("/posts",      "GET",    tags=["posts", "smoke"])
    agent.analyze_endpoint("/posts",      "POST",   tags=["posts", "crud"])
    agent.analyze_endpoint("/posts/{id}", "PUT",    tags=["posts", "crud"])
    agent.analyze_endpoint("/posts/{id}", "DELETE", tags=["posts", "crud"])
    yield agent
    # Print execution plan summary at session end
    import json
    plan = agent.create_execution_plan()
    print(f"\n\n{'='*60}")
    print("📋 PLANNER AGENT — EXECUTION PLAN")
    print(f"{'='*60}")
    print(f"Total test cases planned : {plan.total_tests}")
    print(f"Risk summary             : {plan.risk_summary}")
    for phase in plan.phases:
        print(f"  Phase {phase['phase']} ({phase['name']}): {phase['tests']} endpoint(s)")


@pytest.fixture(scope="session")
def generator() -> GeneratorAgent:
    return GeneratorAgent(seed=42)


@pytest.fixture(scope="session")
def healer() -> HealerAgent:
    agent = HealerAgent()
    yield agent
    report = agent.generate_report()
    if report.total_failures > 0:
        print(f"\n\n{'='*60}")
        print("🩺 HEALER AGENT — SESSION REPORT")
        print(f"{'='*60}")
        print(f"Total failures : {report.total_failures}")
        print(f"Healed         : {report.healed}")
        print(f"Unrecoverable  : {report.unrecoverable}")
        print(f"Success rate   : {report.success_rate}%")


@pytest.fixture(scope="session")
def schema_validator() -> SchemaValidator:
    return SchemaValidator()


@pytest.fixture(scope="session")
def security_checker() -> SecurityChecker:
    return SecurityChecker()


# ── Playwright API request context ───────────────────────────────────────────

@pytest.fixture(scope="session")
def api_request_context(playwright: Playwright) -> APIRequestContext:
    context = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={
            "Content-Type": "application/json; charset=UTF-8",
            "Accept":       "application/json",
        },
    )
    yield context
    context.dispose()


@pytest.fixture(scope="session")
def api(api_request_context: APIRequestContext) -> APIClient:
    return APIClient(api_request_context, BASE_URL)


# ── BDD shared state fixture (function-scoped) ───────────────────────────────

@pytest.fixture
def context(api, generator, healer, schema_validator, security_checker, planner):
    """
    Shared mutable context passed between Gherkin steps.
    Holds the last response, request body, and agent references.
    """
    return {
        "api":              api,
        "generator":        generator,
        "healer":           healer,
        "schema_validator": schema_validator,
        "security_checker": security_checker,
        "planner":          planner,
        "response":         None,
        "request_body":     None,
        "resource_id":      None,
        "notes":            [],
    }
