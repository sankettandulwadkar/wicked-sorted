"""FastAPI app: versioned /v1 endpoints."""

from fastapi import FastAPI
from pydantic import BaseModel
from pydantic import Field

from wicked_sorted.agents.judge import DEFAULT_SELL_CUTOFF
from wicked_sorted.agents.judge import judge
from wicked_sorted.models import Card
from wicked_sorted.models import ItemIn
from wicked_sorted.skills import rules_pack

MAX_ITEMS = 20

app = FastAPI(title="Wicked Sorted API", version="0.1.0")


class SortRequest(BaseModel):
    """Items to sort for one town."""

    town: str = Field(min_length=1, max_length=60)
    items: list[ItemIn] = Field(min_length=1, max_length=MAX_ITEMS)
    sell_cutoff: float = Field(default=DEFAULT_SELL_CUTOFF, ge=0)


class SortResponse(BaseModel):
    """One card per item."""

    town_covered: bool
    cards: list[Card]


@app.get("/v1/health")
def health() -> dict[str, str]:
    """Liveness check used by the post-deploy smoke test."""
    return {"status": "ok"}


@app.post("/v1/sort")
def sort_items(request: SortRequest) -> SortResponse:
    """Returns a verdict card for each named item."""
    cards = []
    for item in request.items:
        rules = rules_pack.lookup(item.name, request.town)
        # Until the Donation finder lands, a donatable category counts as
        # accepted by the approved organization list.
        accepted = bool(rules and rules.category.donatable)
        cards.append(judge(item, rules, accepted, sell_cutoff=request.sell_cutoff))
    covered = rules_pack.load_town_overlay(request.town) is not None
    return SortResponse(town_covered=covered, cards=cards)
