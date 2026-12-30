from pathlib import Path
import argparse, json, uuid, hashlib, re, csv
from collections import Counter, defaultdict
import numpy as np
import trimesh
from scipy import ndimage as ndi
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description="Convert an STL ship hull to an Approximately Up BP shell; non-watertight surfaces are conservatively sealed on the voxel grid")
parser.add_argument("stl", type=Path, help="input STL; target length is fitted to the longest scaled axis after rotation")
parser.add_argument("--target-length", type=int, default=65, help="number of cells along the longest scaled model axis, regardless of rotation; default 65")
parser.add_argument("--x-alignment-shift", default="auto", help="auto (default): align the transformed source-width axis to the voxel-grid centre; or provide a numeric translation along that axis")
parser.add_argument("--scale-x", type=int, default=100, help="morph STL width (X) by this percentage before target-length fitting; range 10..500")
parser.add_argument("--scale-y", type=int, default=100, help="morph STL length (Y) by this percentage before target-length fitting; range 10..500")
parser.add_argument("--scale-z", type=int, default=100, help="morph STL height (Z) by this percentage before target-length fitting; range 10..500")
parser.add_argument("--rotate-x", type=int, default=0, help="rotate the STL by a multiple of 90 degrees around X before morphing")
parser.add_argument("--rotate-y", type=int, default=0, help="rotate the STL by a multiple of 90 degrees around Y before morphing")
parser.add_argument("--rotate-z", type=int, default=0, help="rotate the STL by a multiple of 90 degrees around Z before morphing")
parser.add_argument("--unit-template", type=Path, default=PROJECT_ROOT/'references/templates/unit_template_source.bp')
parser.add_argument("--large-template", type=Path, default=PROJECT_ROOT/'references/templates/large_block_templates_source.bp')
parser.add_argument("--output-dir", type=Path, default=Path('output'))
parser.add_argument("--name", default=None, help="visible blueprint name")
parser.add_argument("--language", choices=("en", "de"), default="en", help="language for generated text: en or de")
parser.add_argument("--include-previews", action="store_true", help="generate preview images")
parser.add_argument("--include-report", action="store_true", help="generate technical JSON report")
parser.add_argument("--include-blocklist", action="store_true", help="generate optional CSV blocklist")
args = parser.parse_args()
BASE = args.output_dir.resolve(); BASE.mkdir(parents=True, exist_ok=True)
STL = args.stl.resolve(); UNIT_SRC = args.unit_template.resolve(); LARGE_SRC = args.large_template.resolve()
TARGET_LENGTH = args.target_length
if TARGET_LENGTH < 10 or TARGET_LENGTH > 100: parser.error("--target-length must be between 10 and 100")
X_ALIGNMENT_REQUEST = str(args.x_alignment_shift).strip().lower()
if X_ALIGNMENT_REQUEST != 'auto':
    try:
        X_ALIGNMENT_SHIFT = float(str(args.x_alignment_shift).replace(',', '.'))
    except ValueError:
        parser.error('--x-alignment-shift must be \"auto\" or a numeric value')
    if not np.isfinite(X_ALIGNMENT_SHIFT):
        parser.error('--x-alignment-shift must be finite')
else:
    X_ALIGNMENT_SHIFT = None  # resolved automatically after the first voxel-grid probe
SCALE_PERCENT = (args.scale_x, args.scale_y, args.scale_z)
if any(v < 10 or v > 500 for v in SCALE_PERCENT):
    parser.error("--scale-x/--scale-y/--scale-z must each be between 10 and 500 percent")
ROTATION_DEGREES = tuple(int(v) % 360 for v in (args.rotate_x, args.rotate_y, args.rotate_z))
if any(v % 90 for v in (args.rotate_x, args.rotate_y, args.rotate_z)):
    parser.error("--rotate-x/--rotate-y/--rotate-z must be multiples of 90 degrees")
SCALE_FACTORS = np.asarray(SCALE_PERCENT, dtype=float) / 100.0
slug = re.sub(r'[^A-Za-z0-9_-]+','_',STL.stem).strip('_') or 'STL_Ship'
LANGUAGE = args.language
TEXT = {
 'en': {
  'default_name': f'{STL.stem} - {TARGET_LENGTH} cells',
  'isometric': 'Isometric', 'top': 'Top view X/Y', 'side': 'Side view X/Z',
  'width': 'X / width', 'length': 'Y / length', 'height': 'Z / height',
  'asymmetric': 'Asymmetric details', 'cells': 'cells', 'blocks': 'blocks', 'shell_cells': 'shell cells',
  'interior_empty': 'Interior left empty', 'iso_title': 'Clean, symmetry-aware outer hull', 'game_xyz': 'Game XYZ', 'mirror_axis': 'X (ship width)',
  'raw_xy': 'Raw surface XY', 'new_xy': 'Retained shell XY', 'removed_xy': 'Removed XY',
  'raw_xz': 'Raw surface XZ', 'new_xz': 'Retained shell XZ', 'removed_xz': 'Removed XZ',
  'visibility_rule': 'Keep sealed surface voxels on the boundary of the voxel-filled solid, then retain cells that are first-hit visible from at least 2 of 26 sampled lattice directions. Non-watertight meshes receive a conservative two-iteration 6-neighbour voxel closing before hole filling. This is a discrete visibility heuristic, not a continuous camera-ray proof.',
  'morph_caption': f'Morph scale X/Y/Z: {args.scale_x}/{args.scale_y}/{args.scale_z}% before fitting the longest scaled axis to {TARGET_LENGTH} cells',
  'symmetry_policy': 'Exact retained raster geometry preserved. Large-block candidates in the exactly mirrored core are committed in mirrored pairs. Unmatched source cells remain 1x1x1; no counterpart geometry is invented.',
  'optimization': 'Symmetry-constrained deterministic greedy exact cover: 2x2 tiles, then 2x1 strips, then 1x1 units. Not guaranteed globally minimal.',
  'import_status': 'Not yet tested in game; please verify the import in Approximately Up.'
 },
 'de': {
  'default_name': f'{STL.stem} - {TARGET_LENGTH} Zellen',
  'isometric': 'Isometrisch', 'top': 'Draufsicht X/Y', 'side': 'Seitenansicht X/Z',
  'width': 'X / Breite', 'length': 'Y / Länge', 'height': 'Z / Höhe',
  'asymmetric': 'Asymmetrische Details', 'cells': 'Zellen', 'blocks': 'Baublöcke', 'shell_cells': 'Hüllzellen',
  'interior_empty': 'Innenraum leer', 'iso_title': 'Bereinigte, symmetrieorientierte Außenhülle', 'game_xyz': 'Spiel-XYZ', 'mirror_axis': 'X (Schiffsbreite)',
  'raw_xy': 'Rohoberfläche XY', 'new_xy': 'Behaltene Hülle XY', 'removed_xy': 'Entfernt XY',
  'raw_xz': 'Rohoberfläche XZ', 'new_xz': 'Behaltene Hülle XZ', 'removed_xz': 'Entfernt XZ',
  'visibility_rule': 'Rohoberflächen-Voxel an der Grenze des gefüllten, wasserdichten Volumens behalten. Danach bleiben Zellen erhalten, die aus mindestens 2 von 26 diskreten Rasterrichtungen als erster Treffer sichtbar sind. Dies ist eine diskrete Sichtbarkeits-Heuristik und kein kontinuierlicher Kamerastrahlen-Beweis.',
  'morph_caption': f'Morph-Skalierung X/Y/Z: {args.scale_x}/{args.scale_y}/{args.scale_z}% vor Anpassung der längsten skalierten Achse auf {TARGET_LENGTH} Zellen',
  'symmetry_policy': 'Die exakt gefilterte Rastergeometrie bleibt erhalten. Großblock-Kandidaten im exakt gespiegelten Kern werden paarweise gespiegelt eingesetzt. Nicht zugeordnete Quellzellen bleiben 1x1x1; es wird keine Gegenstück-Geometrie erfunden.',
  'optimization': 'Symmetriegebundene, deterministische Greedy-Exact-Cover-Optimierung: zuerst 2x2-Flächen, dann 2x1-Streifen, danach 1x1-Einzelblöcke. Ein globales Minimum ist nicht garantiert.',
  'import_status': 'Ingame-Import noch nicht getestet; bitte den Import in Approximately Up prüfen.'
 }
}
T = TEXT[LANGUAGE]
visible_name = args.name or T['default_name']
HEADER_LEN, RECORD_LEN, META_VERSION = 5044, 48, '1.0.327'
TYPE_1 = bytes.fromhex('23372f57ef7420480100000000000000')
TYPE_21 = bytes.fromhex('d000f6459a6eba650100000000000000')
TYPE_22 = bytes.fromhex('a402a0d04566fe300100000000000000')

# Read authentic templates from the already-tested game saves.
def read_bp(path):
    data = path.read_bytes()
    if len(data) < HEADER_LEN or (len(data)-HEADER_LEN) % RECORD_LEN:
        raise ValueError(f'Invalid BP structure: {path.name}')
    return data[:HEADER_LEN], [data[i:i+RECORD_LEN] for i in range(HEADER_LEN, len(data), RECORD_LEN)]

unit_header, unit_records = read_bp(UNIT_SRC)
large_header, large_records = read_bp(LARGE_SRC)
if unit_header != large_header:
    raise RuntimeError('Source headers differ.')
if not unit_records or any(r[:16] != TYPE_1 for r in unit_records):
    raise RuntimeError('Unit source is not pure 1x1x1.')
if len(large_records) != 6:
    raise RuntimeError(f'Expected six large-block templates, got {len(large_records)}.')
header, unit_template = unit_header, unit_records[0]

ORIENTATIONS = {
    '2x1_X':  {'type': TYPE_21, 'orientation': 9, 'ycorr': 0,   'offsets': [(0,0,0),(1,0,0)]},
    '2x1_Y':  {'type': TYPE_21, 'orientation': 6, 'ycorr': 0,   'offsets': [(0,0,0),(0,1,0)]},
    '2x1_Z':  {'type': TYPE_21, 'orientation': 8, 'ycorr': 0,   'offsets': [(0,0,0),(0,0,1)]},
    '2x2_XY': {'type': TYPE_22, 'orientation': 6, 'ycorr': 0,   'offsets': [(0,0,0),(1,0,0),(0,1,0),(1,1,0)]},
    '2x2_XZ': {'type': TYPE_22, 'orientation': 8, 'ycorr': 0,   'offsets': [(0,0,0),(1,0,0),(0,0,1),(1,0,1)]},
    '2x2_YZ': {'type': TYPE_22, 'orientation': 1, 'ycorr': 128, 'offsets': [(0,0,0),(0,1,0),(0,0,1),(0,1,1)]},
}
large_templates = {}
for rec in large_records:
    packed = int.from_bytes(rec[32:36], 'little')
    key = (rec[:16], (packed >> 28) & 0xF)
    if key in large_templates:
        raise RuntimeError(f'Duplicate large template: {key}')
    large_templates[key] = rec
for name, spec in ORIENTATIONS.items():
    if (spec['type'], spec['orientation']) not in large_templates:
        raise RuntimeError(f'Missing tested template for {name}')

# Verified coordinate encoder; exact previous in-game regression points.
def pack_position(x, y, z, orientation, ycorr=0):
    if not all(isinstance(v, int) for v in (x,y,z,orientation,ycorr)):
        raise TypeError('Coordinates and orientation must be integers.')
    if not (0 <= x <= 511 and 0 <= z <= 511 and 0 <= y <= 127):
        raise ValueError(f'Out-of-range coordinate: {(x,y,z)}')
    yraw = (y + 128 + ycorr) & 0xFF
    return ((x << 2) | (z << 11) | (yraw << 20) | (orientation << 28)).to_bytes(4,'little')

regression = {
    (36,20,50,1,0): '90 90 41 19',
    (84,1,48,1,0): '50 81 11 18',
    (34,67,84,1,0): '88 A0 32 1C',
    (49,37,18,1,0): 'C4 90 50 1A',
}
for reg_args, expected in regression.items():
    got=pack_position(*reg_args).hex(' ').upper()
    if got != expected: raise RuntimeError(f'Position encoder regression failed: {reg_args}: {got} != {expected}')

# Load mesh and apply the exact quarter-turn rotation order used by the preview.
# Target length follows the longest dimension after scale morphing; a rotation
# therefore changes only the global axis index, not the physical target size.
mesh = trimesh.load(str(STL), force='mesh')
if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces)==0:
    raise RuntimeError('STL did not load as a triangle mesh.')
if not np.isfinite(mesh.vertices).all():
    raise RuntimeError('STL has non-finite vertex coordinates.')
source_extents_original = mesh.extents.copy()
mesh_is_watertight = bool(mesh.is_watertight)
if not mesh_is_watertight:
    print('Input STL is not watertight; conservative voxel-level sealing will be applied.')
rotation_basis = np.eye(3)
rotation_center = mesh.bounds.mean(axis=0)
for angle, axis in zip(ROTATION_DEGREES, ([1,0,0],[0,1,0],[0,0,1])):
    if angle:
        transform = trimesh.transformations.rotation_matrix(np.deg2rad(angle), axis, point=rotation_center)
        mesh.apply_transform(transform)
        rotation_basis = transform[:3,:3] @ rotation_basis
source_extents = mesh.extents.copy()
# STL source-X is the lateral/width axis. Exact 90-degree turns map it to one
# of the three global axes; the symmetry and lattice alignment follow it.
width_axis = int(np.argmax(np.abs(rotation_basis[:,0])))

# Morph the rotated model around its bounding-box centre, then fit the requested
# number of cells to whichever axis is longest after morphing.
mesh_morphed = mesh.copy()
source_center = mesh_morphed.bounds.mean(axis=0)
mesh_morphed.vertices = (mesh_morphed.vertices - source_center) * SCALE_FACTORS + source_center
scaled_extents = mesh_morphed.extents.copy()
long_axis = int(np.argmax(scaled_extents))
pitch=float(scaled_extents[long_axis]/float(TARGET_LENGTH-1))
width_axis_unit = np.zeros(3, dtype=float)
width_axis_unit[width_axis] = 1.0

# The default unrotated case keeps width_axis=X and reproduces the calibrated
# Krait lattice phase. On rotated models, alignment follows source-X's new axis.
# Trimesh rounds vertex/pitch coordinates to the nearest integer. When the
# transformed bounding-box extrema land almost exactly on half-grid ties, a
# mathematically exact target pitch can produce N-1 or N+1 cells due to float
# rounding. Retry with a sub-voxel phase nudge along the fitted axis; this is
# only 1e-6 voxel and does not measurably change model dimensions.
grid_phase_shift = 0.0
phase_probe = mesh_morphed.voxelized(pitch=pitch, method='subdivide')
probe_shape = tuple(int(a) for a in phase_probe.shape)
if probe_shape[long_axis] != TARGET_LENGTH:
    grid_phase_shift = pitch * 1e-6
    mesh_morphed.apply_translation(np.eye(3)[long_axis] * grid_phase_shift)
    phase_probe = mesh_morphed.voxelized(pitch=pitch, method='subdivide')
    probe_shape = tuple(int(a) for a in phase_probe.shape)
if probe_shape[long_axis] != TARGET_LENGTH:
    raise RuntimeError(f'Voxel-grid phase adjustment could not produce {TARGET_LENGTH} cells on longest axis {long_axis}; got {probe_shape}.')

if X_ALIGNMENT_SHIFT is None:
    voxel_grid_center = float(phase_probe.bounds[:,width_axis].mean())
    model_bbox_center = float(mesh_morphed.bounds[:,width_axis].mean())
    X_ALIGNMENT_SHIFT = voxel_grid_center - model_bbox_center
    if abs(X_ALIGNMENT_SHIFT) < 1e-10:
        X_ALIGNMENT_SHIFT = 0.0
        vox = phase_probe
    else:
        mesh_aligned = mesh_morphed.copy()
        mesh_aligned.apply_translation(width_axis_unit * X_ALIGNMENT_SHIFT)
        vox = mesh_aligned.voxelized(pitch=pitch, method='subdivide')
    X_ALIGNMENT_MODE = 'auto'
else:
    mesh_aligned = mesh_morphed.copy()
    mesh_aligned.apply_translation(width_axis_unit * X_ALIGNMENT_SHIFT)
    vox = mesh_aligned.voxelized(pitch=pitch, method='subdivide')
    X_ALIGNMENT_MODE = 'manual'
raw=np.asarray(vox.matrix,dtype=bool)
shape=tuple(int(a) for a in raw.shape)
nx,ny,nz=shape
if shape[long_axis] != TARGET_LENGTH:
    raise RuntimeError(f'Expected {TARGET_LENGTH} cells along longest model axis {long_axis}, got {shape}.')
raw_cells={(int(x),int(y),int(z)) for x,y,z in np.argwhere(raw)}

# Cavity cleanup stage 1: non-watertight/non-manifold STLs are not rejected.
# Close narrow voxel-scale paths to the interior, then fill enclosed voids.
# Added seal voxels participate in the boundary so an entrance is capped in the
# exported shell, rather than only ignored by the interior-removal test.
# Watertight meshes keep the old path exactly for Krait regression compatibility.
seal_iterations = 0 if mesh_is_watertight else 2
if seal_iterations:
    padded = np.pad(raw, 1, mode='constant', constant_values=False)
    padded = ndi.binary_closing(
        padded, structure=ndi.generate_binary_structure(3,1),
        iterations=seal_iterations, border_value=0,
    )
    sealed_surface = padded[1:-1,1:-1,1:-1] | raw
else:
    sealed_surface = raw.copy()
seal_cells_added = int(np.count_nonzero(sealed_surface & ~raw))
solid = np.asarray(ndi.binary_fill_holes(sealed_surface), dtype=bool)
if solid.shape != raw.shape:
    raise RuntimeError('Filled volume grid shape changed unexpectedly.')
external_boundary=solid & ~ndi.binary_erosion(
    solid, structure=ndi.generate_binary_structure(3,1), border_value=0)
boundary_surface=sealed_surface & external_boundary

# Cavity cleanup stage 2: coarse exterior visibility from all 26 lattice
# directions. Count a cell only when it is the first occupied voxel on that ray.
# Retain cells reached from >=2 independent directions; this preserves ordinary
# outer faces and shallow details but prunes isolated one-direction interior walls.
visibility=np.zeros(raw.shape,dtype=np.uint8)
for dx in (-1,0,1):
  for dy in (-1,0,1):
    for dz in (-1,0,1):
      if (dx,dy,dz)==(0,0,0):
        continue
      starts=[]
      for x in range(nx):
        for y in range(ny):
          for z in range(nz):
            px,py,pz=x-dx,y-dy,z-dz
            if not (0<=px<nx and 0<=py<ny and 0<=pz<nz):
              starts.append((x,y,z))
      for x,y,z in starts:
        while 0<=x<nx and 0<=y<ny and 0<=z<nz:
          if boundary_surface[x,y,z]:
            visibility[x,y,z]+=1
            break
          x+=dx; y+=dy; z+=dz

final_mask=boundary_surface & (visibility>=2)
final_cells={(int(x),int(y),int(z)) for x,y,z in np.argwhere(final_mask)}
if not final_cells:
    raise RuntimeError('Visibility cleanup removed all surface cells.')

# Mirror around the original STL width axis after its quarter-turn rotation.
def mirror_cell(c):
    mirrored=list(c)
    mirrored[width_axis]=shape[width_axis]-1-mirrored[width_axis]
    return tuple(mirrored)
unmatched_cells={c for c in final_cells if mirror_cell(c) not in final_cells}
core_cells=final_cells-unmatched_cells
if any(mirror_cell(c) not in core_cells for c in core_cells):
    raise RuntimeError('Symmetry core is not exactly mirror-closed.')

BASE_X=(100-nx)//2
BASE_Y=(100-ny)//2
BASE_Z=(100-nz)//2
def global_cell(c): return (BASE_X+c[0],BASE_Y+c[1],BASE_Z+c[2])

def canon(cells): return tuple(sorted(cells))
blocks=[]; next_pair=1; block_id=1
remaining=set(core_cells)

def add_block(kind,variant,cells,orientation,ycorr,pair_id,status):
    global block_id
    cells=tuple(sorted(cells))
    anchor=(min(c[0] for c in cells),min(c[1] for c in cells),min(c[2] for c in cells))
    blocks.append({
        'id':f'B{block_id:05d}','kind':kind,'variant':variant,
        'cells_local':cells,'anchor_local':anchor,
        'cells_global':tuple(global_cell(c) for c in cells),
        'anchor_global':global_cell(anchor),'orientation':orientation,'ycorr':ycorr,
        'symmetry_pair':pair_id,'symmetry_status':status,
    })
    block_id+=1

# Symmetry-constrained exact cover: large face tiles first, then strips, then units.
for variant in ['2x2_XY','2x2_XZ','2x2_YZ','2x1_X','2x1_Y','2x1_Z']:
    spec=ORIENTATIONS[variant]; offsets=spec['offsets']; pairs=set()
    for x,y,z in sorted(core_cells):
        cells=canon((x+dx,y+dy,z+dz) for dx,dy,dz in offsets)
        if not all(c in core_cells for c in cells): continue
        mirrored=canon(mirror_cell(c) for c in cells)
        if cells>mirrored: continue
        S,M=set(cells),set(mirrored)
        if S!=M and (S&M): continue
        pairs.add((cells,mirrored))
    for cells,mirrored in sorted(pairs):
        S,M=set(cells),set(mirrored)
        kind='2x2x1' if variant.startswith('2x2') else '2x1x1'
        if S==M:
            if S<=core_cells:
                # Commit only if this surface area is still unoccupied.
                if S<=remaining:
                    remaining-=S
                    pid=f'SYM-{next_pair:05d}';next_pair+=1
                    add_block(kind,variant,cells,spec['orientation'],spec['ycorr'],pid,'self-mirrored')
        elif S<=remaining and M<=remaining:
            remaining-=S|M
            pid=f'SYM-{next_pair:05d}';next_pair+=1
            add_block(kind,variant,cells,spec['orientation'],spec['ycorr'],pid,'paired')
            add_block(kind,variant,mirrored,spec['orientation'],spec['ycorr'],pid,'paired')

# Any remaining symmetric cells become units; asymmetric cells remain source-only units.
seen=set()
for c in sorted(remaining):
    if c in seen: continue
    mc=mirror_cell(c)
    if mc not in remaining: raise RuntimeError(f'Unpaired remaining core cell: {c}')
    pid=f'SYM-{next_pair:05d}';next_pair+=1
    if mc==c:
        add_block('1x1x1','unit',(c,),1,0,pid,'self-mirrored');seen.add(c)
    else:
        add_block('1x1x1','unit',(c,),1,0,pid,'paired')
        add_block('1x1x1','unit',(mc,),1,0,pid,'paired')
        seen.add(c);seen.add(mc)
for c in sorted(unmatched_cells):
    add_block('1x1x1','asymmetric-detail',(c,),1,0,f'ASYM-{block_id:05d}','unpaired-source-detail')

# Validate exact coverage and mirror pairing.
covered=[c for b in blocks for c in b['cells_local']]
covered_set=set(covered)
if len(covered)!=len(covered_set): raise RuntimeError('Block footprints overlap.')
if covered_set!=final_cells:
    raise RuntimeError(f'Exact-cover failure missing={len(final_cells-covered_set)} extra={len(covered_set-final_cells)}')
block_by_key={(b['kind'],b['variant'],canon(b['cells_local'])):b for b in blocks}
for b in blocks:
    if b['symmetry_status']=='paired':
        key=(b['kind'],b['variant'],canon(mirror_cell(c) for c in b['cells_local']))
        if key not in block_by_key: raise RuntimeError(f'Missing mirrored partner: {b["id"]}')

# Build BP records with authentic templates and unique GUIDs.
used_guids=set();used_positions=set();records=[]
for b in blocks:
    x,y,z=b['anchor_global']
    if not all(0<=v<=99 for v in (x,y,z)):
        raise RuntimeError(f'Block outside build cube: {b["id"]}')
    if b['kind']=='1x1x1': template=unit_template
    else:
        typ=TYPE_21 if b['kind']=='2x1x1' else TYPE_22
        template=large_templates[(typ,b['orientation'])]
    pos=pack_position(x,y,z,b['orientation'],b['ycorr'])
    if pos in used_positions: raise RuntimeError(f'Duplicate packed position: {b["id"]}')
    used_positions.add(pos)
    guid=uuid.uuid4().bytes_le
    if guid in used_guids: raise RuntimeError('GUID collision.')
    used_guids.add(guid)
    rec=bytearray(template);rec[16:32]=guid;rec[32:36]=pos
    records.append(bytes(rec))
    b['guid']=str(uuid.UUID(bytes_le=guid))
    b['position_bytes_32_35']=pos.hex(' ').upper()

if any(len(r)!=RECORD_LEN for r in records): raise RuntimeError('Bad record size.')
if any(r[:16] not in (TYPE_1,TYPE_21,TYPE_22) for r in records): raise RuntimeError('Unknown type signature.')

counts=Counter(b['kind'] for b in blocks); variants=Counter(b['variant'] for b in blocks)
new_id=str(uuid.uuid4())
# visible_name is configured by command-line arguments above.
bp_path=BASE/f'{new_id}.bp'; meta_path=BASE/f'{new_id}.bpmeta'
bp_data=header+b''.join(records)
bp_path.write_bytes(bp_data)
meta={'_name':visible_name,'_folder':'','_version':META_VERSION}
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

# Optional preview images. No CSV/blocklist is created by this converter.
preview3 = preview_iso = proj_path = None
if args.include_previews:
    color_map={'1x1x1':(0.30,0.62,0.86,0.98),'2x1x1':(0.20,0.67,0.47,0.98),'2x2x1':(0.91,0.56,0.19,0.98),'asymmetric-detail':(0.86,0.22,0.32,0.99)}
    face_ids=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    polys=[];facecols=[]
    for b in blocks:
        cs=b['cells_global']; xs=[c[0] for c in cs];ys=[c[1] for c in cs];zs=[c[2] for c in cs]
        x0,x1=min(xs),max(xs)+1;y0,y1=min(ys),max(ys)+1;z0,z1=min(zs),max(zs)+1
        vv=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        ck='asymmetric-detail' if b['variant']=='asymmetric-detail' else b['kind']
        for face in face_ids:polys.append([vv[j] for j in face]);facecols.append(color_map[ck])

    legend=[
      Patch(facecolor=color_map['1x1x1'],edgecolor='black',label=f'1×1×1 ({counts["1x1x1"]})'),
      Patch(facecolor=color_map['2x1x1'],edgecolor='black',label=f'2×1×1 ({counts["2x1x1"]})'),
      Patch(facecolor=color_map['2x2x1'],edgecolor='black',label=f'2×2×1 ({counts["2x2x1"]})'),
      Patch(facecolor=color_map['asymmetric-detail'],edgecolor='black',label=f'{T["asymmetric"]} ({len(unmatched_cells)})')]
    preview3=BASE/f'{slug}_{TARGET_LENGTH}_3D.png'
    views=[(24,-55,T['isometric']),(90,-90,T['top']),(0,-90,T['side'])]
    fig=plt.figure(figsize=(18,7.5),dpi=180)
    for i,(el,az,t) in enumerate(views,1):
        ax=fig.add_subplot(1,3,i,projection='3d')
        ax.add_collection3d(Poly3DCollection(polys,facecolors=facecols,edgecolors=(.05,.08,.12,.8),linewidths=.19))
        ax.set_xlim(BASE_X,BASE_X+nx);ax.set_ylim(BASE_Y,BASE_Y+ny);ax.set_zlim(BASE_Z,BASE_Z+nz);ax.set_box_aspect((nx,ny,nz));ax.view_init(elev=el,azim=az);ax.set_title(t)
        if i==1:ax.set_xlabel(T['width']);ax.set_ylabel(T['length']);ax.set_zlabel(T['height'])
        elif i==2:ax.set_xlabel(T['width']);ax.set_ylabel(T['length']);ax.set_zticklabels([])
        else:ax.set_xlabel(T['width']);ax.set_zlabel(T['height']);ax.set_yticklabels([])
        ax.grid(True,alpha=.2);ax.set_xticks(range(BASE_X,BASE_X+nx+1,max(1,min(8,nx))));ax.set_yticks(range(BASE_Y,BASE_Y+ny+1,max(1,min(8,ny))));ax.set_zticks(range(BASE_Z,BASE_Z+nz+1,max(1,min(4,nz))))
    fig.suptitle(f'{visible_name}\n{len(blocks):,} {T["blocks"]} | {len(final_cells):,} {T["shell_cells"]} | {nx}×{ny}×{nz}\n{T["morph_caption"]}',fontsize=13,y=.98)
    fig.legend(handles=legend,loc='upper center',bbox_to_anchor=(.5,.90),ncol=4,frameon=False)
    fig.text(.5,.035,f'{T["game_xyz"]}: X {BASE_X}–{BASE_X+nx-1} | Y {BASE_Y}–{BASE_Y+ny-1} | Z {BASE_Z}–{BASE_Z+nz-1} · {T["interior_empty"]}',ha='center',fontsize=10)
    fig.subplots_adjust(left=.01,right=.99,top=.82,bottom=.12,wspace=.06);fig.savefig(preview3,bbox_inches='tight');plt.close(fig)

    preview_iso=BASE/(f'{slug}_{TARGET_LENGTH}_Isometric.png' if LANGUAGE=='en' else f'{slug}_{TARGET_LENGTH}_Isometrisch.png')
    fig=plt.figure(figsize=(12,10),dpi=200);ax=fig.add_subplot(111,projection='3d')
    ax.add_collection3d(Poly3DCollection(polys,facecolors=facecols,edgecolors=(.05,.08,.12,.82),linewidths=.2))
    ax.set_xlim(BASE_X,BASE_X+nx);ax.set_ylim(BASE_Y,BASE_Y+ny);ax.set_zlim(BASE_Z,BASE_Z+nz);ax.set_box_aspect((nx,ny,nz));ax.view_init(elev=25,azim=-55)
    ax.set_xlabel(T['width']);ax.set_ylabel(T['length']);ax.set_zlabel(T['height']);ax.set_title(f'{visible_name}\n{T["iso_title"]}\n{T["morph_caption"]}',pad=18);ax.grid(True,alpha=.22);ax.legend(handles=legend,loc='upper left');plt.tight_layout();fig.savefig(preview_iso,bbox_inches='tight');plt.close(fig)

    proj_path=BASE/(f'{slug}_{TARGET_LENGTH}_Filter_Comparison.png' if LANGUAGE=='en' else f'{slug}_{TARGET_LENGTH}_Filtervergleich.png')
    fig,axs=plt.subplots(2,3,figsize=(17,9))
    arrs=[raw.any(axis=2),final_mask.any(axis=2),(raw&~final_mask).any(axis=2),raw.any(axis=1),final_mask.any(axis=1),(raw&~final_mask).any(axis=1)]
    titles=[T['raw_xy'],T['new_xy'],T['removed_xy'],T['raw_xz'],T['new_xz'],T['removed_xz']]
    for ax,arr,title in zip(axs.ravel(),arrs,titles):ax.imshow(arr.T,origin='lower',cmap='gray_r',interpolation='nearest');ax.set_title(title);ax.set_aspect('equal')
    fig.tight_layout();fig.savefig(proj_path,dpi=180);plt.close(fig)

# Optional technical report. The human-readable descriptions follow the selected language.
report_path = None
mirror_diff=int(np.count_nonzero(final_mask!=np.flip(final_mask,axis=width_axis)))
# Mesh component count is optional report metadata, not part of voxel conversion.
# Trimesh's split() may invoke hole-repair code (and optional NetworkX) for open
# components. Non-watertight inputs are already handled by voxel-level sealing,
# so avoid splitting those meshes merely to calculate this diagnostic value.
# Keep the historical component count for watertight reference inputs.
if mesh_is_watertight:
    try:
        connected_mesh_components = int(len(mesh.split(only_watertight=False)))
    except ModuleNotFoundError as exc:
        if exc.name != 'networkx':
            raise
        connected_mesh_components = None
else:
    connected_mesh_components = None

report={
 'language':LANGUAGE,
 'name':visible_name,'save_id':new_id,'game_version':META_VERSION,'source_stl':STL.name,
 'morph_scaling':{'x_width_percent':args.scale_x,'y_length_percent':args.scale_y,'z_height_percent':args.scale_z,'global_x_percent_after_rotation':args.scale_x,'global_y_percent_after_rotation':args.scale_y,'global_z_percent_after_rotation':args.scale_z,'applied_before_target_length_fit':True,'scale_axes_basis':'global X/Y/Z after rotation'},
 'stl_rotation_degrees_xyz':list(ROTATION_DEGREES),'rotation_order':'X then Y then Z around the STL bounding-box centre before morph scaling',
 'source_stl_sha256':hashlib.sha256(STL.read_bytes()).hexdigest(),
 'mesh_bounds':mesh.bounds.tolist(),'mesh_extents':mesh.extents.tolist(),'vertices':int(len(mesh.vertices)),'triangles':int(len(mesh.faces)),
 'mesh_watertight':mesh_is_watertight,'winding_consistent':bool(mesh.is_winding_consistent),'connected_mesh_components':connected_mesh_components,
 'connected_mesh_components_note':None if connected_mesh_components is not None else 'Not calculated for non-watertight input; voxel-level sealing does not require mesh splitting.',
 'voxel_sealing_method':'none (watertight input)' if mesh_is_watertight else '2-iteration 6-neighbour binary closing followed by binary hole filling','voxel_sealing_iterations':seal_iterations,'voxel_seal_cells_added':seal_cells_added,
 'longest_stl_axis_after_rotation_and_scaling':'XYZ'[long_axis],'target_long_axis_cells':TARGET_LENGTH,'target_long_axis_index':long_axis,'voxel_pitch_model_units':pitch,'long_axis_grid_phase_shift_model_units':grid_phase_shift,'long_axis_grid_phase_shift_axis':'XYZ'[long_axis],
 'source_mesh_extents_before_rotation':source_extents_original.tolist(),'source_mesh_extents_after_rotation':source_extents.tolist(),'scale_percent_xyz':list(SCALE_PERCENT),
 'scale_factors_xyz':SCALE_FACTORS.tolist(),'mesh_extents_after_morph_before_target_fit':scaled_extents.tolist(),
 'width_symmetry_alignment_mode':X_ALIGNMENT_MODE,'width_symmetry_alignment_shift_model_units':X_ALIGNMENT_SHIFT,'transformed_width_axis':'XYZ'[width_axis],'voxel_grid_dimensions_X_Y_Z':list(shape),
 'raw_surface_voxels':int(raw.sum()),'filled_solid_voxels':int(solid.sum()),
 'true_boundary_surface_candidates':int(boundary_surface.sum()),
 'raw_surface_voxels_removed_as_embedded_or_internal':int(sealed_surface.sum()-boundary_surface.sum()),
 'cells_removed_by_26_direction_visibility_filter':int(boundary_surface.sum()-final_mask.sum()),
 'visibility_rule':T['visibility_rule'],
 'final_outer_surface_cells':int(len(final_cells)),
 'mirror_axis':'XYZ'[width_axis]+' (transformed source width)','mirror_plane_local_axis_index':width_axis,'mirror_plane_local_coordinate':(shape[width_axis]-1)/2,'mirror_difference_cell_count':mirror_diff,
 'unmatched_source_voxels_kept_as_single_units':int(len(unmatched_cells)),'symmetry_core_cells':int(len(core_cells)),
 'symmetry_policy':T['symmetry_policy'],
 'grid_origin_game_xyz':[BASE_X,BASE_Y,BASE_Z],'game_bounds_inclusive':{'min':[BASE_X,BASE_Y,BASE_Z],'max':[BASE_X+nx-1,BASE_Y+ny-1,BASE_Z+nz-1]},
 'counts_by_type':dict(counts),'counts_by_variant':dict(variants),'total_blueprint_blocks':len(blocks),
 'covered_surface_cells':len(covered_set),'interior_filled':False,'non_watertight_mesh_voxel_sealed':not mesh_is_watertight,
 'optimization':T['optimization'],
 'alignment_method':f'Automatic voxel-grid phase alignment to transformed source-width axis (XYZ[{width_axis}])' if X_ALIGNMENT_MODE=='auto' else f'Manual translation along transformed source-width axis (XYZ[{width_axis}])',
 'orientation_map':{k:{'type':'2x1x1' if k.startswith('2x1') else '2x2x1','orientation':v['orientation'],'y_field_correction':v['ycorr'],'offsets':v['offsets']} for k,v in ORIENTATIONS.items()},
 'position_encoding':{'X_field':'(packed >> 2) & 0x1FF','Z_field':'(packed >> 11) & 0x1FF','Y_field':'((packed >> 20) & 0xFF) - 128 - y_field_correction (wrapped to 8 bits)','orientation':'(packed >> 28) & 0x0F','packed':'(X << 2) | (Z << 11) | (((Y + 128 + y_field_correction) & 0xFF) << 20) | (orientation << 28)','byte_order':'little-endian; record bytes 32..35'},
 'templates':{'unit_source':UNIT_SRC.name,'large_source':LARGE_SRC.name,'header_sha256':hashlib.sha256(header).hexdigest()},
 'validations':{'all_final_surface_cells_covered_exactly_once':covered_set==final_cells,'no_footprint_overlap':len(covered)==len(covered_set),'all_blueprint_guids_unique':len(used_guids)==len(records),'all_position_keys_unique':len(used_positions)==len(records),'all_paired_blocks_have_mirrored_partner':all(b['symmetry_status']!='paired' or (b['kind'],b['variant'],canon(mirror_cell(c) for c in b['cells_local'])) in block_by_key for b in blocks),'all_game_coordinates_inside_0_to_99':all(all(0<=v<=99 for v in b['anchor_global']) for b in blocks),'header_size_5044':len(header)==HEADER_LEN,'all_records_48_bytes':all(len(r)==RECORD_LEN for r in records),'all_type_signatures_valid':all(r[:16] in (TYPE_1,TYPE_21,TYPE_22) for r in records),'bp_size_matches_records':len(bp_data)==HEADER_LEN+RECORD_LEN*len(records)},
 'user_in_game_import':T['import_status']
}
# Optional blocklist CSV. Disabled by default; no CSV is created unless requested.
blocklist_path = None
if args.include_blocklist:
    blocklist_path = BASE / (f'{slug}_{TARGET_LENGTH}_Blocklist.csv' if LANGUAGE == 'en' else f'{slug}_{TARGET_LENGTH}_Blockliste.csv')
    internal_columns = [
        'block_id','block_type','variant','anchor_x','anchor_y','anchor_z',
        'covered_cells','orientation','y_field_correction','symmetry_pair','symmetry_status',
        'position_bytes_32_35'
    ]
    translated_columns = {
        'en': {
            'block_id':'block_id','block_type':'block_type','variant':'variant',
            'anchor_x':'anchor_x','anchor_y':'anchor_y','anchor_z':'anchor_z',
            'covered_cells':'covered_cells','orientation':'orientation',
            'y_field_correction':'y_field_correction','symmetry_pair':'symmetry_pair',
            'symmetry_status':'symmetry_status','position_bytes_32_35':'position_bytes_32_35'
        },
        'de': {
            'block_id':'block_id','block_type':'blocktyp','variant':'variante',
            'anchor_x':'anker_x','anchor_y':'anker_y','anchor_z':'anker_z',
            'covered_cells':'belegte_zellen','orientation':'ausrichtung',
            'y_field_correction':'y_feldkorrektur','symmetry_pair':'symmetriepaar',
            'symmetry_status':'symmetriestatus','position_bytes_32_35':'positionsbytes_32_35'
        }
    }[LANGUAGE]
    with blocklist_path.open('w', newline='', encoding='utf-8-sig') as handle:
        writer = csv.DictWriter(handle, fieldnames=[translated_columns[k] for k in internal_columns])
        writer.writeheader()
        for block, record in zip(blocks, records):
            ax, ay, az = block['anchor_global']
            cells_text = ';'.join(f'{x}:{y}:{z}' for x,y,z in block['cells_global'])
            row = {
                'block_id': block['id'], 'block_type': block['kind'], 'variant': block['variant'],
                'anchor_x': ax, 'anchor_y': ay, 'anchor_z': az, 'covered_cells': cells_text,
                'orientation': block['orientation'], 'y_field_correction': block['ycorr'],
                'symmetry_pair': block['symmetry_pair'], 'symmetry_status': block['symmetry_status'],
                'position_bytes_32_35': record[32:36].hex(' ').upper()
            }
            writer.writerow({translated_columns[k]: value for k, value in row.items()})

# Write report last so it can include the optional blocklist path/status.
report['generated_blocklist'] = bool(blocklist_path)
report['blocklist'] = str(blocklist_path) if blocklist_path else None
report['csv_created'] = bool(blocklist_path)
if args.include_report:
    report_path=BASE/(f'{slug}_{TARGET_LENGTH}_Report.json' if LANGUAGE=='en' else f'{slug}_{TARGET_LENGTH}_Bericht.json')
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

print(json.dumps({
 'save_id':new_id,'bp':str(bp_path),'meta':str(meta_path),'blocklist':str(blocklist_path) if blocklist_path else None,
 'preview3d':str(preview3) if preview3 else None,'preview_iso':str(preview_iso) if preview_iso else None,
 'filter_compare':str(proj_path) if proj_path else None,'report':str(report_path) if report_path else None,
 'scale_percent_xyz':list(SCALE_PERCENT),'rotation_degrees_xyz':list(ROTATION_DEGREES),'x_alignment_mode':X_ALIGNMENT_MODE,'x_alignment_shift_model_units':X_ALIGNMENT_SHIFT,
 'grid':shape,'raw_surface':int(raw.sum()),'filled_solid':int(solid.sum()),'boundary_candidates':int(boundary_surface.sum()),'removed_embedded':int(raw.sum()-boundary_surface.sum()),'removed_low_visibility':int(boundary_surface.sum()-final_mask.sum()),'final_cells':len(final_cells),'mirror_diff':mirror_diff,'unmatched':len(unmatched_cells),'blocks':dict(counts),'variants':dict(variants),'total_blocks':len(blocks),'bytes':len(bp_data),
 'generated_previews':bool(args.include_previews),'generated_report':bool(args.include_report),'generated_blocklist':bool(blocklist_path),'blocklist':str(blocklist_path) if blocklist_path else None,'csv_created':bool(blocklist_path),'language':LANGUAGE
},indent=2))
