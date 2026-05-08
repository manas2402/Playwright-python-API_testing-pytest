"""
AI Generator Agent
Responsible for generating realistic test data, edge-case payloads,
malicious inputs for security testing, and schema-compliant bodies.
"""

import random
import string
import logging
from typing import Any
from faker import Faker

logger = logging.getLogger(__name__)
fake = Faker()


class GeneratorAgent:
    """
    AI Generator Agent: Produces all test data needed by test cases.
    Generates valid payloads, invalid payloads, edge cases, and attack strings.
    """

    # ── Security / Attack Payloads ───────────────────────────────────────────

    SQL_INJECTIONS = [
        "' OR '1'='1",
        "'; DROP TABLE users; --",
        "1 UNION SELECT * FROM users--",
        "' OR 1=1--",
        "admin'--",
        "1; SELECT * FROM information_schema.tables",
    ]

    XSS_PAYLOADS = [
        "<script>alert('xss')</script>",
        "<img src=x onerror=alert(1)>",
        "javascript:alert(document.cookie)",
        "<svg onload=alert(1)>",
        '"><script>alert(String.fromCharCode(88,83,83))</script>',
    ]

    OVERSIZED_STRINGS = [
        "A" * 10_001,
        "B" * 100_000,
        " " * 5_000,
        "\x00" * 500,
    ]

    SPECIAL_CHARS = ['<', '>', '"', "'", '&', '{', '}', '|', '\\', '^', '`']

    def __init__(self, seed: int | None = None):
        if seed:
            Faker.seed(seed)
            random.seed(seed)
        logger.info("[GeneratorAgent] Initialized (seed=%s)", seed)

    # ── Valid Data Generators ────────────────────────────────────────────────

    def valid_user(self, **overrides) -> dict:
        """Generate a valid user payload."""
        data = {
            "name":     fake.name(),
            "email":    fake.unique.email(),
            "phone":    fake.phone_number()[:15],
            "username": fake.user_name(),
            "address":  fake.address().replace("\n", ", "),
            "website":  fake.url(),
            "company":  {"name": fake.company(), "bs": fake.bs()},
        }
        data.update(overrides)
        return data

    def valid_post(self, user_id: int | None = None, **overrides) -> dict:
        """Generate a valid post payload."""
        data = {
            "userId": user_id or random.randint(1, 10),
            "title":  fake.sentence(nb_words=6).rstrip("."),
            "body":   fake.paragraph(nb_sentences=4),
        }
        data.update(overrides)
        return data

    def valid_comment(self, post_id: int | None = None, **overrides) -> dict:
        data = {
            "postId": post_id or random.randint(1, 100),
            "name":   fake.sentence(nb_words=4).rstrip("."),
            "email":  fake.email(),
            "body":   fake.paragraph(nb_sentences=2),
        }
        data.update(overrides)
        return data

    # ── Invalid / Edge Case Generators ──────────────────────────────────────

    def missing_required_fields(self, full_payload: dict, required: list[str]) -> dict:
        """Return payload with required fields removed."""
        return {k: v for k, v in full_payload.items() if k not in required}

    def wrong_types_payload(self, template: dict) -> dict:
        """Flip field types to wrong types."""
        mutated = {}
        for k, v in template.items():
            if isinstance(v, str):
                mutated[k] = random.randint(1, 999)
            elif isinstance(v, int):
                mutated[k] = fake.word()
            elif isinstance(v, dict):
                mutated[k] = fake.word()
            else:
                mutated[k] = None
        return mutated

    def empty_payload(self) -> dict:
        return {}

    def null_fields_payload(self, template: dict) -> dict:
        return {k: None for k in template}

    def extra_fields_payload(self, base: dict) -> dict:
        """Add unexpected extra fields."""
        extra = base.copy()
        extra["__extra_field__"] = fake.word()
        extra["injected"] = "<script>alert(1)</script>"
        extra["admin"] = True
        return extra

    # ── Security Payload Generators ──────────────────────────────────────────

    def sql_injection_payloads(self) -> list[dict]:
        """Generate POST bodies containing SQL injection strings."""
        return [
            {"name": sql, "email": fake.email()} for sql in self.SQL_INJECTIONS
        ]

    def xss_payloads(self) -> list[dict]:
        return [
            {"name": xss, "email": fake.email()} for xss in self.XSS_PAYLOADS
        ]

    def oversized_payload(self) -> dict:
        return {
            "name":  self.OVERSIZED_STRINGS[0],
            "email": fake.email(),
            "body":  self.OVERSIZED_STRINGS[1],
        }

    def special_chars_payload(self) -> dict:
        return {
            "name":  "".join(self.SPECIAL_CHARS),
            "email": fake.email(),
            "body":  "Test " + "".join(self.SPECIAL_CHARS),
        }

    def path_traversal_ids(self) -> list[str]:
        return [
            "../etc/passwd",
            "..%2F..%2Fetc%2Fpasswd",
            "1%00",
            "%27",
        ]

    def negative_ids(self) -> list[int | str]:
        return [-1, 0, -9999, 999_999_999]

    def unicode_payload(self) -> dict:
        return {
            "name":  "测试用户 🔥 тест",
            "email": fake.email(),
            "body":  "Unicode: 日本語 العربية Ελληνικά",
        }

    # ── Auth Headers ─────────────────────────────────────────────────────────

    def valid_auth_header(self, token: str = "test-token-123") -> dict:
        return {"Authorization": f"Bearer {token}"}

    def invalid_auth_headers(self) -> list[dict]:
        return [
            {},                                         # missing
            {"Authorization": "Bearer "},              # empty token
            {"Authorization": "InvalidScheme token"},  # wrong scheme
            {"Authorization": "Bearer " + "x" * 512}, # huge token
            {"Authorization": "Bearer expired.jwt.token"},
        ]

    # ── Bulk Generator ───────────────────────────────────────────────────────

    def bulk_users(self, count: int = 5) -> list[dict]:
        return [self.valid_user() for _ in range(count)]

    def random_id(self, max_val: int = 10) -> int:
        return random.randint(1, max_val)

    def nonexistent_id(self) -> int:
        return random.randint(99_000, 99_999)
