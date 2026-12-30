# Blockbibliothek und Footprints

## 1. Bestätigte Typen

| Typ | Anzahl belegter 1×1×1-Zellen | Signatur |
|---|---:|---|
| 1×1×1 | 1 | `23372f57ef7420480100000000000000` |
| 2×1×1 | 2 | `d000f6459a6eba650100000000000000` |
| 2×2×1 | 4 | `a402a0d04566fe300100000000000000` |

## 2. Sechs getestete Großblock-Varianten

Die folgenden Footprints sind im Nutzer-Mixed-Cube-Test mit Würfeln 4, 8 und 16 (auch über Chunk-Grenzen) im Spiel bestätigt worden. Koordinaten sind lokale Offsets zu einer Ankerzelle.

| Variante | Orientierung-Nibble | y-correction | belegte Offsets |
|---|---:|---:|---|
| 2×1 X | `9` | 0 | `(0,0,0),(1,0,0)` |
| 2×1 Y | `6` | 0 | `(0,0,0),(0,1,0)` |
| 2×1 Z | `8` | 0 | `(0,0,0),(0,0,1)` |
| 2×2 XY | `6` | 0 | `(0,0,0),(1,0,0),(0,1,0),(1,1,0)` |
| 2×2 XZ | `8` | 0 | `(0,0,0),(1,0,0),(0,0,1),(1,0,1)` |
| 2×2 YZ | `1` | 128 | `(0,0,0),(0,1,0),(0,0,1),(0,1,1)` |

Die vollständigen echten Record-Vorlagen liegen in `references/templates/large_block_templates.bp` und zusätzlich in `references/large_block_calibration/2x1x1_and_2x2x1_user_templates.bp`.

## 3. Ankerkonvention

Für die im Spiel getesteten Footprints ist der gespeicherte Anker die kleinste/untere Startkoordinate des belegten Footprints. Andere belegte Zellen ergeben sich durch Addition der Offset-Zellen.

Wichtig: Frühe Tests hatten Fehler bei der Übertragung von Byte 35. Die aktuelle Methode dekodiert/packt das vollständige 32-bit-Wort und verwendet eine zum Blocktyp passende Orientierungsvorlage. Keine XOR-Masken auf rohen Byte-35-Werten anwenden.

## 4. Echter Vergleich Großblock gegen Einzelzellen

Der Nutzer hat denselben sechs Großblockformen-Aufbau an vier Positionen dupliziert und jede Großblockform um 5 Blöcke höher durch eine aus 1×1×1 bestehende äquivalente Form dargestellt. Damit konnten 24 echte Großblöcke und ihre 4-Zellen-/2-Zellen-Footprints verglichen werden.

Die Quelle `references/large_block_calibration/large_blocks_vs_units_4copies.bp` und der Begleitbericht `Approximately_Up_Grossblock_4Copy_Analyse.json` sind enthalten. Auswertung CSV: `Approximately_Up_Grossblock_4Copy_Analyse.csv`.

## 5. Optimierung und Symmetrie

- Erst 2×2×1-Kacheln in XY/XZ/YZ suchen, danach 2×1×1-Streifen in X/Y/Z, Rest 1×1×1.
- Bei symmetrischen Schiffen Großblock-Kandidaten nur paarweise spiegelbildlich committen.
- Zellen ohne Spiegelpartner bleiben 1×1×1; niemals Geometrie erfinden, nur um Symmetrie zu erzwingen.
- Der aktuelle Greedy-Optimizer ist deterministisch und symmetrieerhaltend, aber nicht garantiert global optimal.
- Vor Export muss die Vereinigung aller Footprints exakt die Soll-Hüllzellen ergeben, ohne Überschneidungen.

## 6. Absturz-Hinweis

Ein früher, von einem fehlerhaften Assistenten-Test erzeugter Großblock-BP verursachte einen Spielabsturz im `SpaceshipSoundVoxelsSystem::RebuildModularObstaclesJob`. Der Crash-Log ist unter `logs/` enthalten. Die späteren Nutzersaves mit authentischen Großblockdatensätzen sowie die 4/8/16er-Mixed-Cube-Tests funktionierten im Spiel. Verwende niemals die alten fehlerhaften XOR-Positionskorrekturen.
