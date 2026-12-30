# -*- coding: utf-8 -*-
"""Interactive STL orientation/platform preview and generated BP viewer.

This helper is launched by converter_STL_to_Blueprint.pyw with the bundled
virtual-environment Python. It does not write preview images unless a user
explicitly exports them elsewhere (not currently exposed in the GUI).
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

BG = "#0b1220"
PANEL = "#121e30"
PANEL_ALT = "#18283d"
BORDER = "#263b55"
TEXT = "#e8f0fa"
MUTED = "#9fb0c5"
ACCENT = "#41b7e9"
GREEN = "#45c58a"
RED = "#ef7777"

UI = {
    "en": {
        "stl_title": "STL orientation · 100 × 100 × 100 build area",
        "bp_title": "Converted Blueprint preview · 100 × 100 × 100 build area",
        "rotate": "Rotate by 90°",
        "reset": "Reset rotation",
        "apply": "Apply orientation",
        "cancel": "Cancel",
        "close": "Close",
        "x": "X · Width",
        "y": "Y · Length",
        "z": "Z · Height",
        "target": "Target length",
        "current_rotation": "Current rotation",
        "dimensions": "Estimated size after scaling and target-length fitting",
        "axis_ok": "Target length is fitted to the longest axis: {axis}.",
        "axis_warn": "Target length follows the longest model axis after rotation and scaling.",
        "bounds_warn": "WARNING: The scaled model exceeds the 100-cell build area on at least one axis.",
        "watertight": "Watertight mesh; no voxel sealing needed.",
        "not_watertight": "Non-watertight mesh; narrow interior access gaps will be voxel-sealed.",
        "preview_error": "Could not preview the STL:\n{error}",
        "bp_error": "Could not read the generated Blueprint:\n{error}",
        "bp_summary": "{total} blocks · {cells} occupied cells · grid {x} × {y} × {z}",
        "block_counts": "1×1×1: {u}    2×1×1: {a}    2×2×1: {b}",
        "rotation_help": "Use the buttons for exact 90° steps. The camera view is fixed.",
        "model": "STL model",
        "build_area": "Build area: 100 × 100 × 100 cells",
        "front_label": "Front",
        "bp_model": "Blueprint blocks",
        "unknown_type": "Unsupported block signature: {sig}",
        "invalid_bp": "Invalid Blueprint file structure.",
        "applied": "Orientation saved. Return to the converter window.",
    },
    "de": {
        "stl_title": "STL-Ausrichtung · Baubereich 100 × 100 × 100",
        "bp_title": "Vorschau des Blueprints · Baubereich 100 × 100 × 100",
        "rotate": "Um 90° drehen",
        "reset": "Rotation zurücksetzen",
        "apply": "Ausrichtung übernehmen",
        "cancel": "Abbrechen",
        "close": "Schließen",
        "x": "X · Breite",
        "y": "Y · Länge",
        "z": "Z · Höhe",
        "target": "Ziellänge",
        "current_rotation": "Aktuelle Rotation",
        "dimensions": "Geschätzte Größe nach Skalierung und Ziellängen-Anpassung",
        "axis_ok": "Die Ziellänge wird auf die längste Achse angewendet: {axis}.",
        "axis_warn": "Die Ziellänge folgt nach Rotation und Skalierung der längsten Modellachse.",
        "bounds_warn": "WARNUNG: Das skalierte Modell überschreitet den 100-Zellen-Baubereich auf mindestens einer Achse.",
        "watertight": "Geschlossenes Mesh; keine voxelbasierte Abdichtung nötig.",
        "not_watertight": "Nicht geschlossenes Mesh; schmale Zugänge zum Inneren werden beim Voxelisieren versiegelt.",
        "preview_error": "STL-Vorschau nicht möglich:\n{error}",
        "bp_error": "Der erzeugte Blueprint konnte nicht gelesen werden:\n{error}",
        "bp_summary": "{total} Baublöcke · {cells} belegte Zellen · Raster {x} × {y} × {z}",
        "block_counts": "1×1×1: {u}    2×1×1: {a}    2×2×1: {b}",
        "rotation_help": "Mit den Schaltflächen in exakten 90°-Schritten drehen. Die Kameraperspektive bleibt fest.",
        "model": "STL-Modell",
        "build_area": "Baubereich: 100 × 100 × 100 Zellen",
        "front_label": "Vorne",
        "bp_model": "Blueprint-Baublöcke",
        "unknown_type": "Unbekannte Bauteilkennung: {sig}",
        "invalid_bp": "Ungültige Blueprint-Dateistruktur.",
        "applied": "Ausrichtung gespeichert. Zurück zum Converter.",
    },
}

TYPE_1 = bytes.fromhex("23372f57ef7420480100000000000000")
TYPE_21 = bytes.fromhex("d000f6459a6eba650100000000000000")
TYPE_22 = bytes.fromhex("a402a0d04566fe300100000000000000")
HEADER_LEN = 5044
RECORD_LEN = 48


def load_mesh(path: Path) -> trimesh.Trimesh:
    loaded = trimesh.load(str(path), force="mesh", process=True)
    if isinstance(loaded, trimesh.Scene):
        geometries = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh) and len(g.faces)]
        if not geometries:
            raise ValueError("The STL contains no triangle mesh.")
        loaded = trimesh.util.concatenate(geometries)
    if not isinstance(loaded, trimesh.Trimesh) or len(loaded.faces) == 0:
        raise ValueError("The STL contains no triangle mesh.")
    if not np.isfinite(loaded.vertices).all():
        raise ValueError("The STL contains non-finite vertex coordinates.")
    return loaded


def rotate_mesh(mesh: trimesh.Trimesh, rotation_xyz: tuple[int, int, int]) -> trimesh.Trimesh:
    result = mesh.copy()
    center = result.bounds.mean(axis=0)
    for angle, axis in zip(rotation_xyz, ([1, 0, 0], [0, 1, 0], [0, 0, 1])):
        angle = int(angle) % 360
        if angle:
            transform = trimesh.transformations.rotation_matrix(math.radians(angle), axis, point=center)
            result.apply_transform(transform)
    return result


def prepare_stl_preview(path: Path, target_length: int, scales: tuple[int, int, int], rotation: tuple[int, int, int]):
    mesh = rotate_mesh(load_mesh(path), rotation)
    center = mesh.bounds.mean(axis=0)
    factors = np.asarray(scales, dtype=float) / 100.0
    mesh.vertices = (mesh.vertices - center) * factors + center
    extents = mesh.extents.astype(float)
    longest_axis_after_rotation = int(np.argmax(extents))
    if extents[longest_axis_after_rotation] <= 0:
        raise ValueError("The model has no measurable extent.")
    pitch = extents[longest_axis_after_rotation] / float(target_length - 1)
    dims = extents / pitch + 1.0
    # Mirror the exporter's centering convention in the 100-cell build volume.
    origin = (100.0 - dims) / 2.0
    vertices = (mesh.vertices - mesh.bounds[0]) / pitch + origin
    return mesh, vertices, dims, pitch, longest_axis_after_rotation


def decode_blueprint(bp_path: Path):
    data = bp_path.read_bytes()
    if len(data) < HEADER_LEN or (len(data) - HEADER_LEN) % RECORD_LEN:
        raise ValueError("Invalid BP header or record alignment.")
    records = [data[i:i+RECORD_LEN] for i in range(HEADER_LEN, len(data), RECORD_LEN)]
    block_cells = []
    counts = {"1x1x1": 0, "2x1x1": 0, "2x2x1": 0}
    for index, record in enumerate(records):
        signature = record[:16]
        if signature not in (TYPE_1, TYPE_21, TYPE_22):
            raise ValueError(f"Unsupported block signature at record {index}: {signature.hex()}")
        packed = int.from_bytes(record[32:36], "little")
        x = (packed >> 2) & 0x1FF
        z = (packed >> 11) & 0x1FF
        yraw = (packed >> 20) & 0xFF
        orientation = (packed >> 28) & 0xF
        if signature == TYPE_1:
            kind = "1x1x1"; ycorr = 0; offsets = [(0,0,0)]
        elif signature == TYPE_21:
            kind = "2x1x1"; ycorr = 0
            offsets_by_orientation = {9: [(0,0,0),(1,0,0)], 6: [(0,0,0),(0,1,0)], 8: [(0,0,0),(0,0,1)]}
            if orientation not in offsets_by_orientation:
                raise ValueError(f"Unknown 2×1×1 orientation {orientation} at record {index}.")
            offsets = offsets_by_orientation[orientation]
        else:
            kind = "2x2x1"
            offsets_by_orientation = {
                6: (0, [(0,0,0),(1,0,0),(0,1,0),(1,1,0)]),
                8: (0, [(0,0,0),(1,0,0),(0,0,1),(1,0,1)]),
                1: (128, [(0,0,0),(0,1,0),(0,0,1),(0,1,1)]),
            }
            if orientation not in offsets_by_orientation:
                raise ValueError(f"Unknown 2×2×1 orientation {orientation} at record {index}.")
            ycorr, offsets = offsets_by_orientation[orientation]
        y = (yraw - 128 - ycorr) & 0xFF
        counts[kind] += 1
        cells = [(x+dx, y+dy, z+dz) for dx,dy,dz in offsets]
        block_cells.append((kind, cells))
    return block_cells, counts


def block_surface_faces(block_cells):
    # Build a voxel ownership map so hidden internal faces are omitted.
    owners = {}
    for kind, cells in block_cells:
        for cell in cells:
            if cell in owners:
                raise ValueError(f"Overlapping block footprints at cell {cell}.")
            owners[cell] = kind
    face_defs = [
        ((-1,0,0), [(0,0,0),(0,1,0),(0,1,1),(0,0,1)]),
        ((1,0,0), [(1,0,0),(1,0,1),(1,1,1),(1,1,0)]),
        ((0,-1,0), [(0,0,0),(0,0,1),(1,0,1),(1,0,0)]),
        ((0,1,0), [(0,1,0),(1,1,0),(1,1,1),(0,1,1)]),
        ((0,0,-1), [(0,0,0),(1,0,0),(1,1,0),(0,1,0)]),
        ((0,0,1), [(0,0,1),(0,1,1),(1,1,1),(1,0,1)]),
    ]
    faces_by_kind = {"1x1x1": [], "2x1x1": [], "2x2x1": []}
    for (x,y,z), kind in owners.items():
        for (dx,dy,dz), corners in face_defs:
            if (x+dx,y+dy,z+dz) in owners:
                continue
            faces_by_kind[kind].append([(x+cx,y+cy,z+cz) for cx,cy,cz in corners])
    return owners, faces_by_kind


def _preview_font(size: int):
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _project_3d(points: np.ndarray, target: np.ndarray, right: np.ndarray,
                up: np.ndarray, camera_dir: np.ndarray, scale: float,
                center_x: float, center_y: float):
    relative = np.asarray(points, dtype=float) - target
    x_view = relative @ right
    y_view = relative @ up
    depth = relative @ camera_dir
    screen = np.column_stack((center_x + x_view * scale, center_y - y_view * scale))
    return screen, depth


def _draw_projected_line(draw, points, fill, width=1, dash=None):
    points = [(int(round(x)), int(round(y))) for x, y in points]
    if dash is None or len(points) != 2:
        draw.line(points, fill=fill, width=width)
        return
    (x1, y1), (x2, y2) = points
    length = math.hypot(x2 - x1, y2 - y1)
    if length <= 0:
        return
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    position = 0.0
    while position < length:
        end = min(length, position + dash[0])
        draw.line(
            [(int(x1 + dx * position), int(y1 + dy * position)),
             (int(x1 + dx * end), int(y1 + dy * end))],
            fill=fill, width=width,
        )
        position += dash[0] + dash[1]


def _draw_floor_projection_guides(draw, lo, hi, target, right, up, camera_dir,
                                   scale, center_x, center_y,
                                   fill=(240,190,126,185), width=1, dash=(5,4)):
    """Draw the model's exact XY footprint projected onto the checkerboard floor.

    This is a planar footprint outline at build-floor Z=0, not four vertical
    drop-lines from the model. Its X/Y edges use the unexpanded model bounds,
    so the projection has exactly the same footprint size as the model box.
    """
    lo = np.asarray(lo, dtype=float)
    hi = np.asarray(hi, dtype=float)
    x0, x1 = sorted((float(np.clip(lo[0], 0.0, 100.0)),
                     float(np.clip(hi[0], 0.0, 100.0))))
    y0, y1 = sorted((float(np.clip(lo[1], 0.0, 100.0)),
                     float(np.clip(hi[1], 0.0, 100.0))))
    footprint = [
        [(x0, y0, 0.0), (x1, y0, 0.0)],
        [(x1, y0, 0.0), (x1, y1, 0.0)],
        [(x1, y1, 0.0), (x0, y1, 0.0)],
        [(x0, y1, 0.0), (x0, y0, 0.0)],
    ]
    for segment in footprint:
        projected, _ = _project_3d(
            np.asarray(segment, dtype=float), target, right, up,
            camera_dir, scale, center_x, center_y,
        )
        _draw_projected_line(draw, projected, fill, width=width, dash=dash)


def _draw_rear_wall_projection_guides(draw, lo, hi, target, right, up, camera_dir,
                                      scale, center_x, center_y,
                                      fill=(240,190,126,185), width=1, dash=(5,4)):
    """Project the model footprint onto both rear walls at its real Z bounds.

    The exact-size model bounding box is drawn separately around the model.
    These wall guides align their lower edge with the actual STL/BP lower Z
    bound (not the build floor) and do not alter the model bounding box.
    Rear reference walls are X=0 and Y=100 in the 100-cell build volume.
    """
    lo = np.asarray(lo, dtype=float)
    hi = np.asarray(hi, dtype=float)
    z_bottom = float(np.clip(lo[2], 0.0, 100.0))
    z_top = float(np.clip(hi[2], z_bottom, 100.0))
    y0, y1 = sorted((float(np.clip(lo[1], 0.0, 100.0)),
                     float(np.clip(hi[1], 0.0, 100.0))))
    x0, x1 = sorted((float(np.clip(lo[0], 0.0, 100.0)),
                     float(np.clip(hi[0], 0.0, 100.0))))

    # Rear/left wall at X=0: two projected vertical edges and their top edge.
    wall_x_points = [
        [(0.0, y0, z_bottom), (0.0, y0, z_top)],
        [(0.0, y1, z_bottom), (0.0, y1, z_top)],
        [(0.0, y0, z_top), (0.0, y1, z_top)],
        # Bottom edge aligns with the model's real lower Z bound.
        [(0.0, y0, z_bottom), (0.0, y1, z_bottom)],
    ]
    # Rear wall at Y=100: two projected vertical edges and their top edge.
    wall_y_points = [
        [(x0, 100.0, z_bottom), (x0, 100.0, z_top)],
        [(x1, 100.0, z_bottom), (x1, 100.0, z_top)],
        [(x0, 100.0, z_top), (x1, 100.0, z_top)],
        # Bottom edge aligns with the model's real lower Z bound.
        [(x0, 100.0, z_bottom), (x1, 100.0, z_bottom)],
    ]
    for segment in wall_x_points + wall_y_points:
        projected, _ = _project_3d(
            np.asarray(segment, dtype=float), target, right, up,
            camera_dir, scale, center_x, center_y,
        )
        _draw_projected_line(draw, projected, fill, width=width, dash=dash)



def _shade_face_colors(normals: np.ndarray, camera_dir: np.ndarray, alpha: int = 154):
    """Shade one translucent material by each face's angle to a fixed light."""
    normals = np.asarray(normals, dtype=float)
    lengths = np.linalg.norm(normals, axis=1)
    safe = np.zeros_like(normals)
    valid = lengths > 1e-12
    safe[valid] = normals[valid] / lengths[valid, None]
    # Use two-sided lighting because imported STL winding may be inconsistent.
    facing = safe @ camera_dir
    safe[facing < 0] *= -1.0
    light_dir = np.asarray([-0.38, -0.48, 0.79], dtype=float)
    light_dir /= np.linalg.norm(light_dir)
    diffuse = np.clip(safe @ light_dir, 0.0, 1.0)
    intensity = 0.52 + 0.48 * diffuse
    base = np.asarray([85.0, 174.0, 224.0], dtype=float)
    rgb = np.clip(np.round(intensity[:, None] * base[None, :]), 0, 255).astype(np.uint8)
    return [tuple(int(c) for c in row) + (int(alpha),) for row in rgb]


def render_static_preview(args):
    """Render a fixed-camera PNG for embedding in the converter's main window.

    A small orthographic painter is used here instead of Matplotlib's 3D polygon
    collection. It keeps every triangle/quad but avoids the very high memory and
    draw-time cost of sorting hundreds of thousands of STL triangles in mplot3d.
    """
    output_path = Path(args.output_image).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    width = max(480, min(1400, int(args.render_width)))
    height = max(360, min(1100, int(args.render_height)))

    # Fixed orthographic camera matching the orientation editor's default view.
    elevation = math.radians(25.0)
    azimuth = math.radians(-55.0)
    camera_dir = np.array([
        math.cos(elevation) * math.cos(azimuth),
        math.cos(elevation) * math.sin(azimuth),
        math.sin(elevation),
    ], dtype=float)
    look_dir = -camera_dir
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(look_dir, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, look_dir)
    up /= np.linalg.norm(up)
    target = np.array([50.0, 50.0, 50.0])

    corners = np.asarray([
        (0,0,0),(100,0,0),(100,100,0),(0,100,0),
        (0,0,100),(100,0,100),(100,100,100),(0,100,100),
    ], dtype=float)
    edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
    margin_x = 74
    margin_y = 48
    cview = np.column_stack(((corners - target) @ right, (corners - target) @ up))
    ranges = cview.max(axis=0) - cview.min(axis=0)
    scale = min((width - 2 * margin_x) / max(ranges[0], 1),
                (height - 2 * margin_y) / max(ranges[1], 1))
    center_x = width / 2.0
    center_y = height / 2.0
    cube_screen, _ = _project_3d(corners, target, right, up, camera_dir, scale, center_x, center_y)

    # Work in RGBA overlays so model translucency is composited cleanly.
    background = Image.new("RGBA", (width, height), BG)

    # A subtle 10-cell checkerboard is shared by the floor and the two rear
    # build-volume walls (X=0 and Y=100).  The rear walls are intentionally
    # painted before the model so they remain a spatial reference behind it.
    checker_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    checker_draw = ImageDraw.Draw(checker_layer)
    checker_colors = ((26, 49, 73, 92), (41, 66, 91, 92))
    def paint_checker_tile(points_3d, parity):
        projected, _ = _project_3d(
            np.asarray(points_3d, dtype=float), target, right, up,
            camera_dir, scale, center_x, center_y,
        )
        checker_draw.polygon(
            [(int(round(x)), int(round(y))) for x, y in projected],
            fill=checker_colors[parity & 1],
        )

    for ix in range(10):
        for iy in range(10):
            parity = ix + iy
            x0, x1 = ix * 10, (ix + 1) * 10
            y0, y1 = iy * 10, (iy + 1) * 10
            # Floor: Z=0.
            paint_checker_tile([(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)], parity)
            # Rear wall: X=0, tiled across Y (ix) and Z (iy).
            z0, z1 = iy * 10, (iy + 1) * 10
            paint_checker_tile([(0,y0,z0),(0,y1,z0),(0,y1,z1),(0,y0,z1)], parity)
            # Rear wall: Y=100, tiled across X (ix) and Z (iy).
            paint_checker_tile([(x0,100,z0),(x1,100,z0),(x1,100,z1),(x0,100,z1)], parity)
    background = Image.alpha_composite(background, checker_layer)

    grid_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    grid_draw = ImageDraw.Draw(grid_layer)
    grid_color = (64, 91, 119, 160)
    for value in range(0, 101, 10):
        for line_points in (
            [(value,0,0),(value,100,0)],
            [(0,value,0),(100,value,0)],
            # Grid lines on the two rear checkerboard walls.
            [(0,value,0),(0,value,100)],
            [(0,0,value),(0,100,value)],
            [(value,100,0),(value,100,100)],
            [(0,100,value),(100,100,value)],
        ):
            projected, _ = _project_3d(
                np.asarray(line_points, dtype=float), target, right, up,
                camera_dir, scale, center_x, center_y,
            )
            _draw_projected_line(grid_draw, projected, grid_color, width=1)
    background = Image.alpha_composite(background, grid_layer)

    outline_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    outline_draw = ImageDraw.Draw(outline_layer)
    for a, b in edges:
        _draw_projected_line(outline_draw, [cube_screen[a], cube_screen[b]], (106,139,170,190), width=2)
    background = Image.alpha_composite(background, outline_layer)

    # Draw the floor direction arrow along -Y (ship forward in the user's axis convention).
    arrow_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    arrow_draw = ImageDraw.Draw(arrow_layer)
    arrow_3d, _ = _project_3d(
        np.asarray([(7,24,0.5),(7,7,0.5)], dtype=float),
        target, right, up, camera_dir, scale, center_x, center_y,
    )
    start_pt = arrow_3d[0]
    end_pt = arrow_3d[1]
    _draw_projected_line(arrow_draw, arrow_3d, (240,170,75,255), width=3)
    vector = end_pt - start_pt
    norm = np.linalg.norm(vector) or 1.0
    unit = vector / norm
    perpendicular = np.array([-unit[1], unit[0]])
    head = [
        end_pt,
        end_pt - unit * 11 + perpendicular * 5,
        end_pt - unit * 11 - perpendicular * 5,
    ]
    arrow_draw.polygon([(int(x), int(y)) for x, y in head], fill=(240,170,75,255))
    arrow_font = _preview_font(max(10, int(width / 82)))
    arrow_draw.text((int(end_pt[0] + 4), int(end_pt[1] + 5)), UI[args.language]["front_label"],
                    fill=(240,194,122,255), font=arrow_font)
    background = Image.alpha_composite(background, arrow_layer)

    model_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    model_draw = ImageDraw.Draw(model_layer)
    model_alpha = 154

    if args.mode == "render-stl":
        mesh, vertices, _dims, _pitch, _longest = prepare_stl_preview(
            Path(args.stl),
            args.target_length,
            (args.scale_x, args.scale_y, args.scale_z),
            (args.rotate_x, args.rotate_y, args.rotate_z),
        )
        triangles = vertices[mesh.faces]
        screen_triangles, depths = _project_3d(
            triangles.reshape(-1, 3), target, right, up, camera_dir,
            scale, center_x, center_y,
        )
        screen_triangles = screen_triangles.reshape(-1, 3, 2)
        depth_by_face = depths.reshape(-1, 3).mean(axis=1)
        face_normals = np.cross(triangles[:,1] - triangles[:,0], triangles[:,2] - triangles[:,0])
        face_colors = _shade_face_colors(face_normals, camera_dir, alpha=model_alpha)
        # Far-to-near painter order; no polygon outlines. Face brightness is
        # determined by the angle between the triangle normal and fixed light.
        order = np.argsort(depth_by_face, kind="stable")
        for index in order:
            polygon = [(int(round(x)), int(round(y))) for x, y in screen_triangles[index]]
            model_draw.polygon(polygon, fill=face_colors[index])
        # The dashed wireframe is the exact STL bounding box: all 12 edges
        # use the real minimum and maximum XYZ coordinates of the transformed
        # mesh. Its XY footprint is projected onto the floor as a dashed
        # rectangle; no vertical corner drop-lines are drawn.
        lo = vertices.min(axis=0)
        hi = vertices.max(axis=0)
        model_corners = np.asarray([
            (lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),
            (lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2]),
        ],dtype=float)
        projected_bounds, _ = _project_3d(
            model_corners,target,right,up,camera_dir,scale,center_x,center_y
        )
        bound_layer = Image.new("RGBA", (width, height), (0,0,0,0))
        bound_draw = ImageDraw.Draw(bound_layer)
        bound_color = (166,217,243,190)
        for a,b in edges:
            _draw_projected_line(bound_draw,[projected_bounds[a],projected_bounds[b]],
                                 bound_color,width=1,dash=(5,4))
        _draw_floor_projection_guides(
            bound_draw, lo, hi, target, right, up, camera_dir,
            scale, center_x, center_y,
        )
        _draw_rear_wall_projection_guides(
            bound_draw, lo, hi, target, right, up, camera_dir,
            scale, center_x, center_y,
        )
        background = Image.alpha_composite(background, model_layer)
        background = Image.alpha_composite(background, bound_layer)
        title_text = "STL model" if args.language == "en" else "STL-Modell"
    else:
        block_cells, _counts = decode_blueprint(Path(args.blueprint))
        owners, faces_by_kind = block_surface_faces(block_cells)
        quads = [face for faces in faces_by_kind.values() for face in faces]
        if quads:
            faces_array = np.asarray(quads, dtype=float)
            screen_faces, depths = _project_3d(
                faces_array.reshape(-1,3),target,right,up,camera_dir,
                scale,center_x,center_y,
            )
            screen_faces=screen_faces.reshape(-1,4,2)
            depth_by_face=depths.reshape(-1,4).mean(axis=1)
            quad_normals=np.cross(faces_array[:,1]-faces_array[:,0],faces_array[:,2]-faces_array[:,0])
            face_colors=_shade_face_colors(quad_normals,camera_dir,alpha=model_alpha)
            order=np.argsort(depth_by_face,kind="stable")
            for index in order:
                polygon=[(int(round(x)),int(round(y))) for x,y in screen_faces[index]]
                model_draw.polygon(polygon,fill=face_colors[index])
        background = Image.alpha_composite(background,model_layer)

        # Apply the same dashed exact-size bounding box and projected floor
        # footprint to the decoded BP bounds as to the source STL.
        if owners:
            bp_coords = np.asarray(list(owners.keys()), dtype=float)
            bp_lo = bp_coords.min(axis=0)
            bp_hi = bp_coords.max(axis=0) + 1.0
            bp_corners = np.asarray([
                (bp_lo[0],bp_lo[1],bp_lo[2]),(bp_hi[0],bp_lo[1],bp_lo[2]),
                (bp_hi[0],bp_hi[1],bp_lo[2]),(bp_lo[0],bp_hi[1],bp_lo[2]),
                (bp_lo[0],bp_lo[1],bp_hi[2]),(bp_hi[0],bp_lo[1],bp_hi[2]),
                (bp_hi[0],bp_hi[1],bp_hi[2]),(bp_lo[0],bp_hi[1],bp_hi[2]),
            ],dtype=float)
            projected_bp_bounds, _ = _project_3d(
                bp_corners,target,right,up,camera_dir,scale,center_x,center_y
            )
            bp_bound_layer = Image.new("RGBA", (width, height), (0,0,0,0))
            bp_bound_draw = ImageDraw.Draw(bp_bound_layer)
            for a,b in edges:
                _draw_projected_line(bp_bound_draw,[projected_bp_bounds[a],projected_bp_bounds[b]],
                                     (166,217,243,190),width=1,dash=(5,4))
            _draw_floor_projection_guides(
                bp_bound_draw, bp_lo, bp_hi, target, right, up, camera_dir,
                scale, center_x, center_y,
            )
            _draw_rear_wall_projection_guides(
                bp_bound_draw, bp_lo, bp_hi, target, right, up, camera_dir,
                scale, center_x, center_y,
            )
            background = Image.alpha_composite(background,bp_bound_layer)
        title_text = "Blueprint" if args.language == "en" else "Blueprint"

    final = background.convert("RGB")
    draw = ImageDraw.Draw(final)
    title_font = _preview_font(max(12, int(width / 55)))
    label_font = _preview_font(max(10, int(width / 75)))
    small_font = _preview_font(max(9, int(width / 90)))
    draw.text((width // 2, 8), title_text, fill=(232,240,250), font=title_font, anchor="mt")

    # Tick labels are kept on one visible edge per axis; the origin is labelled once
    # to avoid the overlapping 0/25 labels common to three converging axes.
    x_axis_ticks = np.asarray([(value,0,0) for value in (0,25,50,75,100)], dtype=float)
    y_axis_ticks = np.asarray([(0,value,0) for value in (0,25,50,75,100)], dtype=float)
    z_axis_ticks = np.asarray([(0,0,value) for value in (0,25,50,75,100)], dtype=float)
    x_screen, _ = _project_3d(x_axis_ticks,target,right,up,camera_dir,scale,center_x,center_y)
    y_screen, _ = _project_3d(y_axis_ticks,target,right,up,camera_dir,scale,center_x,center_y)
    z_screen, _ = _project_3d(z_axis_ticks,target,right,up,camera_dir,scale,center_x,center_y)
    draw.text((int(x_screen[0,0]-15),int(x_screen[0,1]+10)),"0",
              fill=(159,176,197),font=small_font,anchor="mm")
    for idx, value in enumerate((25,50,75,100), start=1):
        draw.text((int(x_screen[idx,0]),int(x_screen[idx,1]+10)),str(value),
                  fill=(159,176,197),font=small_font,anchor="mt")
        draw.text((int(y_screen[idx,0]-14),int(y_screen[idx,1]+2)),str(value),
                  fill=(159,176,197),font=small_font,anchor="rm")
        draw.text((int(z_screen[idx,0]-13),int(z_screen[idx,1])),str(value),
                  fill=(159,176,197),font=small_font,anchor="rm")

    # Axis names are shown in the GUI beside the image, not over the model.

    final.save(output_path, format="PNG", optimize=False)
    return output_path


class PreviewApp:
    def __init__(self, root: tk.Tk, args):
        self.root = root
        self.args = args
        self.lang = args.language if args.language in UI else "en"
        self.t = UI[self.lang]
        self.mode = args.mode
        self.rotation = [args.rotate_x % 360, args.rotate_y % 360, args.rotate_z % 360]
        self.result_json = Path(args.result_json).resolve() if args.result_json else None
        self.root.title(self.t["stl_title"] if self.mode == "stl" else self.t["bp_title"])
        self.root.geometry("1280x900")
        self.root.minsize(1000, 720)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW", self.cancel)
        self.style = ttk.Style(self.root)
        try: self.style.theme_use("clam")
        except tk.TclError: pass
        self.style.configure("TFrame", background=BG)
        self.style.configure("TLabel", background=BG, foreground=TEXT)
        self.style.configure("Panel.TFrame", background=PANEL)
        self.style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        self.style.configure("Muted.TLabel", background=BG, foreground=MUTED)
        self.style.configure("TButton", padding=(10,7), background=PANEL_ALT, foreground=TEXT)
        self.style.map("TButton", background=[("active", BORDER)])
        self.style.configure("Rotation.TButton", padding=(9,7), background=PANEL_ALT,
                             foreground=TEXT, borderwidth=0, relief="flat",
                             font=("Segoe UI Semibold", 9))
        self.style.map("Rotation.TButton",
                       background=[("pressed", ACCENT_HOVER), ("active", ACCENT)],
                       foreground=[("pressed", "#071321"), ("active", "#071321")])

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=16, pady=(13,7))
        title = self.t["stl_title"] if self.mode == "stl" else self.t["bp_title"]
        tk.Label(header, text=title, bg=BG, fg=TEXT, font=("Segoe UI Semibold", 16)).pack(side="left")
        tk.Label(header, text=self.t["build_area"], bg=PANEL_ALT, fg=ACCENT, padx=10, pady=6,
                 font=("Segoe UI Semibold", 9)).pack(side="right")

        controls = tk.Frame(root, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        controls.pack(fill="x", padx=16, pady=(0,7))
        self.rotation_labels = {}
        if self.mode == "stl":
            for axis, idx in (("X",0),("Y",1),("Z",2)):
                group = tk.Frame(controls, bg=PANEL)
                group.pack(side="left", padx=(10,8), pady=8)
                axis_name = {"X": "Pitch", "Y": "Roll", "Z": "Yaw"}[axis]
                tk.Label(group, text=f"{axis} · {axis_name}", bg=PANEL, fg=ACCENT,
                         font=("Segoe UI Semibold", 9)).pack(side="left", padx=(0,6))
                ttk.Button(group, text="−90°", style="Rotation.TButton",
                           command=lambda i=idx: self.rotate_axis(i,-90)).pack(side="left", padx=2)
                ttk.Button(group, text="+90°", style="Rotation.TButton",
                           command=lambda i=idx: self.rotate_axis(i,90)).pack(side="left", padx=2)
                label = tk.Label(group, text=f"{self.rotation[idx]}°", bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 9), width=5)
                label.pack(side="left", padx=(5,0))
                self.rotation_labels[axis] = label
            ttk.Button(controls, text=self.t["reset"], style="Rotation.TButton", command=self.reset_rotation).pack(side="left", padx=10)
        else:
            self.rotation_labels = {}
            self.stats_label = tk.Label(controls, text="", bg=PANEL, fg=TEXT, font=("Segoe UI Semibold", 10), justify="left")
            self.stats_label.pack(side="left", padx=12, pady=9)

        self.help_label = tk.Label(root, text=self.t["rotation_help"] if self.mode == "stl" else "",
                                   bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w")
        if self.mode == "stl": self.help_label.pack(fill="x", padx=18, pady=(0,5))

        self.preview_image_host = tk.Frame(root, bg=BG)
        self.preview_image_host.pack(fill="both", expand=True, padx=12, pady=(0,0))
        self.preview_image_label = tk.Label(self.preview_image_host, bg=BG)
        self.preview_image_label.pack(expand=True)
        self.preview_photo = None
        self.render_path = Path(args.result_json).with_name("orientation_editor_preview.png") if args.result_json else (
            Path.cwd() / f"approximately_up_preview_{os.getpid()}.png"
        )
        footer = tk.Frame(root, bg=BG)
        footer.pack(fill="x", padx=16, pady=(5,12))
        self.status = tk.Label(footer, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w", justify="left")
        self.status.pack(side="left", fill="x", expand=True)
        if self.mode == "stl":
            ttk.Button(footer, text=self.t["cancel"], command=self.cancel).pack(side="right", padx=(8,0))
            ttk.Button(footer, text=self.t["apply"], command=self.apply).pack(side="right")
        else:
            ttk.Button(footer, text=self.t["close"], command=self.cancel).pack(side="right")

        self.root.after(100, self._load_and_draw)

    def rotate_axis(self, index: int, delta: int):
        self.rotation[index] = (self.rotation[index] + delta) % 360
        self.rotation_labels["XYZ"[index]].configure(text=f"{self.rotation[index]}°")
        self._load_and_draw()

    def reset_rotation(self):
        self.rotation = [0,0,0]
        for axis, value in zip("XYZ", self.rotation):
            self.rotation_labels[axis].configure(text=f"{value}°")
        self._load_and_draw()

    def _load_and_draw(self):
        try:
            self.preview_image_label.configure(image="", text="Updating static preview…", fg=MUTED)
            self.preview_photo = None
            self.preview_image_host.update_idletasks()
            host_width = self.preview_image_host.winfo_width()
            host_height = self.preview_image_host.winfo_height()
            render_width = max(600, min(1200, host_width - 24 if host_width > 300 else 1000))
            render_height = max(420, min(900, host_height - 24 if host_height > 300 else 680))
            if self.mode == "stl":
                self.mesh, vertices, dims, pitch, longest = prepare_stl_preview(
                    Path(self.args.stl), self.args.target_length,
                    (self.args.scale_x,self.args.scale_y,self.args.scale_z), tuple(self.rotation))
                watertight = bool(self.mesh.is_watertight)
                dims_text = f"{dims[0]:.1f} × {dims[1]:.1f} × {dims[2]:.1f} cells"
                rot_text = f"X {self.rotation[0]}° · Y {self.rotation[1]}° · Z {self.rotation[2]}°"
                axis_text = self.t["axis_ok"].format(axis="XYZ"[longest])
                status_text = (
                    f"{self.t['dimensions']}: {dims_text}   |   {self.t['target']}: {self.args.target_length}   |   "
                    f"{self.t['current_rotation']}: {rot_text}\n{axis_text}   "
                    f"{self.t['watertight'] if watertight else self.t['not_watertight']}"
                )
                if np.any(dims > 100.0):
                    status_text += "\n" + self.t["bounds_warn"]
                self.status.configure(text=status_text, fg=GREEN if np.all(dims <= 100.0) else RED)
                render_args = argparse.Namespace(
                    mode="render-stl", output_image=self.render_path,
                    render_width=render_width, render_height=render_height,
                    stl=self.args.stl, target_length=self.args.target_length,
                    scale_x=self.args.scale_x, scale_y=self.args.scale_y, scale_z=self.args.scale_z,
                    rotate_x=self.rotation[0], rotate_y=self.rotation[1], rotate_z=self.rotation[2],
                    language=self.lang,
                )
            else:
                block_cells, counts = decode_blueprint(Path(self.args.blueprint))
                owners, _faces_by_kind = block_surface_faces(block_cells)
                coords = np.asarray(list(owners.keys()), dtype=float)
                mins = coords.min(axis=0); maxs = coords.max(axis=0) + 1
                dims = maxs - mins
                self.stats_label.configure(text=self.t["bp_summary"].format(total=len(block_cells), cells=len(owners), x=int(dims[0]),y=int(dims[1]),z=int(dims[2])) + "\\n" +
                    self.t["block_counts"].format(u=counts["1x1x1"],a=counts["2x1x1"],b=counts["2x2x1"]))
                render_args = argparse.Namespace(
                    mode="render-blueprint", output_image=self.render_path,
                    render_width=render_width, render_height=render_height,
                    blueprint=self.args.blueprint, language=self.lang,
                )

            render_static_preview(render_args)
            photo = tk.PhotoImage(file=str(self.render_path))
            host_width = max(1, self.preview_image_host.winfo_width() - 12)
            host_height = max(1, self.preview_image_host.winfo_height() - 12)
            factor = max(
                1,
                (photo.width() + host_width - 1) // host_width,
                (photo.height() + host_height - 1) // host_height,
            )
            if factor > 1:
                photo = photo.subsample(factor, factor)
            self.preview_photo = photo
            self.preview_image_label.configure(image=photo, text="")
        except Exception as exc:
            self.status.configure(text=str(exc), fg=RED)
            if self.mode == "stl":
                messagebox.showerror(self.t["stl_title"], self.t["preview_error"].format(error=exc), parent=self.root)
            else:
                messagebox.showerror(self.t["bp_title"], self.t["bp_error"].format(error=exc), parent=self.root)
            self.root.after(100, self.cancel)

    def apply(self):
        if self.mode != "stl" or self.result_json is None:
            self.cancel(); return
        payload = {"accepted": True, "rotate_x": self.rotation[0], "rotate_y": self.rotation[1], "rotate_z": self.rotation[2]}
        self.result_json.parent.mkdir(parents=True, exist_ok=True)
        self.result_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self.status.configure(text=self.t["applied"], fg=GREEN)
        self.root.after(150, self.cancel)

    def cancel(self):
        try:
            self.render_path.unlink(missing_ok=True)
        except OSError:
            pass
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("stl", "blueprint", "render-stl", "render-blueprint", "estimate-dimensions"), required=True)
    parser.add_argument("--stl", type=Path)
    parser.add_argument("--blueprint", type=Path)
    parser.add_argument("--target-length", type=int, default=65)
    parser.add_argument("--scale-x", type=int, default=100)
    parser.add_argument("--scale-y", type=int, default=100)
    parser.add_argument("--scale-z", type=int, default=100)
    parser.add_argument("--rotate-x", type=int, default=0)
    parser.add_argument("--rotate-y", type=int, default=0)
    parser.add_argument("--rotate-z", type=int, default=0)
    parser.add_argument("--result-json", type=Path)
    parser.add_argument("--language", choices=("en", "de"), default="en")
    parser.add_argument("--output-image", type=Path)
    parser.add_argument("--render-width", type=int, default=760)
    parser.add_argument("--render-height", type=int, default=580)
    args = parser.parse_args()
    if args.mode in ("stl", "render-stl", "estimate-dimensions") and (not args.stl or not args.stl.is_file()):
        parser.error(f"--mode {args.mode} requires an existing --stl file")
    if args.mode in ("blueprint", "render-blueprint") and (not args.blueprint or not args.blueprint.is_file()):
        parser.error(f"--mode {args.mode} requires an existing --blueprint file")
    if args.mode == "estimate-dimensions":
        _mesh, _vertices, dims, pitch, longest_axis = prepare_stl_preview(
            Path(args.stl), args.target_length,
            (args.scale_x, args.scale_y, args.scale_z),
            (args.rotate_x, args.rotate_y, args.rotate_z),
        )
        print(json.dumps({
            "dimensions_xyz_cells": [float(value) for value in dims],
            "longest_axis_index": int(longest_axis),
            "longest_axis": "XYZ"[longest_axis],
            "target_length_cells": int(args.target_length),
            "voxel_pitch_model_units": float(pitch),
        }))
        return
    if args.mode.startswith("render-"):
        if not args.output_image:
            parser.error("Static render modes require --output-image")
        render_static_preview(args)
        return
    root = tk.Tk()
    PreviewApp(root, args)
    root.mainloop()


if __name__ == "__main__":
    main()
