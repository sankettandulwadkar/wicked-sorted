"""FastAPI app: versioned /v1 endpoints."""

from datetime import date
from datetime import datetime
from functools import lru_cache
import os
from typing import Annotated, Any, Optional

import anthropic
from fastapi import Depends
from fastapi import FastAPI
from fastapi import File
from fastapi import Form
from fastapi import Header
from fastapi import HTTPException
from fastapi import Query
from fastapi import Request
from fastapi import UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pydantic import Field

from wicked_sorted import config
from wicked_sorted import orchestrator
from wicked_sorted.agents import listing_writer
from wicked_sorted.agents import translator
from wicked_sorted.agents.item_matcher import cached_matcher
from wicked_sorted.agents.item_matcher import log_missing
from wicked_sorted.agents.item_matcher import Matcher
from wicked_sorted.agents.vision import VisionError
from wicked_sorted.models import Card
from wicked_sorted.models import FoundItem
from wicked_sorted.models import ItemIn
from wicked_sorted.skills import match_memory
from wicked_sorted.skills import pickup_calendar
from wicked_sorted.skills import pickup_lookup
from wicked_sorted.skills import pilot_totals
from wicked_sorted.skills import place_flags
from wicked_sorted.skills import reports
from wicked_sorted.skills import rules_pack
from wicked_sorted.skills import spend
from wicked_sorted.skills import usage_limits

MAX_ITEMS = 20
# The app's languages: English, Spanish and Portuguese.
LANG_PATTERN = "^(en|es|pt)$"

app = FastAPI(title="Wicked Sorted API", version="0.1.0")


@app.middleware("http")
async def log_spend(request: Request, call_next: Any) -> Any:
    """Logs what each request spent on Claude, for the daily cost watcher."""
    spend.start()
    try:
        return await call_next(request)
    finally:
        spend.finish(request.url.path)


class SortRequest(BaseModel):
    """Items to sort for one town."""

    town: str = Field(min_length=1, max_length=60)
    items: list[ItemIn] = Field(min_length=1, max_length=MAX_ITEMS)
    typed: bool = Field(
        default=False, description="A new typed search, which counts toward the limit"
    )
    lang: str = Field(default="en", pattern=LANG_PATTERN)


class SortResponse(BaseModel):
    """One card per item."""

    town_covered: bool
    cards: list[Card]
    rules_town: str = ""
    rules_link: str = ""
    rules_checked: str = ""


class MatchFeedback(BaseModel):
    """One person's yes or no on how a typed word was read."""

    text: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=60)
    correct: bool


class IdentifyResponse(BaseModel):
    """Items found in a photo, for the user to confirm before sorting."""

    items: list[FoundItem]


@lru_cache(maxsize=1)
def vision_client() -> anthropic.AsyncAnthropic:
    """Returns the shared Claude client; credentials come from the environment."""
    return anthropic.AsyncAnthropic()


@lru_cache(maxsize=1)
def item_matcher() -> Optional[Matcher]:
    """Returns the shared item matcher, or None when no Claude key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    return cached_matcher(anthropic.Anthropic())


@lru_cache(maxsize=1)
def card_translator() -> Optional[translator.Translate]:
    """Returns the card translator, or None when no Claude key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    return translator.claude_translator()  # pragma: no cover - needs a Claude key


def _response(town: str, cards: list[Card]) -> SortResponse:
    name, link, checked = rules_pack.town_source(town)
    return SortResponse(
        town_covered=_covered(town),
        cards=cards,
        rules_town=name,
        rules_link=link,
        rules_checked=checked,
    )


def _covered(town: str) -> bool:
    return rules_pack.load_town_overlay(town) is not None


@app.get("/v1/health")
def health() -> dict[str, str]:
    """Liveness check used by the post-deploy smoke test."""
    return {"status": "ok"}


class Caller(BaseModel):
    """Who is asking, as far as limits go: the app's random ID and the network."""

    install_id: str = ""
    network: str = ""


def caller(
    request: Request,
    x_install_id: Annotated[str, Header(max_length=64)] = "",
) -> Caller:
    """Reads the app's random install ID and the caller's network address."""
    network = request.client.host if request.client else ""
    return Caller(install_id=x_install_id, network=network)


def _limit(message: Optional[str]) -> None:
    if message:
        raise HTTPException(429, message)


def _start_scan(who: Caller) -> None:
    """Counts one photo scan; 429 at the daily limit."""
    _limit(usage_limits.check("scan", who.install_id, who.network))
    pilot_totals.count("scan")


def _refund_scan(who: Caller) -> None:
    """Gives a scan back when the photo couldn't be read or showed no items."""
    usage_limits.refund("scan", who.install_id, who.network)


@app.post("/v1/sort")
def sort_items(
    request: SortRequest,
    matcher: Annotated[Optional[Matcher], Depends(item_matcher)],
    translate: Annotated[Optional[translator.Translate], Depends(card_translator)],
    who: Annotated[Caller, Depends(caller)],
) -> SortResponse:
    """Returns a verdict card for each named (typed) item."""
    _limit(usage_limits.check_sort_call(who.network))
    if request.typed:
        _limit(usage_limits.check("search", who.install_id, who.network))
        pilot_totals.count("search")
    cards = orchestrator.sort_items(request.items, request.town, matcher)
    cards = translator.translate_cards(cards, request.lang, translate)
    return _response(request.town, cards)


@app.post("/v1/match/feedback", status_code=204)
def match_feedback(
    feedback: MatchFeedback, who: Annotated[Caller, Depends(caller)]
) -> None:
    """Teaches the matcher: confirmed matches gain confidence, rejected ones lose it.

    Each phone gets one vote per word, ever, so no one can teach a wrong match.
    """
    if rules_pack.find_category(feedback.name) is None:
        raise HTTPException(422, "Unknown item name.")
    if rules_pack.lookup(feedback.text, "") is not None:
        return  # The rules already know this word; nothing to learn.
    if not usage_limits.first_vote(who.install_id, match_memory.key(feedback.text)):
        return  # This phone already voted on this word.
    match_memory.record(feedback.text, feedback.name, feedback.correct)


class PilotEvent(BaseModel):
    """One anonymous tap the app counts, like "thumbs_up#recycle"."""

    name: str = Field(min_length=1, max_length=40)


@app.post("/v1/event", status_code=204)
def count_event(event: PilotEvent, who: Annotated[Caller, Depends(caller)]) -> None:
    """Adds one to today's anonymous total for a thumbs rating or a tap."""
    if event.name not in pilot_totals.EVENTS:
        raise HTTPException(422, "Unknown event.")
    _limit(usage_limits.check("event", who.install_id, who.network))
    pilot_totals.count(event.name)


@app.post("/v1/report", status_code=204)
def report_problem(
    report: reports.Report, who: Annotated[Caller, Depends(caller)]
) -> None:
    """Keeps a wrong-answer or wrong-place report for the daily triage."""
    _limit(usage_limits.check("report", who.install_id, who.network))
    reports.save(report)
    if report.reason == "place_wrong" and report.place:
        place_flags.report(report.town, report.place, report.address, who.install_id)


class MissingItem(BaseModel):
    """A word someone says we read right, but have no rule for yet."""

    text: str = Field(min_length=1, max_length=60)


@lru_cache(maxsize=1)
def listing_writer_dep() -> Optional[listing_writer.Writer]:
    """Returns the listing writer, or None when no Claude key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    return listing_writer.claude_writer()  # pragma: no cover - needs a Claude key


@app.post("/v1/listing")
def write_listing(
    request: listing_writer.ListingRequest,
    writer: Annotated[Optional[listing_writer.Writer], Depends(listing_writer_dep)],
    who: Annotated[Caller, Depends(caller)],
) -> listing_writer.Listing:
    """Writes a short listing to copy, for "Want to sell it instead?"."""
    _limit(usage_limits.check("listing", who.install_id, who.network))
    listing = writer(request) if writer else None
    if listing is None:
        usage_limits.refund("listing", who.install_id, who.network)
        raise HTTPException(502, "We couldn't write a listing right now. Try again.")
    pilot_totals.count("action#write_listing")
    return listing


@app.post("/v1/match/missing", status_code=204)
def missing_item(missing: MissingItem) -> None:
    """Logs an item we have no rule for, so we know which rules to add next."""
    log_missing(missing.text)


async def _read_photo(photo: UploadFile) -> tuple[bytes, str]:
    content_type = photo.content_type or ""
    if content_type not in config.PHOTO_TYPES:
        raise HTTPException(415, "Send a JPEG, PNG or WebP photo.")
    data = await photo.read(config.MAX_PHOTO_BYTES + 1)
    if len(data) > config.MAX_PHOTO_BYTES:
        raise HTTPException(413, "That photo is too large.")
    return data, content_type


def _retake() -> HTTPException:
    return HTTPException(502, "We couldn't read that photo. Please retake it.")


@app.post("/v1/identify")
async def identify(
    photo: Annotated[UploadFile, File()],
    client: Annotated[anthropic.AsyncAnthropic, Depends(vision_client)],
    who: Annotated[Caller, Depends(caller)],
    translate: Annotated[Optional[translator.Translate], Depends(card_translator)],
    lang: Annotated[str, Form(pattern=LANG_PATTERN)] = "en",
) -> IdentifyResponse:
    """Names the items in a photo so the user can confirm them before sorting.

    A photo of the wrong type or size never counts as a scan, and a scan that
    fails or finds nothing is given back.
    """
    data, content_type = await _read_photo(photo)
    _start_scan(who)
    try:
        items = await orchestrator.identify_photo(client, data, content_type)
    except VisionError as error:
        _refund_scan(who)
        raise _retake() from error
    if not items:
        _refund_scan(who)
    items = await run_in_threadpool(translator.translate_found, items, lang, translate)
    return IdentifyResponse(items=items)


@app.post("/v1/sort/photo")
# FastAPI passes each form field and dependency as its own argument.
# pylint: disable-next=too-many-arguments,too-many-positional-arguments
async def sort_photo(
    photo: Annotated[UploadFile, File()],
    town: Annotated[str, Form(min_length=1, max_length=60)],
    client: Annotated[anthropic.AsyncAnthropic, Depends(vision_client)],
    who: Annotated[Caller, Depends(caller)],
    translate: Annotated[Optional[translator.Translate], Depends(card_translator)],
    lang: Annotated[str, Form(pattern=LANG_PATTERN)] = "en",
) -> SortResponse:
    """Names the items in a photo and returns a verdict card for each."""
    data, content_type = await _read_photo(photo)
    _start_scan(who)
    try:
        cards = await orchestrator.sort_photo(client, data, content_type, town)
    except VisionError as error:
        _refund_scan(who)
        raise _retake() from error
    if not cards:
        _refund_scan(who)
    cards = await run_in_threadpool(translator.translate_cards, cards, lang, translate)
    return _response(town, cards)


Weekday = Annotated[str, Query(pattern="^(mon|tue|wed|thu|fri)$")]


class PickupDay(BaseModel):
    """One upcoming pickup, and the holiday that moved it, if any."""

    date: str
    moved_for: str = ""


class PickupInfo(BaseModel):
    """What the app shows under Pickup reminders in Settings."""

    curbside: bool
    calendar: bool = False
    official_calendar: str = ""
    official_name: str = ""
    note: str = ""
    upcoming: list[PickupDay] = Field(default_factory=list)


def _today() -> date:
    return datetime.now(usage_limits.BOSTON).date()


@app.get("/v1/pickup")
def pickup_info(town: str, day: Optional[Weekday] = None) -> PickupInfo:
    """The town's pickup calendar options, and the next pickups for a weekday."""
    block = pickup_calendar.town_calendar(town)
    if block is None:
        return PickupInfo(curbside=False)
    info = PickupInfo(
        curbside=True,
        calendar=block["holiday_shift"] == "rest_of_week",
        official_calendar=block["official_calendar"],
        official_name=block["official_name"],
        note=block.get("note", ""),
    )
    if info.calendar and day:
        extras = tuple(block["extra_holidays"])
        info.upcoming = [
            PickupDay(date=p.day.isoformat(), moved_for=p.moved_for)
            for p in pickup_calendar.pickups(day, _today(), extras, weeks=3)
        ]
    return info


class AddressLookup(BaseModel):
    """A home address, sent once to find its pickup days. Never logged or stored."""

    town: str = Field(min_length=1, max_length=60)
    address: str = Field(min_length=3, max_length=120)


class HomePickup(BaseModel):
    """One upcoming pickup from the town's own schedule."""

    date: str
    what: str


class AddressPickups(BaseModel):
    """A home's pickup days, as the town's schedule has them."""

    found: bool
    place: str = ""
    days: list[str] = Field(default_factory=list)
    upcoming: list[HomePickup] = Field(default_factory=list)
    live_calendar: str = ""


@app.post("/v1/pickup/lookup")
def pickup_lookup_for_address(
    request: AddressLookup, who: Annotated[Caller, Depends(caller)]
) -> AddressPickups:
    """Finds a home's trash and recycling days from the town's own schedule.

    The address goes in the request body (never the URL, so it stays out of
    access logs), is sent once to the town's schedule service, and is dropped.
    """
    block = pickup_calendar.town_calendar(request.town)
    if block is None or "schedule_area" not in block:
        return AddressPickups(found=False)
    _limit(usage_limits.check("address", who.install_id, who.network))
    found = pickup_lookup.lookup(block["schedule_area"], request.address, _today())
    if found is None or not found.days:
        return AddressPickups(found=False)
    return AddressPickups(
        found=True,
        place=found.place,
        days=found.days,
        upcoming=[
            HomePickup(date=p.day.isoformat(), what=p.what) for p in found.upcoming
        ],
        live_calendar=found.live_calendar,
    )


class AddressStart(BaseModel):
    """The start of a typed address. Never logged or stored."""

    town: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1, max_length=120)


class AddressSuggestions(BaseModel):
    """Addresses in the town's pickup schedule that match what was typed."""

    addresses: list[str] = Field(default_factory=list)


@app.post("/v1/pickup/suggest")
def pickup_address_suggestions(
    request: AddressStart, who: Annotated[Caller, Depends(caller)]
) -> AddressSuggestions:
    """Suggests addresses as the person types, from the town's own schedule.

    Like the lookup, the text is in the request body and is never logged.
    """
    block = pickup_calendar.town_calendar(request.town)
    if block is None or "schedule_area" not in block:
        return AddressSuggestions()
    _limit(usage_limits.check("address_suggest", who.install_id, who.network))
    return AddressSuggestions(
        addresses=pickup_lookup.suggest(block["schedule_area"], request.text)
    )


@app.get("/v1/pickup.ics")
def pickup_ics(town: str, day: Weekday) -> Response:
    """A year of pickups, moved for holidays, to add to the phone's calendar."""
    block = pickup_calendar.town_calendar(town)
    if block is None or block["holiday_shift"] != "rest_of_week":
        raise HTTPException(404, "We can't make a pickup calendar for this town.")
    name = rules_pack.town_source(town)[0]
    days = pickup_calendar.pickups(day, _today(), tuple(block["extra_holidays"]))
    body = pickup_calendar.ics(name, days, block["source"], _today())
    return Response(
        body,
        media_type="text/calendar",
        headers={
            "Content-Disposition": f'inline; filename="{name.lower()}-pickups.ics"'
        },
    )


class WebFiles(StaticFiles):
    """Static files where the page is always re-checked but hashed assets cache."""

    async def get_response(self, path: str, scope: Any) -> Response:
        """Serves one file with a cache rule that fits it."""
        response = await super().get_response(path, scope)
        if path.startswith("assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
        return response


def mount_web(directory: str) -> None:
    """Serves the built web app from this API (used until CloudFront is available).

    Mounted last, so the /v1 routes above take priority. index.html is never
    cached, so phones pick up a new version on the next visit.
    """
    app.mount("/", WebFiles(directory=directory, html=True), name="web")
