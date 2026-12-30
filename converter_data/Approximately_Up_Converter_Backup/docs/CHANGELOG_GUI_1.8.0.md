# GUI 1.8.0 – Rear-Wall-Projektionen und Blueprint-Preview-Fix (30.12.2026)

- Die exakte STL-/BP-Bounding-Box bleibt unverändert um die tatsächlichen Modellgrenzen.
- Zusätzlich werden die oberen Modell-Footprints auf die beiden hinteren Referenzwände (X=0 und Y=100) projiziert: gestrichelte seitliche Vertikalen vom oberen Modellmaß bis zur Bodenlinie sowie die obere Verbindungslinie.
- Die vorhandenen vier separaten Drop-Linien der unteren Bounding-Box-Ecken zum Boden bleiben erhalten.
- Dieselben Wandprojektionen werden sowohl für STL- als auch für Blueprint-Preview gezeichnet.
- Blueprint-Preview-Auswahl setzt den Modus nun vor dem Aktivieren der Preview und erzeugt genau einen Renderauftrag. Dadurch wird kein veralteter STL-Render parallel gestartet und sofort abgebrochen.
- Fehlende BP-Datei wird im Preview-Feld und Activity-Log ausdrücklich gemeldet.
- Produktionskonverter, BP-Serialisierung, Block-Footprints und Referenz-Saves unverändert.
