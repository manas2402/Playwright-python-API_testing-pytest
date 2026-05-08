# features/security.feature
Feature: API Security Validation
  As a security-conscious QA engineer
  I want to verify the API is resilient to common attacks
  So that user data remains safe and the API behaves securely

  Background:
    Given the API base URL is configured
    And the generator agent has valid user data ready

  # ── SQL Injection ─────────────────────────────────────────────────────────

  @security @sql_injection
  Scenario: SQL injection in POST body does not cause server error
    Given the generator agent creates a SQL injection payload
    When I send a POST request to "/users" with the generated payload
    Then the response status should not be 500
    And the response should not contain SQL error messages

  @security @sql_injection
  Scenario: SQL injection in query parameters does not cause server error
    When I send a GET request to "/users?name=' OR '1'='1"
    Then the response status should not be 500
    And the response should not contain SQL error messages

  # ── XSS ──────────────────────────────────────────────────────────────────

  @security @xss
  Scenario: XSS payload in POST body is not reflected unescaped
    Given the generator agent creates an XSS payload
    When I send a POST request to "/users" with the generated payload
    Then the response status should not be 500
    And the XSS payload should not be reflected unescaped in the response

  # ── Oversized Payloads ────────────────────────────────────────────────────

  @security @payload_size
  Scenario: Oversized payload is rejected or handled gracefully
    Given the generator agent creates an oversized payload
    When I send a POST request to "/users" with the generated payload
    Then the response status should not be 500
    And the response should not contain stack traces

  # ── Unauthorized Access ───────────────────────────────────────────────────

  @security @auth
  Scenario: Accessing endpoint with missing auth header
    Given a request with no authorization header
    When I send a GET request to "/users"
    Then the response status should be 200 or 401 or 403
    And the response should not contain stack traces

  @security @auth
  Scenario: Accessing endpoint with malformed auth token
    Given a request with a malformed authorization header
    When I send a GET request to "/users"
    Then the response status should be 200 or 401 or 403
    And the response should not contain stack traces

  # ── Path Traversal ────────────────────────────────────────────────────────

  @security @path_traversal
  Scenario: Path traversal attempt in resource ID
    When I send a GET request to "/users/../posts"
    Then the response status should not be 500
    And the response should not contain stack traces

  # ── Sensitive Data Exposure ───────────────────────────────────────────────

  @security @data_exposure
  Scenario: API response does not expose password fields
    When I send a GET request to "/users/1"
    Then the response status should be 200
    And the response should not expose sensitive data

  @security @data_exposure
  Scenario: API list response does not expose sensitive data
    When I send a GET request to "/users"
    Then the response status should be 200
    And the response should not expose sensitive data

  # ── Response Headers ──────────────────────────────────────────────────────

  @security @headers
  Scenario: Responses include correct Content-Type header
    When I send a GET request to "/users/1"
    Then the response status should be 200
    And the response should have a valid content-type header
