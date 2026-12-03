"""AWS Lambda entry point: the FastAPI app behind API Gateway."""

from mangum import Mangum

from wicked_sorted import secrets
from wicked_sorted.api.app import app

secrets.load_keys()
handler = Mangum(app, lifespan="off")
