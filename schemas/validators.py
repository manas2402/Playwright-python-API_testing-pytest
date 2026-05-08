"""
Schema definitions and Schema Validator utility.
Uses jsonschema for structural validation + pydantic for type safety.
"""

import logging
from typing import Any
import jsonschema
from jsonschema import validate, ValidationError, Draft7Validator
from pydantic import BaseModel, EmailStr, HttpUrl, field_validator

logger = logging.getLogger(__name__)

# ── JSON Schemas (used by jsonschema) ────────────────────────────────────────

USER_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "User",
    "type": "object",
    "required": ["id", "name", "email", "username"],
    "properties": {
        "id":       {"type": "integer", "minimum": 1},
        "name":     {"type": "string",  "minLength": 1, "maxLength": 255},
        "username": {"type": "string",  "minLength": 1, "maxLength": 100},
        "email":    {"type": "string",  "format": "email"},
        "phone":    {"type": "string"},
        "website":  {"type": "string"},
        "address": {
            "type": "object",
            "properties": {
                "street":  {"type": "string"},
                "suite":   {"type": "string"},
                "city":    {"type": "string"},
                "zipcode": {"type": "string"},
                "geo": {
                    "type": "object",
                    "properties": {
                        "lat": {"type": "string"},
                        "lng": {"type": "string"},
                    },
                },
            },
        },
        "company": {
            "type": "object",
            "properties": {
                "name":        {"type": "string"},
                "catchPhrase": {"type": "string"},
                "bs":          {"type": "string"},
            },
        },
    },
    "additionalProperties": True,
}

USER_LIST_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "UserList",
    "type": "array",
    "minItems": 1,
    "items": USER_SCHEMA,
}

POST_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "Post",
    "type": "object",
    "required": ["id", "userId", "title", "body"],
    "properties": {
        "id":     {"type": "integer", "minimum": 1},
        "userId": {"type": "integer", "minimum": 1},
        "title":  {"type": "string",  "minLength": 1},
        "body":   {"type": "string",  "minLength": 1},
    },
    "additionalProperties": False,
}

POST_LIST_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "PostList",
    "type": "array",
    "minItems": 1,
    "items": POST_SCHEMA,
}

ERROR_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "ErrorResponse",
    "type": "object",
    "properties": {
        "message": {"type": "string"},
        "error":   {"type": "string"},
        "status":  {"type": "integer"},
    },
}

DELETED_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "DeletedResponse",
    "type": "object",
    "properties": {},
}


# ── Pydantic Models (strict runtime type checking) ───────────────────────────

class GeoModel(BaseModel):
    lat: str
    lng: str


class AddressModel(BaseModel):
    street: str
    suite: str
    city: str
    zipcode: str
    geo: GeoModel


class CompanyModel(BaseModel):
    name: str
    catchPhrase: str
    bs: str


class UserModel(BaseModel):
    id: int
    name: str
    username: str
    email: str
    phone: str | None = None
    website: str | None = None
    address: AddressModel | None = None
    company: CompanyModel | None = None


class PostModel(BaseModel):
    id: int
    userId: int
    title: str
    body: str


# ── Schema Validator ─────────────────────────────────────────────────────────

class SchemaValidator:
    """
    Validates API responses against JSON schemas and Pydantic models.
    Collects all errors rather than failing on the first one.
    """

    REGISTRY: dict[str, dict] = {
        "user":       USER_SCHEMA,
        "user_list":  USER_LIST_SCHEMA,
        "post":       POST_SCHEMA,
        "post_list":  POST_LIST_SCHEMA,
        "error":      ERROR_SCHEMA,
        "deleted":    DELETED_SCHEMA,
    }

    def validate(self, data: Any, schema_name: str) -> tuple[bool, list[str]]:
        """
        Validate data against a named schema.
        Returns (is_valid, list_of_error_messages).
        """
        schema = self.REGISTRY.get(schema_name)
        if schema is None:
            return False, [f"Unknown schema: '{schema_name}'"]

        validator = Draft7Validator(schema)
        errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))

        if errors:
            messages = [
                f"[{'.'.join(str(p) for p in e.path) or 'root'}] {e.message}"
                for e in errors
            ]
            logger.warning("[SchemaValidator] ❌ %d error(s) for schema '%s': %s",
                           len(messages), schema_name, messages)
            return False, messages

        logger.info("[SchemaValidator] ✅ Schema '%s' passed", schema_name)
        return True, []

    def validate_with_pydantic(self, data: dict, model_cls) -> tuple[bool, list[str]]:
        """Validate data using a Pydantic model."""
        try:
            model_cls(**data)
            return True, []
        except Exception as exc:
            errors = [str(e) for e in exc.errors()] if hasattr(exc, "errors") else [str(exc)]
            return False, errors

    def assert_valid(self, data: Any, schema_name: str):
        """Assert validation passes; raises AssertionError with details on failure."""
        valid, errors = self.validate(data, schema_name)
        assert valid, f"Schema validation failed for '{schema_name}':\n" + "\n".join(errors)

    def assert_field_present(self, data: dict, *fields: str):
        missing = [f for f in fields if f not in data]
        assert not missing, f"Missing required fields: {missing}"

    def assert_no_sensitive_fields(self, data: Any, sensitive: list[str] | None = None):
        """Ensure sensitive fields are not leaked in responses."""
        sensitive = sensitive or ["password", "secret", "token", "credit_card", "ssn", "private_key"]
        leaked = []
        flat = self._flatten(data)
        for key in flat:
            if any(s in key.lower() for s in sensitive):
                leaked.append(key)
        assert not leaked, f"Sensitive fields leaked in response: {leaked}"

    def _flatten(self, data: Any, prefix: str = "") -> list[str]:
        keys = []
        if isinstance(data, dict):
            for k, v in data.items():
                full_key = f"{prefix}.{k}" if prefix else k
                keys.append(full_key)
                keys.extend(self._flatten(v, full_key))
        elif isinstance(data, list):
            for i, item in enumerate(data):
                keys.extend(self._flatten(item, f"{prefix}[{i}]"))
        return keys
