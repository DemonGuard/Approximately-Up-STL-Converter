# Approximately Up – STL-zu-Blueprint Projekt-Backup

**Stand:** 30.12.2026  
**Getestete Spielversion:** Approximately Up `1.0.327`  
**Zweck:** Dieses Archiv enthält die technische Dokumentation, die experimentellen Referenzdaten, die bekannten Blockvorlagen, Hilfsprogramme und erfolgreich getestete STL-Konvertierungen. Es soll einen neuen Chat bzw. eine neue Arbeitsumgebung in die Lage versetzen, ohne erneutes Reverse Engineering weiterzuarbeiten.

## Schnellstart bei Wiederaufnahme

1. Dieses ZIP vollständig entpacken.
2. In einem neuen Chat das gesamte ZIP hochladen.
3. Dazu den Text aus `docs/NEUEN_CHAT_STARTPROMPT_DE.txt` einfügen.
4. Zuerst `docs/TECHNISCHE_SPEZIFIKATION_DE.md`, `docs/GROSSBLOCKS_DE.md` und `docs/PIPELINE_DE.md` lesen lassen.
5. Für die neueste erprobte Implementierung `tools/convert_stl_shell.py` verwenden. Die letzte Krait-Konvertierung befindet sich zusätzlich unverändert als Referenz unter `tools/historical_runs/convert_krait_refined_65_original.py`.

## Ordnerübersicht

- `docs/` – belastbare Erkenntnisse, offene Punkte, Historie und Wiederaufnahme-Anleitung.
- `tools/` – portable BP-Prüfwerkzeuge und parametrisierter STL-Konverter.
- `tools/historical_runs/` – Originalskripte aus den erfolgreichen bzw. experimentellen Läufen; dort sind teils feste Pfade/Dateinamen enthalten.
- `references/libraries/` – Blockbibliotheken v1 bis v7 (JSON und ZIP). **v7 ist die jüngste zusammengeführte Bibliothek; v1 ist historisch und hat bekannte falsche Blocktyp-Zuordnungen.**
- `references/templates/` – echte, im Spiel gespeicherte 1×1×1- und sechs Großblock-Orientierungsvorlagen samt Headerquellen.
- `references/position_calibration/` – Referenzwürfel, Koordinaten-Test-Saves und korrigierter Einzelpunkt.
- `references/chunk_calibration/` – Chunkrahmen und 6×6×6-Markierungsdaten.
- `references/large_block_calibration/` – Vergleich Großblöcke gegen äquivalente 1×1×1-Flächen, Mixed-Cube-Tests und Berichte.
- `references/rotation_calibration/` – isolierte und zusammengesetzte Rotations-Tests.
- `models/source_stl/` – ursprüngliche Rickerts- und Krait-STLs.
- `models/known_good_outputs/` – zuletzt erfolgreiche bzw. vom Nutzer im Spiel geprüfte Ausgaben.
- `logs/` – Crash-Log aus dem fehlgeschlagenen frühen Großblock-Test.
- `manifests/` – SHA-256-Inventar für Integritätskontrolle.
- Historische CSV-/Blocklisten-Dateien können in älteren Referenz- und Ergebnisordnern enthalten sein. Sie dienen nur der Dokumentation; der aktuelle Produktionskonverter erzeugt keine CSV-Dateien.

## Wichtige Ergebnisse

- BP-Datei: 5.044 Byte Header, danach 48-Byte-Records.
- 1×1×1, 2×1×1 und 2×2×1 lassen sich mit echten Vorlagen erzeugen.
- Der gepackte Positionswert liegt little-endian in Record-Bytes 32–35.
- Positionierung und drei unabhängige Multi-Position-Tests wurden im Spiel bestätigt.
- Alle sechs Großblock-Footprints/Orientierungen wurden über echte User-Saves gegen 1×1×1-Ersatzflächen verglichen.
- 4×4×4-, 8×8×8- und 16×16×16-Mixed-Block-Würfel wurden vom Nutzer importiert und als korrekt bestätigt, auch über Chunk-Grenzen.
- Rickerts-Schiff- und Krait-Mk-II-Konvertierungen wurden im Spiel getestet. Die Krait ist nahezu perfekt; kleine Löcher wurden vom Nutzer akzeptiert, weil sie leichter zu flicken sind als unsichtbare Innenblöcke.

## Wichtige Einschränkungen

- Die Spezifikation ist experimentell für Spielversion 1.0.327. Bei einem Spielupdate zuerst einen kleinen Regressionstest ausführen.
- Die Hüllenbereinigung hängt stark von der STL-Topologie ab. Der letzte Krait-Lauf verwendete ein watertight Mesh, Solid-Fill, Boundary Extraction und einen 26-Richtungs-Sichtbarkeitstest.
- Der Großblock-Optimizer ist symmetrieorientiert und deterministisch, aber kein garantiert globales Minimum.
- Große offene Hangars/Öffnungen zum Hauptraum werden nicht in jeder Geometrie zuverlässig automatisch verschlossen. Kleine Löcher in der Hülle sind als akzeptierter Trade-off dokumentiert.
- Nicht jedes alte Experiment ist ein gültiger Produktionsdatensatz. Die Dokumente markieren bekannte Fehlversuche.

## Integrität

`manifests/SHA256SUMS.txt` enthält die SHA-256-Prüfsummen aller im Backup enthaltenen Dateien (außer der Prüfsummendatei selbst). `manifests/backup_inventory.json` enthält zusätzlich Größen und relative Pfade.


## Windows-GUI ab Version 1.2.0

Der externe GUI-Einstiegspunkt heißt `converter_STL_to_Blueprint.pyw`. Im Windows-Paket liegen nur diese `.pyw`-Datei, die bilinguale Root-README und der Standardordner `output` direkt im Stammverzeichnis. Alle übrigen Anwendungsdateien liegen in `converter_data/`.

Die GUI ist standardmäßig englisch und kann auf Deutsch umgestellt werden. Die Auswahl wird lokal in `converter_data/app_data/settings.json` gespeichert. Die gewählte Sprache wird auf UI-Texte, automatisch erzeugte Blueprint-Namen, Bildbeschriftungen und Berichtstexte angewendet.

Preview images and the technical JSON report are optional checkboxes and default to off. The converter does not create CSV/blocklist files. Each run is written to its own subfolder under the selected output directory; the default is the root `output/` folder.

## Windows-GUI ab Version 1.2.2

- Create Blueprint activation updates when the STL path or requested length changes.
- Optional blocklist CSV is available and disabled by default.
- No per-conversion ZIP archive is created; `.bp` and `.bpmeta` are saved directly.
- Preview images and JSON report remain optional.


### Änderungen in GUI 1.2.2

- Der Ergebnis-Button `Open Blueprint folder` öffnet `%USERPROFILE%\AppData\LocalLow\ApproximatelyGames\ApproximatelyUp\Blueprints`.
- Der automatisch generierte Blueprint-Name enthält nur noch STL-Namen und Zielgröße, ohne den Zusatz „symmetric outer hull“.
- Die zulässige Ziel-Länge beträgt 10 bis 100 Zellen.
- Der Advanced-Settings-Bereich bleibt für spätere Funktionen erhalten.


Current converter build: GUI 2.0.0 / Engine 1.7.3. The BP format, templates and calibrated watertight Krait path remain unchanged; the current converter now supports voxel-level sealing for non-watertight inputs and applies target length along the longest post-rotation, post-scale axis.

## Historischer Stand – Windows-GUI 1.4.0

- `Preview & orient STL` öffnet einen interaktiven 3D-Editor mit 100×100×100-Baubereich und bemaßter 100×100-Grundplattform.
- Das Modell kann in 90°-Schritten um X, Y und Z gedreht werden. Die Rotationswerte werden in `app_data/settings.json` der GUI gespeichert.
- Der Editor zeigt die geschätzten Zellabmessungen nach Scale X/Y/Z und Ziellängen-Anpassung. Ab GUI 1.7.0 wird die Ziellänge auf die längste skalierte Achse nach Rotation angewendet; diese kann global X, Y oder Z sein.
- Die Export-Engine wendet dieselben Rotationen in fester Reihenfolge X → Y → Z um die Mitte der STL-Bounding-Box an.
- Nach einer erfolgreichen Konvertierung kann die echte `.bp`-Datei über `Preview Blueprint` interaktiv angezeigt werden. Der Viewer rekonstruiert die 1×1×1-, 2×1×1- und 2×2×1-Footprints direkt aus den gespeicherten Records und benötigt keinen optionalen PNG-Export.

GUI 1.4.0 war der Ausgangsstand für die integrierte Vorschau in 1.5.0. Der Produktionskonverter liegt weiterhin unter `tools/convert_stl_shell.py`; der Vorschauhelfer ist `tools/preview_3d.py`.


## Windows-GUI ab Version 1.5.0 – integrierte statische Vorschau

- Die Hauptoberfläche zeigt rechts eine feste 3D-Vorschau; die Abschnitte 02 (Größe/Blueprint) und 03 (Ausgabe) liegen links untereinander.
- Die STL-Vorschau aktualisiert sich einmalig nach dem Laden der STL sowie nach Änderungen an Ziellänge, Scale X/Y/Z oder Rotation. Es gibt keine Kamerabewegung und keine kontinuierliche Live-Visualisierung. Die Flächen werden winkelabhängig schattiert, ohne Polygonkanten einzublenden.
- Die bestehende Vierteldrehungs-Logik X → Y → Z und der separate 90°-Ausrichtungsdialog bleiben erhalten. Auch dessen Kameraperspektive ist fest; die Mausnavigation wurde entfernt.
- Ein Bodenpfeil markiert Y− als Schiffs-Längs-/Vorwärtsrichtung.
- Die STL-Vorschau zeichnet alle Quell-Dreiecke ohne 10.000-Flächen-Stichprobe. STL-Dreiecke und sichtbare Blueprint-Blockflächen verwenden eine einheitliche Farbe mit leichter Transparenz.
- Nach einer erfolgreichen Konvertierung kann die echte BP-Vorschau im selben Hauptfenster über die STL-/Blueprint-Register gewechselt werden. Sie rekonstruiert weiterhin die bestätigten 1×1×1-, 2×1×1- und 2×2×1-Footprints direkt aus der BP-Datei.
- Die statische Vorschau wird als PNG-Hilfsbild erzeugt und in die GUI eingebettet. Sie benötigt keinen optionalen PNG-Export der Konvertierung.
- Der Renderer nutzt eine feste orthografische Projektion für die eingebettete Ansicht. Zoom 0–300 % skaliert nur das gecachte Bild und startet keinen neuen Renderlauf. Die GUI verbreitert die Abschnitte 02/03 und reduziert die Vorschaufläche entsprechend. X/Y/Z-Rotationsschaltflächen sind thematisch gestaltet; Tooltips ordnen X=Pitch, Y=Roll und Z=Yaw zu. Die BP-Erzeugung und Record-Kodierung bleiben unverändert.

Aktueller GUI-/Engine-Stand: **1.7.0**. Der Produktionskonverter bleibt `tools/convert_stl_shell.py`; Vorschau und Ausrichtungsdialog verwenden `tools/preview_3d.py`.


## Windows-GUI / Engine 1.7.0 – Shading, Ziellänge und offene Meshes

- STL- und Blueprint-Vorschau zeigen keine expliziten Polygon- bzw. Blockkanten. Die Flächen erhalten eine winkelabhängige Beleuchtung bei gemeinsamer Materialfarbe und leichter Transparenz.
- Der Zoom reicht von 0 bis 300 Prozent und skaliert ausschließlich das bereits gerenderte Bild. 0 Prozent blendet das Bild aus.
- Das Vorschaupanel ist kleiner; 02 „Size & Blueprint“ und 03 „Output“ erhalten mehr Breite.
- Rotationstasten verwenden das dunkle GUI-Theme. Tooltips: X = Pitch, Y = Roll, Z = Yaw.
- Die Ziellänge wird nach Rotation und Scale X/Y/Z an die längste verbleibende Achse angepasst. Sie wird nicht auf global Y gezwungen. Symmetrie- und Rasterphasen-Ausrichtung folgen der transformierten ursprünglichen STL-X-/Breitenachse.
- Bei nicht-watertight bzw. nicht-manifold Eingaben wird die strikte Watertight-Abbruchbedingung übersprungen. Vor dem Solid-Fill werden zwei Iterationen eines 6-Nachbar-Voxel-Closing angewendet; anschließend folgt Hole-Filling und die vorhandene Boundary-/Visibility-Bereinigung. Das schließt schmale voxelgroße Zugänge zum Innenraum. Sehr breite Öffnungen können weiterhin eine manuelle Sichtprüfung erfordern.
- Eine subvoxelgroße Phasenverschiebung entlang der längsten Achse wird nur dann versucht, wenn die Voxelrundung sonst nicht exakt die angeforderte Zellzahl erzeugt. Die kalibrierte Krait-Konvertierung ohne Rotation bleibt unverändert.
- Getestet: Krait Mk II, 65 Zellen (6.200 Hüllzellen, 2.107 Blöcke, unverändert); nicht-watertight `xxx_-_donny.stl`, 90 Zellen, unrotiert und mit Z=90° (beide mit vollständiger statischer BP-Validierung). Ingame-Import der neuen Donny-Ausgaben steht noch aus.


### GUI/Engine 1.7.2 (30.12.2026)

- Die statische 3D-Vorschau ist standardmäßig ausgeschaltet und wird über eine Kopfzeilen-Checkbox aktiviert. Ausgeschaltet startet kein Vorschau-Renderer; 02/03 verwenden die volle Breite. Eingeschaltet erhält die Vorschau etwa ein Drittel der Breite, 02/03 zusammen etwa zwei Drittel.
- Zoom 100–300 % in 25-%-Schritten skaliert ausschließlich das gecachte Bild.
- Fehlerkorrektur für nicht-watertight Meshes: Der Report ruft für offene Meshes nicht mehr `mesh.split()` auf. Trimesh konnte dabei im Hole-Repair-Pfad das nicht deklarierte optionale Paket `networkx` anfordern. Die Komponentenanzahl wird für nicht-watertight Eingaben deshalb bewusst als `null` ausgewiesen; voxelbasierte Abdichtung und BP-Konvertierung benötigen diese Diagnosemetrik nicht. Watertight Referenzmeshes behalten die bisherige Metrik.
- BP-Serialisierung, Positionskodierung, Blocktypen, Footprints und die Hüllen-/Voxel-Konvertierung bleiben unverändert.


1.7.2-Testnotiz: Die vom Nutzer erneut hochgeladene Donny-STL (`xxx_-_donny(1).stl`) wurde bei Ziellänge 100 erfolgreich voxelbasiert versiegelt und konvertiert (8.155 finale Hüllzellen, 3.350 Blöcke), auch wenn `networkx` nicht importierbar ist. Für nicht-watertight Eingaben wird die optionale `mesh.split()`-Komponentenmetrik im Report übersprungen; sie ist nicht Teil des Konvertierungsalgorithmus.


### GUI 1.7.3 (30.12.2026)
Der Vorschaubereich bleibt im Hauptfenster dauerhaft sichtbar (ca. ein Drittel der Breite); 02/03 behalten ca. zwei Drittel. Eine Checkbox im Kopf der Vorschau schaltet ausschließlich die Vorschauerzeugung ein/aus. Standard ist aus; ohne Haken wird kein Renderer gestartet. Beim Ausschalten werden Renderprozess und Bildcache freigegeben. Konvertergeometrie und BP-Serialisierung unverändert.


### GUI 1.7.4
Vorschau-UI-Feinschliff ohne Änderungen am Konverter oder BP-Format. Siehe `docs/CHANGELOG_GUI_1.7.4.md`.


## Windows-GUI 1.7.5

Die Bereiche 02/03 links und die 3D-Vorschau rechts teilen sich die verfügbare Breite gleichmäßig (1:1). Der Zoom-Slider ist optisch kürzer und schmaler; 100–300 % in 25-%-Schritten bleiben unverändert. Produktionskonverter und BP-Serializer wurden nicht geändert.


### Windows-GUI 1.7.6
Die GUI verwendet eine kompakte 50/50-Aufteilung für Einstellungen und Vorschau. Reset Rotation liegt in der Rotationszeile, Width-axis shift neben Scale X/Y/Z. Ziellänge und Blueprint-Name teilen sich eine Zeile. Results und Activity werden nebeneinander angezeigt und passen im Standardfenster ohne vertikales Scrollen. Details: `docs/CHANGELOG_GUI_1.7.6.md`.


### GUI 1.7.7
The preview helper now labels the floor-forward arrow as “Front” / “Vorne” according to the selected UI language while retaining global Y−. It also exposes `--mode estimate-dimensions`, which reports approximate X/Width × Y/Length × Z/Height cell dimensions after the same quarter-turn rotations, global axis scaling and longest-axis fit used by the static preview. The GUI updates this estimate when STL, target length, scale or rotation inputs change. The estimate is informational and may differ slightly from the final voxel grid. The GUI scrollbar is hidden when all content fits and shown only on smaller overflowing layouts. See `docs/CHANGELOG_GUI_1.7.7.md`.


### GUI 1.7.8
Preview-Maße je Achse und bis zur Bodenebene verlängerte gestrichelte STL-Umrisse; vollständiger Width-axis alignment shift neben Scale X/Y/Z. Siehe `docs/CHANGELOG_GUI_1.7.8.md`.


### GUI 1.7.9
Vorschau-Rahmen und Schachbrett-Rückwände; siehe `docs/CHANGELOG_GUI_1.7.9.md`.


### GUI 1.8.0
Die STL- und Blueprint-Vorschau zeigen zusätzlich gestrichelte Projektionen auf beide hinteren Referenzwände (X=0 und Y=100), ohne die exakte Modell-Bounding-Box zu verändern. Der Blueprint-Preview-Aufruf wurde gegen doppelte/veraltete Renderaufträge abgesichert; fehlende BP-Dateien werden angezeigt. Produktionskonverter und BP-Serializer unverändert. Siehe `docs/CHANGELOG_GUI_1.8.0.md`.


## Windows-GUI 1.8.1 – Zustimmung zur Ersteinrichtung

Beim Programmstart werden lediglich bereits vorhandene lokale Python-Komponenten geprüft. Es erfolgen keine Downloads, Installationen oder Erstellung einer virtuellen Umgebung. Fehlen benötigte Bibliotheken, fordert eine grüne Schaltfläche neben „Create Blueprint“ zur Einrichtung auf. Erst nach Klick und Bestätigung werden die private virtuelle Umgebung erzeugt und NumPy, SciPy, trimesh, Matplotlib sowie Pillow heruntergeladen/installiert.

GUI 1.8.1 startet jede Sitzung mit X/Y/Z-Rotation 0°. Die sichtbaren −90°/+90°-Drehknöpfe wenden intern die jeweils entgegengesetzte Richtung an. Hintere gestrichelte Rahmenprojektionen in STL und Blueprint schließen jetzt auch die Unterkante auf Z=0. Produktionskonverter und BP-Serializer bleiben unverändert.


### GUI 1.8.2
Siehe `docs/CHANGELOG_GUI_1.8.2.md` für Setup-Zustimmung, englischen Paketstandard, korrigierte Wand-Unterkante und Blueprint-Preview-Aktivierung.


### GUI 1.8.2
Siehe `docs/CHANGELOG_GUI_1.8.2.md` für Setup-Zustimmung ohne zweites Popup, englischen Paketstandard, korrigierte Wand-Unterkante und Blueprint-Preview-Aktivierung.


### GUI 1.8.2
Siehe `docs/CHANGELOG_GUI_1.8.2.md` für Setup-Zustimmung ohne zweites Popup, englischen Paketstandard, korrigierte Wand-Unterkante und robusten Blueprint-Preview-Aufruf.


## GUI 2.0.0 preview update
The static preview now projects the exact STL/Blueprint XY footprint onto the floor as a dashed rectangle. The four vertical corner drop-lines to Z=0 have been removed. Rear-wall guides remain unchanged. Production converter and BP serialization are unchanged.


### GUI 2.0.0 – Boden-Footprint statt vertikaler Drop-Linien

- Der gestrichelte Außenrahmen der STL-/Blueprint-Vorschau bleibt exakt auf den realen Modellgrenzen.
- Die vier vertikalen Ecklinien bis Z=0 entfallen.
- Stattdessen zeigt der Boden ein gestricheltes Rechteck als Projektion der exakten X/Y-Grundfläche des Modells.
- Die beiden rückwärtigen Wandprojektionen und ihre Schachbrettdarstellung bleiben unverändert.
- Die Änderung betrifft ausschließlich `tools/preview_3d.py`; Produktionskonverter und BP-Serializer bleiben unverändert.
- Details: `docs/CHANGELOG_GUI_2.0.0.md`.


### GUI 2.0.0 – Boden-Footprint statt vertikaler Drop-Linien

- Der gestrichelte Außenrahmen der STL-/Blueprint-Vorschau bleibt exakt auf den realen Modellgrenzen.
- Die vier vertikalen Ecklinien bis Z=0 entfallen.
- Stattdessen zeigt der Boden ein gestricheltes Rechteck als Projektion der exakten X/Y-Grundfläche des Modells.
- Die beiden rückwärtigen Wandprojektionen und ihre Schachbrettdarstellung bleiben unverändert.
- Die Änderung betrifft ausschließlich `tools/preview_3d.py`; Produktionskonverter und BP-Serializer bleiben unverändert.
- Details: `docs/CHANGELOG_GUI_2.0.0.md`.


### GUI 2.0.0 – Boden-Footprint statt vertikaler Drop-Linien

- Der gestrichelte Außenrahmen der STL-/Blueprint-Vorschau bleibt exakt auf den realen Modellgrenzen.
- Die vier vertikalen Ecklinien bis Z=0 entfallen.
- Stattdessen zeigt der Boden ein gestricheltes Rechteck als Projektion der exakten X/Y-Grundfläche des Modells.
- Die beiden rückwärtigen Wandprojektionen und ihre Schachbrettdarstellung bleiben unverändert.
- Die Änderung betrifft ausschließlich `tools/preview_3d.py`; Produktionskonverter und BP-Serializer bleiben unverändert.
- Details: `docs/CHANGELOG_GUI_2.0.0.md`.


## Lizenz

Die Projektdateien dieses Backups werden unter der MIT-Lizenz bereitgestellt. Siehe `LICENSE` im Stammverzeichnis dieses Backups. Für Python-Abhängigkeiten, fremde Inhalte und Marken gelten weiterhin die jeweiligen Bedingungen der Rechteinhaber.
