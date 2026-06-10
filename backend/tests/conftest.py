"""Pytest configuration and fixtures.

Tests run against a throwaway SQLite DB with the deterministic `fake` LLM and the
RAG singletons swapped for fakes — so the whole suite is fast, offline, and needs
no API key, no Postgres, no MiniLM/ChromaDB download, and no ingested corpus.
"""
import os
import pathlib

# Must be set BEFORE the app (and its cached Settings) are imported.
_DB = pathlib.Path("_pytest.db")
if _DB.exists():
    _DB.unlink()
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./_pytest.db")
os.environ.setdefault("LLM_PROVIDER", "fake")
os.environ.setdefault("ENV", "test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    from tests.fakes import FakeEmbedder, FakeRetriever, FakeVectorStore

    monkeypatch.setattr("app.api.deps.get_retriever", lambda: FakeRetriever())
    monkeypatch.setattr("app.api.deps.get_vector_store", lambda: FakeVectorStore())
    monkeypatch.setattr("app.api.deps.get_embedder", lambda: FakeEmbedder())

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
