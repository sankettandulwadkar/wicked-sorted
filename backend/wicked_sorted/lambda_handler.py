"""AWS Lambda entry point: the FastAPI app behind API Gateway."""

import os

from mangum import Mangum

from wicked_sorted import secrets
from wicked_sorted.api.app import app
from wicked_sorted.api.app import mount_web

secrets.load_keys()
if os.environ.get("WS_WEB_DIR"):
    mount_web(os.environ["WS_WEB_DIR"])
handler = Mangum(app, lifespan="off")
