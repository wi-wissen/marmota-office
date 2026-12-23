<img src="icons/app/suite.svg" width="96" alt="">

# Marmota Office

A free office suite that feels familiar: documents, spreadsheets and presentations. For Linux and Windows 11.

Marmota Office is a small fork of [ElixirOffice](https://github.com/leag1234/elixiroffice). Read there what the suite can do, which formats it opens and how its parts fit together. This page only covers what we do differently.

**Status:** early, but usable. Get the current version from the [releases](https://github.com/wi-wissen/marmota-office/releases/latest); a Flatpak from [FlatPark](https://flatpark.org) is on its way.

## What is different here

- **Three programs instead of one.** Documents, Spreadsheets and Presentations each have their own icon in the app menu and the taskbar, and start with an empty file of their kind. They are named in the language of your system. On Windows, a fourth icon, Marmota Office, opens the start page with your recent files. It is still a single installation.
- **One window per file,** no tabs. If you prefer tabs, turn them on in the options.
- Documents are blue, spreadsheets green, presentations orange.
- The title bar is part of the window on Linux and Windows, with save, undo and search in it.
- The ribbon folds step by step when the window gets narrow, and shows extra tabs for what you have selected.
- Small floating toolbars appear next to the pointer when you select text, also inside a spreadsheet cell, and on a right-click. In presentations, shapes and pictures have their own.
- Shadows of shapes and pictures are soft, as set in the file: on screen, in the slide show, in print and in PDF files.
- Six picture styles, such as rounded corners, a soft shadow or a white frame. They look the same in other programs.
- Presenter View has the layout PowerPoint users know: current slide, next slide, notes, timer and tools. With a second display, the slides open there and your notes stay with you, also under Wayland.
- Slides play video and sound. YouTube videos can be added too; they are stored in the file the way PowerPoint does it.
- Files open with the fonts installed on your computer right away, once the app has listed them after its first start.
- The app can start with the computer, without a window, so that the first file opens faster. You turn this on in the options; the Flatpak does not have it.
- Presentations show the fonts embedded in them, and a free font stands in for Aptos.
- The toolbar icons come from LibreOffice (Colibre). In German, bold and italic carry F and K.
- AI stays out of sight until you enter a service of your own in the options.
- Macros never run. The app tells you when a file contains some.
- Switches that do nothing for local files are gone, such as AutoSave.
- The app contacts nobody by itself. On Windows it asks once whether it may look for new versions; on Linux, updates are up to Flatpak.

## Where it comes from

ONLYOFFICE (Ascensio System SIA) → [Euro-Office](https://github.com/Euro-Office) → [ElixirOffice](https://github.com/leag1234/elixiroffice) → Marmota Office

- Toolbar icons: Colibre by Andreas Kainz and Rizal Muttaqin for [LibreOffice](https://www.libreoffice.org/), CC0. We drew the missing ones in the same style (`icons/own`), many of them after ElixirOffice and Microsoft's Fluent UI System Icons (MIT).
- Everything else, including fonts and dictionaries: see [NOTICE](NOTICE) and the notices of ElixirOffice.

Marmota Office is not affiliated with or endorsed by ElixirOffice, Euro-Office, Ascensio System SIA, The Document Foundation or Microsoft.

## Build it

This repository holds only our changes. The script fetches the pinned version of ElixirOffice (`upstream.json`), applies the patches and rebuilds the interface. Everything we do not change is taken from the official ElixirOffice release.

You need Linux with git, Node.js 22 and Python 3.

```bash
scripts/build.sh prepare
```

```bash
scripts/build.sh package linux
```

The result is in `work/app/dist`. GitHub builds Windows and Linux test versions (see the Actions tab).

| Folder | Content |
| --- | --- |
| `patches/` | our source changes, one topic per file |
| `icons/` | toolbar and app icons |
| `linux/` | start helper: full screen on a chosen display under Wayland |
| `scripts/` | build, name and icons |

Fixes that also concern ElixirOffice are meant to go back there as pull requests.

## License

[AGPL-3.0](LICENSE)
