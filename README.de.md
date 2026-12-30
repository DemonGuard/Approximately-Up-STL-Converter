# Approximately Up – STL-zu-Blueprint-Konverter

**Version:** 2.0.0 · **Plattform:** Windows · **Zielformat:** Approximately Up 1.0.327

[English](README.md) | [Deutsch](README.de.md) · [Änderungsprotokoll](CHANGELOG.md) · [Lizenz](LICENSE)

Ein Windows-Desktopwerkzeug, das ein STL-Schiffsmodell in einen Approximately-Up-Blueprint (`.bp`) umwandelt. Das Modell wird voxelisiert, auf seine äußere Hülle reduziert und mit unterstützten Spielblöcken aufgebaut. Anschließend werden Blueprint und Metadatendatei gespeichert.

> **Projektstatus:** Experimentelles Community-Werkzeug. Das Blueprint-Format und die Blockvorlagen wurden für Approximately Up 1.0.327 durch Reverse Engineering untersucht und getestet. Bitte teste erzeugte Blueprints immer im Spiel und sichere vorhandene Spielstände.

## Funktionen

- **STL-zu-Blueprint-Konvertierung** mit Fokus auf die sichtbare Außenhülle statt eines vollständig gefüllten Schiffsinneren.
- **Verarbeitung nicht-watertight Meshes** durch konservatives Voxel-Sealing. Das hilft bei offenen oder fehlerhaften Meshes, ist aber keine universelle Mesh-Reparatur.
- **Anpassung an die längste Achse:** Die Ziellänge wird auf die nach Rotation und Skalierung längste Modellachse angewendet.
- **Unabhängige Skalierung auf X/Y/Z** und 90-Grad-Rotationssteuerung.
- **Großblock-Optimierung** mit kalibrierten 1×1×1-, 2×1×1- und 2×2×1-Blockvorlagen.
- **Symmetrieorientierte Platzierung**, soweit die voxelisierte Geometrie dies zulässt.
- **Integrierte statische 3D-Vorschau** für STL und erzeugte Blueprints, einschließlich Maßanzeige, Begrenzungsrahmen, Bodenprojektion und hinteren Referenzwänden.
- **Optionale Diagnoseausgaben:** Vorschaubilder, JSON-Bericht und CSV-Blockliste.

## Voraussetzungen

- Windows (64 Bit).
- Python 3.11 oder neuer (64 Bit).
- Python-Installation mit **Tcl/Tk-Unterstützung** (für die Tkinter-Oberfläche).
- Internetverbindung für die erstmalige Einrichtung, sofern die benötigten Pakete noch nicht in der privaten Umgebung vorhanden sind.

Die Anwendung verwendet NumPy, SciPy, trimesh, Matplotlib und Pillow aus [`tools/requirements.txt`](converter_data/Approximately_Up_Converter_Backup/tools/requirements.txt). Diese Pakete sind nicht im Repository enthalten; sie werden in der privaten virtuellen Umgebung der Anwendung installiert.

## Installation

1. Lade das Repository als ZIP herunter oder klone es mit Git.
2. Entpacke den vollständigen Ordner an einen beschreibbaren Speicherort. **Behalte die Ordnerstruktur bei.**
3. Installiere Python 3.11+ (64 Bit) mit Tcl/Tk, falls noch nicht vorhanden.
4. Starte `converter_STL_to_Blueprint.pyw` per Doppelklick.
5. Beim ersten Start prüft die Anwendung nur lokal, ob alle benötigten Komponenten vorhanden sind. Es wird nicht automatisch eine virtuelle Umgebung erstellt und es werden keine Pakete heruntergeladen oder installiert.
6. Fehlen Komponenten, erscheint neben **Create Blueprint** die grüne Schaltfläche **Download required components**. Lies den Erklärungstext daneben und klicke erst dann, wenn du der Erstellung von `converter_data/.venv` und dem Download/der Installation der Pakete zustimmst.
7. Nach erfolgreicher Einrichtung verschwindet die Schaltfläche. Solange die private Umgebung intakt ist, muss die Einrichtung nicht erneut durchgeführt werden.

Bei Startproblemen kannst du `Start_Converter_Debug.bat` ausführen. Sie startet dieselbe Anwendung mit sichtbarer Konsole. Protokolle liegen unter `converter_data/logs/`.

## Schnellstart

1. Öffne die Anwendung und wähle eine `.stl`-Datei.
2. Stelle die Ziellänge ein (10–100 Zellen).
3. Passe bei Bedarf Scale X/Y/Z an.
4. Drehe das Modell über die X/Y/Z-Steuerung. Jede neue Programmsitzung startet mit **0° / 0° / 0°**. Die sichtbaren Tasten `−90°` und `+90°` wenden absichtlich die jeweils entgegengesetzte interne Drehrichtung an.
5. Die Rotationen werden in der Reihenfolge X → Y → Z um die Mitte der STL-Bounding-Box angewendet; danach folgt die Achsenskalierung. Die Ziellänge wird an die längste resultierende Achse angepasst und **nicht** fest auf global Y gelegt.
6. Aktiviere bei Bedarf die Vorschau über das Kästchen im Vorschaubereich. Standardmäßig ist sie ausgeschaltet, um Ressourcen zu sparen.
7. Klicke auf **Create Blueprint**.

Die Ausgabe wird in einem eigenen Unterordner unter `output/` (oder dem gewählten Ausgabeordner) gespeichert. Pro Lauf entstehen:

- `<name>.bp` – die Blueprint-Datei.
- `<name>.bpmeta` – zugehörige Metadaten.

Es wird kein zusätzliches ZIP pro Blueprint erzeugt.

## Vorschau

- Der Vorschaubereich bleibt im Hauptfenster sichtbar; das Kästchen schaltet nur das Rendering ein oder aus.
- Standardmäßig ist das Rendering deaktiviert. Ohne Haken wird kein Renderer gestartet und eine laufende Vorschau wird abgebrochen.
- STL- und Blueprint-Ansichten verwenden eine feste Kamera und statische Bilder; es gibt keine kontinuierliche 3D-Kamerasteuerung.
- STL-Dreiecke und sichtbare Blueprint-Blockflächen werden je nach Flächenwinkel schattiert, ohne Polygon- oder Blockkanten einzuzeichnen.
- Der gestrichelte Begrenzungsrahmen folgt den tatsächlichen Modellabmessungen. Ein gestricheltes Rechteck projiziert den Grundriss auf den Boden; zusätzliche gestrichelte Projektionslinien liegen auf den hinteren Referenzwänden.
- Der Bodenpfeil markiert die Vorwärtsrichtung des Schiffs („Front“ / „Vorne“, global Y−).
- Der Zoom-Slider skaliert nur das zwischengespeicherte Bild. STL-Aufbereitung, Blueprint-Decodierung und Rendering werden dadurch nicht erneut gestartet.
- Neben den Vorschauachsen werden ungefähre Werte für Breite × Länge × Höhe angezeigt. Es handelt sich um Schätzungen; das endgültige Voxelraster kann geringfügig abweichen.

## Hinweise und Einschränkungen

- Das Zielformat wurde gegen **Approximately Up 1.0.327** getestet. Ein Spielupdate kann Blueprint-Serialisierung oder Blockdefinitionen ändern. Führe nach Updates zuerst kleine In-Game-Regressionstests durch.
- Der Konverter arbeitet mit einer voxelbasierten Außenhüllen-Pipeline. Kleine Löcher können verbleiben und sind gegebenenfalls leichter im Spiel zu schließen als versteckte Innenblöcke.
- Voxel-Sealing kann Öffnungen in nicht-watertight STLs schließen, ist aber keine universelle Reparatur. Sehr große Öffnungen, komplexe Schnittmengen oder ungewöhnliche Topologien können weiterhin unerwartete Ergebnisse verursachen.
- Kleine sichtbare Vertiefungen sollen möglichst erhalten bleiben. Große Hangars oder Öffnungen zum Hauptraum werden nicht bei jedem Modell zuverlässig geschlossen.
- Die Großblock-Platzierung ist deterministisch und symmetrieorientiert, garantiert aber kein globales Minimum der Blockanzahl.
- Eine erfolgreiche Strukturprüfung ersetzt nicht den Import des Blueprints im Spiel.
- Bewahre die Original-STL auf und sichere bestehende Spiel-Blueprints vor Tests.

## Ordnerstruktur

```text
.
├── converter_STL_to_Blueprint.pyw       # Windows-GUI-Einstiegspunkt
├── Start_Converter_Debug.bat            # Diagnose-Starter
├── converter_data/
│   ├── assets/                           # Anwendungssymbol und UI-Dateien
│   ├── app_data/                         # Lokale Einstellungen
│   ├── docs/                             # GUI-Changelogs und Release-Notizen
│   └── Approximately_Up_Converter_Backup/
│       ├── tools/                        # Konverter, Vorschauhelfer, Werkzeuge
│       ├── references/                   # Kalibrierte Spielvorlagen und Test-Saves
│       ├── docs/                         # Technische Spezifikation und Experimente
│       ├── models/                       # Beispiel-STLs und geprüfte Ausgaben
│       ├── logs/                          # Historische Diagnoseprotokolle
│       └── manifests/                    # Inventar und SHA-256-Prüfsummen
├── output/                               # Erzeugte Blueprints (nicht committen)
├── README.md
├── README.de.md
├── LICENSE
└── .gitignore
```

Die vollständige Ordnerstruktur muss erhalten bleiben. Die GUI erwartet den Datenordner an der oben gezeigten relativen Position.

## Fehlerbehebung

| Problem | Mögliche Lösung |
|---|---|
| Doppelklick auf `.pyw` öffnet nichts | `Start_Converter_Debug.bat` starten und `converter_data/logs/launch_error.log` prüfen. Python-Installation und `.pyw`-Dateizuordnung kontrollieren. |
| Ersteinrichtung schlägt fehl | `converter_data/logs/startup.log` prüfen, Internetverbindung sicherstellen und den grünen Einrichtungsbutton erneut verwenden. Vor dem Klick werden keine Pakete installiert. |
| Vorschau ist langsam | **Enable preview** deaktiviert lassen. Die Konvertierung benötigt die Vorschau nicht. |
| Nicht-watertight STL erzeugt eine unerwartete Hülle | Vorschau und Diagnosebericht prüfen. Voxel-Sealing ist eine Näherung und hängt von der Mesh-Topologie ab. |
| Blueprint-Vorschau bleibt leer | Prüfen, ob die Konvertierung abgeschlossen wurde und die `.bp`-Datei im Ausgabeordner liegt. Fehlermeldungen stehen im Activity-Bereich. |
| Blueprint sieht im Spiel falsch aus | `.bp` und `.bpmeta` sichern, Spielversion und Konvertierungseinstellungen notieren und die technischen Referenzdokumente prüfen, bevor der Konverter verändert wird. |

Wenn die private Python-Umgebung beschädigt ist, schließe die Anwendung und lösche `converter_data/.venv`. Beim nächsten Start erkennt die GUI nur, dass die Einrichtung fehlt. Über den grünen Button kannst du die Umgebung ausdrücklich neu erstellen lassen.

## Technische Dokumentation

- [Technische Spezifikation](converter_data/Approximately_Up_Converter_Backup/docs/TECHNISCHE_SPEZIFIKATION_DE.md)
- [Großblock-Referenz](converter_data/Approximately_Up_Converter_Backup/docs/GROSSBLOCKS_DE.md)
- [Konvertierungspipeline](converter_data/Approximately_Up_Converter_Backup/docs/PIPELINE_DE.md)
- [Referenzindex](converter_data/Approximately_Up_Converter_Backup/docs/REFERENZ_INDEX_DE.md)
- [Änderungsprotokoll 2.0.0](converter_data/Approximately_Up_Converter_Backup/docs/CHANGELOG_GUI_2.0.0.md)
- [SHA-256-Inventar](converter_data/Approximately_Up_Converter_Backup/manifests/SHA256SUMS.txt)

## Mitwirken

Fehlerberichte und Verbesserungen sind willkommen. Bitte beachte [CONTRIBUTING.md](CONTRIBUTING.md). Hilfreich sind Anwendungs-, Windows-, Python- und Spielversion, Reproduktionsschritte sowie relevante Protokolle und Berichte. Teile nur STL-/BP-Dateien, die du weitergeben darfst.

## Lizenz

Dieses Repository steht unter der [MIT-Lizenz](LICENSE). Du darfst das Projekt verwenden, kopieren, verändern, zusammenführen, veröffentlichen, weitergeben, unterlizenzieren und verkaufen, sofern der Copyright- und Lizenzhinweis erhalten bleibt.

Die Lizenz gilt für den Projektcode, die Dokumentation und die beigefügten Beispiel-/Referenzdateien, soweit die Projektmitwirkenden die entsprechenden Rechte besitzen. Python-Pakete von Drittanbietern, fremde Inhalte und Marken bleiben den jeweiligen Rechteinhabern und deren Bedingungen unterworfen. Siehe [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Haftungsausschluss

Dies ist ein unabhängiges Community-Projekt und steht in keiner Verbindung zu den Entwicklern oder Herausgebern von Approximately Up. „Approximately Up“ und zugehörige Spielnamen/-inhalte sind Eigentum der jeweiligen Rechteinhaber.
