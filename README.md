# 🤖 AI-Powered API Test Framework
### Playwright + Python + Gherkin + AI Agents

A production-grade API testing framework with three intelligent AI agents, BDD Gherkin specs, schema validation, and built-in security testing.

---

## 🏗 Architecture

```
api_testing_framework/
├── agents/
│   ├── planner_agent.py      # 📋 Plans test strategy & risk analysis
│   ├── generator_agent.py    # ⚙️  Generates valid/invalid/attack payloads
│   └── healer_agent.py       # 🩺 Detects & auto-heals test failures
├── schemas/
│   └── validators.py         # JSON Schema + Pydantic validation
├── utils/
│   ├── api_client.py         # Playwright APIRequestContext wrapper
│   └── security_checker.py   # Security assertions (SQLi, XSS, headers…)
├── tests/
│   ├── conftest.py           # Pytest fixtures & agent wiring
│   ├── features/             # Gherkin .feature files
│   │   ├── users_crud.feature
│   │   ├── posts_crud.feature
│   │   └── security.feature
│   └── step_defs/
│       └── test_steps.py     # Given/When/Then implementations
├── reports/                  # Auto-generated HTML reports
├── pytest.ini
└── requirements.txt
```

---

## 🤖 AI Agents

### 📋 PlannerAgent
- Analyses each API endpoint and assigns **risk level** (`LOW → CRITICAL`)
- Generates **test priority** (P0–P3) per HTTP method
- Produces a phased **execution plan** (Smoke → Functional → Security)
- Recommends security checks and schema validations per endpoint
- Prints a session-end summary of all planned test cases

### ⚙️ GeneratorAgent
- Generates **realistic payloads** using Faker (users, posts, comments)
- Produces **negative test data**: missing fields, wrong types, nulls, extras
- Generates **attack payloads**: SQL injection strings, XSS vectors, oversized bodies, Unicode, path traversal IDs
- Generates **invalid auth headers** for security testing

### 🩺 HealerAgent
- **Diagnoses** failures: timeout, rate-limit, auth failure, schema drift, 5xx, network error
- Applies **healing strategies**: exponential backoff, token refresh, data re-seed
- Provides **human-readable fix suggestions** for each failure type
- Generates a **session-end healing report** with success rate

---

## 🥒 Gherkin Features

| Feature File         | Scenarios | Tags                                         |
|----------------------|-----------|----------------------------------------------|
| `users_crud.feature` | 10        | smoke, crud, get, post, put, delete, negative |
| `posts_crud.feature` | 9         | smoke, crud, get, post, put, delete, negative |
| `security.feature`   | 10        | security, sql_injection, xss, auth, headers   |

---

## 🛡 Security Tests Covered

| Attack Vector         | Test Approach                                      |
|-----------------------|----------------------------------------------------|
| SQL Injection         | Injected strings in body and query params          |
| XSS                   | Script tags in body, checked for unescaped echo    |
| Oversized Payload     | 100 KB+ bodies — checks for graceful rejection     |
| Missing Auth          | No/invalid Authorization header                    |
| Path Traversal        | `../` sequences in resource IDs                    |
| Sensitive Data Leak   | `password`, `secret`, `token` in responses         |
| Content-Type Header   | Ensures `application/json` is declared             |
| Stack Trace Exposure  | Regex patterns for Python/Java/SQL errors          |

---

## ✅ Schema Validation

Uses **jsonschema** (Draft 7) for structural checks and **Pydantic v2** for type safety.

Schemas defined: `user`, `user_list`, `post`, `post_list`, `error`, `deleted`

Each schema validates: required fields, field types, value constraints, no extra sensitive fields.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Run all tests
```bash
cd api_testing_framework
pytest
```

### 3. Run by tag
```bash
# Smoke tests only
pytest -m smoke

# Security tests only
pytest -m security

# CRUD tests only
pytest -m crud

# Users only
pytest -m users

# Combined
pytest -m "smoke and users"
pytest -m "security and not auth"
```

### 4. Run specific feature
```bash
pytest tests/step_defs/test_steps.py -m "post and users"
```

### 5. View HTML report
```
open reports/report.html
```

---

## 📊 Test Matrix

| Method | Endpoint   | Happy Path | Not Found | Bad Input | Security | Schema |
|--------|------------|:----------:|:---------:|:---------:|:--------:|:------:|
| GET    | /users     | ✅         | ✅        | —         | ✅       | ✅     |
| GET    | /users/:id | ✅         | ✅        | —         | ✅       | ✅     |
| POST   | /users     | ✅         | —         | ✅        | ✅       | ✅     |
| PUT    | /users/:id | ✅         | ✅        | ✅        | —        | ✅     |
| DELETE | /users/:id | ✅         | ✅        | —         | —        | ✅     |
| GET    | /posts     | ✅         | ✅        | —         | ✅       | ✅     |
| GET    | /posts/:id | ✅         | —         | ✅        | —        | ✅     |
| POST   | /posts     | ✅         | —         | ✅        | —        | ✅     |
| PUT    | /posts/:id | ✅         | —         | —         | —        | ✅     |
| DELETE | /posts/:id | ✅         | ✅        | —         | —        | ✅     |

---

## 🔧 Configuration

Edit `pytest.ini` for:
- Log level and format
- Test paths
- HTML report output location
- Custom markers

Edit `tests/conftest.py` to change `BASE_URL` or add new endpoint plans to PlannerAgent.

---

## 🧩 Extending the Framework

### Add a new endpoint
1. Add a `.feature` file in `tests/features/`
2. Register the endpoint in `conftest.py` planner
3. Add any new step definitions to `test_steps.py`
4. Add a schema to `schemas/validators.py` if needed

### Add a new security check
1. Add the check method to `utils/security_checker.py`
2. Write a `Then` step in `test_steps.py`
3. Add a Gherkin scenario in `security.feature`
