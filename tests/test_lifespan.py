from fastapi.testclient import TestClient

import main


def test_startup_initializes_database(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "init_db", lambda: calls.append(True))
    with TestClient(main.app):
        assert calls == [True]
