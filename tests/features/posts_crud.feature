# features/posts_crud.feature
Feature: Posts API — CRUD Operations
  As a QA engineer
  I want to validate all CRUD operations on the /posts endpoint
  So that the API handles create, read, update, delete correctly

  Background:
    Given the API base URL is configured
    And the generator agent has valid user data ready

  # ── GET ───────────────────────────────────────────────────────────────────

  @smoke @get @posts
  Scenario: Get all posts returns a non-empty list
    When I send a GET request to "/posts"
    Then the response status should be 200
    And the response body should match the "post_list" schema
    And the response should not expose sensitive data

  @smoke @get @posts
  Scenario: Get a single post by valid ID
    When I send a GET request to "/posts/1"
    Then the response status should be 200
    And the response body should match the "post" schema
    And the response body should contain field "userId"
    And the response body should contain field "title"
    And the response body should contain field "body"

  @get @posts @negative
  Scenario: Get a post with an invalid string ID
    When I send a GET request to "/posts/invalid-id"
    Then the response status should be 404

  # ── POST ──────────────────────────────────────────────────────────────────

  @crud @post @posts
  Scenario: Create a new post with valid data
    Given the generator agent creates a valid post payload
    When I send a POST request to "/posts" with the generated payload
    Then the response status should be 201
    And the response body should contain field "id"
    And the response body should contain field "title"

  @crud @post @posts @negative
  Scenario: Create a post with empty payload
    Given an empty request payload
    When I send a POST request to "/posts" with the generated payload
    Then the response status should be 400 or 422 or 201

  # ── PUT ───────────────────────────────────────────────────────────────────

  @crud @put @posts
  Scenario: Update a post with valid data
    Given the generator agent creates a valid post payload
    When I send a PUT request to "/posts/1" with the generated payload
    Then the response status should be 200
    And the response body should contain field "id"
    And the response body should contain field "title"

  # ── DELETE ────────────────────────────────────────────────────────────────

  @crud @delete @posts
  Scenario: Delete an existing post
    When I send a DELETE request to "/posts/1"
    Then the response status should be 200
    And the response body should match the "deleted" schema

  @crud @delete @posts @negative
  Scenario: Delete post with non-existent ID
    When I send a DELETE request to "/posts/99999"
    Then the response status should be 200 or 404
