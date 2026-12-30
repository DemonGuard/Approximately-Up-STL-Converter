# GUI 1.7.3 – dauerhaft sichtbarer Vorschaubereich (30.12.2026)

## Korrektur
- Der Vorschaubereich wird nicht mehr mit `grid_remove()` versteckt. Er bleibt rechts im Hauptfenster dauerhaft vorhanden.
- 02 Size & Blueprint sowie 03 Output behalten durchgehend rund zwei Drittel der Breite; die Vorschaufläche behält rund ein Drittel.
- Die Checkbox „Vorschau aktivieren“ / „Enable preview“ sitzt direkt neben der Überschrift des Vorschaupanels.
- Die Checkbox schaltet ausschließlich die Vorschauerzeugung: Standard ist ausgeschaltet; ohne Haken erscheint ein Hinweistext, es wird kein Renderer gestartet.
- Beim Ausschalten werden ein laufender Renderprozess beendet und das zwischengespeicherte Bild freigegeben.
- Die Checkbox-Einstellung wird weiterhin gespeichert.

## Unverändert
- STL-Einlesen und Konvertierung, voxelbasierte Abdichtung, längste-Achse-Skalierung und BP-Serialisierung wurden nicht geändert.
- Zoom bleibt 100–300 % in 25-%-Schritten.
