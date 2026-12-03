"""Loads API keys from AWS Secrets Manager when running on AWS.

Locally the keys come from backend/.env instead.
"""

import json
import os
from typing import Any

SECRET_ID_VAR = "WS_SECRET_ID"
SECRET_REGION_VAR = "WS_SECRET_REGION"
KEYS = ("ANTHROPIC_API_KEY", "GOOGLE_MAPS_API_KEY")


def _secretsmanager() -> Any:  # pragma: no cover - needs AWS
    # Imported here: boto3 ships with the Lambda runtime but not the local app.
    # pylint: disable-next=import-outside-toplevel
    import boto3  # type: ignore[import-untyped]

    return boto3.client("secretsmanager", region_name=os.environ.get(SECRET_REGION_VAR))


def load_keys(client: Any = None) -> None:
    """Copies the keys this API needs from the secret into the environment."""
    secret_id = os.environ.get(SECRET_ID_VAR)
    if not secret_id or all(os.environ.get(key) for key in KEYS):
        return
    client = client or _secretsmanager()
    values = json.loads(client.get_secret_value(SecretId=secret_id)["SecretString"])
    for key in KEYS:
        if key in values and not os.environ.get(key):
            os.environ[key] = values[key]
