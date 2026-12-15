"""Foundation test fixtures without live providers."""
import pytest
from fastapi.testclient import TestClient
from bot import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
