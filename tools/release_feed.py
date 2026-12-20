"""Puts the parts each build wrote (feed-windows-x64.json, feed-mac-arm64.json ...) into
the release's latest.json, with what is new from whats-new.json. Installed apps read it
to find the next version (marklatex/models/updates.py).

    python tools/release_feed.py release/feed-*.json  >  release/latest.json

It stops if a part is for another version, or if a platform is missing: a release
without one of them would leave those computers out (--allow-missing to make one anyway).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from marklatex import __version__  # noqa: E402
from marklatex.models import updates  # noqa: E402

PLATFORMS = ("windows-x64", "mac-arm64", "mac-x64")


def merge(parts, version=__version__, allow_missing=False):
    files = {}
    for part in parts:
        data = json.loads(Path(part).read_text(encoding="utf-8"))
        if data.get("version") != version:
            raise SystemExit(f"{part} is for {data.get('version')}, not {version}")
        files.update(data["files"])
    missing = [key for key in PLATFORMS if key not in files]
    if missing and not allow_missing:
        raise SystemExit(f"No installer for {', '.join(missing)}")
    notes = updates.whats_new(version)
    if not notes:
        raise SystemExit(f"whats-new.json has nothing for {version}")
    feed = {"version": version, "notes": notes, "files": files}
    updates.read_feed(json.dumps(feed))                       # the apps can read it
    return feed


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("parts", nargs="+")
    parser.add_argument("--allow-missing", action="store_true")
    options = parser.parse_args()
    print(json.dumps(merge(options.parts, allow_missing=options.allow_missing), indent=2))


if __name__ == "__main__":
    main()
