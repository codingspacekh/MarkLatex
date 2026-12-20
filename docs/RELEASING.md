# Releasing MarkLatex

MarkLatex's installers and updates work as OneEditor's, MicroLab's and the gradebook's do.
MarkLatex is open source (GNU GPL v3), so, as OneEditor, its installers are published as a
**GitHub release in its own public repo**, `codingspacekh/MarkLatex`, beside the code. Every
installed MarkLatex reads that repo's latest release's `latest.json` when it opens and every
6 hours; it says a new version is out, downloads it when asked (or by itself, if that is
turned on), and puts it in on **Restart and update** or when MarkLatex is next closed.

## Once

1. **The repo**: public, `codingspacekh/MarkLatex` (the address is in
   `src/marklatex/models/updates.py`, `RELEASES`). Push `main` and the tags:

   ```
   git remote add origin https://github.com/codingspacekh/MarkLatex.git
   git push -u origin main --tags
   ```

2. **The Mac certificate**: the same self-made code-signing certificate the gradebook,
   OneEditor and MicroLab use ("ZISPP Gradebook", in this Mac's keychain). It stays on this
   Mac, as theirs does: name it in `~/.marklatex/release.env` (never in the project):

   ```
   CSC_NAME=ZISPP Gradebook
   ```

   A Mac copy signed with it updates by itself, and only to a version signed with the same
   certificate (the app checks its fingerprint before it puts anything in).
3. **`gh`** logged in on this Mac (`gh auth login`).
4. Every computer installs the first version **by hand, once**; after that it updates itself.

## Each version

1. Raise `__version__` in `src/marklatex/__init__.py` (e.g. `1.1.0`), and write what's new for
   it in `src/marklatex/assets/whats-new.json`: short lines a student understands; they are
   shown when the version is out and after the update. The build refuses a version without them.
2. `python -m unittest`, `ruff check .` and `mypy` green; merge into `main`; tag it and push the tag:

   ```
   git tag v1.1.0
   git push origin main v1.1.0
   ```

3. The **Release** workflow (Actions) checks the tag is the version, makes a **draft** release
   `v1.1.0`, and builds the three installers into it, each on its own computer: Windows
   (`MarkLatex-Setup-1.1.0.exe` and the `-win.zip`), Mac with an Apple chip and Mac with
   Intel (each a `.dmg` to install and a `.zip` for updates). Each built app checks itself
   (`--self-check`: every export, the fonts, the licences) before it is uploaded. Last, it
   adds `latest.json`.
4. **Macs**: when the workflow has finished, on this Mac (with the certificate):

   ```
   python tools/release_mac.py v1.1.0
   ```

   It takes the two Mac apps from the draft, signs them with `CSC_NAME`, checks the signature
   (and lets this Mac's own chip's app check itself), makes their `.dmg` and `.zip` again,
   updates `latest.json`, and puts it all back in the draft. (An Apple-chip app can only be
   built on an Apple-chip Mac, so GitHub builds both; signing needs no running, so this Intel
   Mac signs both.) macOS may ask to let codesign use the certificate: **Always Allow**.
   `--dry` signs into `release/` without uploading.
5. Look at the draft (7 files: the `.exe`, the Windows `.zip`, two `.dmg`, two Mac `.zip` and
   `latest.json`), then **publish** it. Every installed MarkLatex sees it within 6 hours, or at
   its next start. A bad release is put right by the next one. **Publish only after step 4**:
   Macs given an unsigned version can't update by themselves after it.

## A test installer (no release)

To try MarkLatex on a real school computer before a release: `git push origin main:installer`.
The **installer** workflow builds the same installers as a release and keeps them with the
run for 14 days (**Actions ▸ installer ▸ the run ▸ Artifacts**). Nothing is published, and
installed apps don't see it. **Run workflow** on its page does the same.

## Locally

- `python tools/make_icon.py`: the app icon (`assets/icon.png`, `icon.ico`, `packaging/icon.icns`).
- `python tools/build_installer.py`: the installer for this computer, into `release/`, signed
  with `CSC_NAME` on this Mac
  (in a virtual environment with `pip install -e . pyinstaller`; on Windows, Inno Setup 6 too).
  `--app-only` builds and checks the app, without the installer. It stops before building
  if the version has nothing in `whats-new.json`, or a package it would ship has no licence text.
- The list *About ▸ Other licences* shows (`THIRD_PARTY_LICENSES.txt` in the app) is made by
  every build from the packages it ships (`marklatex/about.py`). A new font or file that isn't
  a Python package: add its licence to `OWN_FILES` there.
- To try an update without GitHub: serve a folder laid out like a release
  (`latest/download/latest.json` and `download/v1.1.0/<files>`) with `python -m http.server`,
  and start the installed app with `MARKLATEX_RELEASES=http://127.0.0.1:8000`.

## On the computers

- **Windows**: the installer isn't signed: *Windows protected your PC* ▸ **More info** ▸
  **Run anyway**. It installs for the user alone (no administrator password); updates run it
  again without questions after MarkLatex closes.
- **Mac**: not notarised: the first time, **System Settings ▸ Privacy & Security ▸ Open
  Anyway**. Apple-chip Macs take the `arm64` DMG, Intel Macs the `x64` one.
