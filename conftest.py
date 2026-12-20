import os

import boto3
import pytest
from moto import mock_aws

from backend.local_server import create_mock_resources


@pytest.fixture
def aws(monkeypatch):
    """Empty in-memory tables and topic, so tests never touch a real account."""
    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.setenv(key, "testing")
    monkeypatch.setenv("AGENT_MODE", "fallback")
    with mock_aws():
        import store
        store._tables.clear()
        create_mock_resources()
        yield boto3
        store._tables.clear()
