# Wicked Sorted back end

Python + FastAPI, deployed to AWS Lambda behind API Gateway (deployment comes in a later PR).

## Run locally

```bash
cd backend
python3 -m venv ../.venv && ../.venv/bin/pip install -r requirements-dev.txt
../.venv/bin/uvicorn wicked_sorted.api.app:app --reload   # needs `pip install uvicorn`
../.venv/bin/pytest
```

## Layout

- `rules/ma/state.json`: statewide rules pack (versioned; later synced to S3).
- `rules/ma/towns/<town>.json`: one overlay per pilot town.
- `wicked_sorted/skills/`: shared skills (rules lookup, hazard check).
- `wicked_sorted/agents/`: one file per agent.
- `wicked_sorted/api/`: the versioned `/v1` API.
