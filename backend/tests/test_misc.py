from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.core.config import settings
from app.core.rate_limit import RateLimiter
from app.modules.auth.schemas import RegisterRequest
from app.modules.businesses.routes import (
    BranchCreate,
    BranchUpdate,
    ServiceCreate,
    clean_updates,
)
from app.modules.public.routes import like_pattern


def fake_request(ip="1.2.3.4"):
    return SimpleNamespace(client=SimpleNamespace(host=ip))


def test_rate_limiter_blocks_after_limit(monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    limiter = RateLimiter("test", max_calls=2, window_seconds=60)

    limiter(fake_request())
    limiter(fake_request())

    with pytest.raises(HTTPException) as exc:
        limiter(fake_request())

    assert exc.value.status_code == 429
    assert "Retry-After" in exc.value.headers

    limiter(fake_request("5.6.7.8"))  # other clients are unaffected


def test_like_pattern_escapes_wildcards():
    assert like_pattern(" 50%_off ") == "%50\\%\\_off%"


def test_invalid_timezone_is_rejected():
    base = dict(name="Main", address="x", city="Tehran")

    BranchCreate(**base, timezone="Asia/Tehran")

    with pytest.raises(ValidationError):
        BranchCreate(**base, timezone="Mars/Olympus")

    with pytest.raises(ValidationError):
        BranchUpdate(timezone="not-a-timezone")


def test_patch_with_explicit_null_is_rejected():
    update = BranchUpdate.model_validate({"name": None})

    with pytest.raises(HTTPException) as exc:
        clean_updates(update, {"name"})

    assert exc.value.status_code == 422


def test_patch_without_the_field_is_fine():
    update = BranchUpdate.model_validate({"city": "Tehran"})

    assert clean_updates(update, {"name", "city"}) == {"city": "Tehran"}


def test_full_name_longer_than_db_column_is_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="x" * 121,
            email="a@example.com",
            password="12345678",
        )


def test_absurd_service_values_are_rejected():
    with pytest.raises(ValidationError):
        ServiceCreate(name="Cut", duration_minutes=60, price_amount=10**12)

    with pytest.raises(ValidationError):
        ServiceCreate(name="Cut", duration_minutes=100000, price_amount=1)
