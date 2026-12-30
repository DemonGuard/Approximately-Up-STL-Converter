# STL-zu-Blueprint-Pipeline

## Zielverhalten (vom Nutzer festgelegt)

- Eingabe: STL-Schiff; watertight ist bevorzugt, nicht-watertight / non-manifold wird voxelbasiert behandelt.
- Längste Dimension auf die vom Nutzer gewünschte Zelllänge skalieren.
- Nur die Außenhülle bauen; Schiffskern/-inneres grundsätzlich leer lassen.
- Unsichtbare/innenliegende Blockzellen konsequent entfernen.
- Kleine abgegrenzte Vertiefungen und charakteristische Einbuchtungen möglichst erhalten.
- Große Öffnungen, die den kompletten Innenraum freilegen (z.B. offener Hangar ohne Trennung), müssen nicht als offene Innenansicht erhalten bleiben; Hülle soll visuell geschlossen sein, soweit geometrisch zuverlässig ableitbar.
- Kleine Löcher nach Voxelisierung sind akzeptabel, da sie im Spiel leichter nachträglich zu flicken sind als versteckte Innenblöcke.
- 2×1×1 und 2×2×1 nutzen, um Bauteilanzahl zu reduzieren.
- Bei symmetrischen Schiffen soll die Blockverteilung ebenfalls spiegelsymmetrisch sein, soweit die belegte Geometrie es zulässt. Fehlende Spiegelpartner nicht erfinden.

## Empfohlene Verarbeitung

1. STL laden; Bounds, Extents, Watertightness, Normalen und längste Achse prüfen.
2. Vierteldrehungen X → Y → Z um den Bounding-Box-Mittelpunkt anwenden. Es ist keine feste Ausrichtung der Längsachse auf global Y erforderlich; die längste Achse wird erst nach Rotation und Morph-Skalierung bestimmt.
3. Voxel-Pitch so berechnen, dass die längste Dimension nach Rotation und Morph-Skalierung die gewünschte Rasterlänge erhält. Falls Trimesh-Rundung an einer halben Rasterphase N−1/N+1 Zellen erzeugt, einen subvoxelgroßen Phasenversatz entlang dieser Achse versuchen und die tatsächliche Rasterform prüfen.
4. Oberflächen-Voxelisierung erzeugen; Innenvolumen nicht direkt als Blueprint-Blöcke ausgeben.
5. Für watertight Meshes bleibt der kalibrierte Solid-Fill-Pfad unverändert. Für nicht-watertight/non-manifold Meshes zuerst zwei Iterationen 6-Nachbar-Binary-Closing ausführen, anschließend eingeschlossene Hohlräume füllen. Die geschlossenen Seal-Voxel werden bei der Boundary-Bestimmung berücksichtigt; interne Flächen werden danach wie bisher entfernt.
6. 26-Richtungs-First-Hit-Sichtbarkeits-Heuristik: nur Zellen behalten, die mindestens aus zwei Richtungen first-hit sind. Das ist eine diskrete Sichtbarkeitsapproximation, kein kontinuierlicher Sichtbeweis.
7. Vor der Rasterung die Mitte der transformierten ursprünglichen STL-X-/Breitenachse automatisch auf die entsprechende Mitte des Voxelrasters ausrichten. Nach Rotation kann diese Breitenachse global X, Y oder Z sein; der historische CLI-Name `--x-alignment-shift` bleibt aus Kompatibilitätsgründen bestehen.
8. Transformierte ursprüngliche STL-X-/Breitenachse als Spiegelachse bestimmen. Exakt symmetrischen Kern entlang dieser Achse spiegelbildlich behandeln. Nicht gepaarte Rasterzellen bleiben als echte Quelldetails erhalten; in der aktuellen Optimierung werden sie konservativ als 1×1×1 ausgegeben.
9. Symmetrie-erhaltende exakte Footprint-Coverage: 2×2, danach 2×1, dann Units. Kein Block darf Zellen außerhalb der Hüllenmaske belegen.
10. Spielkoordinaten innerhalb 0..99 zentrieren.
11. Records aus echten Vorlagen erzeugen, IDs neu, Positionswörter packen, Header unverändert übernehmen.
12. BP und Meta erzeugen und statisch validieren. Vorschauen, JSON-Prüfbericht und CSV-Blockliste nur bei jeweils aktivierter Option erzeugen.
13. Nutzer prüft den Import im Spiel. Statische Validierung ersetzt keinen In-Game-Test.

## Letzter erfolgreicher Krait-Mk-II-Lauf

- Datei: `models/source_stl/krait_mk2.stl`.
- Längsachse: STL-Y, 65 Zellen.
- Raster: 64 × 65 × 13.
- Watertight: ja.
- Dieser kalibrierte Lauf ohne Rotation bleibt Regressionstest für die ursprüngliche Krait-Pipeline.
- Voxel Pitch: `mesh.extents[Y] / 64`.
- X-Symmetrie-Ausrichtungsverschiebung: automatisch berechnet `-0.518318697810173` Modelleinheiten (Bounding-Box-Mitte auf Voxelgitter-Mitte ausrichten).
- Roh-Oberflächenvoxels: 8.547.
- gefülltes Volumen: 18.455.
- Boundary-Kandidaten: 6.233.
- eingebettete/innere Kandidaten entfernt: 2.314.
- zusätzliche Zellen durch 26-Richtungsfilter entfernt: 33.
- Hüllzellen final: 6.200.
- Großblockverteilung: 1×1×1 = 426; 2×1×1 = 475; 2×2×1 = 1.206; insgesamt 2.107 Bauteile.
- Der Nutzer testete die Krait-Version im Spiel und bewertete sie als nahezu perfekt. Kleine Hüllenlöcher sind akzeptiert. Die Außenansicht und Symmetrie waren gut; vorherige unsichtbare Innenblöcke sollten möglichst vermieden werden.

## Bekannte Grenzen und Vorsicht

- Die 26-Richtungs-Sichtbarkeits-Heuristik kann kleine echte Features entfernen und trotzdem vereinzelte versteckte Zellen übersehen.
- Nicht-watertight/non-manifold Meshes werden nicht mehr allein wegen des Watertight-Flags abgebrochen. Zwei Iterationen 6-Nachbar-Voxel-Closing plus Hole-Filling schließen schmale voxelgroße Zugänge und ermöglichen eine Außenhüllenextraktion. Das ist keine universelle Reparatur beliebig großer oder komplexer Öffnungen; bei breiten Hangars/Einlässen bleibt die Vorschauprüfung erforderlich.
- Sehr breite Hangar-/Innenraumöffnungen können größer als der verwendete Closing-Radius sein. Für diese Geometrien ist die Kappung nicht garantiert und muss im Vorschau-/Prüfbericht kontrolliert werden.
- Die Voxel-Ästhetik ist eine Rasterapproximation; Details unter einer Zelle werden reduziert oder verschwinden.
- Die Krait-Konverterdatei ist eine auf den erfolgreichen Krait-Lauf zurückgehende Referenz und parametrisierte Variante. Bei anderer STL Achsen, Symmetrieausrichtung, watertightness, Pitch und Build Bounds überprüfen.


## Morphing vor dem Raster-Fit (GUI 1.3.0)

Vor der Voxelisierung kann die STL-Geometrie achsenweise mit Scale X/Y/Z (10–500 %, Standard 100 %) um die Mitte ihrer Bounding-Box skaliert werden. Erst danach wird der Pitch anhand der gemorphten STL-Y-Ausdehnung so gewählt, dass die angeforderte Ziellänge entsteht. Damit bleibt die Y-Zellzahl fest; Scale Y verändert die relativen Breiten- und Höhenproportionen gegenüber dieser Ziellänge.


## Automatische Rasterphasen-Ausrichtung (GUI 1.3.1)

Die X-Alignment-Einstellung steht standardmäßig auf `auto`. Der Konverter erzeugt zunächst ein Voxelraster ohne zusätzliche X-Verschiebung und berechnet dessen tatsächliche X-Mitte aus `VoxelGrid.bounds`. Danach wird die X-Mitte der gemorphten STL-Bounding-Box auf diese Rastermitte verschoben und die Oberfläche erneut voxelisiert. Damit wird vermieden, dass eine geometrisch symmetrische STL zwischen zwei Rasterphasen liegt und künstlich viele nicht gepaarte Zellen erzeugt. Ein numerischer X-Alignment-Wert überschreibt die automatische Berechnung weiterhin.

Regression Krait Mk II, 65 Zellen, Scale 100/100/100:
- 1.3.0 Standard (Shift 0): 1.793 unmatched Zellen, 2.179 Einzelblöcke, 3.377 Blöcke gesamt.
- 1.3.1 Auto (Shift -0.518318697810173): 70 unmatched Zellen, 426 Einzelblöcke, 2.107 Blöcke gesamt.
- Das 1.3.1-Ergebnis entspricht dem früheren, vom Nutzer als nahezu perfekt bestätigten Krait-Lauf.


## 12. GUI/Engine 1.7.0 – Zielachse, Rasterphase und nicht-watertight Eingaben

- Ziellänge wird nach Rotation (X → Y → Z) und Scale X/Y/Z an der längsten resultierenden globalen Achse X, Y oder Z festgelegt. Global Y ist keine Voraussetzung.
- Die ursprüngliche STL-X-/Breitenachse wird über die Rotationsmatrix verfolgt und als Symmetrie-/Rasterphasen-Ausrichtungsachse verwendet. Der manuelle Shift bewegt entlang dieser transformierten Achse.
- Wenn Trimesh aufgrund von Fließkomma-/Halbrasterrundung nicht exakt die Ziellänge rastert, wird nur in diesem Fall eine Verschiebung von 1e-6 Voxel entlang der längsten Achse getestet. Der resultierende Rasterumfang wird erneut streng geprüft.
- Nicht-watertight/non-manifold: zwei Iterationen von 6-Nachbar-Binary-Closing; anschließend `binary_fill_holes`. Seal-Voxel werden in die Boundary-Auswahl übernommen, danach folgt unverändert der 26-Richtungs-Visibility-Filter. Watertight Eingaben nutzen weiterhin den vorherigen Pfad.
- Regression: Krait Mk II / 65 Zellen bleibt bei 64×65×13 Raster, 6.200 Hüllzellen und 2.107 Blöcken. Nicht-watertight `xxx_-_donny.stl` konvertiert bei 90 Zellen zu 35×90×36 ohne Rotation und 90×35×36 mit Z=90°; statische Validierungen bestanden. Ingame-Import der Donny-Ergebnisse noch ungetestet.
