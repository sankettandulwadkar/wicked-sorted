# Wicked Sorted back end

Python + FastAPI, deployed to AWS Lambda behind API Gateway (deployment comes in a later PR).

## Run locally

One-time setup:

```bash
cd backend
python3 -m venv ../.venv && ../.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env   # then paste your Anthropic key into .env
```

Start the API (from `backend/`):

```bash
set -a; source .env; set +a; ../.venv/bin/uvicorn wicked_sorted.api.app:app --reload
```

Then open http://127.0.0.1:8000/docs:

- `POST /v1/sort/photo`: upload a photo (JPEG, PNG or WebP, up to 5 MB) and a town.
- `POST /v1/sort`: typed item names; needs no key.

Run the tests (no key needed; Claude is faked): `../.venv/bin/pytest`

## Layout

- `rules/ma/state.json`: statewide rules pack (versioned; later synced to S3).
- `rules/ma/towns/<town>.json`: one overlay per pilot town.
- `wicked_sorted/skills/`: shared skills (rules lookup, hazard check).
- `wicked_sorted/agents/`: one file per agent.
- `wicked_sorted/orchestrator.py`: runs the agents for one scan.
- `wicked_sorted/config.py`: pinned model versions and limits.
- `wicked_sorted/api/`: the versioned `/v1` API.
