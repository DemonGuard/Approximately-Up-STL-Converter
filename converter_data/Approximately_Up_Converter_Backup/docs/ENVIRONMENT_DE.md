# Laufzeitumgebung und Reproduktion

Der erfolgreiche Krait-Run wurde mit Python/Numpy/Trimesh/SciPy/Matplotlib ausgeführt. Die Versionsstände waren in der ursprünglichen Umgebung nicht vollständig eingefroren; deshalb gibt `tools/requirements.txt` Mindestversionen an, keine garantierte bytegenaue Reproduktionsumgebung.

Spielversion: Approximately Up 1.0.327.  
Im Crash-Log: Unity `6000.4.8f1`, Windows 10, NVIDIA RTX 3070.

Für wirklich reproduzierbare spätere Runs sollte zusätzlich `pip freeze` im neuen Arbeitsrechner gespeichert werden und die STL-Quelldatei per SHA-256 im Bericht gekennzeichnet sein.
