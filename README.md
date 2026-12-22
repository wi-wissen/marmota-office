<img src="icons/app/suite.svg" width="96" alt="">

# Marmota Office

A free office suite that feels familiar: documents, spreadsheets and presentations. For Linux and Windows 11.

Marmota Office is a small fork of [ElixirOffice](https://github.com/leag1234/elixiroffice). Read there what the suite can do, which formats it opens and how its parts fit together. This page only covers what we do differently.

**Status:** 0.1.0 is the first release. Get it from the [releases](https://github.com/wi-wissen/marmota-office/releases/latest); a Flatpak from [FlatPark](https://flatpark.org) is on its way.

## What is different here

- The title bar is part of the window on Linux and Windows, with save, undo and search in it.
- Presenter View has the layout PowerPoint users know: current slide, next slide, notes, timer and tools. With a second display, the slides open there and your notes stay with you.
- Documents are blue, spreadsheets green, presentations orange.
- The toolbar icons come from LibreOffice (Colibre). In German, bold and italic carry F and K.
- AI stays out of sight until you enter a service of your own in the options.
- Switches that do nothing for local files are gone, such as AutoSave.
- Marmota Office does not look for updates by itself. Flatpak will do that.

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
