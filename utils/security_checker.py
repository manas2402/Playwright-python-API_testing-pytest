"""
Security Checker: validates API responses for common security issues.
Used by step definitions to assert security properties.
"""

import logging
import re
from typing import Any
from playwright.sync_api import APIResponse

logger = logging.getLogger(__name__)


class SecurityChecker:
    """
    Checks API responses for security vulnerabilities and best-practice headers.
    """

    REQUIRED_SECURITY_HEADERS = [
        "content-type",
    ]

    SENSITIVE_PATTERNS = [
        re.compile(r"password", re.I),
        re.compile(r"secret", re.I),
        re.compile(r"private.?key", re.I),
        re.compile(r"access.?token", re.I),
        re.compile(r"api.?key", re.I),
        re.compile(r"credit.?card", re.I),
        re.compile(r"ssn", re.I),
    ]

    SQL_ERROR_PATTERNS = [
        re.compile(r"sql syntax", re.I),
        re.compile(r"mysql_fetch", re.I),
        re.compile(r"ORA-[0-9]+", re.I),
        re.compile(r"sqlite3\.", re.I),
        re.compile(r"pg::.*error", re.I),
        re.compile(r"syntax error.*sql", re.I),
    ]

    STACK_TRACE_PATTERNS = [
        re.compile(r"at \w+\.\w+\("),
        re.compile(r"Traceback \(most recent call last\)", re.I),
        re.compile(r"NullPointerException", re.I),
    ]

    def check_no_sql_errors(self, response: APIResponse) -> tuple[bool, str]:
        body = response.text()
        for pattern in self.SQL_ERROR_PATTERNS:
            if pattern.search(body):
                return False, f"SQL error pattern found: {pattern.pattern}"
        return True, "No SQL errors detected"

    def check_no_stack_traces(self, response: APIResponse) -> tuple[bool, str]:
        body = response.text()
        for pattern in self.STACK_TRACE_PATTERNS:
            if pattern.search(body):
                return False, f"Stack trace pattern found: {pattern.pattern}"
        return True, "No stack traces detected"

    def check_no_sensitive_data(self, data: Any, context: str = "") -> tuple[bool, list[str]]:
        body_str = str(data)
        found = []
        for pattern in self.SENSITIVE_PATTERNS:
            if pattern.search(body_str):
                found.append(pattern.pattern)
        if found:
            return False, [f"Sensitive pattern found in {context}: {p}" for p in found]
        return True, []

    def check_content_type(self, response: APIResponse) -> tuple[bool, str]:
        ct = response.headers.get("content-type", "")
        if "application/json" in ct:
            return True, f"Content-Type: {ct}"
        return False, f"Expected application/json, got: {ct!r}"

    def check_auth_required(self, status_without_auth: int) -> tuple[bool, str]:
        if status_without_auth in (401, 403):
            return True, f"Auth correctly enforced (HTTP {status_without_auth})"
        return False, f"Endpoint accessible without auth (HTTP {status_without_auth})"

    def check_xss_not_reflected(self, response: APIResponse, payload: str) -> tuple[bool, str]:
        """Ensure XSS payload is not reflected back unescaped."""
        body = response.text()
        script_tag = "<script>"
        if script_tag in body and payload in body:
            return False, "XSS payload reflected in response"
        return True, "XSS payload not reflected"

    def check_rate_limit_headers(self, response: APIResponse) -> tuple[bool, str]:
        """Check for common rate-limit headers (informational)."""
        rl_headers = [h for h in response.headers if "ratelimit" in h.lower() or "retry-after" in h.lower()]
        if rl_headers:
            return True, f"Rate-limit headers present: {rl_headers}"
        return False, "No rate-limit headers found (consider adding them)"

    def assert_secure_response(self, response: APIResponse, body: Any):
        """Run all critical security checks and raise on failure."""
        ok, msg = self.check_no_sql_errors(response)
        assert ok, f"Security violation: {msg}"

        ok, msg = self.check_no_stack_traces(response)
        assert ok, f"Security violation: {msg}"

        ok, msg = self.check_content_type(response)
        assert ok, f"Security violation: {msg}"

        if isinstance(body, (dict, list)):
            ok, msgs = self.check_no_sensitive_data(body, context="response_body")
            # Informational — log but don't fail (JSONPlaceholder may echo inputs)
            if not ok:
                logger.warning("[SecurityChecker] ⚠ %s", "; ".join(msgs))
