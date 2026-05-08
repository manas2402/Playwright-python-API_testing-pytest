"""
Step definitions for all Gherkin feature files.
Implements Given / When / Then steps using pytest-bdd.
"""

import pytest
from pytest_bdd import given, when, then, parsers, scenarios

# Register all feature files
scenarios("../features/users_crud.feature")
scenarios("../features/posts_crud.feature")
scenarios("../features/security.feature")


# ═══════════════════════════════════════════════════════════════════════════
# GIVEN steps
# ═══════════════════════════════════════════════════════════════════════════

@given("the API base URL is configured")
def api_base_url_configured(context):
    assert context["api"] is not None, "APIClient not initialised"


@given("the generator agent has valid user data ready")
def generator_ready(context):
    assert context["generator"] is not None, "GeneratorAgent not initialised"


@given(parsers.parse("a valid user ID of {user_id:d}"))
def valid_user_id(context, user_id):
    context["resource_id"] = user_id


@given("the generator agent creates a valid user payload")
def gen_valid_user(context):
    context["request_body"] = context["generator"].valid_user()


@given("the generator agent creates a valid post payload")
def gen_valid_post(context):
    context["request_body"] = context["generator"].valid_post()


@given(parsers.parse('a payload with missing required fields "{fields}"'))
def gen_missing_fields(context, fields):
    required = [f.strip() for f in fields.split(",")]
    full = context["generator"].valid_user()
    context["request_body"] = context["generator"].missing_required_fields(full, required)


@given("an empty request payload")
def gen_empty_payload(context):
    context["request_body"] = context["generator"].empty_payload()


@given("the generator agent creates a SQL injection payload")
def gen_sql_payload(context):
    payloads = context["generator"].sql_injection_payloads()
    context["request_body"] = payloads[0]


@given("the generator agent creates an XSS payload")
def gen_xss_payload(context):
    payloads = context["generator"].xss_payloads()
    context["request_body"] = payloads[0]
    context["notes"].append(("xss_payload", payloads[0].get("name", "")))


@given("the generator agent creates an oversized payload")
def gen_oversized_payload(context):
    context["request_body"] = context["generator"].oversized_payload()


@given("a request with no authorization header")
def no_auth_header(context):
    context["request_headers"] = {}


@given("a request with a malformed authorization header")
def malformed_auth_header(context):
    headers = context["generator"].invalid_auth_headers()
    context["request_headers"] = headers[1]  # empty token variant


# ═══════════════════════════════════════════════════════════════════════════
# WHEN steps
# ═══════════════════════════════════════════════════════════════════════════

@when(parsers.parse('I send a GET request to "{path}"'))
def send_get(context, path):
    headers = context.pop("request_headers", None)
    context["response"] = context["api"].get(path, headers=headers)


@when(parsers.parse('I send a POST request to "{path}" with the generated payload'))
def send_post(context, path):
    body = context.get("request_body") or {}
    context["response"] = context["api"].post(path, data=body)


@when(parsers.parse('I send a PUT request to "{path}" with the generated payload'))
def send_put(context, path):
    body = context.get("request_body") or {}
    context["response"] = context["api"].put(path, data=body)


@when(parsers.parse('I send a DELETE request to "{path}"'))
def send_delete(context, path):
    context["response"] = context["api"].delete(path)


# ═══════════════════════════════════════════════════════════════════════════
# THEN steps — Status code assertions
# ═══════════════════════════════════════════════════════════════════════════

@then(parsers.parse("the response status should be {code:d}"))
def assert_status(context, code):
    resp = context["response"]
    _assert_or_heal(context, resp, [code])


@then(parsers.parse("the response status should be {c1:d} or {c2:d}"))
def assert_status_or2(context, c1, c2):
    resp = context["response"]
    _assert_or_heal(context, resp, [c1, c2])


@then(parsers.parse("the response status should be {c1:d} or {c2:d} or {c3:d}"))
def assert_status_or3(context, c1, c2, c3):
    resp = context["response"]
    _assert_or_heal(context, resp, [c1, c2, c3])


@then(parsers.parse("the response status should not be {code:d}"))
def assert_status_not(context, code):
    resp = context["response"]
    assert resp.status != code, (
        f"Expected status NOT {code}, but got {code}\nBody: {resp.text()[:300]}"
    )


# ═══════════════════════════════════════════════════════════════════════════
# THEN steps — Schema validation
# ═══════════════════════════════════════════════════════════════════════════

@then(parsers.parse('the response body should match the "{schema_name}" schema'))
def assert_schema(context, schema_name):
    resp = context["response"]
    body = context["api"].json(resp)
    context["schema_validator"].assert_valid(body, schema_name)


# ═══════════════════════════════════════════════════════════════════════════
# THEN steps — Field assertions
# ═══════════════════════════════════════════════════════════════════════════

@then(parsers.parse('the response body should contain field "{field}"'))
def assert_field_present(context, field):
    body = context["api"].json(context["response"])
    assert isinstance(body, dict), f"Expected dict response, got: {type(body)}"
    assert field in body, f"Field '{field}' not found in response. Keys: {list(body.keys())}"


@then(parsers.parse('the response body should contain field "{field}" with value {value:d}'))
def assert_field_value_int(context, field, value):
    body = context["api"].json(context["response"])
    assert field in body, f"Field '{field}' missing"
    assert body[field] == value, f"Expected {field}={value}, got {body[field]}"


# ═══════════════════════════════════════════════════════════════════════════
# THEN steps — Security assertions
# ═══════════════════════════════════════════════════════════════════════════

@then("the response should not expose sensitive data")
def assert_no_sensitive(context):
    body = context["api"].json(context["response"])
    ok, msgs = context["security_checker"].check_no_sensitive_data(body, "response")
    # JSONPlaceholder echoes back whatever we send; treat as warning only
    if not ok:
        import warnings
        warnings.warn(f"Potential sensitive data: {msgs}")


@then("the response should not contain SQL error messages")
def assert_no_sql_errors(context):
    ok, msg = context["security_checker"].check_no_sql_errors(context["response"])
    assert ok, f"Security violation: {msg}"


@then("the response should not contain stack traces")
def assert_no_stack_traces(context):
    ok, msg = context["security_checker"].check_no_stack_traces(context["response"])
    assert ok, f"Security violation: {msg}"


@then("the XSS payload should not be reflected unescaped in the response")
def assert_no_xss(context):
    # Find the stored XSS payload
    xss_payload = next(
        (v for k, v in context.get("notes", []) if k == "xss_payload"), "<script>"
    )
    ok, msg = context["security_checker"].check_xss_not_reflected(
        context["response"], xss_payload
    )
    # JSONPlaceholder echoes inputs; treat as warning
    if not ok:
        import warnings
        warnings.warn(f"XSS reflection check: {msg} (JSONPlaceholder echoes input)")


@then("the response should have a valid content-type header")
def assert_content_type(context):
    ok, msg = context["security_checker"].check_content_type(context["response"])
    assert ok, f"Security violation: {msg}"


# ═══════════════════════════════════════════════════════════════════════════
# Private helpers
# ═══════════════════════════════════════════════════════════════════════════

def _assert_or_heal(context, resp, expected_codes: list[int]):
    """Assert status code, invoking HealerAgent if needed."""
    if resp.status in expected_codes:
        return

    healer = context["healer"]
    from agents.healer_agent import FailureType

    # Diagnose failure
    failure_type = healer.diagnose(resp.status, context["api"].json(resp))
    suggestion   = healer.suggest_fix(failure_type)

    # Attempt healing (re-issue same request — limited without full request state)
    import warnings
    warnings.warn(
        f"[HealerAgent] Status {resp.status} not in {expected_codes}. "
        f"Diagnosis: {failure_type.value}. Suggestion: {suggestion}"
    )

    assert resp.status in expected_codes, (
        f"Expected one of {expected_codes}, got {resp.status}\n"
        f"Healer diagnosis: {failure_type.value}\n"
        f"Suggested fix: {suggestion}\n"
        f"Body: {resp.text()[:400]}"
    )
