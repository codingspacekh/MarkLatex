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

2. **The Mac certificate, for GitHub**: the same self-made code-signing certificate the
   gradebook, OneEditor and MicroLab use ("ZISPP Gradebook"). The Apple-chip Mac app can only
   be built on an Apple-chip Mac, so GitHub builds both Mac apps, and signs them with it:
   - Keychain Access ▸ **My Certificates** ▸ right-click **ZISPP Gradebook** ▸ **Export…** ▸
     `MarkLatex-signing.p12`, with a password.
   - In a terminal of your own (it asks for the password, and nothing is shown):

     ```
     base64 -i MarkLatex-signing.p12 | gh secret set MAC_CERTIFICATE -R codingspacekh/MarkLatex
     gh secret set MAC_CERTIFICATE_PASSWORD -R codingspacekh/MarkLatex
     rm MarkLatex-signing.p12
     ```

   Without these two secrets everything still builds, but the Mac apps are signed ad hoc:
   those Macs can't update by themselves, and are offered the new `.dmg` in Downloads instead.
   (A Mac copy updates by itself only to a version signed with the same certificate as the one
   it runs: the app checks the certificate's fingerprint before it puts anything in.)
3. **This Mac**, for a build of its own (Intel, `x64`): name the certificate in
   `~/.marklatex/release.env` (never in the project):

   ```
   CSC_NAME=ZISPP Gradebook
   ```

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
4. Look at the draft (7 files: the `.exe`, the Windows `.zip`, two `.dmg`, two Mac `.zip` and
   `latest.json`), then **publish** it. Every installed MarkLatex sees it
   within 6 hours, or at its next start. A bad release is put right by the next one.

## A test installer (no release)

To try MarkLatex on a real school computer before a release: `git push origin main:installer`.
The **installer** workflow builds the same installers as a release and keeps them with the
run for 14 days (**Actions ▸ installer ▸ the run ▸ Artifacts**). Nothing is published, and
installed apps don't see it. **Run workflow** on its page does the same.

## Locally

- `python tools/make_icon.py`: the app icon (`assets/icon.png`, `icon.ico`, `packaging/icon.icns`).
- `python tools/build_installer.py`: the installer for this computer, into `release/`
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
