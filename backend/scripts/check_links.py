"""Checks every link in the rules pack and fails if any page is gone (404 or 410).

Run weekly by CI, so a town or state page that moves is caught before someone
taps a dead link. Sites that block scripts (403, 429) or time out are only
reported, since they usually open fine on a phone.
"""

from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request
from urllib.request import urlopen

RULES = Path(__file__).resolve().parents[1] / "rules"
GONE = {404, 410}
AGENT = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/605.1.15"


def links() -> list[str]:
    """Every http(s) link in the rules pack."""
    found: set[str] = set()
    for path in RULES.rglob("*.json"):
        found |= set(re.findall(r'https?://[^"\s]+', path.read_text(encoding="utf-8")))
    return sorted(found)


def status(url: str) -> int:
    """The page's HTTP status after redirects, or 0 if it couldn't be reached."""
    try:
        with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=20) as page:
            return int(page.status)
    except HTTPError as error:
        return error.code
    except OSError:
        return 0


def main() -> int:
    """Prints any link that isn't a plain 200 and fails only on pages that are gone."""
    gone = 0
    for url in links():
        code = status(url)
        if code != 200:
            print(f"{code or 'unreachable'} {url}")
        gone += code in GONE
    print(f"{gone} dead link(s).")
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main())
