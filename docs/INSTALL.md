# Installing MarkLatex

MarkLatex is free. Download it from the project's **Releases** page on GitHub
(<https://github.com/codingspacekh/MarkLatex/releases>), under the newest version, in **Assets**.
You install it **once**: after that, new versions arrive in the app (see *Updates* below).

| Your computer | Download |
|---|---|
| Windows 10 or 11 (64-bit) | `MarkLatex-Setup-<version>.exe` (installer) |
| Windows, without installing (e.g. from a USB stick) | `MarkLatex-<version>-win.zip`: unzip it and run `MarkLatex.exe` |
| Mac with an Apple chip (M1, M2, M3, M4…) | `MarkLatex-<version>-mac-arm64.dmg` |
| Mac with an Intel processor | `MarkLatex-<version>-mac-x64.dmg` |

**Which Mac do I have?** Apple menu  ▸ **About This Mac**. If it says **Chip: Apple M…**, take
`arm64`. If it says **Processor: … Intel …**, take `x64`.

MarkLatex works offline once installed. It brings everything it needs with it (Python, its
fonts, and what draws formulas and makes PDFs), so a note looks and exports the same on every
computer. (A web page export loads its formula and diagram drawing from the internet when
it is opened.)

## Windows

1. Double-click `MarkLatex-Setup-<version>.exe`.
2. Windows may show **"Windows protected your PC"**. MarkLatex is safe, but it is not signed
   with a paid certificate. Click **More info**, then **Run anyway**.
3. Choose where to install it (your own user folder is fine; no administrator password is
   needed) and click **Install**. MarkLatex is in the Start menu.

**Uninstall:** Settings ▸ Apps ▸ Installed apps ▸ MarkLatex ▸ Uninstall. Your notes are kept.

## macOS

1. Double-click the `.dmg` file, then drag **MarkLatex** into the **Applications** folder.
2. Open MarkLatex from Applications. Because MarkLatex is not notarised by Apple (that costs a
   yearly fee), the Mac says it **"cannot be verified"** or **"cannot be opened"**. Click
   **Done** (or **Cancel**), not **Move to Trash**.
3. Open **System Settings ▸ Privacy & Security**, scroll down to **Security**, and click
   **Open Anyway** next to "MarkLatex was blocked…". Enter your password and click **Open**.
   - On older macOS versions you can instead **right-click** (or Control-click) MarkLatex in
     Applications, choose **Open**, then **Open** again.
4. You only do this once. After that MarkLatex opens normally.

The menu bar's first menu is **MarkLatex**: About MarkLatex, Check for Updates… and
Settings… (⌘,). A Markdown file can be opened with it from the Finder (right-click ▸
Open With ▸ MarkLatex), or dropped on it in the Dock.

**Uninstall:** drag MarkLatex from Applications to the Bin. Your notes are kept.

## Where your notes are

In the folder **MarkLatex** in your home folder (`MarkLatex/notes`): plain `.md` files you can
copy, back up or open with any editor. Settings ▸ Notes folder can choose another folder, like
one that is synced. Uninstalling MarkLatex never deletes them.

## Updates

MarkLatex looks for a newer version a few seconds after it opens and every 6 hours (only the
newest version's number is asked for: nothing about you or your notes is sent).

1. When one is out, a note at the bottom of the window says **"MarkLatex 1.0.1 is out."**, with
   **What's new** and **Download**. Keep working while it downloads.
2. When it says **"MarkLatex 1.0.1 is ready."**, click **Restart and update**, or **Later**: then it
   goes in the next time you close MarkLatex. It never restarts by itself, and your notes are
   never touched.
3. After the update, the note says **"Updated to MarkLatex 1.0.1."** once, with what is new.

**Help ▸ Check for Updates…** (on a Mac: **MarkLatex ▸ Check for Updates…**) shows your
version, looks now, and has **Download updates by itself** (off at first: turn it on to skip
the Download step). Without the internet nothing is said; it looks again later.

A Mac that cannot put the update in by itself (for example when MarkLatex isn't in a folder it
may change) downloads the new `.dmg` to **Downloads** instead: **Show it**, open it, and drag
MarkLatex into Applications again.

## Licence

MarkLatex is free and open-source software under the GNU GPL v3: you may use it, share it
and change it. **Help ▸ About MarkLatex** shows the licence, and **Other licences** the
licences of everything MarkLatex includes. The source code is at
<https://github.com/codingspacekh/MarkLatex>. Made by CodingSpaceKH, <https://codingspacekh.dev>.
