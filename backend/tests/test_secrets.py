import json

from wicked_sorted import secrets


class FakeSecrets:
    def __init__(self):
        self.calls = []

    def get_secret_value(self, SecretId):  # noqa: N803 - boto3 argument name
        self.calls.append(SecretId)
        return {"SecretString": json.dumps({"ANTHROPIC_API_KEY": "from-secret"})}


def test_loads_key_from_secret(monkeypatch):
    monkeypatch.setenv("WS_SECRET_ID", "wicked-sorted/dev")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    fake = FakeSecrets()
    secrets.load_keys(fake)
    assert fake.calls == ["wicked-sorted/dev"]
    import os

    assert os.environ["ANTHROPIC_API_KEY"] == "from-secret"


def test_skips_without_secret_id(monkeypatch):
    monkeypatch.delenv("WS_SECRET_ID", raising=False)
    fake = FakeSecrets()
    secrets.load_keys(fake)
    assert fake.calls == []


def test_skips_when_key_already_set(monkeypatch):
    monkeypatch.setenv("WS_SECRET_ID", "wicked-sorted/dev")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "local")
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "local")
    fake = FakeSecrets()
    secrets.load_keys(fake)
    assert fake.calls == []


def test_lambda_handler_imports(monkeypatch):
    monkeypatch.delenv("WS_SECRET_ID", raising=False)
    from wicked_sorted import lambda_handler

    assert callable(lambda_handler.handler)


def test_web_app_is_served_after_api(tmp_path):
    from fastapi.testclient import TestClient

    from wicked_sorted.api import app as app_module

    (tmp_path / "index.html").write_text("<h1>Wicked Sorted</h1>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app-1a2b.js").write_text("console.log(1)")
    app_module.mount_web(str(tmp_path))
    try:
        client = TestClient(app_module.app)
        page = client.get("/")
        assert "Wicked Sorted" in page.text
        assert page.headers["cache-control"] == "no-cache"
        asset = client.get("/assets/app-1a2b.js")
        assert "immutable" in asset.headers["cache-control"]
        assert client.get("/v1/health").json() == {"status": "ok"}
    finally:
        app_module.app.router.routes.pop()
