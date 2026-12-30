# GUI 1.7.7 – Größenanzeige und Fensterverhalten (30.12.2026)

- Vollständige Feldbeschriftung „Width-axis alignment shift“ wiederhergestellt; deutsche Entsprechung „Breitenachsen-Ausrichtungsversatz“.
- Status-Text neben „Create Blueprint“ von 9 auf 10 pt vergrößert.
- Hauptfenster-Scrollbar wird automatisch ausgeblendet, wenn der Inhalt hineinpasst, und bei kleineren Fenstern nur bei tatsächlichem Überlauf eingeblendet.
- Äußeren oberen Abstand reduziert und Canvas-Y-Position bei passender Fensterhöhe auf 0 gesetzt, um einen unnötigen Leerraum oben zu vermeiden.
- Bodenpfeil bleibt auf global Y− und wird in der 3D-Vorschau abhängig von der ausgewählten Sprache als „Front“ oder „Vorne“ beschriftet.
- Neue ungefähre Anzeige der Abmessungen X/Width × Y/Length × Z/Height in Zellen. Berechnung nutzt `prepare_stl_preview()` und damit dieselbe Vierteldrehungs-Reihenfolge, Scale X/Y/Z und Anpassung an die längste skalierte Achse wie die vorhandene Vorschau.
- Maßanzeige aktualisiert sich nach STL-, Ziellängen-, Skalierungs- und Rotationsänderungen. Ein Hilfsmodus `estimate-dimensions` der Vorschauwerkzeuge liefert strukturierte JSON-Werte; die GUI zeigt gerundete Näherungswerte.
- Beim Schließen werden ausstehende und laufende Maßermittlungsprozesse beendet.
- Produktionskonverter `convert_stl_shell.py`, BP-Serializer und kontrollierte Referenzdateien unverändert. Der Preview-Helper wurde um die sprachabhängige Front-Beschriftung und den Maßermittlungsmodus ergänzt.
- Native Windows-Ausführung und In-Game-Import nicht getestet.
