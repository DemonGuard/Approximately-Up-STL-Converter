# Referenzdateien – Index

| Bereich | Datei | Wofür sie wichtig ist |
|---|---|---|
| Templates | `references/templates/unit_template_source.bp` | Echte 1×1×1-Records und bestätigter Header |
| Templates | `references/templates/large_block_templates_source.bp` | Alle sechs echten 2×1×1-/2×2×1-Orientierungsvorlagen |
| Position | `references/position_calibration/full_64x64x32_unit_cube.bp` | Vollständiges 64×64×32 Raster ohne Löcher/Überlappungen |
| Position | `references/position_calibration/64x64x32_cube_missing_four_cells.bp` | Kontrollierte vier-Zellen-Lücke |
| Position | `references/position_calibration/100x100x100_build_limit_frame.bp` | Äußerer maximaler Baubereich; 100 Zellen je Kante |
| Position | `references/position_calibration/corrected_position_X2.4_Y1.4_Z3.2.bp` | Nutzer-korrigierter Einzelpositionsanker; bytes `90 90 41 19` |
| Chunks | `references/chunk_calibration/six_by_six_by_six_coordinate_markers.bp` | Markierung aller 216 Chunkkoordinaten |
| Chunks | `references/chunk_calibration/six_by_six_by_six_chunk_frames.bp` | 6×6×6 Anordnung 16er-Chunkrahmen |
| Großblöcke | `references/large_block_calibration/six_large_block_orientation_templates.bp` | Sechs originale Großblockdatensätze |
| Großblöcke | `references/large_block_calibration/equivalent_18_unit_cells.bp` | Footprint-Ersatz aus 18 einzelnen Zellen |
| Großblöcke | `references/large_block_calibration/four_copies_large_block_vs_unit_reference.bp` | Mehrfachvergleich derselben Form an vier Positionen |
| Großblöcke | `references/large_block_calibration/mixed_4_8_16_cube_game_test_bundle.zip` | Drei im Spiel bestätigte Mischblock-Würfel |
| Pipeline | `models/source_stl/krait_mk2.stl` | Krait-Quelle für den letzten erfolgreichen 65-Zellen-Lauf |
| Pipeline | `models/known_good_outputs/krait_mk2_65_clean_shell.bp` | Letzter vom Nutzer geprüfter Krait-Blueprint |
| Pipeline | `models/known_good_outputs/krait_mk2_65_blocklist.csv` | Vollständige Block-Footprints und Ankerkoordinaten |

Die Bibliotheken v1–v7 liegen unter `references/libraries/`. v7 ist die jüngste kumulative Bibliothek; ältere Versionen bleiben für die Historie erhalten.
