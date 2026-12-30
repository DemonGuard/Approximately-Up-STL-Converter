# Technische Spezifikation – Approximately Up BP

## 1. Geltungsbereich

Experimentell reverse-engineertes Format der Spielversion **1.0.327**. Die Erkenntnisse stammen aus kontrollierten, vom Nutzer im Spiel erstellten und wieder importierten Referenzdateien. Nicht ohne Regressionstest auf andere Versionen übertragen.

## 2. BP-Dateiaufbau

- Header: **5.044 Byte**.
- Danach Records mit jeweils **48 Byte**.
- Prüfkriterium: `(Dateigröße - 5044) % 48 == 0`.
- `.bpmeta` ist eine separate JSON-Datei mit demselben Save-ID-Basename.
- Bewährte Metadatenform:
  `{"_name":"Anzeigename","_folder":"","_version":"1.0.327"}`
- GUID liegt in Record-Bytes `[16:32]` und muss im .NET-GUID-Byteformat geschrieben werden (`uuid.UUID(...).bytes_le`). Jeder Block braucht eine neue GUID.

## 3. Record-Felder

| Bytebereich | Bedeutung |
|---|---|
| 0–15 | Blocktyp-Signatur |
| 16–31 | GUID |
| 32–35 | 32-bit gepackte Positions-/Orientierungsadresse, little-endian |
| 36–47 | sonstige Blockdaten; aus echten Vorlagen unverändert übernehmen |

**Achtung:** Die vier Bytes 32–35 sind gemeinsam gepackt. Frühere Versuche, Byte 35 komplett als Orientierung zu behandeln oder XOR-Masken zu übertragen, waren falsch.

## 4. Bestätigte Blocktyp-Signaturen

| Typ | Signatur (Hex, 16 Byte) |
|---|---|
| 1×1×1 | `23372f57ef7420480100000000000000` |
| 2×1×1 | `d000f6459a6eba650100000000000000` |
| 2×2×1 | `a402a0d04566fe300100000000000000` |

Für 2×2×1 ist die Signatur `a402a0d04566fe300100000000000000` maßgeblich; ältere frühe Notizen hatten an dieser Stelle eine fehlerhafte Zeichenfolge.

## 5. Gepackte Positionsadresse

Das 32-bit-Wort `p = int.from_bytes(record[32:36], 'little')` wird so dekodiert:

```python
X_field = (p >> 2)  & 0x1FF
Z_field = (p >> 11) & 0x1FF
Y_raw   = (p >> 20) & 0xFF
orientation = (p >> 28) & 0x0F
```

Für die getestete Encoder-Konvention:

```python
Y_raw = (Y + 128 + y_field_correction) & 0xFF
p = (X << 2) | (Z << 11) | (Y_raw << 20) | (orientation << 28)
record[32:36] = p.to_bytes(4, 'little')
```

- `X`, `Y`, `Z` sind absolute Spielzellkoordinaten, in den erfolgreich getesteten Konvertern innerhalb `0..99`.
- `y_field_correction` ist normalerweise 0; die getestete 2×2×1-YZ-Variante benötigt 128.
- Beim Dekodieren der Y-Koordinate die jeweilige variantenspezifische Korrektur berücksichtigen: `Y = ((Y_raw - 128 - y_field_correction + 128) % 256)` in der implementierten Wrap-Arithmetik; der einfache Normalfall ohne Korrektur entspricht `Y_raw - 128` (modulo 256). Die Produktionsimplementierung und Tests in `tools/au_bp_tools.py` zeigen die rohe und normalisierte Ansicht.
- Das Koordinaten-/Chunk-Raster ist in drei Dimensionen organisiert. Die getestete Chunk-Kantenlänge beträgt 16 Zellen. Chunkkoordinate und lokale Koordinate: `chunk = coord // 16`, `local = coord % 16`.
- Baubereich durch Nutzertest: 100×100×100 Zellen.

## 6. Regressionstests für Positionen

Diese Koordinaten-/Orientierungspaare müssen exakt dieselben vier Bytes liefern:

| X,Y,Z,orientation,ycorr | Bytes 32–35 |
|---|---|
| `(36,20,50,1,0)` | `90 90 41 19` |
| `(84,1,48,1,0)` | `50 81 11 18` |
| `(34,67,84,1,0)` | `88 A0 32 1C` |
| `(49,37,18,1,0)` | `C4 90 50 1A` |
| Nutzer-korrigierter Punkt X2.4/Y1.4/Z3.2 → absolute `(36,20,50)` | `90 90 41 19` |

Die drei unabhängigen Spieltests `X5.4/Y0.1/Z3.0`, `X2.2/Y4.3/Z5.4`, `X3.1/Y2.5/Z1.2` wurden vom Nutzer alle als exakt korrekt bestätigt.

## 7. Absolute XYZ- und Chunk-Konvention

Benutzerkonvention im Projekt:
- X = links/rechts
- Y = vorne/hinten
- Z = hoch/runter
- Schreibweise etwa `X2.4 / Y1.4 / Z3.2` = Chunk `(2,1,3)`, lokale Zelle `(4,4,2)`.
- Globale Zellkoordinate ist `16 * chunk + local`: `(36,20,50)` im Beispiel.

Die sechs Chunk-Koordinaten pro Achse des 6×6×6-Testbereichs wurden mit Markierungs-Blueprints geprüft. Die 16er-Chunk-Interpretation ist eine experimentell bestätigte Adressierungsstruktur; die interne Implementierung der Spiel-Engine ist nicht bekannt.

## 8. Sichere BP-Erzeugung

- Immer vollständige 48-Byte-Templates kopieren.
- Nur explizit kalibrierte Felder ändern.
- Frische .NET-GUID je Record.
- Keine doppelten vollständigen 4-Byte-Positionsschlüssel.
- Keine Footprint-Überlappungen.
- Header unverändert aus einem bestätigten Save übernehmen.
- `.bp` und `.bpmeta` müssen denselben zufälligen UUID-Basename verwenden.
- Datei im ZIP auf Lesbarkeit prüfen und BP-Roundtrip gegen Originalbytes validieren.


## 9. X-Rasterphasen-Ausrichtung (GUI/Engine 1.3.1)

Die STL-Bounding-Box-Mitte in X muss für symmetrische Rasterung nicht automatisch mit der Weltkoordinate 0 übereinstimmen. Trimesh verankert das Voxelraster an seiner Pitch-Lattice. Der Konverter richtet deshalb im Standardmodus `auto` die X-Mitte der gemorphten Mesh-Bounding-Box an der X-Mitte des zunächst erzeugten Voxelgitters aus:

```python
voxel_grid_center_x = phase_probe.bounds[:, 0].mean()
model_bbox_center_x = mesh_morphed.bounds[:, 0].mean()
x_shift = voxel_grid_center_x - model_bbox_center_x
```

Danach wird das Mesh um `x_shift` verschoben und erneut voxelisiert. Bei Krait Mk II / 65 Zellen ergibt dies `-0.518318697810173` Modelleinheiten und reproduziert das vom Nutzer bestätigte Ergebnis mit 6.200 Hüllzellen und 2.107 Baublöcken. Ein numerischer Shift kann als manueller Override übergeben werden; dann wird die automatische Berechnung übersprungen.

## 10. STL-Rotation vor dem Voxelisieren (GUI/Engine 1.4.0)

Die GUI erlaubt exakte Vierteldrehungen der Eingabe-STL um X, Y und Z. Die Export-Engine verwendet dieselbe feste Reihenfolge:

1. STL laden.
2. Drehungen um X, dann Y, dann Z, jeweils um den Mittelpunkt der ursprünglichen STL-Bounding-Box.
3. Prüfen, dass die längste Modellachse nach der Rotation auf Y zeigt.
4. Scale X/Y/Z um den Mittelpunkt der rotierten Bounding-Box anwenden.
5. Auf die angegebene Ziellänge entlang Y fitten und voxelisieren.

CLI-Argumente: `--rotate-x`, `--rotate-y`, `--rotate-z`; nur Vielfache von 90 Grad sind zulässig. Die interaktive Vorschau befindet sich in `tools/preview_3d.py` und verwendet exakt dieselbe Rotationsreihenfolge wie `tools/convert_stl_shell.py`.

Der 100×100×100-Rahmen in der STL-Vorschau ist eine visuelle Referenz für den Baubereich. Die dort angezeigten Modellmaße sind extents-basierte Zellschätzungen. Die nachgelagerte Blueprint-Vorschau liest die tatsächlich exportierten BP-Records und stellt deren bestätigte Block-Footprints dar.


## 11. GUI 1.5.0 – statische Vorschau im Hauptfenster

Diese Änderung betrifft ausschließlich die Darstellung in der Windows-GUI; das BP-Format, die Positionskodierung, die Vorlagen und der Produktionskonverter werden nicht verändert.

- Die Hauptoberfläche zeigt die STL- und nach Konvertierung die Blueprint-Vorschau im selben rechten Vorschaufeld.
- Die STL-Vorschau wird einmal nach Dateiauswahl und nach Änderungen an Ziellänge, Scale X/Y/Z oder Rotation neu gerendert. Die Blueprint-Vorschau wird nach erfolgreicher Konvertierung aus der tatsächlich geschriebenen `.bp`-Datei geladen.
- Beide Ansichten verwenden eine feste Kameraperspektive ohne Mausnavigation. Der Bodenpfeil zeigt entlang positiver Spiel-Y-Richtung (Schiffslänge/Vorne).
- Der statische STL-Renderer verarbeitet alle Dreiecke aus `mesh.faces`; es gibt keine frühere Begrenzung auf 10.000 Dreiecke. Die Blueprint-Vorschau verarbeitet alle sichtbaren Außenflächen der dekodierten Block-Footprints.
- STL- und Blueprint-Flächen verwenden eine gemeinsame Materialfarbe mit leichter Transparenz. Die Blueprint-Ansicht unterscheidet die drei Blocktypen visuell nicht mehr über unterschiedliche Farben.
- Die eingebettete Vorschau wird über `tools/preview_3d.py` als PNG-Hilfsbild erzeugt und in der GUI angezeigt. Sie ist unabhängig von der optionalen Exportvorschau-Checkbox.
- Die separate 90°-Ausrichtungsoberfläche bleibt aus Kompatibilitätsgründen bestehen; die Rotationsanwendung X → Y → Z um den ursprünglichen STL-Bounding-Box-Mittelpunkt ist unverändert. Die Kameranavigation ist auch in diesem Fenster deaktiviert.

Die PNG-Vorschau dient nur der visuellen Orientierung. Sie verändert weder STL-Koordinaten noch BP-Records und stellt keinen zusätzlichen In-Game-Test dar.


## 12. GUI/Engine 1.7.0 – Zielachse und nicht-watertight Meshes

Die ältere Anleitung in Abschnitt 10 beschrieb den ursprünglichen GUI-1.4.0-Workflow, der die längste Achse auf Spiel-Y ausrichtete. Diese Vorgabe ist ab GUI/Engine 1.7.0 **historisch und nicht mehr gültig**. Die aktuelle Engine: 

1. Rotiert das Quellmesh in der festen Reihenfolge X → Y → Z um die Mitte seiner ursprünglichen Bounding-Box.
2. Wendet Scale X/Y/Z an.
3. Wählt die längste globale Achse der rotierten und skalierten Extents (X, Y oder Z).
4. Berechnet den Voxel-Pitch so, dass diese Achse die angeforderte Ziellänge erhält. Falls die Rundung des Voxelizers an einer numerischen Halb-Rastergrenze eine Zellzahlabweichung erzeugt, wird nur dann ein subvoxelgroßer Phasenversatz von 1e-6 Pitch entlang dieser Achse versucht. Die erzeugte Rasterdimension wird danach strikt auf die Ziellänge geprüft.
5. Verfolgt die ursprüngliche Quell-X-/Breitenachse über die Rotationsmatrix. Diese transformierte Achse dient als Symmetrie- und Rasterphasen-Ausrichtungsachse. Der historische CLI-Name `--x-alignment-shift` bleibt kompatibel und bezeichnet nun den Versatz entlang dieser transformierten Achse.

### Nicht-watertight / non-manifold Eingaben

Die frühere harte Prüfung `mesh.is_watertight` wurde entfernt. Watertight Eingaben behalten weiterhin den bisherigen kalibrierten Solid-Fill-Pfad. Bei nicht-watertight oder non-manifold Eingaben wird die Voxeloberfläche vor dem Solid-Fill mit zwei Iterationen eines 6-Nachbar-Binary-Closing ergänzt. Danach werden eingeschlossene Hohlräume mit `binary_fill_holes` gefüllt; hinzugefügte Seal-Voxel werden bei der Boundary-Auswahl berücksichtigt. Die bestehende Boundary- und 26-Richtungs-Visibility-Bereinigung folgt anschließend.

Dieses Verfahren schließt schmale voxelgroße Zugänge zum Innenraum und vermeidet den zuvor beobachteten unmittelbaren Abbruch. Es ist eine diskrete voxelbasierte Abdichtung, keine universelle Reparatur beliebig großer oder selbstüberschneidender Mesh-Lücken. Sehr breite Öffnungen müssen in der Vorschau und im technischen Bericht kontrolliert werden.

### Regressionsergebnisse (statisch)

- Krait Mk II, Ziellänge 65, ohne Rotation: Raster 64×65×13, 6.200 Hüllzellen, 2.107 Blöcke; identisch zum bekannten Referenzlauf.
- Nicht-watertight `xxx_-_donny.stl`, Ziellänge 90, ohne Rotation: Raster 35×90×36; 6.606 finale Hüllzellen und 2.747 Blöcke.
- Dieselbe Eingabe mit Z=90°: Raster 90×35×36; 6.530 finale Hüllzellen und 2.695 Blöcke.
- In beiden Donny-Läufen bestanden sämtliche statischen Prüfungen für vollständige Footprint-Abdeckung, keine Überschneidungen, eindeutige GUIDs/Positionskeys, gültige Typ-Signaturen, 5.044-Byte-Header, 48-Byte-Records, BP-Größe und Koordinaten im Bereich 0..99. Ein In-Game-Import ist noch nicht bestätigt.
