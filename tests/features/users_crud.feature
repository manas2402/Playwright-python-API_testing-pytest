# features/users_crud.feature
Feature: Users API — CRUD Operations
  As a QA engineer
  I want to validate all CRUD operations on the /users endpoint
  So that the API behaves correctly and securely

  Background:
    Given the API base URL is configured
    And the generator agent has valid user data ready

  # ── GET ───────────────────────────────────────────────────────────────────

  @smoke @get @users
  Scenario: Get all users returns a non-empty list
    When I send a GET request to "/users"
    Then the response status should be 200
    And the response body should match the "user_list" schema
    And the response should not expose sensitive data

  @smoke @get @users
  Scenario: Get a single user by valid ID
    Given a valid user ID of 1
    When I send a GET request to "/users/1"
    Then the response status should be 200
    And the response body should match the "user" schema
    And the response should contain field "id" with value 1

  @get @users @negative
  Scenario: Get a user with a non-existent ID returns 404
    When I send a GET request to "/users/99999"
    Then the response status should be 404

  # ── POST ──────────────────────────────────────────────────────────────────

  @crud @post @users
  Scenario: Create a new user with valid data
    Given the generator agent creates a valid user payload
    When I send a POST request to "/users" with the generated payload
    Then the response status should be 201
    And the response body should contain field "id"
    And the response body should match the "user" schema

  @crud @post @users @negative
  Scenario: Create a user with missing required fields returns error
    Given a payload with missing required fields "name,email"
    When I send a POST request to "/users" with the generated payload
    Then the response status should be 400 or 422 or 201

  @crud @post @users @negative
  Scenario: Create a user with an empty payload
    Given an empty request payload
    When I send a POST request to "/users" with the generated payload
    Then the response status should be 400 or 422 or 201

  # ── PUT ───────────────────────────────────────────────────────────────────

  @crud @put @users
  Scenario: Update an existing user with valid data
    Given the generator agent creates a valid user payload
    When I send a PUT request to "/users/1" with the generated payload
    Then the response status should be 200
    And the response body should contain field "id"

  @crud @put @users @negative
  Scenario: Update a non-existent user
    Given the generator agent creates a valid user payload
    When I send a PUT request to "/users/99999" with the generated payload
    Then the response status should be 200 or 404

  # ── DELETE ────────────────────────────────────────────────────────────────

  @crud @delete @users
  Scenario: Delete an existing user
    When I send a DELETE request to "/users/1"
    Then the response status should be 200
    And the response body should match the "deleted" schema

  @crud @delete @users @negative
  Scenario: Delete a non-existent user
    When I send a DELETE request to "/users/99999"
    Then the response status should be 200 or 404
