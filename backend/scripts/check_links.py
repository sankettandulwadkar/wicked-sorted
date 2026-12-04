"""Checks every link in the rules pack and fails on dead or broken pages.

Run weekly by CI, so a town or state page that moves is caught before someone
taps a dead link. A server error (5xx) or a site that can't be reached is tried
twice more (after 30 seconds, then 2 minutes) and fails the run only if it's
still broken. Sites that block scripts (403, 429) are only reported, since they
open fine on a phone. So are sites in SCRIPT_SHY, which never answer a script
at all (no status, just a timeout) but open fine in a browser.
"""

from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request
from urllib.request import urlopen

RULES = Path(__file__).resolve().parents[1] / "rules"
GONE = {404, 410}
RETRIES = (30, 120)  # seconds to wait before each new try of a broken link
SCRIPT_SHY = {"www.bestbuy.com"}  # hangs on any non-browser request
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
    except OSError as error:
        print(f"  {url}: {error!r}")
        return 0


def broken(code: int) -> bool:
    """True for a page that's gone, a server error, or no answer at all."""
    return code in GONE or code >= 500 or code == 0


def main() -> int:
    """Prints any link that isn't a plain 200 and fails on broken ones."""
    failed = 0
    for url in links():
        code = status(url)
        for wait in RETRIES:
            if not broken(code) or code in GONE:
                break
            time.sleep(wait)
            code = status(url)
        if code != 200:
            print(f"{code or 'unreachable'} {url}")
        failed += broken(code) and urlparse(url).hostname not in SCRIPT_SHY
    print(f"{failed} broken link(s).")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
