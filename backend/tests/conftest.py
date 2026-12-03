"""
Pytest Configuration and Shared Fixtures
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture(autouse=True, scope="session")
def reload_disposable_domains():
    """
    Force the disposable domain cache to reload once per session.
    This is needed because the module-level cache is populated on first use
    and must reflect the current contents of disposable_domains.txt.
    """
    from app.services.verifier.disposable import reload_domains
    reload_domains()


@pytest.fixture(scope="module")
def client():
    """
    Create a test client for the FastAPI application.
    Uses FastAPI's built-in TestClient (synchronous).
    """
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_emails():
    """Sample email addresses for testing."""
    return [
        "alice@example.com",
        "bob@gmail.com",
        "charlie@yahoo.com",
        "DUPLICATE@example.com",
        "duplicate@example.com",
        "invalid-email-address",
        "missing@",
        "@nodomain.com",
        "user@mailinator.com",  # Disposable
        "user+tag@example.com",
    ]


@pytest.fixture
def sample_valid_emails():
    """Sample valid email addresses."""
    return [
        "user@example.com",
        "firstname.lastname@company.com",
        "user+tag@domain.org",
    ]


@pytest.fixture
def sample_invalid_emails():
    """Sample invalid email addresses."""
    return [
        "not-an-email",
        "missing@",
        "@nodomain.com",
        "spaces in@email.com",
        "",
        "   ",
    ]
