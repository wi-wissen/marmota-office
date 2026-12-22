<img src="icons/app/suite.svg" width="96" alt="">

# Marmota Office

Ein freies Office für Linux, gemacht für Schule und Unterricht: Texte, Tabellen und Präsentationen.

Marmota Office ist ein schlanker Fork von [ElixirOffice](https://github.com/leag1234/elixiroffice). Was das Programm kann, welche Formate es liest und wie die Teile zusammenhängen, steht dort. Hier steht nur, was wir anders machen.

**Stand:** in Entwicklung. Es gibt noch keine fertige Ausgabe.

## Was bei uns anders ist

- Die Titelleiste ist Teil des Fensters, mit Speichern, Rückgängig und Suche, auch unter Wayland und Windows.
- Texte sind blau, Tabellen grün, Präsentationen orange.
- Die Symbole kommen aus LibreOffice (Colibre). Fett und Kursiv tragen auf Deutsch F und K.
- KI ist unsichtbar, bis du in den Optionen selbst einen Dienst einträgst.
- Schalter, die bei lokalen Dateien nichts bewirken, sind weg: AutoSpeichern und das Benutzerbild.
- Marmota Office sucht nicht von sich aus nach Updates. Das übernimmt später Flatpak.

## Woher es kommt

ONLYOFFICE (Ascensio System SIA) → [Euro-Office](https://github.com/Euro-Office) → [ElixirOffice](https://github.com/leag1234/elixiroffice) → Marmota Office

- Symbole in der Oberfläche: Colibre von Andreas Kainz und Rizal Muttaqin für [LibreOffice](https://www.libreoffice.org/), CC0. Fehlende Symbole haben wir im selben Stil ergänzt (`icons/own`), oft nach Vorlagen von ElixirOffice und Microsofts Fluent UI System Icons (MIT).
- Alles Weitere, auch Schriften und Wörterbücher: siehe [NOTICE](NOTICE) und die Hinweise bei ElixirOffice.

Marmota Office gehört nicht zu ElixirOffice, Euro-Office, Ascensio System SIA, The Document Foundation oder Microsoft und wird von ihnen nicht unterstützt.

## Selbst bauen

Dieses Repository enthält nur unsere Änderungen. Das Skript holt die festgelegte Version von ElixirOffice (`upstream.json`), wendet die Patches an und baut die Oberfläche neu. Alles, was wir nicht ändern, kommt aus der offiziellen Ausgabe von ElixirOffice.

Du brauchst Linux mit git, Node.js 22 und Python 3.

```bash
scripts/build.sh prepare
```

```bash
scripts/build.sh package linux
```

Das Ergebnis liegt in `work/app/dist`. Die Windows-Testversion baut GitHub (Reiter „Actions“).

| Ordner | Inhalt |
| --- | --- |
| `patches/` | unsere Änderungen am Quelltext, ein Thema je Datei |
| `icons/` | Symbole der Oberfläche und Programm-Icons |
| `scripts/` | Bau, Name und Symbole |

Fehler, die auch ElixirOffice betreffen, sollen als Pull Request dorthin zurückgehen.

## Lizenz

[AGPL-3.0](LICENSE)

---

**English:** Marmota Office is a small fork of [ElixirOffice](https://github.com/leag1234/elixiroffice), an office suite for Linux made for schools. This repository holds only our patches, icons and build scripts. It is in development and has no release yet. Licence: AGPL-3.0.
