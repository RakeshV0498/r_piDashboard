import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["PIDASH_PASSWORD"] = "test-pass"
os.environ["PIDASH_SECRET"] = "test-secret"
os.environ["PIDASH_DATA_DIR"] = _tmp
os.environ["PIDASH_DB_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["PIDASH_KEYS_DIR"] = f"{_tmp}/keys"
os.environ["PIDASH_STATIC_DIR"] = f"{_tmp}/nostatic"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel

from app import db
from app.main import app


@pytest.fixture()
def client():
    SQLModel.metadata.drop_all(db.get_engine())
    with TestClient(app) as c:
        r = c.post("/api/auth/login", json={"password": "test-pass"})
        assert r.status_code == 200
        yield c


@pytest.fixture()
def anon_client():
    with TestClient(app) as c:
        yield c
