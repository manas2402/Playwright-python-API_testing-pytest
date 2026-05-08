"""
API Client: thin wrapper around Playwright's APIRequestContext.
Provides typed methods for GET / POST / PUT / DELETE with logging.
"""

import json
import logging
from typing import Any
from playwright.sync_api import APIRequestContext, APIResponse

logger = logging.getLogger(__name__)


class APIClient:
    """Wraps Playwright APIRequestContext with convenience helpers."""

    def __init__(self, request: APIRequestContext, base_url: str, default_headers: dict | None = None):
        self.request = request
        self.base_url = base_url.rstrip("/")
        self.default_headers = {
            "Content-Type": "application/json; charset=UTF-8",
            "Accept":       "application/json",
            **(default_headers or {}),
        }
        logger.info("[APIClient] Ready → %s", self.base_url)

    # ── Core HTTP methods ────────────────────────────────────────────────────

    def get(self, path: str, params: dict | None = None, headers: dict | None = None) -> APIResponse:
        url = self._url(path)
        merged = {**self.default_headers, **(headers or {})}
        logger.info("GET  %s  params=%s", url, params)
        resp = self.request.get(url, params=params, headers=merged)
        self._log_response(resp)
        return resp

    def post(self, path: str, data: dict | None = None, headers: dict | None = None) -> APIResponse:
        url = self._url(path)
        merged = {**self.default_headers, **(headers or {})}
        logger.info("POST %s  body=%s", url, json.dumps(data)[:200])
        resp = self.request.post(url, data=json.dumps(data), headers=merged)
        self._log_response(resp)
        return resp

    def put(self, path: str, data: dict | None = None, headers: dict | None = None) -> APIResponse:
        url = self._url(path)
        merged = {**self.default_headers, **(headers or {})}
        logger.info("PUT  %s  body=%s", url, json.dumps(data)[:200])
        resp = self.request.put(url, data=json.dumps(data), headers=merged)
        self._log_response(resp)
        return resp

    def delete(self, path: str, headers: dict | None = None) -> APIResponse:
        url = self._url(path)
        merged = {**self.default_headers, **(headers or {})}
        logger.info("DEL  %s", url)
        resp = self.request.delete(url, headers=merged)
        self._log_response(resp)
        return resp

    def patch(self, path: str, data: dict | None = None, headers: dict | None = None) -> APIResponse:
        url = self._url(path)
        merged = {**self.default_headers, **(headers or {})}
        logger.info("PATCH %s body=%s", url, json.dumps(data)[:200])
        resp = self.request.patch(url, data=json.dumps(data), headers=merged)
        self._log_response(resp)
        return resp

    # ── Helpers ──────────────────────────────────────────────────────────────

    def json(self, response: APIResponse) -> Any:
        try:
            return response.json()
        except Exception:
            return {}

    def assert_status(self, response: APIResponse, *expected: int):
        assert response.status in expected, (
            f"Expected status {expected}, got {response.status}\n"
            f"Body: {response.text()[:500]}"
        )

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def _log_response(self, resp: APIResponse):
        logger.info("← %d  (%s)", resp.status, resp.headers.get("content-type", ""))
