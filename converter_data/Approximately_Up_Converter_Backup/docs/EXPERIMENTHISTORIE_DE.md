# Experiment- und Validierungshistorie

## Dateiformat / Blockbibliothek

- v1: vorläufige Bibliothek; **falsche Zuordnung von 2×1×1 und 2×2×1**. Nur historische Spur, nicht für Produktionsdaten verwenden.
- v2: Blocktypsignaturen/Fußabdrücke kontrolliert berichtigt.
- v3: Weltachsen und Positionsschritte untersucht.
- v4: fortlaufende Rotationen großer Blöcke.
- v5: isolierte Rotationscodes.
- v6: korrigierte Yaw-Positionsdatensätze.
- v7: zusammengesetzte Rotationen; neueste kumulative Bibliothek.

## Position und Chunks

- `xyz.bp`: Richtungs-/Positionsreferenz.
- 64×64×32 Referenzwürfel: 131.072 Units, im Spiel vollständig, ohne Lücken oder Überschneidungen.
- Würfel mit fehlender Ecke: genau vier fehlende Zellen, kontrollierter Offset-Test.
- 100×100×100 Kantenrahmen: 1.184 Blöcke (12*100-16). Nutzer bestätigte jede Kante exakt 100 Zellen; damit Baubereich 100³.
- 16×16×16 Chunkrahmen und 6×6×1 / 6×6×6 Kopien: Chunk-Kantenlänge 16 und dreidimensionale 16er-Adressstruktur experimentell belegt.
- 6×6×6 Markierungscodierung: Nummer `N=1+X+6Y+36Z`; Nutzerbeispiele X2/Y3/Z4=165. Innerhalb eines Chunks nutzt das Markierungsmuster lokale Zellpositionen.
- Einzeltest X2.4/Y1.4/Z3.2 wurde zunächst um 3 lokale Z-Zellen zu hoch erzeugt. Nutzer korrigierte Save: nur Byte 33 änderte sich von `A8` auf `90`, korrekte Bytes 32–35 `90 90 41 19`.
- Drei unabhängige Positionen wurden danach alle korrekt im Spiel bestätigt: X5.4/Y0.1/Z3.0; X2.2/Y4.3/Z5.4; X3.1/Y2.5/Z1.2.

## Großblöcke

- Sechs Varianten: 2×1 X/Y/Z und 2×2 XY/XZ/YZ.
- Nutzer stellte sechs Großblockformen sowie passende 18 Units-Save her.
- Vier Kopien derselben Struktur erlaubten Positionsvergleich an unterschiedlichen Stellen.
- Mixed-Cube-Testgrößen 4, 8 und 16 mit Ecken aus Units, Kanten aus 2×1, Flächen aus 2×2. Nutzer bestätigte alle im Spiel; insbesondere 16er-Cube überquert Grenzen in X, Y, Z.
- Ein früher Assistent-Test verursachte beim Laden einen Crash im modular obstacle rebuild. Danach wurden tatsächliche User-Saves als verbindliche Vorlagen verwendet.

## STL-Konvertierungen

- Rickerts kleine STL, 35 Zellen: Unit-only shell, Nutzer importiert und bestätigt; Form stimmte.
- Rickerts 40-Zellenlauf: symmetrieorientierte Großblock-Paarung.
- Krait Mk II, 65 Zellen, erste Großblockversion: Form und Symmetrie sehr gut, aber versteckte Innenblöcke.
- Bereinigte Krait Mk II: watertight mesh, Solid-Fill + Exterior-Boundary + 26-Richtungs-Visibility, symmetrieorientierte Großblockoptimierung. Nutzer bestätigt im Spiel nahezu perfekte Form und Symmetrie, kleine Löcher akzeptiert; Priorität ist, keine unsichtbaren Innenblöcke zu bauen.

## Aktuelle bestätigte Nutzerpräferenz

- Schiffsinneres leer.
- Hülle von außen geschlossen/repräsentativ; große Öffnungen, die den gesamten Innenraum zeigen, sollen nicht als offene Innenansicht beibehalten werden.
- Kleine vom Innenraum getrennte Vertiefungen sollen erhalten bleiben.
- Kleine Voxel-Löcher sind akzeptabel und können im Spiel geflickt werden.
- Unsichtbare Innenblöcke sind deutlich unerwünschter als kleine Hüllenlöcher.
- Symmetrische Schiffe: auch Großblockverteilung symmetrisch, wo möglich; bei echten unsymmetrischen Detailzellen keine Geometrie künstlich ergänzen.


## GUI/Engine 1.7.0 – Shading, Ziellänge und nicht-watertight Meshes (30.12.2026)

- STL- und BP-Vorschau ohne explizite Polygon-/Blockkanten; Flächen werden winkelabhängig schattiert. Zoom 0–300 % skaliert das gecachte Bild ohne neuen Renderlauf.
- Abschnitt 02 und 03 wurden verbreitert; die quadratische Vorschau wurde auf 580×580 px im Xvfb-GUI-Test reduziert. Rotationsbuttons nutzen `Rotation.TButton`; Tooltips ordnen X=Pitch, Y=Roll, Z=Yaw zu.
- Ziel-Länge folgt nach Rotation und Scale X/Y/Z der längsten globalen Achse. Bei Rotation folgt die Symmetrie-/Rasterausrichtung der transformierten ursprünglichen STL-X-Breitenachse.
- Nicht-watertight `xxx_-_donny.stl` (902.744 Faces) wurde erfolgreich mit Ziellänge 90 konvertiert. Unrotiert: 35×90×36 Raster, 6.606 finale Hüllzellen, 2.747 Blöcke. Z=90°: 90×35×36 Raster, 6.530 Hüllzellen, 2.695 Blöcke. Beide BP-Dateien bestanden alle statischen Prüfungen zu Header/Records, Footprints, GUIDs, Positionskeys und 0..99 Koordinaten.
- Krait Mk II Regression ohne Rotation und 65 Zellen blieb exakt: 64×65×13 Raster, 6.200 Hüllzellen, 2.107 Blöcke. Das bekannte Referenzergebnis wurde nicht verändert.
- GUI-Smoke-Test unter Xvfb: quadratischer Preview-Host 580×580; Abschnitte 02/03 je 620 px; Zoom 300 % erzeugte 1740×1740 Pixel aus dem Cache, 0 % blendete das Bild aus; beide Zoomaktionen starteten keinen Renderlauf. Rotation Z=90° löste eine neue Vorschau aus, Blueprint-Vorschau wurde aus echter BP-Datei gerendert.
- Nicht durchgeführt: nativer Windows-Test und In-Game-Import der neuen Donny-Blueprints. Die beiden anderen im Nutzerlog genannten Dateien (`Small Version Rickerts Ship.stl`, `xxx_-_roci_whole.stl`) lagen nicht als STL-Anhang vor und wurden daher nicht direkt getestet.


## GUI/Engine 1.7.2 – optionale Vorschau und Donny-Reportfehler (30.12.2026)

- Die integrierte 3D-Vorschau ist standardmäßig ausgeschaltet. Beim Ausschalten werden Renderprozesse beendet und die Bilddaten freigegeben; 02/03 erhalten die gesamte Breite. Beim Einschalten nimmt das Preview-Panel ungefähr ein Drittel der Breite ein. Zoom 100–300 % in 25-%-Schritten skaliert nur das gecachte Bild.
- Der Nutzer-Log zur nicht-watertight `xxx_-_donny.stl` zeigte `ModuleNotFoundError: networkx` bei `mesh.split(only_watertight=False)` in der abschließenden Report-Metadaten-Erstellung. Die Konvertierung scheiterte nicht in der voxelbasierten Abdichtung, sondern erst beim optionalen Komponenten-Zähler.
- Seit 1.7.2 wird die Komponentenanzahl für nicht-watertight Eingaben nicht berechnet und im Report als `null` markiert. Diese Diagnosemetrik ist für Voxel-Sealing und BP-Erstellung nicht erforderlich. Für watertight Referenzmeshes bleibt die bisherige Auswertung erhalten.
- Native Windows- und In-Game-Tests dieser Version bleiben offen.


## GUI 1.7.3 – dauerhaft sichtbarer Vorschaubereich (30.12.2026)
- Der Vorschaubereich bleibt im Layout immer rechts eingeblendet. Die 2:1-Breitenaufteilung zwischen Einstellungen 02/03 und Vorschau bleibt unabhängig vom Status stabil.
- Eine Checkbox direkt in der Vorschau-Kopfzeile aktiviert/deaktiviert ausschließlich das Rendering. Standardwert ist aus; ohne Haken kein Renderprozess und keine Bildberechnung.
- Beim Deaktivieren werden aktive Renderaufträge abgebrochen und Bild-Caches freigegeben.
- Konverter, BP-Serialisierung und Geometrie-Pipeline bleiben unverändert.


## GUI 1.7.4 – Vorschau-Feinschliff (30.12.2026)
- Deaktivierungshinweis nur innerhalb der Vorschaufläche, mit Absatz getrennt.
- Statusmeldung über dem Zoom-Slider und separate Prozentanzeige entfernt; Zoom-Beschriftung nur „Zoom“.
- Zoom- und Achsenbeschriftungen nutzen den Panel-Hintergrund.
- Layout bleibt 2:1: 02/03 links gemeinsam, Vorschau rechts.
- Tooltip zum Width-axis alignment shift erläutert Auto-Zentrierung und manuelle Verschiebung.
- Separater Button „Preview & orient STL“ entfernt.
- Konverter, Geometrie-Pipeline und BP-Serializer unverändert.


## GUI 1.7.5 – Layout-Feinschliff (30.12.2026)
- Bereiche 02/03 und Vorschau gleich breit (1:1).
- Zoom-Slider optisch kürzer und schmaler; weiterhin 100–300 % in 25-%-Schritten.
- Produktionskonverter und BP-Serializer unverändert.


## GUI 1.7.6 – kompaktes Layout (30.12.2026)
- Zoom-Slider 195 px lang; Bereich 100–300 % und 25-%-Schritte unverändert.
- Reset Rotation in dieselbe Zeile wie X/Y/Z; Width-axis shift neben Scale X/Y/Z.
- Ziellänge und Blueprint-Name teilen sich eine kompakte Zeile; Längenhinweis als Tooltip.
- Results und Activity nebeneinander; vier Logzeilen sichtbar.
- Im GUI-Test 1440×980: Inhalt 936 px hoch bei 980 px verfügbarem Canvas; alle Hauptbereiche einschließlich Footer sichtbar.
- Produktionskonverter, Preview-Renderer, BP-Serializer und Referenzdateien unverändert.
- Nativer Windows- und In-Game-Test offen.


## GUI 1.7.7 – Größenanzeige und Fensterverhalten (30.12.2026)
- „Width-axis alignment shift“ als vollständige Feldbeschriftung wiederhergestellt; deutsche Entsprechung ist lokalisiert.
- Status neben „Create Blueprint“ auf 10 pt vergrößert.
- Scrollbar nur bei tatsächlichem vertikalem Überlauf; bei passendem Fenster ausgeblendet und Y-Position am oberen Rand zurückgesetzt.
- Bodenpfeil zeigt weiterhin global Y− und trägt die lokalisierte Beschriftung „Front“ / „Vorne“.
- Geschätzte Zellmaße X/Width × Y/Length × Z/Height werden aus der STL-Bounding-Box nach X→Y→Z-Rotation und globaler Scale X/Y/Z berechnet; die längste skalierte Achse wird auf die eingestellte Ziellänge angepasst. Werte werden bei relevanten Eingabeänderungen neu berechnet.
- Die Anzeige ist ausdrücklich eine Näherung; endgültige Voxelabmessungen können leicht abweichen. Produktionskonverter, BP-Serialisierung und kontrollierte Referenzdateien unverändert.
- GUI getestet unter Xvfb; nativer Windows- und In-Game-Test offen.


## GUI 1.7.8 – Preview-Maße und Boden-Hilfslinien (30.12.2026)
- Geschätzte Zellmaße stehen neben der Preview-Achsenlegende (X/Width, Y/Length, Z/Height).
- Die Schätzung berücksichtigt Rotation, Scale X/Y/Z und Ziellängen-Fitting über denselben Preview-Helper.
- STL-Begrenzung und Eck-Hilfslinien werden bis zur Bodenebene Z=0 verlängert.
- Vollständiger Width-axis alignment shift steht wieder neben den Skalierungsfeldern und ist zweizeilig umgebrochen.
- Produktionskonverter und BP-Serializer bleiben unverändert.


## GUI 1.7.9 – Vorschau-Rahmen und Rückwände (30.12.2026)
- STL-Begrenzungsrahmen verwendet die tatsächlichen unteren und oberen Mesh-Grenzen. Boden-Drop-Linien sind separat.
- Blueprint erhält denselben gestrichelten Begrenzungsrahmen und vier zusätzliche Boden-Drop-Linien.
- Boden sowie die beiden hinteren Wände X=0 und Y=100 teilen ein dezentes 10-Zellen-Schachbrett mit passenden Rasterlinien.
- Produktionskonverter und BP-Serializer unverändert.


## GUI 1.8.0 – Rear-Wall-Projektionen und Blueprint-Preview-Fix (30.12.2026)
- Die exakte Modell-Bounding-Box bleibt unverändert; zusätzliche gestrichelte Projektionen führen von der oberen Modellbegrenzung auf die hinteren Wände X=0 und Y=100 bis zur Bodenlinie.
- Die vier separaten unteren Bounding-Box-Drops zum Boden bleiben erhalten; neue Wandprojektionen gelten für STL und Blueprint.
- Blueprint-Preview setzt den Modus vor dem Aktivieren und startet nur einen Renderauftrag; dadurch wird kein zwischenzeitlicher STL-Render begonnen.
- Fehlende BP-Dateien werden im Vorschaubereich und Activity-Log gemeldet.
- Produktionskonverter, BP-Serializer und Referenzdateien unverändert.


## GUI 1.8.1 – Opt-in-Ersteinrichtung, Rotation und Wandprojektionen

- Der Programmstart prüft nur bereits vorhandene lokale Python-Komponenten. Ohne ausdrückliche Bestätigung werden weder virtuelle Umgebung erstellt noch Pakete heruntergeladen/installiert. Fehlen Komponenten, erscheint neben „Blueprint erstellen“ eine grüne Schaltfläche; Klick plus zusätzlicher Bestätigungsdialog startet die Einrichtung. Nach Erfolg verschwindet die Schaltfläche.
- Die GUI startet jede Sitzung mit Rotation X/Y/Z = 0°; alte Rotationswerte in `settings.json` werden nicht mehr übernommen.
- Die sichtbaren −90°/+90°-Schaltflächen wenden für X, Y und Z die jeweils entgegengesetzte interne Drehrichtung an.
- Rückwand-Projektionen in der STL- und Blueprint-Vorschau enthalten jetzt auch die untere Abschlusskante auf Z=0. Ihre X-/Y-Ausdehnung folgt den exakten Modellgrenzen und ändert den eigentlichen Außenrahmen nicht.
- Produktionskonverter, BP-Serializer und kontrollierte Referenzdateien bytegenau unverändert.


## GUI 2.0.0 – Bodenprojektion der Modellgrundfläche (30.12.2026)
- Die vier senkrechten Eck-Verlängerungen von der Modellunterkante zum Baubereichsboden Z=0 wurden entfernt.
- Stattdessen zeigt die STL- und Blueprint-Vorschau ein gestricheltes Rechteck auf dem Schachbrettboden.
- Das Rechteck verwendet exakt die X/Y-Min-/Max-Grenzen des jeweiligen Modells und verändert den eigentlichen Außenrahmen nicht.
- Die beiden hinteren Wandprojektionen und deren Schachbrettmuster bleiben erhalten.
- Produktionskonverter, BP-Serializer und Konvertierungspipeline sind unverändert.
