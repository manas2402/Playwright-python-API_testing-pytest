"""
AI Healer Agent
Responsible for detecting test failures, diagnosing root causes,
applying self-healing strategies, and logging remediation actions.
"""

import time
import logging
from dataclasses import dataclass, field
from typing import Any, Callable
from enum import Enum

logger = logging.getLogger(__name__)


class FailureType(str, Enum):
    TIMEOUT          = "timeout"
    STATUS_MISMATCH  = "status_mismatch"
    SCHEMA_MISMATCH  = "schema_mismatch"
    AUTH_FAILURE     = "auth_failure"
    NETWORK_ERROR    = "network_error"
    RATE_LIMITED     = "rate_limited"
    DATA_NOT_FOUND   = "data_not_found"
    UNKNOWN          = "unknown"


@dataclass
class HealingAction:
    failure_type: FailureType
    strategy: str
    description: str
    applied: bool = False
    success: bool = False
    retry_count: int = 0
    error_detail: str = ""


@dataclass
class HealingReport:
    total_failures: int
    healed: int
    unrecoverable: int
    actions: list[HealingAction] = field(default_factory=list)

    @property
    def success_rate(self) -> float:
        if self.total_failures == 0:
            return 100.0
        return round((self.healed / self.total_failures) * 100, 2)


class HealerAgent:
    """
    AI Healer Agent: Detects, diagnoses, and auto-heals test failures.
    Implements retry logic, token refresh, dynamic waits, and fallback strategies.
    """

    MAX_RETRIES = 3
    BASE_BACKOFF = 0.5  # seconds

    def __init__(self):
        self.healing_log: list[HealingAction] = []
        self.token_cache: dict[str, str] = {}
        logger.info("[HealerAgent] Initialized")

    # ── Public API ────────────────────────────────────────────────────────────

    def diagnose(self, response_status: int, response_body: Any, error: Exception | None = None) -> FailureType:
        """Diagnose the failure type from a bad response."""
        if error and "timeout" in str(error).lower():
            return FailureType.TIMEOUT
        if response_status == 429:
            return FailureType.RATE_LIMITED
        if response_status in (401, 403):
            return FailureType.AUTH_FAILURE
        if response_status == 404:
            return FailureType.DATA_NOT_FOUND
        if response_status == 0 or error:
            return FailureType.NETWORK_ERROR
        if response_status >= 500:
            return FailureType.STATUS_MISMATCH
        return FailureType.UNKNOWN

    def heal(
        self,
        failure_type: FailureType,
        action_fn: Callable,
        context: dict | None = None,
    ) -> tuple[bool, Any]:
        """
        Attempt to heal a failure by applying the appropriate strategy.
        Returns (success, result).
        """
        strategy = self._pick_strategy(failure_type)
        action = HealingAction(
            failure_type=failure_type,
            strategy=strategy,
            description=self._describe_strategy(failure_type),
        )

        logger.info(
            "[HealerAgent] Healing %s with strategy: %s",
            failure_type.value, strategy,
        )

        result = None
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                wait = self._backoff(failure_type, attempt)
                if wait:
                    logger.debug("[HealerAgent] Waiting %.1fs before retry %d", wait, attempt)
                    time.sleep(wait)

                self._pre_heal(failure_type, context)
                result = action_fn()
                action.applied = True
                action.success = True
                action.retry_count = attempt
                self.healing_log.append(action)
                logger.info("[HealerAgent] ✅ Healed on attempt %d", attempt)
                return True, result

            except Exception as exc:
                action.error_detail = str(exc)
                logger.warning("[HealerAgent] Attempt %d failed: %s", attempt, exc)

        action.applied = True
        action.success = False
        action.retry_count = self.MAX_RETRIES
        self.healing_log.append(action)
        logger.error("[HealerAgent] ❌ Could not heal %s after %d attempts", failure_type.value, self.MAX_RETRIES)
        return False, None

    def retry_with_backoff(self, fn: Callable, max_attempts: int = 3) -> Any:
        """Generic exponential-backoff retry wrapper."""
        last_exc = None
        for attempt in range(1, max_attempts + 1):
            try:
                return fn()
            except Exception as exc:
                last_exc = exc
                wait = self.BASE_BACKOFF * (2 ** (attempt - 1))
                logger.warning("[HealerAgent] Retry %d/%d after %.1fs – %s", attempt, max_attempts, wait, exc)
                time.sleep(wait)
        raise last_exc

    def refresh_token(self, token_key: str = "default") -> str:
        """Simulate refreshing an auth token."""
        new_token = f"healed-token-{int(time.time())}"
        self.token_cache[token_key] = new_token
        logger.info("[HealerAgent] Token refreshed for key '%s'", token_key)
        return new_token

    def generate_report(self) -> HealingReport:
        healed = sum(1 for a in self.healing_log if a.success)
        return HealingReport(
            total_failures=len(self.healing_log),
            healed=healed,
            unrecoverable=len(self.healing_log) - healed,
            actions=self.healing_log,
        )

    def suggest_fix(self, failure_type: FailureType, context: dict | None = None) -> str:
        """Return a human-readable fix suggestion."""
        suggestions = {
            FailureType.TIMEOUT:         "Increase request timeout or check server load.",
            FailureType.RATE_LIMITED:    "Implement request throttling / exponential backoff.",
            FailureType.AUTH_FAILURE:    "Verify token validity and refresh logic.",
            FailureType.SCHEMA_MISMATCH: "Update response schema — API contract may have changed.",
            FailureType.DATA_NOT_FOUND:  "Ensure test data is seeded before running this test.",
            FailureType.NETWORK_ERROR:   "Check network connectivity and DNS resolution.",
            FailureType.STATUS_MISMATCH: "Server returned 5xx — check application logs.",
            FailureType.UNKNOWN:         "Review raw response and error logs for clues.",
        }
        return suggestions.get(failure_type, "Unknown failure — manual inspection required.")

    # ── Private helpers ───────────────────────────────────────────────────────

    def _pick_strategy(self, ft: FailureType) -> str:
        return {
            FailureType.TIMEOUT:         "exponential_backoff_retry",
            FailureType.RATE_LIMITED:    "rate_limit_backoff",
            FailureType.AUTH_FAILURE:    "token_refresh_retry",
            FailureType.SCHEMA_MISMATCH: "schema_fallback",
            FailureType.DATA_NOT_FOUND:  "data_reseed_retry",
            FailureType.NETWORK_ERROR:   "network_retry",
            FailureType.STATUS_MISMATCH: "server_error_retry",
            FailureType.UNKNOWN:         "generic_retry",
        }.get(ft, "generic_retry")

    def _describe_strategy(self, ft: FailureType) -> str:
        return {
            FailureType.TIMEOUT:         "Retry with increasing timeouts",
            FailureType.RATE_LIMITED:    "Wait for rate-limit window to reset",
            FailureType.AUTH_FAILURE:    "Refresh auth token and replay request",
            FailureType.SCHEMA_MISMATCH: "Relax schema and flag drift",
            FailureType.DATA_NOT_FOUND:  "Re-seed test data then retry",
            FailureType.NETWORK_ERROR:   "Wait for network recovery and retry",
            FailureType.STATUS_MISMATCH: "Retry on transient 5xx errors",
            FailureType.UNKNOWN:         "Generic retry with backoff",
        }.get(ft, "Generic retry")

    def _backoff(self, ft: FailureType, attempt: int) -> float:
        if ft == FailureType.RATE_LIMITED:
            return min(30.0, self.BASE_BACKOFF * (3 ** attempt))
        if ft in (FailureType.TIMEOUT, FailureType.NETWORK_ERROR):
            return self.BASE_BACKOFF * (2 ** (attempt - 1))
        return self.BASE_BACKOFF * attempt

    def _pre_heal(self, ft: FailureType, context: dict | None):
        """Side-effects before a retry (e.g. refresh token)."""
        if ft == FailureType.AUTH_FAILURE:
            self.refresh_token()
