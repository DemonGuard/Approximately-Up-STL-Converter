# -*- coding: utf-8 -*-
"""Approximately Up STL to Blueprint Converter - bilingual Windows GUI."""
from __future__ import annotations

import json
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
import importlib
from pathlib import Path

# Tkinter is part of the standard Windows Python installer, but some custom
# installations omit Tcl/Tk. Keep the import failure reportable instead of
# letting a double-clicked .pyw disappear without a diagnostic.
try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    _TK_IMPORT_ERROR = None
except Exception as _tk_exc:  # noqa: BLE001 - captured for the launch diagnostic
    tk = None
    ttk = None
    filedialog = None
    messagebox = None
    _TK_IMPORT_ERROR = _tk_exc

# Pillow is installed into the application's private virtual environment.
# Do not import it from the global interpreter at module load time: on a clean
# PC this caused the .pyw to exit before its own dependency bootstrap could run.
Image = None
ImageTk = None
_PIL_DLL_HANDLES = []

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "converter_data"
PROJECT_DIR = DATA_DIR / "Approximately_Up_Converter_Backup"
TOOLS_DIR = PROJECT_DIR / "tools"
CONVERTER = TOOLS_DIR / "convert_stl_shell.py"
PREVIEW_TOOL = TOOLS_DIR / "preview_3d.py"
REQUIREMENTS = TOOLS_DIR / "requirements.txt"
VENV_DIR = DATA_DIR / ".venv"
OUTPUT_ROOT = APP_DIR / "output"
GAME_BLUEPRINTS_DIR = (Path(os.environ.get("USERPROFILE", str(Path.home()))) / "AppData" / "LocalLow" / "ApproximatelyGames" / "ApproximatelyUp" / "Blueprints")
APP_DATA_DIR = DATA_DIR / "app_data"
SETTINGS_PATH = APP_DATA_DIR / "settings.json"
LOG_DIR = DATA_DIR / "logs"
APP_VERSION = "2.0.0"


def load_pillow_from_environment(python_exe: Path) -> None:
    """Load Pillow from the same private environment used by the converter.

    The GUI process itself runs with the selected system Python (so that
    Tkinter remains available), while the heavy dependencies live in the app
    venv.  Pillow is the only dependency the GUI imports directly, therefore
    its venv site-packages directory is added only after setup has succeeded.
    """
    global Image, ImageTk
    if Image is not None and ImageTk is not None:
        return

    probe = subprocess.run(
        [str(python_exe), "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=30,
    )
    if probe.returncode != 0:
        raise RuntimeError("Could not locate the private Python site-packages directory: " + (probe.stderr or probe.stdout).strip())
    site_packages = Path(probe.stdout.strip()).resolve()
    if not site_packages.is_dir():
        raise RuntimeError(f"The private Python packages folder does not exist: {site_packages}")

    site_text = str(site_packages)
    if site_text not in sys.path:
        sys.path.insert(0, site_text)

    # Pillow's Windows wheel may ship DLLs alongside its package. Keep the
    # directory handles alive for the lifetime of the process.
    if os.name == "nt" and hasattr(os, "add_dll_directory"):
        for dll_dir in (site_packages / "PIL", site_packages / "Pillow.libs"):
            if dll_dir.is_dir():
                try:
                    _PIL_DLL_HANDLES.append(os.add_dll_directory(str(dll_dir)))
                except OSError:
                    pass

    try:
        Image = importlib.import_module("PIL.Image")
        ImageTk = importlib.import_module("PIL.ImageTk")
    except Exception as exc:
        Image = None
        ImageTk = None
        raise RuntimeError(f"Pillow is installed in the app environment but could not be loaded by the GUI: {exc}") from exc

BG = "#0b1220"
PANEL = "#121e30"
PANEL_ALT = "#18283d"
BORDER = "#263b55"
TEXT = "#e8f0fa"
MUTED = "#9fb0c5"
ACCENT = "#41b7e9"
ACCENT_HOVER = "#69c9f0"
GREEN = "#45c58a"
RED = "#ef7777"

UI = {
    "en": {
        "window_title": "Approximately Up · STL to Blueprint",
        "subtitle": "STL → Blueprint Converter",
        "language": "Language",
        "input_title": "01  ·  SHIP MODEL",
        "browse": "Choose STL…",
        "preview_orient": "Preview & orient STL…",
        "preview_blueprint": "Preview Blueprint",
        "preview_panel_title": "3D PREVIEW",
        "preview_toggle": "Enable preview",
        "preview_disabled": "Preview is disabled.\n\nTick the checkbox next to this panel title to render STL or Blueprint views.",
        "preview_stl_tab": "STL",
        "preview_bp_tab": "Blueprint",
        "preview_select_stl": "Select an STL file to display the model here.",
        "preview_waiting": "3D preview is ready when the Python environment has finished loading.",
        "preview_loading": "Updating static preview…",
        "preview_ready_stl": "STL · fixed camera · all triangles",
        "preview_ready_bp": "Blueprint · fixed camera · all exposed block faces",
        "preview_invalid": "Enter valid size and scale values to refresh the preview.",
        "preview_error": "Preview could not be rendered: {error}",
        "preview_zoom": "Zoom",
        "preview_axis_x": "X · Width",
        "preview_axis_y": "Y · Length",
        "preview_axis_z": "Z · Height",
        "rotation_title": "STL ROTATION",
        "advanced_section": "ADVANCED SETTINGS",
        "rotation_hint": "Rotate in exact 90° steps. The static preview updates once after each change.",
        "rotation_reset": "Reset rotation",
        "rotation_x_tip": "X rotation = Pitch (nose up/down).",
        "rotation_y_tip": "Y rotation = Roll (wings tilt left/right).",
        "rotation_z_tip": "Z rotation = Yaw (nose turns left/right).",
        "stl_hint": "Choose an STL, then preview and rotate it on the 100 × 100 × 100 build platform.",
        "status_preview_open": "3D orientation preview is open…",
        "preview_tool_missing": "The 3D preview tool is missing.",
        "preview_applied": "STL orientation updated.",
        "preview_cancelled": "STL orientation unchanged.",
        "preview_start_log": "Opening the interactive 3D orientation preview.",
        "preview_apply_log": "Applied STL rotation: X={x}°, Y={y}°, Z={z}°.",
        "settings_title": "02  ·  SIZE & BLUEPRINT",
        "length": "Length (cells)",
        "length_hint": "10 to 100 cells along the longest model axis.",
        "blueprint_name": "In-game blueprint name (optional)",
        "output_title": "03  ·  OUTPUT",
        "output_folder": "Output folder",
        "choose_folder": "Browse…",
        "output_hint": "Each conversion is saved in its own subfolder inside this folder.",
        "optional_files": "Optional files",
        "preview_check": "Generate preview images (3D, isometric and filter comparison)",
        "report_check": "Generate technical JSON report",
        "blocklist_check": "Generate optional blocklist CSV",
        "x_shift": "Width-axis\nalignment shift",
        "x_shift_short": "Width-axis\nalignment shift",
        "x_shift_hint": "Auto centers the model on the voxel grid along its original width axis (the width axis follows the STL rotation). Enter a number to apply a manual offset in model units along that same width axis; positive and negative values move the model in opposite directions. Leave auto unless you need to correct lateral placement or symmetry.",
        "scale_x": "Scale X",
        "scale_y": "Scale Y",
        "scale_z": "Scale Z",
        "scale_x_tip": "Scales the model along global X after rotation and before target-length fitting.",
        "scale_y_tip": "Scales the model along global Y after rotation and before target-length fitting.",
        "scale_z_tip": "Scales the model along global Z after rotation and before target-length fitting.",
        "scale_range": "Scale values must be whole percentages between 10 and 500.",
        "dimensions_estimate_waiting": "Estimated dimensions (W × L × H): —",
        "dimensions_estimate_busy": "Estimated dimensions (W × L × H): calculating…",
        "dimensions_estimate_unavailable": "Estimated dimensions (W × L × H): unavailable",
        "dimensions_estimate": "Approx. W × L × H: {width} × {length} × {height} cells",
        "dimensions_estimate_hint": "Approximate cell dimensions after the selected 90° rotations and Scale X/Y/Z. The longest scaled axis is fitted to the Length setting. Final voxel dimensions can differ slightly, typically by about one cell.",
        "convert": "Create Blueprint",
        "download_setup": "Download required components",
        "download_setup_tip": "Clicking this button is your consent to create the converter’s private Python environment and download/install NumPy, SciPy, trimesh, Matplotlib and Pillow. An internet connection may be required.",
        "setup_consent_required": "Required components: a private Python environment plus NumPy, SciPy, trimesh, Matplotlib and Pillow. Click the green button to create the environment and download/install these libraries. An internet connection may be required. Nothing is downloaded or installed before you click.",
        "setup_confirm_title": "Download and install components?",
        "setup_confirm_text": "This will create the converter's private Python environment and download/install NumPy, SciPy, trimesh, Matplotlib and Pillow. An internet connection may be required. Continue?",
        "result_title": "RESULT",
        "result_empty": "No conversion has been run yet.",
        "open_folder": "Open output folder",
        "open_blueprints_folder": "Open Blueprint folder",
        "open_blocklist": "Open blocklist",
        "open_preview": "Open 3D preview",
        "open_report": "Open report",
        "activity": "ACTIVITY",
        "clear_log": "Clear log",
        "footer_local": "Local processing · Your STL never leaves this PC",
        "footer_version": "Demon_Guard · ChatGPT · Approximately Up 1.0.327 · Community tool",
        "status_check_python": "Checking Python installation…",
        "status_create_venv": "Creating Python environment…",
        "status_check_libraries": "Checking required libraries…",
        "status_install_libraries": "Installing libraries…",
        "status_verify_libraries": "Verifying installed libraries…",
        "status_ready": "Ready, choose an STL file",
        "status_setup_failed": "Setup failed",
        "startup_check_only_log": "Checking existing local Python components only; no downloads or installations will be started.",
        "setup_consent_log": "User explicitly consented to component download and installation by clicking the green setup button.",
        "status_converting": "Voxelizing and optimizing ship…",
        "status_convert_done": "Conversion completed successfully",
        "status_convert_failed": "Conversion failed",
        "setup_title": "Python setup",
        "setup_error": "The Python environment could not be prepared.",
        "input_error_title": "Check input",
        "missing_stl": "Please select an existing STL file.",
        "not_stl": "The selected file is not an STL file.",
        "length_int": "Length must be a whole number.",
        "length_range": "Length must be between 10 and 100 cells.",
        "shift_number": "X alignment shift must be auto or a number, e.g. 0.0.",
        "converter_missing": "The converter script is missing.",
        "conversion_running": "Conversion in progress. Processing time depends on model size and detail.",
        "conversion_error_title": "Conversion failed",
        "conversion_error_text": "The conversion failed. See the activity log for details.",
        "file_missing_title": "File not found",
        "file_missing_text": "The requested output file was not found. Please open the output folder.",
        "blueprints_folder_error": "Could not open the game Blueprint folder:\n{path}\n\n{details}",
        "close_running_title": "Conversion is running",
        "close_running_text": "A conversion is still running. Close the window anyway?",
        "setup_log": "Startup log",
        "ready_log": "Python environment is ready.",
        "missing_project": "Converter data is missing. Extract the complete ZIP again and keep the converter_data folder next to this .pyw file.",
        "python_version": "Python 3.11 or newer is required. Detected version: {version}",
        "venv_failed": "Could not create the virtual environment:\n{details}",
        "venv_missing": "Python executable is missing from the virtual environment: {path}",
        "libraries_missing": "Some required libraries are missing or cannot be imported.",
        "installing_detail": "Installing NumPy, SciPy, trimesh, Matplotlib and Pillow. Internet access is required if they are not already installed.",
        "install_timeout": "Library installation timed out. Check the startup log: {path}",
        "install_failed": "Could not install required libraries. Check your internet connection and startup log: {path}",
        "verify_failed": "Installation finished, but one or more libraries still cannot be imported:\n{details}",
        "all_libraries_ready": "All required libraries are available.",
        "setup_progress": "Setup progress (estimated)",
        "install_progress": "Installing libraries · approx. {percent}%",
        "checking_python_log": "Checking Python interpreter…",
        "venv_reuse_log": "Existing virtual environment found; reusing it.",
        "venv_create_log": "Creating a local virtual environment.",
        "pip_start_log": "Starting dependency installation. Progress is estimated from package activity.",
        "pip_output_log": "pip: {line}",
        "conversion_start_log": "Conversion started.",
        "conversion_success_log": "Conversion completed.",
        "conversion_failure_log": "ERROR: {error}",
        "result_summary": "{total} blocks · Grid {x} × {y} × {z}\n1×1×1: {u}   |   2×1×1: {a}   |   2×2×1: {b}\nSaved to: {path}",
        "result_simple": "Conversion finished. Results: {path}",
        "preview_not_created": "Preview images were not requested.",
        "report_not_created": "Technical report was not requested.",
        "language_saved": "Language preference saved.",
        "install_percent_note": "The percentage is a staged estimate; pip does not expose a reliable total for all transitive packages.",
    },
    "de": {
        "window_title": "Approximately Up · STL zu Blueprint",
        "subtitle": "STL → Blueprint-Konverter",
        "language": "Sprache",
        "input_title": "01  ·  SCHIFFSMODELL",
        "browse": "STL auswählen…",
        "preview_orient": "STL ansehen & ausrichten…",
        "preview_blueprint": "Blueprint-Vorschau",
        "preview_panel_title": "3D-VORSCHAU",
        "preview_toggle": "Vorschau aktivieren",
        "preview_disabled": "Die Vorschau ist ausgeschaltet.\n\nAktiviere das Kästchen neben dieser Überschrift, um STL- oder Blueprint-Ansichten zu rendern.",
        "preview_stl_tab": "STL",
        "preview_bp_tab": "Blueprint",
        "preview_select_stl": "Wähle eine STL-Datei aus, um das Modell hier anzuzeigen.",
        "preview_waiting": "Die 3D-Vorschau ist verfügbar, sobald die Python-Umgebung fertig geladen ist.",
        "preview_loading": "Statische Vorschau wird aktualisiert…",
        "preview_ready_stl": "STL · feste Kameraperspektive · alle Dreiecke",
        "preview_ready_bp": "Blueprint · feste Kameraperspektive · alle sichtbaren Blockflächen",
        "preview_invalid": "Gültige Größen- und Skalierungswerte eingeben, um die Vorschau zu aktualisieren.",
        "preview_error": "Vorschau konnte nicht erstellt werden: {error}",
        "preview_zoom": "Zoom",
        "preview_axis_x": "X · Breite",
        "preview_axis_y": "Y · Länge",
        "preview_axis_z": "Z · Höhe",
        "rotation_title": "STL-ROTATION",
        "advanced_section": "ERWEITERTE EINSTELLUNGEN",
        "rotation_hint": "In exakten 90°-Schritten drehen. Die statische Vorschau wird danach einmal aktualisiert.",
        "rotation_reset": "Rotation zurücksetzen",
        "rotation_x_tip": "Rotation um X = Pitch (Nase hoch/runter).",
        "rotation_y_tip": "Rotation um Y = Roll (Flügel neigen links/rechts).",
        "rotation_z_tip": "Rotation um Z = Yaw (Nase dreht links/rechts).",
        "stl_hint": "STL auswählen und auf der 100 × 100 × 100 großen Bauplattform ansehen und drehen.",
        "status_preview_open": "3D-Ausrichtungsvorschau ist geöffnet…",
        "preview_tool_missing": "Das 3D-Vorschauwerkzeug fehlt.",
        "preview_applied": "STL-Ausrichtung übernommen.",
        "preview_cancelled": "STL-Ausrichtung unverändert.",
        "preview_start_log": "Interaktive 3D-Ausrichtungsvorschau wird geöffnet.",
        "preview_apply_log": "STL-Rotation übernommen: X={x}°, Y={y}°, Z={z}°.",
        "settings_title": "02  ·  GRÖSSE & BLUEPRINT",
        "length": "Länge (Zellen)",
        "length_hint": "10 bis 100 Zellen entlang der längsten Modellachse.",
        "blueprint_name": "Blueprint-Name im Spiel (optional)",
        "output_title": "03  ·  AUSGABE",
        "output_folder": "Ausgabeordner",
        "choose_folder": "Durchsuchen…",
        "output_hint": "Jede Konvertierung wird in einem eigenen Unterordner dieses Ordners gespeichert.",
        "optional_files": "Optionale Dateien",
        "preview_check": "Vorschaubilder erstellen (3D, isometrisch und Filtervergleich)",
        "report_check": "Technischen JSON-Prüfbericht erstellen",
        "blocklist_check": "Optionale Blockliste als CSV erstellen",
        "x_shift": "Breitenachsen-\nAusrichtungsversatz",
        "x_shift_short": "Breitenachsen-\nAusrichtungsversatz",
        "x_shift_hint": "Auto zentriert das Modell entlang seiner ursprünglichen Breitenachse auf dem Voxelraster. Diese Achse dreht sich mit der STL-Rotation mit. Ein Zahlenwert verschiebt das Modell manuell entlang derselben Achse – positive und negative Werte in entgegengesetzte Richtungen. Normalerweise auf „auto“ lassen; einen Zahlenwert nur verwenden, wenn die seitliche Platzierung oder Symmetrie gezielt korrigiert werden soll.",
        "scale_x": "Scale X",
        "scale_y": "Scale Y",
        "scale_z": "Scale Z",
        "scale_x_tip": "Skaliert das Modell nach der Rotation entlang der globalen X-Achse, bevor die Ziellänge angepasst wird.",
        "scale_y_tip": "Ändert die Schiffslänge vor der Anpassung an die Ziellänge. Dadurch ändern sich auch die endgültigen Breiten-/Höhenverhältnisse.",
        "scale_z_tip": "Skaliert das Modell nach der Rotation entlang der globalen Z-Achse, bevor die Ziellänge angepasst wird.",
        "scale_range": "Die Skalierungswerte müssen ganze Prozentzahlen zwischen 10 und 500 sein.",
        "dimensions_estimate_waiting": "Geschätzte Abmessungen (B × L × H): —",
        "dimensions_estimate_busy": "Geschätzte Abmessungen (B × L × H): werden berechnet…",
        "dimensions_estimate_unavailable": "Geschätzte Abmessungen (B × L × H): nicht verfügbar",
        "dimensions_estimate": "Ca. B × L × H: {width} × {length} × {height} Zellen",
        "dimensions_estimate_hint": "Ungefähre Zellabmessungen nach den gewählten 90°-Rotationen und Scale X/Y/Z. Die längste skalierte Achse wird auf die Einstellung „Länge“ angepasst. Die endgültigen Voxel-Abmessungen können leicht abweichen, typischerweise um etwa eine Zelle.",
        "convert": "Blueprint erstellen",
        "download_setup": "Benötigte Komponenten laden",
        "download_setup_tip": "Mit dem Klick auf diese Schaltfläche stimmst du zu, dass die private Python-Umgebung des Converters erstellt und NumPy, SciPy, trimesh, Matplotlib und Pillow heruntergeladen und installiert werden. Eine Internetverbindung kann erforderlich sein.",
        "setup_consent_required": "Benötigt werden eine private Python-Umgebung sowie NumPy, SciPy, trimesh, Matplotlib und Pillow. Mit einem Klick auf die grüne Schaltfläche stimmst du zu, dass die Umgebung erstellt und diese Bibliotheken heruntergeladen und installiert werden. Eine Internetverbindung kann erforderlich sein. Vor deinem Klick geschieht nichts.",
        "setup_confirm_title": "Komponenten herunterladen und installieren?",
        "setup_confirm_text": "Der Converter erstellt seine private Python-Umgebung und lädt NumPy, SciPy, trimesh, Matplotlib und Pillow herunter und installiert sie. Eine Internetverbindung kann erforderlich sein. Fortfahren?",
        "result_title": "ERGEBNIS",
        "result_empty": "Noch keine Konvertierung durchgeführt.",
        "open_folder": "Ausgabeordner öffnen",
        "open_blueprints_folder": "Blueprint-Ordner öffnen",
        "open_blocklist": "Blockliste öffnen",
        "open_preview": "3D-Vorschau öffnen",
        "open_report": "Prüfbericht öffnen",
        "activity": "AKTIVITÄT",
        "clear_log": "Log leeren",
        "footer_local": "Lokale Verarbeitung · Deine STL verlässt diesen PC nicht",
        "footer_version": "Demon_Guard · ChatGPT · Approximately Up 1.0.327 · Community-Tool",
        "status_check_python": "Python-Installation wird geprüft…",
        "status_create_venv": "Python-Umgebung wird erstellt…",
        "status_check_libraries": "Benötigte Bibliotheken werden geprüft…",
        "status_install_libraries": "Bibliotheken werden installiert…",
        "status_verify_libraries": "Installierte Bibliotheken werden überprüft…",
        "status_ready": "Bereit, STL-Datei auswählen",
        "status_setup_failed": "Einrichtung fehlgeschlagen",
        "startup_check_only_log": "Es werden nur bereits lokal vorhandene Python-Komponenten geprüft. Es werden keine Downloads oder Installationen gestartet.",
        "setup_consent_log": "Der Nutzer hat dem Herunterladen und Installieren der Komponenten mit einem Klick auf die grüne Einrichtungsschaltfläche ausdrücklich zugestimmt.",
        "status_converting": "Schiff wird voxelisiert und optimiert…",
        "status_convert_done": "Konvertierung erfolgreich abgeschlossen",
        "status_convert_failed": "Konvertierung fehlgeschlagen",
        "setup_title": "Python-Einrichtung",
        "setup_error": "Die Python-Umgebung konnte nicht vorbereitet werden.",
        "input_error_title": "Eingaben prüfen",
        "missing_stl": "Bitte eine vorhandene STL-Datei auswählen.",
        "not_stl": "Die ausgewählte Datei ist keine STL-Datei.",
        "length_int": "Die Länge muss eine ganze Zahl sein.",
        "length_range": "Die Länge muss zwischen 10 und 100 Zellen liegen.",
        "shift_number": "Der X-Alignment-Shift muss auto oder eine Zahl sein, z. B. 0.0.",
        "converter_missing": "Das Konverter-Skript fehlt.",
        "conversion_running": "Konvertierung läuft. Die Dauer hängt von Größe und Detailgrad des Modells ab.",
        "conversion_error_title": "Konvertierung fehlgeschlagen",
        "conversion_error_text": "Die Konvertierung ist fehlgeschlagen. Details stehen im Aktivitätsprotokoll.",
        "file_missing_title": "Datei nicht gefunden",
        "file_missing_text": "Die gewünschte Ausgabedatei wurde nicht gefunden. Bitte den Ausgabeordner öffnen.",
        "blueprints_folder_error": "Der Spiel-Blueprint-Ordner konnte nicht geöffnet werden:\n{path}\n\n{details}",
        "close_running_title": "Konvertierung läuft",
        "close_running_text": "Die Konvertierung läuft noch. Möchtest du das Fenster trotzdem schließen?",
        "setup_log": "Startprotokoll",
        "ready_log": "Python-Umgebung ist einsatzbereit.",
        "missing_project": "Konverterdateien fehlen. Entpacke das vollständige ZIP erneut und lasse den Ordner converter_data neben dieser .pyw-Datei liegen.",
        "python_version": "Python 3.11 oder neuer wird benötigt. Erkannte Version: {version}",
        "venv_failed": "Die virtuelle Umgebung konnte nicht erstellt werden:\n{details}",
        "venv_missing": "Python-Programm in der virtuellen Umgebung fehlt: {path}",
        "libraries_missing": "Einige benötigte Bibliotheken fehlen oder können nicht importiert werden.",
        "installing_detail": "NumPy, SciPy, trimesh, Matplotlib und Pillow werden installiert. Falls sie noch fehlen, ist eine Internetverbindung erforderlich.",
        "install_timeout": "Zeitüberschreitung bei der Bibliotheksinstallation. Prüfe das Startprotokoll: {path}",
        "install_failed": "Die benötigten Bibliotheken konnten nicht installiert werden. Prüfe Internetverbindung und Startprotokoll: {path}",
        "verify_failed": "Die Installation wurde beendet, aber Bibliotheken können weiterhin nicht importiert werden:\n{details}",
        "all_libraries_ready": "Alle benötigten Bibliotheken sind verfügbar.",
        "setup_progress": "Einrichtungsfortschritt (geschätzt)",
        "install_progress": "Bibliotheken werden installiert · ca. {percent}%",
        "checking_python_log": "Python-Interpreter wird geprüft…",
        "venv_reuse_log": "Vorhandene virtuelle Umgebung gefunden; sie wird wiederverwendet.",
        "venv_create_log": "Lokale virtuelle Python-Umgebung wird erstellt.",
        "pip_start_log": "Installation der Abhängigkeiten gestartet. Der Fortschritt wird anhand der Paketaktivität geschätzt.",
        "pip_output_log": "pip: {line}",
        "conversion_start_log": "Konvertierung gestartet.",
        "conversion_success_log": "Konvertierung abgeschlossen.",
        "conversion_failure_log": "FEHLER: {error}",
        "result_summary": "{total} Baublöcke · Raster {x} × {y} × {z}\n1×1×1: {u}   |   2×1×1: {a}   |   2×2×1: {b}\nGespeichert unter: {path}",
        "result_simple": "Konvertierung abgeschlossen. Ergebnisse: {path}",
        "preview_not_created": "Vorschaubilder wurden nicht angefordert.",
        "report_not_created": "Prüfbericht wurde nicht angefordert.",
        "language_saved": "Spracheinstellung gespeichert.",
        "install_percent_note": "Die Prozentanzeige ist eine stufenbasierte Schätzung; pip kennt keine verlässliche Gesamtzahl aller abhängigen Pakete.",
    },
}


def console_python() -> Path:
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        candidate = exe.with_name("python.exe")
        if candidate.exists():
            return candidate
    return exe


def safe_slug(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9_-]+", "_", text).strip("_")
    return text or "STL_Ship"


class HoverTooltip:
    """Small themed tooltip whose text follows the currently selected UI language."""
    def __init__(self, widget, text_getter):
        self.widget = widget
        self.text_getter = text_getter
        self.tip = None
        self.after_id = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<ButtonPress>", self.hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self.after_id = self.widget.after(450, self.show)

    def _cancel(self):
        if self.after_id is not None:
            try:
                self.widget.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    def show(self):
        self.after_id = None
        if self.tip is not None:
            return
        text = self.text_getter()
        if not text:
            return
        try:
            x = self.widget.winfo_rootx() + 8
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 7
            self.tip = win = tk.Toplevel(self.widget)
            win.wm_overrideredirect(True)
            win.wm_geometry(f"+{x}+{y}")
            frame = tk.Frame(win, bg="#20354c", highlightbackground="#4d789b", highlightthickness=1)
            frame.pack()
            label = tk.Label(frame, text=text, justify="left", wraplength=310,
                             bg="#20354c", fg="#e8f0fa", padx=10, pady=7,
                             font=("Segoe UI", 9))
            label.pack()
        except tk.TclError:
            self.tip = None

    def hide(self, _event=None):
        self._cancel()
        if self.tip is not None:
            try:
                self.tip.destroy()
            except tk.TclError:
                pass
            self.tip = None


class ConverterApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.settings = self._load_settings()
        self.language = self.settings.get("language", "en")
        if self.language not in UI:
            self.language = "en"

        self.root.geometry("1440x980")
        self.root.minsize(1160, 780)
        self.root.configure(bg=BG)
        self.root.option_add("*Font", "{Segoe UI} 10")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.ui_queue: queue.Queue = queue.Queue()
        self.env_ready = False
        self.busy = False
        self.worker: threading.Thread | None = None
        self.python_exe: Path | None = None
        self.last_result: dict | None = None
        self.last_output: Path | None = None
        self.text_bindings: list[tuple[tk.Widget, str]] = []
        self.status_key = "status_check_python"
        self.status_extra = None
        self.setup_percent = 0

        OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
        self.stl_var = tk.StringVar()
        self.length_var = tk.StringVar(value="65")
        self.name_var = tk.StringVar()
        self.output_var = tk.StringVar(value=str(OUTPUT_ROOT))
        self.shift_var = tk.StringVar(value="auto")
        self.scale_x_var = tk.StringVar(value="100")
        self.scale_y_var = tk.StringVar(value="100")
        self.scale_z_var = tk.StringVar(value="100")
        # Every application start begins at the neutral orientation. Rotation
        # values are session state and intentionally are not restored from settings.
        self.rotation_x_var = tk.StringVar(value="0")
        self.rotation_y_var = tk.StringVar(value="0")
        self.rotation_z_var = tk.StringVar(value="0")
        self.preview_process = None
        self.preview_result_path = APP_DATA_DIR / "preview_orientation_result.json"
        self.blueprint_preview_processes = []
        self.embedded_preview_mode = "stl"
        self.embedded_preview_photo = None
        self.embedded_preview_source_image = None
        self.embedded_preview_process = None
        self.embedded_preview_pending = None
        self.embedded_preview_generation = 0
        self.preview_zoom_var = tk.IntVar(value=100)
        # The static preview is opt-in. Fresh installs default to off so the
        # converter remains comfortable to use on low-resource PCs.
        self.preview_enabled_var = tk.BooleanVar(value=bool(self.settings.get("preview_enabled", False)))
        self.preview_var = tk.BooleanVar(value=False)
        self.report_var = tk.BooleanVar(value=False)
        self.blocklist_var = tk.BooleanVar(value=False)
        self.language_var = tk.StringVar(value="English" if self.language == "en" else "Deutsch")
        self.status_var = tk.StringVar()
        self.dimensions_estimate_var = tk.StringVar(value="")
        self.dimension_estimate_data = None
        self.dimension_estimate_generation = 0
        self.dimension_estimate_pending = None
        self.dimension_estimate_process = None

        self._setup_style()
        icon_path = DATA_DIR / "assets" / "AU_Converter.ico"
        if icon_path.exists():
            try:
                self.root.iconbitmap(str(icon_path))
            except tk.TclError:
                pass
        self._build_ui()
        # Keep the action button synchronized with file/length edits. The previous
        # GUI only recalculated this state after environment setup, so selecting an
        # STL could leave the button disabled indefinitely.
        self.stl_var.trace_add("write", self._on_inputs_changed)
        self.length_var.trace_add("write", self._on_inputs_changed)
        for variable in (
            self.scale_x_var, self.scale_y_var, self.scale_z_var,
            self.rotation_x_var, self.rotation_y_var, self.rotation_z_var,
        ):
            variable.trace_add("write", self._on_preview_inputs_changed)
        self._refresh_language()
        self._accept_startup_argument()
        self._update_ready_state()
        self.root.after(100, self._poll_queue)
        self._start_environment_check()

    def t(self, key: str) -> str:
        return UI[self.language].get(key, key)

    def _load_settings(self) -> dict:
        try:
            return json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {"language": "en"}

    def _save_settings(self):
        try:
            APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
            SETTINGS_PATH.write_text(json.dumps({
                "language": self.language,
                "preview_enabled": bool(self.preview_enabled_var.get()),
            }, indent=2), encoding="utf-8")
        except OSError:
            pass

    def _setup_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
        # Section headings must blend into their parent surface, not use the
        # platform theme's default label background (which looked like black tiles).
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        style.configure("Section.TLabel", background=PANEL, foreground=TEXT,
                        font=("Segoe UI Semibold", 11))
        style.configure("SmallMuted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("PreviewMuted.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI Semibold", 21))
        style.configure("Subtitle.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 10))
        style.configure("Accent.TButton", background=ACCENT, foreground="#071321", font=("Segoe UI Semibold", 11), padding=(18, 11), borderwidth=0)
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER), ("disabled", "#40566b")], foreground=[("disabled", "#aab7c6")])
        style.configure("Secondary.TButton", background=PANEL_ALT, foreground=TEXT, padding=(12, 8), borderwidth=0)
        style.map("Secondary.TButton", background=[("active", BORDER)])
        style.configure("Download.TButton", background=PANEL_ALT, foreground=GREEN,
                        bordercolor=BORDER, lightcolor=PANEL_ALT, darkcolor=PANEL_ALT,
                        padding=(10, 4), font=("Segoe UI Semibold", 9))
        style.map("Download.TButton",
                  foreground=[("disabled", MUTED), ("active", "#6fe0a8")],
                  background=[("active", BORDER), ("disabled", PANEL_ALT)])
        style.configure("Rotation.TButton", background=PANEL_ALT, foreground=TEXT,
                        padding=(8, 6), borderwidth=0, relief="flat",
                        font=("Segoe UI Semibold", 9))
        style.map("Rotation.TButton",
                  background=[("pressed", ACCENT_HOVER), ("active", ACCENT)],
                  foreground=[("pressed", "#071321"), ("active", "#071321")])
        style.configure("PreviewTab.TButton", background=PANEL_ALT, foreground=TEXT,
                        padding=(6, 4), borderwidth=0, relief="flat",
                        font=("Segoe UI Semibold", 9))
        style.map("PreviewTab.TButton", background=[("active", BORDER), ("disabled", PANEL_ALT)],
                  foreground=[("disabled", MUTED), ("active", TEXT)])
        style.configure("PreviewTabSelected.TButton", background=ACCENT, foreground="#071321",
                        padding=(6, 4), borderwidth=0, relief="flat",
                        font=("Segoe UI Semibold", 9))
        style.map("PreviewTabSelected.TButton", background=[("active", ACCENT_HOVER)],
                  foreground=[("active", "#071321")])
        style.configure("TEntry", fieldbackground="#0d1828", foreground=TEXT, insertcolor=TEXT, bordercolor=BORDER, padding=8)
        style.configure("TSpinbox", fieldbackground="#0d1828", foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER, padding=7)
        style.configure("TCombobox", fieldbackground="#0d1828", background=PANEL_ALT,
                        foreground=TEXT, arrowcolor=TEXT, bordercolor=BORDER, padding=7)
        style.map("TCombobox",
                  fieldbackground=[("readonly", "#0d1828"), ("!disabled", "#0d1828")],
                  background=[("readonly", PANEL_ALT), ("active", BORDER)],
                  foreground=[("readonly", TEXT), ("!disabled", TEXT)],
                  arrowcolor=[("readonly", TEXT), ("active", ACCENT)])
        style.configure("TCheckbutton", background=PANEL, foreground=TEXT)
        style.map("TCheckbutton", background=[("active", PANEL)], foreground=[("active", TEXT)])
        style.configure("Header.TCheckbutton", background=BG, foreground=MUTED,
                        font=("Segoe UI", 9), padding=(0, 2))
        style.map("Header.TCheckbutton", background=[("active", BG)],
                  foreground=[("active", TEXT), ("disabled", MUTED)])
        style.configure("Panel.TCheckbutton", background=PANEL, foreground=MUTED,
                        font=("Segoe UI", 9), padding=(0, 2))
        style.map("Panel.TCheckbutton", background=[("active", PANEL)],
                  foreground=[("active", TEXT), ("disabled", MUTED)])
        style.configure("Horizontal.TProgressbar", troughcolor="#22334a", background=ACCENT, bordercolor="#22334a", lightcolor=ACCENT, darkcolor=ACCENT)

    def _bind_text(self, widget: tk.Widget, key: str):
        self.text_bindings.append((widget, key))
        return widget

    def _label(self, parent, key, style="Muted.TLabel", **kwargs):
        widget = ttk.Label(parent, text=self.t(key), style=style, **kwargs)
        self._bind_text(widget, key)
        return widget

    def _button(self, parent, key, command, style="Secondary.TButton", **kwargs):
        widget = ttk.Button(parent, text=self.t(key), command=command, style=style, **kwargs)
        self._bind_text(widget, key)
        return widget

    def _build_ui(self):
        # A scrollable content surface keeps Advanced settings and the activity
        # log accessible on smaller laptop displays instead of letting pack()
        # silently collapse widgets when the full layout exceeds the window.
        self.content_canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0, borderwidth=0,
                                        yscrollincrement=20)
        self.content_scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.content_canvas.yview)
        self.content_canvas.configure(yscrollcommand=self.content_scrollbar.set)
        self.content_scrollbar.pack(side="right", fill="y")
        self._content_scrollbar_visible = True
        self._scrollbar_check_pending = None
        self.content_canvas.pack(side="left", fill="both", expand=True)
        outer = tk.Frame(self.content_canvas, bg=BG)
        self.content_window = self.content_canvas.create_window((0, 0), window=outer, anchor="nw")
        outer.bind("<Configure>", self._on_content_outer_configure)
        self.content_canvas.bind("<Configure>", self._on_content_canvas_configure)
        self.content_canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        outer.pack_propagate(True)
        outer.configure(padx=20, pady=0)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 9))
        logo = tk.Canvas(header, width=54, height=54, bg=BG, highlightthickness=0)
        logo.pack(side="left", padx=(0, 14))
        logo.create_polygon(27, 4, 48, 16, 48, 39, 27, 51, 6, 39, 6, 16, fill="#173b5b", outline=ACCENT, width=2)
        logo.create_line(27, 4, 27, 27, fill=ACCENT, width=2)
        logo.create_line(6, 16, 27, 27, 48, 16, fill=ACCENT, width=2)
        logo.create_line(27, 27, 27, 51, fill=ACCENT, width=2)
        title_area = tk.Frame(header, bg=BG)
        title_area.pack(side="left", fill="x", expand=True)
        ttk.Label(title_area, text="Approximately Up", style="Title.TLabel").pack(anchor="w")
        self.subtitle_label = ttk.Label(title_area, text=self.t("subtitle"), style="Subtitle.TLabel")
        self._bind_text(self.subtitle_label, "subtitle")
        self.subtitle_label.pack(anchor="w", pady=(1, 0))
        language_area = tk.Frame(header, bg=BG)
        language_area.pack(side="right", anchor="ne", pady=5)
        self._label(language_area, "language", "SmallMuted.TLabel").pack(anchor="e", pady=(0, 4))
        # A custom Tk menu keeps the language selector in the same dark theme
        # on Windows, instead of inheriting the light native Combobox popup.
        self.language_button = tk.Menubutton(
            language_area,
            text=self.language_var.get(),
            bg=PANEL_ALT,
            fg=TEXT,
            activebackground=BORDER,
            activeforeground=TEXT,
            relief="flat",
            borderwidth=0,
            padx=12,
            pady=7,
            font=("Segoe UI Semibold", 9),
            cursor="hand2",
            indicatoron=True,
            direction="below",
        )
        self.language_menu = tk.Menu(
            self.language_button,
            tearoff=0,
            bg=PANEL_ALT,
            fg=TEXT,
            activebackground=ACCENT,
            activeforeground="#071321",
            disabledforeground=MUTED,
            bd=1,
            relief="solid",
            activeborderwidth=0,
            font=("Segoe UI", 9),
        )
        self.language_menu.add_command(label="English", command=lambda: self._select_language("en"))
        self.language_menu.add_command(label="Deutsch", command=lambda: self._select_language("de"))
        self.language_button.configure(menu=self.language_menu)
        self.language_button.pack(anchor="e")
        self.version_label = tk.Label(header, text=f"WINDOWS GUI · v{APP_VERSION}", bg="#10283b", fg="#8bd9f8", padx=12, pady=7, font=("Segoe UI Semibold", 8))
        self.version_label.pack(side="right", anchor="ne", padx=(0, 18), pady=8)

        self._card_title(outer, "input_title")
        input_body = self._last_card_body
        input_row = tk.Frame(input_body, bg=PANEL)
        input_row.pack(fill="x")
        self.stl_entry = ttk.Entry(input_row, textvariable=self.stl_var)
        self.stl_entry.pack(side="left", fill="x", expand=True, ipady=3)
        self.browse_btn = self._button(input_row, "browse", self.choose_stl)
        self.browse_btn.pack(side="left", padx=(10, 0))
        self._label(input_body, "stl_hint", "Muted.TLabel", wraplength=900).pack(anchor="w", pady=(9, 0))
        settings = tk.Frame(outer, bg=BG)
        settings.pack(fill="x", pady=4)
        settings.grid_columnconfigure(0, minsize=520, weight=1, uniform="main_columns")
        settings.grid_columnconfigure(1, minsize=520, weight=1, uniform="main_columns")
        settings.grid_rowconfigure(0, weight=1)
        self.settings_grid = settings

        left_stack = tk.Frame(settings, bg=BG)
        left_stack.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.settings_left_stack = left_stack

        left = self._card(left_stack, "settings_title", expand=False)
        left.pack(fill="x", pady=(0, 9))
        self.settings_02_card = left
        body = left._body
        # Keep the two primary fields on one compact line so the result and
        # activity panels remain visible in the standard window height.
        primary_row = tk.Frame(body, bg=PANEL)
        primary_row.pack(fill="x")
        length_cell = tk.Frame(primary_row, bg=PANEL)
        length_cell.pack(side="left", fill="x", padx=(0, 16))
        length_label = self._label(length_cell, "length")
        length_label.pack(side="left")
        self.length_spin = ttk.Spinbox(
            length_cell, from_=10, to=100, width=6,
            textvariable=self.length_var, justify="center",
        )
        self.length_spin.pack(side="left", padx=(7, 0), ipady=1)
        HoverTooltip(length_label, lambda: self.t("length_hint"))

        name_cell = tk.Frame(primary_row, bg=PANEL)
        name_cell.pack(side="left", fill="x", expand=True)
        self._label(name_cell, "blueprint_name").pack(side="left", padx=(0, 8))
        self.name_entry = ttk.Entry(name_cell, textvariable=self.name_var)
        self.name_entry.pack(side="left", fill="x", expand=True, ipady=1)

        # Advanced size controls are part of section 02.  All three scale axes
        # and the width-axis offset share one compact row.
        advanced_inner = tk.Frame(body, bg=PANEL)
        advanced_inner.pack(fill="x", pady=(10, 0))
        self._label(advanced_inner, "advanced_section", "Section.TLabel").pack(anchor="w", pady=(0, 4))

        scale_row = tk.Frame(advanced_inner, bg=PANEL)
        scale_row.pack(fill="x")
        self.scale_vars = {"x": self.scale_x_var, "y": self.scale_y_var, "z": self.scale_z_var}
        self.scale_tooltips = []
        for axis, key, tip_key in (("x", "scale_x", "scale_x_tip"),
                                   ("y", "scale_y", "scale_y_tip"),
                                   ("z", "scale_z", "scale_z_tip")):
            cell = tk.Frame(scale_row, bg=PANEL)
            cell.pack(side="left", fill="x", expand=True, padx=(0, 4))
            label = self._label(cell, key)
            label.pack(side="left")
            spin = ttk.Spinbox(cell, from_=10, to=500, increment=5, width=5,
                               textvariable=self.scale_vars[axis], justify="center")
            spin.pack(side="left", padx=(4, 1), ipady=1)
            ttk.Label(cell, text="%", style="Muted.TLabel").pack(side="left")
            HoverTooltip(label, lambda k=tip_key: self.t(k))

        # Keep the full two-line Width-axis alignment shift label beside Scale X/Y/Z.
        shift_cell = tk.Frame(scale_row, bg=PANEL)
        shift_cell.pack(side="left", fill="x", expand=True, padx=(4, 0))
        shift_label = self._label(shift_cell, "x_shift")
        shift_label.pack(side="left")
        self.shift_entry = ttk.Entry(shift_cell, textvariable=self.shift_var, width=8)
        self.shift_entry.pack(side="left", padx=(6, 0), ipady=1)
        HoverTooltip(shift_label, lambda: self.t("x_shift_hint"))

        # Rotation title, axis controls and reset share a single row.
        rotation_row = tk.Frame(advanced_inner, bg=PANEL)
        rotation_row.pack(fill="x", pady=(9, 0))
        self._label(rotation_row, "rotation_title", "Section.TLabel").pack(side="left", padx=(0, 9))
        self.rotation_value_labels = {}
        for axis, variable in (("X", self.rotation_x_var), ("Y", self.rotation_y_var), ("Z", self.rotation_z_var)):
            group = tk.Frame(rotation_row, bg=PANEL)
            group.pack(side="left", fill="x", expand=True, padx=(0, 4))
            axis_label = tk.Label(group, text=axis, bg=PANEL, fg=ACCENT, width=1,
                                  font=("Segoe UI Semibold", 9), cursor="question_arrow")
            axis_label.pack(side="left")
            HoverTooltip(axis_label, lambda k=f"rotation_{axis.lower()}_tip": self.t(k))
            value_label = tk.Label(group, text=f"{int(variable.get()) % 360}°", bg=PANEL, fg=TEXT,
                                   width=4, font=("Segoe UI Semibold", 8))
            value_label.pack(side="left", padx=(2, 3))
            self.rotation_value_labels[axis] = value_label
            ttk.Button(group, text="−90", width=4, style="Rotation.TButton",
                       command=lambda v=variable: self._rotate_input(v, 90)).pack(side="left", padx=(0, 2))
            ttk.Button(group, text="+90", width=4, style="Rotation.TButton",
                       command=lambda v=variable: self._rotate_input(v, -90)).pack(side="left")
        ttk.Button(rotation_row, text=self.t("rotation_reset"), style="Rotation.TButton",
                   command=self.reset_input_rotation).pack(side="right", padx=(3, 0))

        right = self._card(left_stack, "output_title", expand=False)
        right.pack(fill="x")
        self.settings_03_card = right
        out_body = right._body
        self._label(out_body, "output_folder").pack(anchor="w", pady=(0, 5))
        out_row = tk.Frame(out_body, bg=PANEL)
        out_row.pack(fill="x")
        self.output_entry = ttk.Entry(out_row, textvariable=self.output_var)
        self.output_entry.pack(side="left", fill="x", expand=True, ipady=3)
        self._button(out_row, "choose_folder", self.choose_output).pack(side="left", padx=(8, 0))
        self._label(out_body, "output_hint", "Muted.TLabel", wraplength=600).pack(anchor="w", pady=(4, 6))
        self._label(out_body, "optional_files", "Section.TLabel").pack(anchor="w", pady=(1, 3))
        self.preview_check = ttk.Checkbutton(out_body, variable=self.preview_var)
        self.preview_check.pack(anchor="w", pady=0)
        extra_checks = tk.Frame(out_body, bg=PANEL)
        extra_checks.pack(fill="x")
        self.report_check = ttk.Checkbutton(extra_checks, variable=self.report_var)
        self.blocklist_check = ttk.Checkbutton(extra_checks, variable=self.blocklist_var)
        self._bind_text(self.preview_check, "preview_check")
        self._bind_text(self.report_check, "report_check")
        self._bind_text(self.blocklist_check, "blocklist_check")
        self.report_check.pack(side="left", anchor="w", pady=0)
        self.blocklist_check.pack(side="left", anchor="w", padx=(16, 0), pady=0)

        preview_card = self._card(settings, "preview_panel_title", expand=False)
        preview_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.preview_card = preview_card
        self.preview_toggle_check = ttk.Checkbutton(
            preview_card._head, text=self.t("preview_toggle"), variable=self.preview_enabled_var,
            command=self._on_preview_toggle, style="Panel.TCheckbutton",
        )
        self._bind_text(self.preview_toggle_check, "preview_toggle")
        self.preview_toggle_check.pack(side="right", padx=(8, 0))
        preview_card._body.pack_configure(fill="both", expand=True)
        self.preview_layout = tk.Frame(preview_card._body, bg=PANEL)
        self.preview_layout.pack(fill="both", expand=True)

        # Vertical preview controls sit to the left of the square image.
        self.preview_controls = tk.Frame(self.preview_layout, bg=PANEL, width=142)
        self.preview_controls.pack(side="left", fill="y", padx=(0, 8))
        self.preview_controls.pack_propagate(False)
        self.preview_stl_tab_btn = self._button(
            self.preview_controls, "preview_stl_tab",
            lambda: self.show_embedded_preview("stl", enable_if_disabled=True), style="PreviewTabSelected.TButton", width=12,
        )
        self.preview_stl_tab_btn.pack(fill="x", pady=(0, 2))
        self.preview_bp_tab_btn = self._button(
            self.preview_controls, "preview_bp_tab",
            lambda: self.show_embedded_preview("blueprint", enable_if_disabled=True), state="disabled", width=12,
            style="PreviewTab.TButton",
        )
        self.preview_bp_tab_btn.pack(fill="x", pady=(0, 4))
        self._label(self.preview_controls, "preview_zoom", "PreviewMuted.TLabel").pack(anchor="center", pady=0)
        self.preview_zoom_slider = tk.Scale(
            self.preview_controls, from_=300, to=100, resolution=25, tickinterval=25,
            orient="vertical", variable=self.preview_zoom_var,
            command=self._on_zoom_slider, showvalue=False,
            bg=PANEL, fg=TEXT, troughcolor="#243b55", activebackground=ACCENT,
            highlightthickness=0, bd=0, sliderlength=14, width=12, length=195,
        )
        # Keep the same 100–300% range and 25% increments, with a longer
        # but still slim slider for easier reading and finer placement.
        self.preview_zoom_slider.pack(anchor="center", pady=0)
        axis_legend = tk.Frame(self.preview_controls, bg=PANEL)
        axis_legend.pack(fill="x", pady=(5, 0))
        self.preview_dimension_vars = {
            "x": tk.StringVar(value="—"),
            "y": tk.StringVar(value="—"),
            "z": tk.StringVar(value="—"),
        }
        for axis, axis_key in (("x", "preview_axis_x"), ("y", "preview_axis_y"), ("z", "preview_axis_z")):
            axis_row = tk.Frame(axis_legend, bg=PANEL)
            axis_row.pack(fill="x", pady=1)
            self._label(axis_row, axis_key, "PreviewMuted.TLabel").pack(side="left", anchor="w")
            value_label = tk.Label(
                axis_row, textvariable=self.preview_dimension_vars[axis],
                bg=PANEL, fg=ACCENT, anchor="e", width=5,
                font=("Segoe UI Semibold", 9),
            )
            value_label.pack(side="right", anchor="e")
            HoverTooltip(value_label, lambda: self.t("dimensions_estimate_hint"))

        self.preview_stage = tk.Frame(self.preview_layout, bg=PANEL)
        self.preview_stage.pack(side="left", fill="both", expand=True)
        self.preview_square_area = tk.Frame(self.preview_stage, bg=PANEL)
        self.preview_square_area.pack(fill="both", expand=True)
        self.preview_image_host = tk.Frame(
            self.preview_square_area, bg="#07101d",
            highlightbackground=BORDER, highlightthickness=1,
        )
        self.preview_image_label = tk.Label(
            self.preview_image_host, text=self.t("preview_select_stl"),
            bg="#07101d", fg=MUTED, justify="center",
            font=("Segoe UI", 10), wraplength=560, anchor="center",
        )
        self.preview_image_label.place(relx=0.5, rely=0.5, anchor="center")
        self.preview_square_area.bind("<Configure>", self._layout_preview_square)
        self._apply_preview_visibility(initial=True)

        self.action_frame = tk.Frame(outer, bg=BG)
        self.action_frame.pack(fill="x", pady=(4, 4))
        self.convert_btn = self._button(self.action_frame, "convert", self.start_conversion, style="Accent.TButton", state="disabled")
        self.convert_btn.pack(side="left")
        self.download_setup_btn = ttk.Button(
            self.action_frame, text=self.t("download_setup"), style="Download.TButton",
            command=self._request_environment_setup,
        )
        self._bind_text(self.download_setup_btn, "download_setup")
        HoverTooltip(self.download_setup_btn, lambda: self.t("download_setup_tip"))
        # Hidden until the read-only local environment check finds missing components.
        self.download_setup_btn.pack_forget()
        self.status_label = tk.Label(
            self.action_frame, textvariable=self.status_var, bg=BG, fg=MUTED,
            font=("Segoe UI", 9), justify="left", anchor="w", wraplength=860,
        )
        self.status_label.pack(side="left", fill="x", expand=True, padx=15)
        progress_row = tk.Frame(outer, bg=BG)
        progress_row.pack(fill="x", pady=(0, 6))
        self.progress = ttk.Progressbar(progress_row, mode="determinate", maximum=100, value=0, style="Horizontal.TProgressbar")
        self.progress.pack(side="left", fill="x", expand=True)
        self.progress_text = tk.Label(progress_row, text="0%", bg=BG, fg=MUTED, font=("Segoe UI Semibold", 9), width=7, anchor="e")
        self.progress_text.pack(side="left", padx=(8, 0))

        # Results and activity share one horizontal row, keeping both visible
        # without requiring the user to scroll on the standard desktop layout.
        bottom_row = tk.Frame(outer, bg=BG)
        bottom_row.pack(fill="both", expand=True, pady=(5, 0))
        bottom_row.grid_columnconfigure(0, weight=1, uniform="bottom")
        bottom_row.grid_columnconfigure(1, weight=1, uniform="bottom")
        bottom_row.grid_rowconfigure(0, weight=1)

        self.result_card = self._card(bottom_row, "result_title", expand=False)
        self.result_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        result_body = self.result_card._body
        self.result_text = tk.Label(result_body, text=self.t("result_empty"), bg=PANEL, fg=MUTED,
                                     anchor="w", justify="left", wraplength=620)
        self.result_text.pack(fill="x")
        result_buttons = tk.Frame(result_body, bg=PANEL)
        result_buttons.pack(fill="x", pady=(5, 0))
        result_button_specs = [
            ("open_folder", self.open_output, "open_folder_btn", "disabled"),
            ("open_blueprints_folder", self.open_blueprints_folder, "open_blueprints_folder_btn", "normal"),
            ("preview_blueprint", self.open_blueprint_preview, "preview_blueprint_btn", "disabled"),
            ("open_preview", lambda: self.open_result_file("preview3d"), "open_preview_btn", "disabled"),
            ("open_report", lambda: self.open_result_file("report"), "open_report_btn", "disabled"),
            ("open_blocklist", lambda: self.open_result_file("blocklist"), "open_blocklist_btn", "disabled"),
        ]
        for col in range(3):
            result_buttons.grid_columnconfigure(col, weight=1, uniform="result_buttons")
        for index, (key, command, attr, state) in enumerate(result_button_specs):
            btn = self._button(result_buttons, key, command, state=state)
            setattr(self, attr, btn)
            btn.grid(row=index // 3, column=index % 3, sticky="ew", padx=2, pady=2)

        self.activity_card = tk.Frame(bottom_row, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        self.activity_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        log_head = tk.Frame(self.activity_card, bg=PANEL)
        log_head.pack(fill="x", padx=12, pady=(7, 3))
        self._label(log_head, "activity", "Section.TLabel").pack(side="left")
        self._button(log_head, "clear_log", self.clear_log).pack(side="right")
        log_frame = tk.Frame(self.activity_card, bg="#07101d", highlightbackground=BORDER, highlightthickness=1)
        log_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        self.log = tk.Text(log_frame, height=4, bg="#07101d", fg="#b8c9dc", insertbackground=TEXT,
                           relief="flat", wrap="word", padx=10, pady=6, font=("Consolas", 9), state="disabled")
        self.log.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(log_frame, command=self.log.yview)
        scroll.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scroll.set)

        footer = tk.Frame(outer, bg=BG)
        footer.pack(fill="x", pady=(5, 0))
        self._label(footer, "footer_local", "SmallMuted.TLabel").pack(side="left")
        self._label(footer, "footer_version", "SmallMuted.TLabel").pack(side="right")
        self.root.after_idle(self._update_scrollbar_visibility)

    def _on_content_outer_configure(self, _event=None):
        try:
            bounds = self.content_canvas.bbox("all")
            if bounds:
                self.content_canvas.configure(scrollregion=bounds)
        except tk.TclError:
            pass
        self._schedule_scrollbar_visibility_check()

    def _on_content_canvas_configure(self, event):
        try:
            self.content_canvas.itemconfigure(self.content_window, width=event.width)
        except tk.TclError:
            pass
        self._schedule_scrollbar_visibility_check()

    def _schedule_scrollbar_visibility_check(self):
        if self._scrollbar_check_pending is None:
            self._scrollbar_check_pending = self.root.after_idle(self._update_scrollbar_visibility)

    def _update_scrollbar_visibility(self):
        self._scrollbar_check_pending = None
        try:
            self.content_canvas.update_idletasks()
            bounds = self.content_canvas.bbox("all")
            if not bounds:
                return
            self.content_canvas.configure(scrollregion=bounds)
            content_height = bounds[3] - bounds[1]
            viewport_height = self.content_canvas.winfo_height()
            needs_scroll = content_height > viewport_height + 3
            if needs_scroll and not self._content_scrollbar_visible:
                self.content_scrollbar.pack(side="right", fill="y")
                self._content_scrollbar_visible = True
            elif not needs_scroll and self._content_scrollbar_visible:
                self.content_scrollbar.pack_forget()
                self._content_scrollbar_visible = False
            if not needs_scroll:
                self.content_canvas.yview_moveto(0.0)
        except tk.TclError:
            pass

    def _cancel_embedded_preview_render(self):
        """Cancel pending/active static preview work and release cached images."""
        self.embedded_preview_generation += 1
        if self.embedded_preview_pending is not None:
            try:
                self.root.after_cancel(self.embedded_preview_pending)
            except tk.TclError:
                pass
            self.embedded_preview_pending = None
        if self.embedded_preview_process is not None:
            proc = self.embedded_preview_process["process"]
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=1.0)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
            self.embedded_preview_process = None
        self.embedded_preview_photo = None
        self.embedded_preview_source_image = None
        if hasattr(self, "preview_image_label"):
            self.preview_image_label.configure(image="", text="")

    def _apply_preview_visibility(self, initial: bool = False, schedule_render: bool = True):
        """Keep the preview panel visible; toggle only the expensive renderer."""
        if not hasattr(self, "preview_card"):
            return

        # Layout is stable in both states: settings (02/03) and preview each
        # occupy half of the available width.
        self.settings_left_stack.grid_configure(columnspan=1)
        self.settings_grid.grid_columnconfigure(0, weight=1, minsize=520, uniform="main_columns")
        self.settings_grid.grid_columnconfigure(1, weight=1, minsize=520, uniform="main_columns")
        self.preview_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        if self.preview_enabled_var.get():
            if not initial and schedule_render:
                self.root.after_idle(lambda: self._schedule_embedded_preview(delay_ms=80))
        else:
            self._cancel_embedded_preview_render()
            self._set_embedded_preview_message(self.t("preview_disabled"))

        if not initial:
            self._save_settings()
        self.settings_grid.update_idletasks()

    def _on_preview_toggle(self):
        enabled = bool(self.preview_enabled_var.get())
        self._apply_preview_visibility()
        if enabled:
            self._append_log(self.t("preview_loading"))
        else:
            self._append_log(self.t("preview_disabled"))

    def _on_mousewheel(self, event):
        try:
            if self.content_canvas.winfo_exists():
                self.content_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except (tk.TclError, AttributeError):
            pass

    def _card(self, parent, title_key, expand=True):
        frame = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        if expand:
            frame.pack(fill="x", pady=(0, 0))
        head = tk.Frame(frame, bg=PANEL)
        head.pack(fill="x", padx=12, pady=(7, 1))
        title = ttk.Label(head, text=self.t(title_key), style="Section.TLabel")
        self._bind_text(title, title_key)
        title.pack(side="left", anchor="w")
        frame._head = head
        frame._title = title
        frame._body = tk.Frame(frame, bg=PANEL)
        frame._body.pack(fill="x", padx=12, pady=(5, 7))
        return frame

    def _card_title(self, parent, title_key):
        card = self._card(parent, title_key, expand=True)
        self._last_card_body = card._body

    def _refresh_language(self):
        self.root.title(self.t("window_title"))
        for widget, key in self.text_bindings:
            try:
                widget.configure(text=self.t(key))
            except tk.TclError:
                pass
        self.language_var.set("English" if self.language == "en" else "Deutsch")
        if hasattr(self, "language_button"):
            self.language_button.configure(text=self.language_var.get())
        if self.status_key == "install_progress" and self.status_extra is not None:
            text = self.t("install_progress").format(percent=self.status_extra)
            self.status_var.set(text)
        else:
            self.status_var.set(self.t(self.status_key))
        if not self.busy and self.last_result is None:
            self.result_text.configure(text=self.t("result_empty"))
        if hasattr(self, "preview_image_label") and not self.preview_enabled_var.get():
            self._set_embedded_preview_message(self.t("preview_disabled"))
        if hasattr(self, "preview_dimension_vars"):
            if self.dimension_estimate_data:
                self._render_dimensions_estimate()
            else:
                self.dimensions_estimate_var.set(self.t("dimensions_estimate_waiting"))
                self._set_preview_dimension_values("—")

    def _select_language(self, language: str):
        self.language = "de" if language == "de" else "en"
        self._save_settings()
        self._refresh_language()
        if hasattr(self, "preview_image_label") and self.preview_enabled_var.get():
            self._schedule_embedded_preview(delay_ms=80)
        if hasattr(self, "preview_dimension_vars"):
            self._render_dimensions_estimate()
        self._append_log(self.t("language_saved"))

    def _accept_startup_argument(self):
        if len(sys.argv) > 1:
            candidate = Path(sys.argv[1].strip('"')).expanduser()
            if candidate.exists() and candidate.suffix.lower() == ".stl":
                self.stl_var.set(str(candidate))

    def _append_log(self, text: str):
        self.log.configure(state="normal")
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def choose_stl(self):
        filename = filedialog.askopenfilename(title=self.t("browse"), filetypes=[("STL mesh", "*.stl"), ("All files", "*.*")])
        if filename:
            self.stl_var.set(filename)
            if not self.name_var.get().strip():
                self.name_entry.delete(0, "end")
        self._update_ready_state()

    def _select_stl_preview_for_input_change(self):
        if not hasattr(self, "preview_stl_tab_btn"):
            return
        self.embedded_preview_mode = "stl"
        self.preview_stl_tab_btn.configure(style="PreviewTabSelected.TButton")
        self.preview_bp_tab_btn.configure(style="PreviewTab.TButton")

    def _on_inputs_changed(self, *_args):
        self._update_ready_state()
        self._select_stl_preview_for_input_change()
        self._schedule_embedded_preview()
        self._schedule_dimensions_estimate()

    def _on_preview_inputs_changed(self, *_args):
        self._update_rotation_display()
        self._select_stl_preview_for_input_change()
        self._schedule_embedded_preview()
        self._schedule_dimensions_estimate()

    def _set_preview_dimension_values(self, value: str):
        """Set the compact per-axis size values beside the preview legend."""
        for variable in getattr(self, "preview_dimension_vars", {}).values():
            variable.set(value)

    def _schedule_dimensions_estimate(self, delay_ms: int = 550):
        """Debounce an approximate size calculation using the exact preview transform pipeline."""
        if not hasattr(self, "preview_dimension_vars"):
            return
        self.dimension_estimate_generation += 1
        generation = self.dimension_estimate_generation

        if self.dimension_estimate_pending is not None:
            try:
                self.root.after_cancel(self.dimension_estimate_pending)
            except tk.TclError:
                pass
            self.dimension_estimate_pending = None

        # Stop an obsolete estimate if the user changes a setting while it runs.
        info = self.dimension_estimate_process
        if info is not None:
            proc = info["process"]
            if proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=0.35)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                try:
                    proc.communicate(timeout=0.25)
                except Exception:
                    pass
            self.dimension_estimate_process = None

        raw_stl = self.stl_var.get().strip().strip('"')
        try:
            stl = Path(raw_stl).expanduser().resolve()
            if not stl.is_file() or stl.suffix.lower() != ".stl":
                self.dimension_estimate_data = None
                self.dimensions_estimate_var.set(self.t("dimensions_estimate_waiting"))
                self._set_preview_dimension_values("—")
                return
            length = self._get_length()
            scales = self._get_scales()
            rotations = self._get_rotations()
        except Exception:
            self.dimension_estimate_data = None
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_waiting"))
            self._set_preview_dimension_values("—")
            return

        if not self.env_ready or not self.python_exe or not self.python_exe.is_file():
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_waiting"))
            self._set_preview_dimension_values("—")
            return

        self.dimensions_estimate_var.set(self.t("dimensions_estimate_busy"))
        self._set_preview_dimension_values("…")
        self.dimension_estimate_pending = self.root.after(
            delay_ms,
            lambda g=generation, p=stl, n=length, sc=scales, ro=rotations:
                self._start_dimensions_estimate(g, p, n, sc, ro),
        )

    def _start_dimensions_estimate(self, generation: int, stl: Path, length: int,
                                   scales: tuple[int, int, int], rotations: tuple[int, int, int]):
        self.dimension_estimate_pending = None
        if generation != self.dimension_estimate_generation:
            return
        if not self.python_exe or not self.python_exe.is_file() or not PREVIEW_TOOL.is_file():
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_unavailable"))
            self._set_preview_dimension_values("—")
            return

        cmd = [
            str(self.python_exe), str(PREVIEW_TOOL),
            "--mode", "estimate-dimensions", "--stl", str(stl),
            "--target-length", str(length),
            "--scale-x", str(scales[0]), "--scale-y", str(scales[1]), "--scale-z", str(scales[2]),
            "--rotate-x", str(rotations[0]), "--rotate-y", str(rotations[1]), "--rotate-z", str(rotations[2]),
        ]
        try:
            proc = subprocess.Popen(
                cmd, cwd=str(PROJECT_DIR), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self.dimension_estimate_process = {"process": proc, "generation": generation}
            self.root.after(120, self._poll_dimensions_estimate)
        except Exception:
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_unavailable"))
            self._set_preview_dimension_values("—")

    def _poll_dimensions_estimate(self):
        info = self.dimension_estimate_process
        if info is None:
            return
        proc = info["process"]
        if proc.poll() is None:
            self.root.after(120, self._poll_dimensions_estimate)
            return
        try:
            output, _ = proc.communicate()
        except Exception:
            output = ""
        self.dimension_estimate_process = None
        if info["generation"] != self.dimension_estimate_generation:
            return
        try:
            if proc.returncode != 0:
                raise ValueError(output[-1200:] or "Dimension helper failed")
            data = json.loads((output or "").strip())
            dims = data.get("dimensions_xyz_cells")
            if not isinstance(dims, list) or len(dims) != 3:
                raise ValueError("Invalid dimensions result")
            self.dimension_estimate_data = data
            self._render_dimensions_estimate()
        except Exception:
            self.dimension_estimate_data = None
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_unavailable"))
            self._set_preview_dimension_values("—")

    def _render_dimensions_estimate(self):
        data = self.dimension_estimate_data
        if not data:
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_waiting"))
            self._set_preview_dimension_values("—")
            return
        try:
            dims = [max(1, int(round(float(value)))) for value in data["dimensions_xyz_cells"]]
            self.dimensions_estimate_var.set(self.t("dimensions_estimate").format(
                width=dims[0], length=dims[1], height=dims[2]
            ))
            for axis, value in zip(("x", "y", "z"), dims):
                if axis in self.preview_dimension_vars:
                    self.preview_dimension_vars[axis].set(f"≈{value}")
        except (KeyError, TypeError, ValueError):
            self.dimensions_estimate_var.set(self.t("dimensions_estimate_unavailable"))
            self._set_preview_dimension_values("—")

    def _update_rotation_display(self):
        labels = getattr(self, "rotation_value_labels", {})
        for axis, variable in zip("XYZ", (self.rotation_x_var, self.rotation_y_var, self.rotation_z_var)):
            label = labels.get(axis)
            if label is not None:
                try:
                    label.configure(text=f"{int(variable.get()) % 360}°")
                except (ValueError, tk.TclError):
                    label.configure(text="—")

    def _rotate_input(self, variable: tk.StringVar, delta: int):
        try:
            current = int(variable.get()) % 360
        except (TypeError, ValueError):
            current = 0
        variable.set(str((current + delta) % 360))
        self._update_rotation_display()

    def reset_input_rotation(self):
        for variable in (self.rotation_x_var, self.rotation_y_var, self.rotation_z_var):
            variable.set("0")
        self._update_rotation_display()

    def _on_zoom_slider(self, value):
        try:
            zoom = int(round(float(value) / 25.0) * 25)
            zoom = max(100, min(300, zoom))
            self.preview_zoom_var.set(zoom)
        except (TypeError, ValueError):
            zoom = max(100, min(300, int(self.preview_zoom_var.get())))
        self._apply_preview_zoom()

    def _layout_preview_square(self, _event=None):
        if not hasattr(self, "preview_square_area"):
            return
        self.preview_square_area.update_idletasks()
        width = self.preview_square_area.winfo_width()
        height = self.preview_square_area.winfo_height()
        side = max(1, min(width, height))
        x = max(0, (width - side) // 2)
        y = max(0, (height - side) // 2)
        self.preview_image_host.place(x=x, y=y, width=side, height=side)
        if hasattr(self, "preview_image_label"):
            self.preview_image_label.configure(wraplength=max(160, side - 36))
        self._apply_preview_zoom()

    def _apply_preview_zoom(self):
        source = self.embedded_preview_source_image
        host = getattr(self, "preview_image_host", None)
        label = getattr(self, "preview_image_label", None)
        if source is None or host is None or label is None:
            return
        try:
            zoom = max(100, min(300, int(self.preview_zoom_var.get())))
            width = max(1, int(round(source.width * zoom / 100.0)))
            height = max(1, int(round(source.height * zoom / 100.0)))
            resampling = getattr(Image, "Resampling", Image).LANCZOS
            resized = source.resize((width, height), resampling)
            photo = ImageTk.PhotoImage(resized, master=self.root)
            self.embedded_preview_photo = photo
            label.configure(image=photo, text="")
            label.place(relx=0.5, rely=0.5, anchor="center")
        except tk.TclError as exc:
            self._set_embedded_preview_message(f"Preview zoom failed: {exc}", RED)

    def _set_embedded_preview_message(self, message: str, color=MUTED):
        if not hasattr(self, "preview_image_label"):
            return
        self.embedded_preview_photo = None
        self.embedded_preview_source_image = None
        self.preview_image_label.configure(image="", text=message, fg=color)

    def _schedule_embedded_preview(self, delay_ms: int = 650):
        if not hasattr(self, "preview_image_label") or not self.preview_enabled_var.get():
            return
        if self.embedded_preview_pending is not None:
            try:
                self.root.after_cancel(self.embedded_preview_pending)
            except tk.TclError:
                pass
            self.embedded_preview_pending = None
        self.embedded_preview_generation += 1
        generation = self.embedded_preview_generation
        process_info = self.embedded_preview_process
        if process_info is not None:
            proc = process_info["process"]
            if proc.poll() is None:
                try:
                    proc.terminate()
                except OSError:
                    pass
            self.embedded_preview_process = None
        self._set_embedded_preview_message(self.t("preview_loading"))
        self.embedded_preview_pending = self.root.after(
            delay_ms, lambda g=generation: self._start_embedded_preview_render(g)
        )

    def _start_embedded_preview_render(self, generation: int):
        self.embedded_preview_pending = None
        if generation != self.embedded_preview_generation or not self.preview_enabled_var.get():
            return
        if not self.python_exe or not self.python_exe.is_file() or not PREVIEW_TOOL.is_file():
            self._set_embedded_preview_message(self.t("preview_waiting"))
            return

        mode = self.embedded_preview_mode
        cmd = [str(self.python_exe), str(PREVIEW_TOOL)]
        if mode == "stl":
            raw_stl = self.stl_var.get().strip().strip('"')
            try:
                stl = Path(raw_stl).expanduser().resolve()
                if not stl.is_file() or stl.suffix.lower() != ".stl":
                    self._set_embedded_preview_message(self.t("preview_select_stl"))
                    return
                length = self._get_length()
                scales = self._get_scales()
                rotations = self._get_rotations()
            except Exception:
                self._set_embedded_preview_message(self.t("preview_invalid"))
                return
            cmd.extend([
                "--mode", "render-stl", "--stl", str(stl),
                "--target-length", str(length),
                "--scale-x", str(scales[0]), "--scale-y", str(scales[1]), "--scale-z", str(scales[2]),
                "--rotate-x", str(rotations[0]), "--rotate-y", str(rotations[1]), "--rotate-z", str(rotations[2]),
            ])
        else:
            bp = self.last_result.get("bp") if self.last_result else None
            if not bp or not Path(bp).is_file():
                detail = f"Blueprint preview file not found: {bp!r}"
                self._set_embedded_preview_message(self.t("preview_error").format(error=detail), RED)
                self._append_log(detail)
                return
            cmd.extend(["--mode", "render-blueprint", "--blueprint", str(Path(bp).resolve())])

        self.preview_square_area.update_idletasks()
        available_side = min(self.preview_square_area.winfo_width(), self.preview_square_area.winfo_height())
        # Render once at a square source resolution. The zoom slider only scales
        # this cached PNG in Tk and never invokes the 3D renderer again.
        render_size = max(180, min(900, available_side if available_side > 100 else 360))
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        image_path = APP_DATA_DIR / f"embedded_preview_{generation}.png"
        cmd.extend([
            "--output-image", str(image_path),
            "--render-width", str(render_size),
            "--render-height", str(render_size),
            "--language", self.language,
        ])
        try:
            proc = subprocess.Popen(
                cmd, cwd=str(PROJECT_DIR),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            self.embedded_preview_process = {
                "process": proc, "generation": generation,
                "image": image_path, "mode": mode,
            }
            self.root.after(120, self._poll_embedded_preview_render)
        except Exception as exc:
            self._set_embedded_preview_message(self.t("preview_error").format(error=exc), RED)

    def _poll_embedded_preview_render(self):
        info = self.embedded_preview_process
        if info is None:
            return
        proc = info["process"]
        if proc.poll() is None:
            self.root.after(120, self._poll_embedded_preview_render)
            return
        try:
            output, _ = proc.communicate()
        except Exception:
            output = ""
        self.embedded_preview_process = None
        generation = info["generation"]
        image_path = info["image"]
        mode = info["mode"]
        if generation != self.embedded_preview_generation or mode != self.embedded_preview_mode:
            try:
                image_path.unlink(missing_ok=True)
            except OSError:
                pass
            return
        if proc.returncode != 0 or not image_path.is_file():
            detail = (output or "No renderer output was returned.")[-1800:]
            self._set_embedded_preview_message(self.t("preview_error").format(error=detail), RED)
            return
        try:
            with Image.open(image_path) as source_image:
                self.embedded_preview_source_image = source_image.convert("RGBA")
            self._apply_preview_zoom()
        except Exception as exc:
            self._set_embedded_preview_message(self.t("preview_error").format(error=exc), RED)

    def show_embedded_preview(self, mode: str, enable_if_disabled: bool = False):
        """Select a preview mode; a direct tab click is explicit opt-in to rendering."""
        mode = "blueprint" if mode == "blueprint" else "stl"
        if mode == "blueprint":
            bp = self.last_result.get("bp") if self.last_result else None
            if not bp or not Path(bp).is_file():
                self.embedded_preview_mode = "blueprint"
                self._set_embedded_preview_message(self.t("file_missing_text"), RED)
                self._append_log("Blueprint tab selected, but no readable BP result is available.")
                return
        self.embedded_preview_mode = mode
        self.preview_stl_tab_btn.configure(style="PreviewTabSelected.TButton" if mode == "stl" else "PreviewTab.TButton")
        self.preview_bp_tab_btn.configure(
            style="PreviewTabSelected.TButton" if mode == "blueprint" else "PreviewTab.TButton",
            state="normal" if self.last_result and self.last_result.get("bp") and Path(self.last_result["bp"]).is_file() else "disabled",
        )
        if not self.preview_enabled_var.get():
            if not enable_if_disabled:
                return
            # A direct click on STL/Blueprint is an explicit request to render.
            # Keep the panel in place but avoid scheduling an intermediate STL
            # request before the selected Blueprint mode is queued.
            self.preview_enabled_var.set(True)
            self._apply_preview_visibility(schedule_render=False)
        self._schedule_embedded_preview(delay_ms=100)

    def choose_output(self):
        folder = filedialog.askdirectory(title=self.t("choose_folder"), mustexist=False, initialdir=self.output_var.get() or str(OUTPUT_ROOT))
        if folder:
            self.output_var.set(folder)

    def _get_length(self) -> int:
        try:
            value = int(self.length_var.get().strip())
        except ValueError as exc:
            raise ValueError(self.t("length_int")) from exc
        if not 10 <= value <= 100:
            raise ValueError(self.t("length_range"))
        return value

    def _get_shift(self) -> str:
        raw = self.shift_var.get().strip().replace(",", ".")
        if raw.lower() == "auto":
            return "auto"
        try:
            value = float(raw)
            if not math.isfinite(value):
                raise ValueError
            return str(value)
        except ValueError as exc:
            raise ValueError(self.t("shift_number")) from exc

    def _get_scales(self) -> tuple[int, int, int]:
        values = []
        for var in (self.scale_x_var, self.scale_y_var, self.scale_z_var):
            try:
                value = int(var.get().strip())
            except (TypeError, ValueError) as exc:
                raise ValueError(self.t("scale_range")) from exc
            if not 10 <= value <= 500:
                raise ValueError(self.t("scale_range"))
            values.append(value)
        return tuple(values)

    def _get_rotations(self) -> tuple[int, int, int]:
        values = []
        for var in (self.rotation_x_var, self.rotation_y_var, self.rotation_z_var):
            try:
                value = int(var.get().strip())
            except (TypeError, ValueError) as exc:
                raise ValueError("Rotation values must be valid 90-degree steps.") from exc
            if value % 90:
                raise ValueError("Rotation values must be multiples of 90 degrees.")
            values.append(value % 360)
        return tuple(values)

    def _update_ready_state(self):
        raw_stl = self.stl_var.get().strip().strip('"')
        try:
            stl_path = Path(raw_stl).expanduser() if raw_stl else None
            stl_ok = bool(stl_path and stl_path.is_file() and stl_path.suffix.lower() == ".stl")
        except (OSError, ValueError):
            stl_ok = False
        try:
            length_ok = 10 <= int(self.length_var.get().strip()) <= 100
        except (TypeError, ValueError):
            length_ok = False
        editor_open = self.preview_process is not None
        enabled = self.env_ready and stl_ok and length_ok and not self.busy and not editor_open
        self.convert_btn.configure(state="normal" if enabled else "disabled")

    def _set_progress(self, percent: int, status_key: str | None = None, extra=None):
        percent = max(0, min(100, int(percent)))
        self.progress.configure(mode="determinate", value=percent)
        self.progress_text.configure(text=f"{percent}%")
        if status_key:
            self.status_key = status_key
            self.status_extra = extra
            if status_key == "install_progress":
                self.status_var.set(self.t(status_key).format(percent=extra if extra is not None else percent))
            else:
                self.status_var.set(self.t(status_key))

    def _show_download_setup_button(self):
        if not hasattr(self, "download_setup_btn"):
            return
        if not self.download_setup_btn.winfo_manager():
            self.download_setup_btn.pack(side="left", padx=(8, 10), before=self.status_label)
        self.download_setup_btn.configure(state="normal")

    def _hide_download_setup_button(self):
        if hasattr(self, "download_setup_btn"):
            self.download_setup_btn.pack_forget()

    def _start_environment_check(self):
        """Check only already-installed local components; never create or download at startup."""
        if not PROJECT_DIR.exists() or not CONVERTER.exists() or not REQUIREMENTS.exists():
            self.status_key = "status_setup_failed"
            self._refresh_language()
            self.status_label.configure(fg=RED)
            self._append_log(self.t("missing_project"))
            messagebox.showerror(self.t("setup_title"), self.t("missing_project"))
            return
        self.busy = True
        self._hide_download_setup_button()
        self._set_progress(2, "status_check_python")
        self.status_label.configure(fg=ACCENT)
        self._append_log(self.t("setup_progress"))
        self._append_log(self.t("install_percent_note"))
        self._append_log(self.t("startup_check_only_log"))
        self.worker = threading.Thread(target=self._check_existing_environment, daemon=True)
        self.worker.start()

    def _check_existing_environment(self):
        """Read-only environment probe. It does not create venvs or invoke pip."""
        try:
            if sys.version_info < (3, 11):
                raise RuntimeError(self.t("python_version").format(version=sys.version.split()[0]))
            candidates = [VENV_DIR / "Scripts" / "python.exe"]
            candidates.extend([
                APP_DIR / "Approximately_Up_Converter_Backup" / ".venv" / "Scripts" / "python.exe",
                APP_DIR.parent / "Approximately_Up_Local_Tool_Windows" / "Approximately_Up_Converter_Backup" / ".venv" / "Scripts" / "python.exe",
            ])
            seen = set()
            diagnostic = []
            for candidate in candidates:
                key = str(candidate.resolve())
                if key in seen:
                    continue
                seen.add(key)
                if not candidate.is_file():
                    continue
                result = subprocess.run(
                    [str(candidate), "-c", "import numpy, scipy, trimesh, matplotlib, PIL"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60,
                )
                if result.returncode == 0:
                    self.ui_queue.put(("env_ready", str(candidate)))
                    return
                diagnostic.append((result.stderr or result.stdout or "Required imports failed").strip()[-1000:])
            reason = diagnostic[-1] if diagnostic else "No existing private Python environment was found."
            self.ui_queue.put(("env_consent_required", reason))
        except Exception as exc:
            self.ui_queue.put(("env_error", str(exc)))

    def _request_environment_setup(self):
        """Start setup after the user's explicit click on the explanatory green button."""
        if self.busy:
            return
        # The adjacent status text describes every package and the fact that
        # clicking starts downloads/installation. The click itself is consent;
        # no second confirmation popup is shown.
        self._hide_download_setup_button()
        self.busy = True
        self._set_progress(3, "status_create_venv")
        self.status_label.configure(fg=ACCENT)
        self._append_log(self.t("setup_progress"))
        self._append_log(self.t("install_percent_note"))
        self._append_log(self.t("setup_consent_log"))
        self.worker = threading.Thread(target=self._prepare_environment, daemon=True)
        self.worker.start()

    def _prepare_environment(self):
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        startup_log = LOG_DIR / "startup.log"

        def log(message: str):
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{stamp}] {message}"
            try:
                with startup_log.open("a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
            except OSError:
                pass
            self.ui_queue.put(("log", message))

        def progress(percent: int, status_key: str, extra=None):
            self.ui_queue.put(("startup_progress", (percent, status_key, extra)))

        def run_import_check(python_exe: Path):
            result = subprocess.run(
                [str(python_exe), "-c", "import numpy, scipy, trimesh, matplotlib, PIL"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60,
            )
            return result.returncode == 0, (result.stderr or result.stdout or "").strip()

        try:
            base_python = console_python()
            log(self.t("checking_python_log"))
            if sys.version_info < (3, 11):
                raise RuntimeError(self.t("python_version").format(version=sys.version.split()[0]))
            progress(8, "status_check_python")

            py = VENV_DIR / "Scripts" / "python.exe"
            if not py.exists():
                # Reuse the previous GUI's environment when the 1.1.x folder is kept
                # beside this new package. This avoids reinstalling large wheels.
                legacy_candidates = [
                    APP_DIR / "Approximately_Up_Converter_Backup" / ".venv" / "Scripts" / "python.exe",
                    APP_DIR.parent / "Approximately_Up_Local_Tool_Windows" / "Approximately_Up_Converter_Backup" / ".venv" / "Scripts" / "python.exe",
                ]
                for legacy in legacy_candidates:
                    if legacy.is_file():
                        legacy_ok, _legacy_error = run_import_check(legacy)
                        if legacy_ok:
                            py = legacy
                            break
            if py.exists():
                progress(18, "status_check_libraries")
                log(self.t("venv_reuse_log"))
            else:
                progress(12, "status_create_venv")
                log(self.t("venv_create_log"))
                creation = subprocess.run(
                    [str(base_python), "-m", "venv", str(VENV_DIR)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=180,
                )
                if creation.returncode != 0:
                    raise RuntimeError(self.t("venv_failed").format(details=creation.stderr or creation.stdout))
                if not py.exists():
                    raise RuntimeError(self.t("venv_missing").format(path=py))
            self.python_exe = py

            progress(28, "status_check_libraries")
            ok, import_error = run_import_check(py)
            if not ok:
                log(self.t("libraries_missing"))
                if import_error:
                    log(import_error[-1200:])
                log(self.t("installing_detail"))
                log(self.t("pip_start_log"))
                env = os.environ.copy()
                env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
                env["PIP_NO_INPUT"] = "1"
                env["PYTHONUNBUFFERED"] = "1"
                command = [
                    str(py), "-m", "pip", "install", "--disable-pip-version-check",
                    "--prefer-binary", "--progress-bar", "off", "--timeout", "25", "--retries", "1",
                    "-r", str(REQUIREMENTS),
                ]
                process = subprocess.Popen(
                    command, cwd=str(PROJECT_DIR), env=env,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", bufsize=1,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                seen_packages = set()
                progress(32, "install_progress", 32)
                assert process.stdout is not None
                for output_line in process.stdout:
                    line = output_line.rstrip("\r\n")
                    if not line:
                        continue
                    log(self.t("pip_output_log").format(line=line))
                    match = re.match(r"Collecting\s+([A-Za-z0-9_.-]+)", line)
                    if match:
                        seen_packages.add(match.group(1).lower())
                        # pip doesn't disclose the final transitive dependency count.
                        estimate = min(88, 32 + len(seen_packages) * 5)
                        progress(estimate, "install_progress", estimate)
                    elif "Installing collected packages" in line:
                        progress(91, "install_progress", 91)
                return_code = process.wait(timeout=1200)
                if return_code != 0:
                    raise RuntimeError(self.t("install_failed").format(path=startup_log))
            else:
                progress(82, "status_verify_libraries")

            progress(95, "status_verify_libraries")
            ok, import_error = run_import_check(py)
            if not ok:
                raise RuntimeError(self.t("verify_failed").format(details=import_error[-2500:]))
            log(self.t("all_libraries_ready"))
            self.ui_queue.put(("env_ready", str(py)))
        except subprocess.TimeoutExpired as exc:
            try:
                if "process" in locals() and process.poll() is None:
                    process.kill()
            except Exception:
                pass
            self.ui_queue.put(("env_error", self.t("install_timeout").format(path=startup_log) + f"\n{exc}"))
        except Exception as exc:
            log(str(exc))
            self.ui_queue.put(("env_error", str(exc)))

    def open_stl_orientation_preview(self):
        if self.preview_process is not None:
            return
        try:
            stl = Path(self.stl_var.get().strip().strip('"')).expanduser().resolve()
            if not stl.is_file() or stl.suffix.lower() != ".stl":
                raise ValueError(self.t("missing_stl"))
            if not PREVIEW_TOOL.is_file():
                raise RuntimeError(self.t("preview_tool_missing"))
            length = self._get_length()
            scales = self._get_scales()
            rotations = self._get_rotations()
            if not self.python_exe or not self.python_exe.exists():
                raise RuntimeError(self.t("status_check_libraries"))
            self.preview_result_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                self.preview_result_path.unlink(missing_ok=True)
            except OSError:
                pass
            python_gui = self.python_exe
            if os.name == "nt":
                candidate = self.python_exe.with_name("pythonw.exe")
                if candidate.is_file():
                    python_gui = candidate
            cmd = [
                str(python_gui), str(PREVIEW_TOOL), "--mode", "stl", "--stl", str(stl),
                "--target-length", str(length), "--scale-x", str(scales[0]),
                "--scale-y", str(scales[1]), "--scale-z", str(scales[2]),
                "--rotate-x", str(rotations[0]), "--rotate-y", str(rotations[1]), "--rotate-z", str(rotations[2]),
                "--result-json", str(self.preview_result_path), "--language", self.language,
            ]
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self.preview_process = subprocess.Popen(cmd, cwd=str(PROJECT_DIR), creationflags=creationflags)
            self.status_var.set(self.t("status_preview_open"))
            self.status_label.configure(fg=ACCENT)
            self._append_log(self.t("preview_start_log"))
            self._update_ready_state()
            self.root.after(350, self._poll_stl_preview_process)
        except Exception as exc:
            messagebox.showerror(self.t("input_error_title"), str(exc))

    def _poll_stl_preview_process(self):
        proc = self.preview_process
        if proc is None:
            return
        if proc.poll() is None:
            self.root.after(350, self._poll_stl_preview_process)
            return
        self.preview_process = None
        applied = False
        if self.preview_result_path.is_file():
            try:
                result = json.loads(self.preview_result_path.read_text(encoding="utf-8"))
                if result.get("accepted"):
                    self.rotation_x_var.set(str(int(result.get("rotate_x", 0)) % 360))
                    self.rotation_y_var.set(str(int(result.get("rotate_y", 0)) % 360))
                    self.rotation_z_var.set(str(int(result.get("rotate_z", 0)) % 360))
                    self._save_settings()
                    applied = True
                    self._append_log(self.t("preview_apply_log").format(
                        x=self.rotation_x_var.get(), y=self.rotation_y_var.get(), z=self.rotation_z_var.get()))
                self.preview_result_path.unlink(missing_ok=True)
            except Exception as exc:
                self._append_log(f"Preview result could not be read: {exc}")
        self.status_key = "status_ready"
        self.status_var.set(self.t("status_ready"))
        self.status_label.configure(fg=GREEN)
        if applied:
            self._append_log(self.t("preview_applied"))
        else:
            self._append_log(self.t("preview_cancelled"))
        self._update_ready_state()

    def open_blueprint_preview(self):
        """Select and render the generated BP; the user action enables preview if needed."""
        self.show_embedded_preview("blueprint", enable_if_disabled=True)
        if self.embedded_preview_mode == "blueprint" and self.last_result and self.last_result.get("bp") and Path(self.last_result["bp"]).is_file():
            self._append_log(self.t("preview_loading"))

    def start_conversion(self):
        try:
            stl = Path(self.stl_var.get().strip().strip('"')).expanduser().resolve()
            if not stl.is_file():
                raise ValueError(self.t("missing_stl"))
            if stl.suffix.lower() != ".stl":
                raise ValueError(self.t("not_stl"))
            length = self._get_length()
            shift = self._get_shift()
            scale_x, scale_y, scale_z = self._get_scales()
            rotations = self._get_rotations()
            output_base = Path(self.output_var.get().strip()).expanduser() if self.output_var.get().strip() else OUTPUT_ROOT
            output_base = output_base.resolve()
            slug = safe_slug(stl.stem)
            run_output = output_base / f"{slug}_{length}"
            suffix = 2
            while run_output.exists():
                run_output = output_base / f"{slug}_{length}_{suffix:02d}"
                suffix += 1
            name = self.name_var.get().strip()
            if not CONVERTER.exists():
                raise RuntimeError(self.t("converter_missing"))
        except Exception as exc:
            messagebox.showerror(self.t("input_error_title"), str(exc))
            return

        self.last_result = None
        self.last_output = run_output
        self.busy = True
        self.convert_btn.configure(state="disabled")
        self.browse_btn.configure(state="disabled")
        self.status_key = "status_converting"
        self.status_extra = None
        self.status_var.set(self.t("status_converting"))
        self.status_label.configure(fg=ACCENT)
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        self.progress_text.configure(text="…")
        self.result_text.configure(text=self.t("conversion_running"), fg=MUTED)
        self.open_folder_btn.configure(state="disabled")
        self.preview_blueprint_btn.configure(state="disabled")
        self.open_blocklist_btn.configure(state="disabled")
        self.open_preview_btn.configure(state="disabled")
        self.open_report_btn.configure(state="disabled")
        self._append_log("─" * 68)
        self._append_log(f"STL: {stl}")
        self._append_log(f"Target length: {length} on longest post-rotation axis | Scale X/Y/Z: {scale_x}/{scale_y}/{scale_z}% | Rotation X/Y/Z: {rotations} | Width-axis alignment shift: {shift}")
        self._append_log(f"Output: {run_output}")
        self._append_log(self.t("conversion_start_log"))
        self.worker = threading.Thread(
            target=self._run_conversion,
            args=(stl, length, shift, (scale_x, scale_y, scale_z), rotations, run_output, name, self.language, self.preview_var.get(), self.report_var.get(), self.blocklist_var.get()),
            daemon=True,
        )
        self.worker.start()

    def _run_conversion(self, stl: Path, length: int, shift: str, scales: tuple[int, int, int], rotations: tuple[int, int, int], output: Path, name: str, language: str, previews: bool, report: bool, blocklist: bool):
        try:
            if not self.python_exe or not self.python_exe.exists():
                raise RuntimeError("Virtual environment Python executable is unavailable.")
            cmd = [
                str(self.python_exe), str(CONVERTER), str(stl),
                "--target-length", str(length),
                "--x-alignment-shift", str(shift),
                "--scale-x", str(scales[0]),
                "--scale-y", str(scales[1]),
                "--scale-z", str(scales[2]),
                "--rotate-x", str(rotations[0]),
                "--rotate-y", str(rotations[1]),
                "--rotate-z", str(rotations[2]),
                "--output-dir", str(output),
                "--language", language,
            ]
            if name:
                cmd.extend(["--name", name])
            if previews:
                cmd.append("--include-previews")
            if report:
                cmd.append("--include-report")
            if blocklist:
                cmd.append("--include-blocklist")
            proc = subprocess.Popen(
                cmd, cwd=str(PROJECT_DIR), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            captured = []
            assert proc.stdout is not None
            for line in proc.stdout:
                captured.append(line)
                self.ui_queue.put(("log", line.rstrip("\r\n")))
            code = proc.wait()
            output_text = "".join(captured)
            if code != 0:
                raise RuntimeError(f"Converter exit code {code}.\n\n{output_text[-7000:]}")
            try:
                result = json.loads(output_text.strip())
            except json.JSONDecodeError:
                result = None
            self.ui_queue.put(("conversion_done", {"output": str(output), "result": result, "log": output_text, "language": language}))
        except Exception as exc:
            self.ui_queue.put(("conversion_error", str(exc)))

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                elif kind == "startup_progress":
                    percent, status_key, extra = payload
                    self._set_progress(percent, status_key, extra)
                elif kind == "env_consent_required":
                    self.busy = False
                    self.env_ready = False
                    self.python_exe = None
                    self._set_progress(0, "setup_consent_required")
                    self.status_label.configure(fg=GREEN)
                    self._append_log(self.t("setup_consent_required"))
                    if payload:
                        self._append_log(str(payload))
                    self._show_download_setup_button()
                    self._update_ready_state()
                elif kind == "env_ready":
                    try:
                        env_python = Path(str(payload)) if payload else self.python_exe
                        if env_python is None or not env_python.is_file():
                            raise RuntimeError("The prepared virtual-environment Python executable could not be found.")
                        self.python_exe = env_python
                        load_pillow_from_environment(env_python)
                    except Exception as exc:
                        self.busy = False
                        self.env_ready = False
                        self.status_key = "status_setup_failed"
                        self.status_var.set(self.t(self.status_key))
                        self.status_label.configure(fg=RED)
                        self._append_log("Pillow GUI initialization failed: " + str(exc))
                        self._show_download_setup_button()
                        self._update_ready_state()
                        messagebox.showerror(self.t("setup_title"), self.t("setup_error") + "\n\n" + str(exc))
                        continue
                    self.env_ready = True
                    self.busy = False
                    self._hide_download_setup_button()
                    self._set_progress(100, "status_ready")
                    self.status_label.configure(fg=GREEN)
                    self._append_log(self.t("ready_log"))
                    self._update_ready_state()
                    if self.stl_var.get().strip():
                        self._schedule_embedded_preview(delay_ms=100)
                        self._schedule_dimensions_estimate(delay_ms=100)
                elif kind == "env_error":
                    self.busy = False
                    self.status_key = "status_setup_failed"
                    self.status_extra = None
                    self.status_var.set(self.t("status_setup_failed"))
                    self.status_label.configure(fg=RED)
                    self._append_log("ERROR: " + str(payload))
                    self._show_download_setup_button()
                    self._update_ready_state()
                    messagebox.showerror(self.t("setup_title"), self.t("setup_error") + "\n\n" + str(payload))
                elif kind == "conversion_done":
                    self.busy = False
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=100)
                    self.progress_text.configure(text="100%")
                    self.browse_btn.configure(state="normal")
                    self.last_output = Path(payload["output"])
                    self.last_result = payload.get("result") or {}
                    result = self.last_result
                    counts = result.get("blocks", {})
                    total = result.get("total_blocks", "?")
                    grid = result.get("grid", ["?", "?", "?"])
                    if len(grid) != 3:
                        grid = ["?", "?", "?"]
                    try:
                        summary = self.t("result_summary").format(
                            total=total, x=grid[0], y=grid[1], z=grid[2],
                            u=counts.get("1x1x1", 0), a=counts.get("2x1x1", 0), b=counts.get("2x2x1", 0), path=self.last_output,
                        )
                    except Exception:
                        summary = self.t("result_simple").format(path=self.last_output)
                    self.result_text.configure(text=summary, fg=GREEN)
                    self.status_key = "status_convert_done"
                    self.status_var.set(self.t(self.status_key))
                    self.status_label.configure(fg=GREEN)
                    self.open_folder_btn.configure(state="normal")
                    bp_available = bool(result.get("bp") and Path(result["bp"]).exists())
                    self.preview_blueprint_btn.configure(state="normal" if bp_available else "disabled")
                    self.preview_bp_tab_btn.configure(state="normal" if bp_available else "disabled")
                    self.open_blocklist_btn.configure(state="normal" if result.get("blocklist") and Path(result["blocklist"]).exists() else "disabled")
                    self.open_preview_btn.configure(state="normal" if result.get("preview3d") else "disabled")
                    self.open_report_btn.configure(state="normal" if result.get("report") else "disabled")
                    self._append_log(self.t("conversion_success_log"))
                    self._update_ready_state()
                    if bp_available:
                        self.show_embedded_preview("blueprint")
                elif kind == "conversion_error":
                    self.busy = False
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=0)
                    self.progress_text.configure(text="0%")
                    self.browse_btn.configure(state="normal")
                    self.status_key = "status_convert_failed"
                    self.status_var.set(self.t(self.status_key))
                    self.status_label.configure(fg=RED)
                    self.result_text.configure(text=self.t("conversion_error_text"), fg=RED)
                    self._append_log(self.t("conversion_failure_log").format(error=payload))
                    self._update_ready_state()
                    messagebox.showerror(self.t("conversion_error_title"), str(payload)[-5000:])
        except queue.Empty:
            pass
        self.root.after(100, self._poll_queue)

    def open_output(self):
        if self.last_output and self.last_output.exists():
            os.startfile(str(self.last_output))

    def open_blueprints_folder(self):
        """Open the game's local Blueprint library in Windows Explorer."""
        path = GAME_BLUEPRINTS_DIR
        try:
            # Create the expected directory if the game has not created it yet.
            # This keeps the button useful even before the first in-game save.
            path.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
            self._append_log(f"Opened game Blueprint folder: {path}")
        except Exception as exc:
            messagebox.showerror(
                self.t("file_missing_title"),
                self.t("blueprints_folder_error").format(path=path, details=exc),
            )

    def open_result_file(self, which: str):
        if not self.last_result or not self.last_output:
            return
        path = self.last_result.get(which)
        if path and Path(path).exists():
            os.startfile(str(path))
        else:
            messagebox.showinfo(self.t("file_missing_title"), self.t("file_missing_text"))

    def on_close(self):
        # Ask before cancelling any active preview/conversion work. If the user
        # chooses to keep the window open, all current activity remains intact.
        if self.busy:
            if not messagebox.askyesno(self.t("close_running_title"), self.t("close_running_text")):
                return
        if self.embedded_preview_pending is not None:
            try:
                self.root.after_cancel(self.embedded_preview_pending)
            except tk.TclError:
                pass
            self.embedded_preview_pending = None
        if self.embedded_preview_process is not None:
            proc = self.embedded_preview_process["process"]
            if proc.poll() is None:
                try:
                    proc.terminate()
                except OSError:
                    pass
            self.embedded_preview_process = None
        if self.dimension_estimate_pending is not None:
            try:
                self.root.after_cancel(self.dimension_estimate_pending)
            except tk.TclError:
                pass
            self.dimension_estimate_pending = None
        if self.dimension_estimate_process is not None:
            proc = self.dimension_estimate_process["process"]
            if proc.poll() is None:
                try:
                    proc.terminate()
                except OSError:
                    pass
            self.dimension_estimate_process = None
        if self.preview_process is not None and self.preview_process.poll() is None:
            try:
                self.preview_process.terminate()
            except Exception:
                pass
        self.root.destroy()


def main():
    if _TK_IMPORT_ERROR is not None:
        raise RuntimeError(
            "Tkinter/Tcl-Tk is missing from this Python installation. "
            "Reinstall Python 3.11+ and include the Tcl/Tk and IDLE feature. "
            f"Original import error: {_TK_IMPORT_ERROR}"
        ) from _TK_IMPORT_ERROR
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    ConverterApp(root)
    root.mainloop()


def _report_launch_failure() -> None:
    """Persist startup exceptions that would otherwise be hidden by pythonw.exe."""
    details = traceback.format_exc()
    log_path = APP_DIR / "converter_data" / "logs" / "launch_error.log"
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write("\n" + "=" * 72 + "\n")
            handle.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
            handle.write(details)
    except Exception:
        fallback = APP_DIR / "launch_error.log"
        try:
            fallback.write_text(details, encoding="utf-8")
            log_path = fallback
        except Exception:
            pass

    # tkinter may itself be unavailable. In that case the diagnostic log is
    # still written, and the companion .bat launcher displays the traceback.
    if messagebox is not None:
        try:
            messagebox.showerror(
                "Approximately Up Converter – Startup error",
                "The application could not start.\n\n"
                f"Details were written to:\n{log_path}\n\n"
                f"{details[-2500:]}"
            )
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except Exception:
        _report_launch_failure()
        if messagebox is None:
            print(traceback.format_exc(), file=sys.stderr)
