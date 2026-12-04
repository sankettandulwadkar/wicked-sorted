"""Fails if requirements-lock.txt is missing or disagrees with requirements.txt.

CI runs this so a change to requirements.txt can't ship without a fresh lock.
"""

from pathlib import Path
import re
import sys

BACKEND = Path(__file__).resolve().parent.parent


def _pins(path: Path) -> dict[str, str]:
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        name, _, version = line.partition("==")
        if not version:
            sys.exit(f"{path.name}: '{line}' needs an exact version (name==x.y.z)")
        pins[re.sub(r"[-_.]+", "-", name).lower()] = version
    return pins


def main() -> None:
    """Checks every direct dependency is locked at the same version."""
    wanted = _pins(BACKEND / "requirements.txt")
    locked = _pins(BACKEND / "requirements-lock.txt")
    wrong = [
        f"{name}=={version} (lock has {locked.get(name, 'nothing')})"
        for name, version in wanted.items()
        if locked.get(name) != version
    ]
    if wrong:
        sys.exit(
            "Run scripts/lock.sh; the lock is out of date for: " + ", ".join(wrong)
        )
    print(f"Lock OK: {len(locked)} packages pinned.")


if __name__ == "__main__":
    main()
