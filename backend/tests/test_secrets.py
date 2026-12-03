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
    fake = FakeSecrets()
    secrets.load_keys(fake)
    assert fake.calls == []


def test_lambda_handler_imports(monkeypatch):
    monkeypatch.delenv("WS_SECRET_ID", raising=False)
    from wicked_sorted import lambda_handler

    assert callable(lambda_handler.handler)
