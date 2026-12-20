"""Signs the two Mac apps of a draft release with this Mac's certificate, as OneEditor's
and MicroLab's `npm run release:mac` do: the certificate never leaves this Mac.

    python tools/release_mac.py v1.1.0          (after the Release workflow has finished)
    python tools/release_mac.py v1.1.0 --dry    (sign into release/ only, upload nothing)

GitHub builds both Mac apps (an Apple-chip app can only be built on an Apple-chip Mac),
unsigned. This takes them from the draft, signs each with CSC_NAME (the "ZISPP Gradebook"
certificate, named in ~/.marklatex/release.env), checks the signature, lets this Mac's own
chip's app check itself, makes the .zip and .dmg again, puts their new sizes and SHA-256 in
latest.json, and uploads all of it to the draft. Then: look at the draft, and publish it.

Signing needs no running: this Intel Mac signs the Apple-chip app as well. Every installed
Mac copy, signed the same way, then takes only updates signed with this certificate.
"""
import argparse
import json
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_installer import (  # noqa: E402
    RELEASE,
    certificate_name,
    mac_files,
    run,
    say,
    self_check,
    sign_mac,
)

from marklatex.models import updates  # noqa: E402

REPO = "codingspacekh/MarkLatex"
CHIPS = ("arm64", "x64")


def gh(*arguments, capture=False):
    command = ["gh", *arguments, "--repo", REPO]
    if capture:
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout
    run(command)
    return ""


def version_of(app):
    plist = app / "Contents" / "Info.plist"
    text = subprocess.run(["plutil", "-extract", "CFBundleShortVersionString", "raw", plist],
                          check=True, capture_output=True, text=True).stdout
    return text.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("tag", help="the release's tag, like v1.1.0")
    parser.add_argument("--dry", action="store_true", help="sign into release/, upload nothing")
    options = parser.parse_args()
    if sys.platform != "darwin":
        sys.exit("This runs on the Mac with the signing certificate.")
    signer = certificate_name()
    if not signer:
        sys.exit("No certificate: put CSC_NAME=ZISPP Gradebook in ~/.marklatex/release.env")
    version = options.tag.removeprefix("v")

    say(f"MarkLatex {version}: the draft release")
    release = json.loads(gh("release", "view", options.tag, "--json", "isDraft,assets", capture=True))
    if not release["isDraft"]:
        sys.exit(f"{options.tag} is published already: sign before publishing (a new version then).")
    names = {asset["name"] for asset in release["assets"]}
    wanted = [f"MarkLatex-{version}-mac-{chip}.zip" for chip in CHIPS] + ["latest.json"]
    missing = [name for name in wanted if name not in names]
    if missing:
        sys.exit(f"Not in the draft yet: {', '.join(missing)}. Wait for the Release workflow to finish.")

    this_chip = updates.platform_key("darwin", platform.machine()).removeprefix("mac-")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        patterns = [part for name in wanted for part in ("--pattern", name)]
        gh("release", "download", options.tag, "--dir", str(work), *patterns)
        feed = json.loads((work / "latest.json").read_text(encoding="utf-8"))
        if feed["version"] != version:
            sys.exit(f"latest.json is for {feed['version']}, not {version}")
        for chip in CHIPS:
            unpacked = work / chip
            run(["ditto", "-x", "-k", work / f"MarkLatex-{version}-mac-{chip}.zip", unpacked])
            app = unpacked / "MarkLatex.app"
            if version_of(app) != version:
                sys.exit(f"The {chip} app is {version_of(app)}, not {version}")
            run(["xattr", "-cr", app])                        # (anything downloading added)
            sign_mac(app, signer)
            run(["codesign", "--verify", "--deep", "--strict", "--verbose=1", app])
            if chip == this_chip:                             # the other chip can't run here
                self_check(app / "Contents" / "MacOS" / "MarkLatex")
            feed["files"].update(mac_files(app, chip, version))
        updates.read_feed(json.dumps(feed))                   # the apps can still read it
        latest = RELEASE / "latest.json"
        latest.write_text(json.dumps(feed, indent=2), encoding="utf-8")

    signed = [RELEASE / f"MarkLatex-{version}-mac-{chip}.{kind}" for chip in CHIPS for kind in ("zip", "dmg")]
    if options.dry:
        say(f"Signed, not uploaded (--dry): {RELEASE}")
        return
    say("Uploading the signed Mac installers and latest.json to the draft")
    gh("release", "upload", options.tag, "--clobber", *map(str, signed), str(latest))
    say(f"Done. Look at the draft (github.com/{REPO}/releases), then publish it.")


if __name__ == "__main__":
    main()
