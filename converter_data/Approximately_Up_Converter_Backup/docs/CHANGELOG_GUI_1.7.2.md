# GUI / Konverter 1.7.2 – optionale Vorschau und robuste Mesh-Berichte (30.12.2026)

## GUI
- Die statische 3D-Vorschau ist standardmäßig ausgeschaltet und kann über „3D-Vorschau anzeigen“ in der Kopfzeile aktiviert werden.
- Im ausgeschalteten Zustand wird kein Vorschau-Renderer gestartet; ein laufender Renderprozess wird beendet, das Vorschaubild aus dem Speicher freigegeben und 02/03 erhalten die gesamte verfügbare Breite.
- Im eingeschalteten Zustand nimmt die Vorschau ungefähr ein Drittel der Breite ein; 02 und 03 erhalten zusammen ungefähr zwei Drittel.
- Zoom 100–300 % in 25-%-Schritten. Der Zoom skaliert weiterhin nur das gecachte Bild und startet keinen neuen Renderlauf.
- Die Vorschauauflösung orientiert sich an der kleineren tatsächlichen Panelgröße, um bei der schmaleren Ein-Drittel-Ansicht nicht unnötig große Bilder zu rendern.
- Die Einstellung zum Ein-/Ausschalten wird in `converter_data/app_data/settings.json` gespeichert; bei frischer Installation ist sie `false`.

## Konverterfehler aus Donny-Log
- Fehlerursache: Beim Erstellen der optionalen Report-Metadaten rief der Konverter `mesh.split(only_watertight=False)` auf. Bei offenen Mesh-Komponenten führte Trimesh intern `fill_holes()` aus und versuchte dabei `networkx` zu importieren. `networkx` war keine deklarierte Abhängigkeit; die Konvertierung brach daher nach der eigentlichen Voxelverarbeitung im Berichtsschritt ab.
- Korrektur: Für nicht-watertight Eingaben wird die verbundene Komponentenanzahl nicht mehr berechnet (`connected_mesh_components: null`). Die voxelbasierte Abdichtung benötigt diese Mesh-Aufteilung nicht. Für watertight Referenzeingaben bleibt die bisherige Komponentenanzahl erhalten.
- Dadurch wird keine zusätzliche Python-Abhängigkeit benötigt und es wird eine potentiell große Graph-Aufteilung bei offenen Meshes vermieden.
- BP-Header, 48-Byte-Records, Positionierung, Block-Footprints, Rotations-/Skalierungsreihenfolge und Voxel-/Shell-Algorithmen bleiben unverändert.

## Verifikation
- Python-Syntaxprüfung der GUI und des Konverters.
- Zusätzlich wurde das Abschalten während eines simuliert laufenden Renderprozesses getestet: Prozess wird beendet, Cache freigegeben und Panel verborgen.
- GUI-Smoke-Test unter Xvfb: Vorschau startet standardmäßig verborgen; Toggle blendet die Vorschau in 1/3-Breite ein und aus (gemessen: 33,7 %); bei ausgeschalteter Vorschau spannen 02/03 die volle Breite auf. Zoom 100–300 % mit 25-%-Schritten; beim Ausschalten werden ein ausstehender Renderauftrag und das gecachte Bild entfernt.
- Exakte Donny-STL (`xxx_-_donny(1).stl`, SHA-256 `783fe601f69154ba108d713d3d31a49ce8e4a178afbd52132d08d2f14203be46`) bei Ziellänge 100 direkt getestet, während `networkx` im Testprozess absichtlich blockiert war: 39×100×40 Raster, 8.155 finale Hüllzellen, 3.350 Blöcke; 9.428 zusätzliche Voxel durch das Sealing. BP-Prüfung: 5.044-Byte-Header, 3.350 gültige 48-Byte-Records, eindeutige GUIDs/Positionskeys und keine unbekannten Blocktypen.
- Kontrollierte Krait-Mk-II-Referenz aus dem Backup: 64×65×13 Raster, 6.200 Hüllzellen und 2.107 Blöcke. BP-Header und sämtliche Record-Bytes außerhalb der neu erzeugten GUID-Felder stimmen exakt mit `krait_mk2_65_clean_shell.bp` überein.
- Native Windows-Ausführung und In-Game-Import bleiben ungetestet.
