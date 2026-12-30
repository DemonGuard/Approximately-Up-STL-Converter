# Werkzeuge

## `au_bp_tools.py`

Python-Modul zum Lesen/Schreiben und Dekodieren von `.bp`-Records. Enthält:
- `read_bp(path)` – Header + 48-Byte-Records lesen.
- `decode_position(raw4, y_field_correction=0)` – gepackte Adresse aus Bytes 32–35 lesen.
- `encode_position(x,y,z,orientation,y_field_correction=0)` – Adresse kodieren.
- `validate_bp(bp)` – Recordanzahl, Typen, GUID-/Positionsschlüssel-Eindeutigkeit prüfen.
- `write_bp_pair(...)` – BP und Meta-Paar schreiben.

## `inspect_bp.py`

Beispiel:

```bash
python tools/inspect_bp.py path/to/save.bp --json
python tools/inspect_bp.py path/to/save.bp --records
```

## `convert_stl_shell.py`

Benötigt Python-Abhängigkeiten aus `requirements.txt`.

Beispiel (PowerShell oder Bash):

```bash
python -m pip install -r tools/requirements.txt
python tools/convert_stl_shell.py models/source_stl/krait_mk2.stl \
  --target-length 65 \
  --x-alignment-shift -0.518318697810173 \
  --output-dir output
```

Wichtige Voraussetzungen:
- Die längste STL-Achse muss STL-Y sein.
- Das Mesh muss watertight sein (sonst bricht der konservative Solid-Fill-Lauf bewusst ab).
- `--x-alignment-shift` ist modellabhängig. Der Wert oben gehört zum enthaltenen Krait Mk-II-Mesh, nicht zu beliebigen STLs.
- Für ein neues symmetrisches Modell zuerst die STL-Geometrie und Rasterausrichtung prüfen. Der Standard-Shift ist 0.
- Ziel-Länge ist 10 bis 100 Zellen.
- Der Converter schreibt .bp/.bpmeta, CSV-Blockliste, Bericht, 3D-Ansichten, Filtervergleich und ZIP nach `--output-dir`.

Der Konverter ist eine produktionsnahe experimentelle Referenz, keine allgemeine CAD- oder Mesh-Reparatursoftware. Vor einem In-Game-Einsatz immer Blueprint zunächst separat testen.

## Historische Skripte

`tools/historical_runs/` enthält ältere Experiment- und Erzeugungsskripte. Einige referenzieren absolute `/mnt/data`-Pfade oder frühere Dateinamen und sind nicht als portable CLI gedacht. Sie dienen der Reproduzierbarkeit und technischen Nachvollziehbarkeit.


## Morph-Skalierung (GUI 1.3.0)

Der CLI-Konverter akzeptiert `--scale-x`, `--scale-y` und `--scale-z` als ganzzahlige Prozentwerte von 10 bis 500. 100 bedeutet unverändert. Die Skalierung wird unabhängig pro STL-Achse um die Mitte der Bounding-Box angewendet und erfolgt vor der Anpassung auf `--target-length` entlang STL-Y. Da die Ziellänge anschließend festgelegt wird, beeinflusst Scale Y vor allem das endgültige Breiten-/Höhenverhältnis relativ zur Länge.

## Interaktive 3D-Vorschau (GUI 1.4.0)

`preview_3d.py` wird von der Windows-GUI mit der lokalen `.venv` gestartet:

- `--mode stl`: interaktive STL-Ausrichtung auf einer 100×100×100-Plattform. Rotationen um X/Y/Z erfolgen in 90°-Schritten. `--result-json` erhält die übernommene Rotation.
- `--mode blueprint`: liest `.bp`-Records direkt und zeigt die tatsächlich gespeicherten Footprints der drei bestätigten Blocktypen.

Die Rotationsreihenfolge ist X → Y → Z um die Mitte der STL-Bounding-Box. Dieselbe Transformation wird in `convert_stl_shell.py` angewendet. Der Viewer benötigt die bereits vorhandenen Abhängigkeiten NumPy, trimesh und Matplotlib; es kommen keine neuen Python-Pakete hinzu.


## Vorschau-Hilfsmodus 1.7.7: Maßschätzung
`preview_3d.py --mode estimate-dimensions` lädt die STL und ermittelt ungefähre Zellabmessungen für X/Breite, Y/Länge und Z/Höhe. Die Berechnung nutzt dieselbe Drehung X→Y→Z, Scale X/Y/Z und Anpassung der längsten skalierten Achse wie die statische STL-Vorschau. Die Ausgabe ist ein JSON-Objekt mit `dimensions_xyz_cells`, `longest_axis` und `target_length_cells`. Die Maße sind Näherungen; die spätere Voxelisierung kann geringfügig abweichen.
