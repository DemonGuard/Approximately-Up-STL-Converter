from pathlib import Path
import json, uuid, zipfile, csv, hashlib, itertools
from collections import Counter, defaultdict
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch

BASE = Path('/mnt/data')
STL = BASE / 'Small Version Rickerts Ship(1).stl'
UNIT_SRC = BASE / '251a3804-c168-4ad4-9487-2af19f3c9d41.bp'
LARGE_SRC = BASE / '2x1x1 and 2x2x1 blocks.bp'
HEADER_LEN = 5044
RECORD_LEN = 48
META_VERSION = '1.0.327'
TYPE_1 = bytes.fromhex('23372f57ef7420480100000000000000')
TYPE_21 = bytes.fromhex('d000f6459a6eba650100000000000000')
TYPE_22 = bytes.fromhex('a402a0d04566fe300100000000000000')

# ---- Read and validate authentic user-confirmed templates. ----
def read_bp(path):
    data = path.read_bytes()
    if len(data) < HEADER_LEN or (len(data)-HEADER_LEN) % RECORD_LEN:
        raise ValueError(f'Invalid BP structure: {path.name}')
    return data[:HEADER_LEN], [data[i:i+RECORD_LEN] for i in range(HEADER_LEN, len(data), RECORD_LEN)]

unit_header, unit_records = read_bp(UNIT_SRC)
large_header, large_records = read_bp(LARGE_SRC)
if unit_header != large_header:
    raise RuntimeError('Template headers do not match.')
if not unit_records or any(r[:16] != TYPE_1 for r in unit_records):
    raise RuntimeError('1x1x1 source does not contain only verified unit records.')
if len(large_records) != 6:
    raise RuntimeError('Expected exactly six authentic large-block orientation templates.')
header = unit_header
unit_template = unit_records[0]
unit_pos = unit_template[32:36]
unit_ori = (int.from_bytes(unit_pos, 'little') >> 28) & 0xF
if unit_ori != 1:
    raise RuntimeError(f'Unexpected unit orientation nibble: {unit_ori}')

# The six orientations were validated by the user's mixed-block cube tests.
ORIENTATIONS = {
    '2x1_X': {'type': TYPE_21, 'orientation': 9, 'ycorr': 0, 'offsets': [(0,0,0),(1,0,0)]},
    '2x1_Y': {'type': TYPE_21, 'orientation': 6, 'ycorr': 0, 'offsets': [(0,0,0),(0,1,0)]},
    '2x1_Z': {'type': TYPE_21, 'orientation': 8, 'ycorr': 0, 'offsets': [(0,0,0),(0,0,1)]},
    '2x2_XY': {'type': TYPE_22, 'orientation': 6, 'ycorr': 0, 'offsets': [(0,0,0),(1,0,0),(0,1,0),(1,1,0)]},
    '2x2_XZ': {'type': TYPE_22, 'orientation': 8, 'ycorr': 0, 'offsets': [(0,0,0),(1,0,0),(0,0,1),(1,0,1)]},
    '2x2_YZ': {'type': TYPE_22, 'orientation': 1, 'ycorr': 128, 'offsets': [(0,0,0),(0,1,0),(0,0,1),(0,1,1)]},
}
large_templates = {}
for r in large_records:
    p = int.from_bytes(r[32:36], 'little')
    key = (r[:16], (p >> 28) & 0xF)
    if key in large_templates:
        raise RuntimeError(f'Duplicate large template: {key}')
    large_templates[key] = r
for name, spec in ORIENTATIONS.items():
    if (spec['type'], spec['orientation']) not in large_templates:
        raise RuntimeError(f'Missing authentic template for {name}')

# ---- Position encoding already confirmed in-game with unit tests and mixed cubes. ----
def pack_position(x, y, z, orientation, y_field_correction=0):
    if not all(isinstance(v, int) for v in (x,y,z,orientation,y_field_correction)):
        raise TypeError('Position components must be integers.')
    if not (0 <= x <= 511 and 0 <= z <= 511 and 0 <= y <= 127):
        raise ValueError(f'Coordinate out of supported calibrated range: {(x,y,z)}')
    if not 0 <= orientation <= 15:
        raise ValueError('Orientation nibble out of range.')
    yraw = (y + 128 + y_field_correction) & 0xFF
    packed = (x << 2) | (z << 11) | (yraw << 20) | (orientation << 28)
    return packed.to_bytes(4, 'little')

# Regression tests using points confirmed by the user.
known = {
    (36,20,50,1,0): '90 90 41 19',
    (84,1,48,1,0): '50 81 11 18',
    (34,67,84,1,0): '88 A0 32 1C',
    (49,37,18,1,0): 'C4 90 50 1A',
}
for args, expected in known.items():
    actual = pack_position(*args).hex(' ').upper()
    if actual != expected:
        raise RuntimeError(f'Coordinate encoder regression: {args}: {actual} != {expected}')

# ---- Load STL, voxelize the surface at exactly 40 cells along the longest axis. ----
mesh = trimesh.load(str(STL), force='mesh')
if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
    raise RuntimeError('STL did not load as a triangle mesh.')
if not np.isfinite(mesh.vertices).all():
    raise RuntimeError('STL contains non-finite vertices.')
long_axis = int(np.argmax(mesh.extents))
if long_axis != 1:
    raise RuntimeError(f'Expected the longest axis to be STL Y, found {long_axis}.')
pitch = float(mesh.extents[long_axis] / 39.0)
vox = mesh.voxelized(pitch=pitch, method='subdivide')
occ_matrix = np.asarray(vox.matrix, dtype=bool)
shape = tuple(int(v) for v in occ_matrix.shape)
if shape[1] != 40:
    raise RuntimeError(f'Expected 40 cells along the longest axis, got grid {shape}.')
raw_cells = {(int(x),int(y),int(z)) for x,y,z in np.argwhere(occ_matrix)}
if not raw_cells:
    raise RuntimeError('Surface voxelization returned no occupied cells.')

# Detect near-perfect mirror symmetry across ship width (local X).
nx, ny, nz = shape
def mirror_cell(c):
    return (nx - 1 - c[0], c[1], c[2])
unmatched_cells = {c for c in raw_cells if mirror_cell(c) not in raw_cells}
core_cells = raw_cells - unmatched_cells
if any(mirror_cell(c) not in core_cells for c in core_cells):
    raise RuntimeError('The symmetric core is not exactly mirror-closed.')
mirror_difference = int(np.count_nonzero(occ_matrix != occ_matrix[::-1,:,:]))

# Place the model in the center of the 100x100x100 build region.
BASE_X = (100 - nx) // 2
BASE_Y = (100 - ny) // 2
BASE_Z = (100 - nz) // 2

def global_cell(c):
    return (BASE_X+c[0], BASE_Y+c[1], BASE_Z+c[2])

# ---- Symmetry-aware block covering. ----
# Symmetric candidates are always committed together. Non-mirrored tiny cells
# are deliberately kept as 1x1x1 to preserve the original STL geometry.
remaining = set(core_cells)
blocks = []
next_pair = 1
block_id = 1

def canon(cells):
    return tuple(sorted(cells))

def add_block(kind, variant, cells, orientation, ycorr, pair_id, symmetry_status):
    global block_id
    cells = tuple(sorted(cells))
    anchor = (min(c[0] for c in cells), min(c[1] for c in cells), min(c[2] for c in cells))
    blocks.append({
        'id': f'B{block_id:04d}', 'kind': kind, 'variant': variant,
        'cells_local': cells, 'anchor_local': anchor,
        'cells_global': tuple(global_cell(c) for c in cells),
        'anchor_global': global_cell(anchor),
        'orientation': orientation, 'ycorr': ycorr,
        'symmetry_pair': pair_id, 'symmetry_status': symmetry_status,
    })
    block_id += 1

# Prefer 2x2 surface tiles, then 2x1 edge/strip blocks; within each size,
# the order is deterministic. Every asymmetric operation is mirrored.
for variant in ['2x2_XY','2x2_XZ','2x2_YZ','2x1_X','2x1_Y','2x1_Z']:
    spec = ORIENTATIONS[variant]
    offsets = spec['offsets']
    candidate_pairs = set()
    for x,y,z in sorted(core_cells):
        cells = canon((x+dx,y+dy,z+dz) for dx,dy,dz in offsets)
        if not all(c in core_cells for c in cells):
            continue
        mirrored = canon(mirror_cell(c) for c in cells)
        if cells > mirrored:
            continue
        S, M = set(cells), set(mirrored)
        # A mirrored pair that partially overlaps itself cannot be placed twice.
        if S != M and (S & M):
            continue
        candidate_pairs.add((cells, mirrored))
    for cells, mirrored in sorted(candidate_pairs):
        S, M = set(cells), set(mirrored)
        if S == M:
            if S <= remaining:
                remaining -= S
                pid = f'SYM-{next_pair:04d}'; next_pair += 1
                add_block('2x2x1' if variant.startswith('2x2') else '2x1x1', variant, cells,
                          spec['orientation'], spec['ycorr'], pid, 'self-mirrored')
        elif S <= remaining and M <= remaining:
            remaining -= (S | M)
            pid = f'SYM-{next_pair:04d}'; next_pair += 1
            kind = '2x2x1' if variant.startswith('2x2') else '2x1x1'
            add_block(kind, variant, cells, spec['orientation'], spec['ycorr'], pid, 'paired')
            add_block(kind, variant, mirrored, spec['orientation'], spec['ycorr'], pid, 'paired')

# Remaining symmetric cells become mirrored unit-block pairs or center-plane units.
# First pair the exact symmetric core leftovers.
seen = set()
for c in sorted(remaining):
    if c in seen:
        continue
    mc = mirror_cell(c)
    if mc not in remaining:
        raise RuntimeError(f'Unpaired cell remains in symmetric core: {c}')
    pid = f'SYM-{next_pair:04d}'; next_pair += 1
    if mc == c:
        add_block('1x1x1', 'unit', (c,), 1, 0, pid, 'self-mirrored')
        seen.add(c)
    else:
        add_block('1x1x1', 'unit', (c,), 1, 0, pid, 'paired')
        add_block('1x1x1', 'unit', (mc,), 1, 0, pid, 'paired')
        seen.add(c); seen.add(mc)
remaining.clear()
# Preserve five non-mirrored source details without inventing their counterpart.
for c in sorted(unmatched_cells):
    add_block('1x1x1', 'asymmetric-detail', (c,), 1, 0, f'ASYM-{block_id:04d}', 'unpaired-source-detail')

# ---- Validate exact one-time surface coverage, symmetry, positions, types. ----
covered = [c for b in blocks for c in b['cells_local']]
covered_set = set(covered)
if len(covered) != len(covered_set):
    raise RuntimeError('Block footprints overlap.')
if covered_set != raw_cells:
    raise RuntimeError(f'Coverage mismatch: missing={len(raw_cells-covered_set)}, extra={len(covered_set-raw_cells)}')

# Check that every paired block has an exact mirrored partner of same type/variant.
block_by_key = {}
for b in blocks:
    block_by_key[(b['kind'],b['variant'],canon(b['cells_local']))] = b
mirrored_pair_checks = 0
for b in blocks:
    if b['symmetry_status'] == 'paired':
        mkey = (b['kind'],b['variant'],canon(mirror_cell(c) for c in b['cells_local']))
        if mkey not in block_by_key:
            raise RuntimeError(f'Missing mirrored block for {b["id"]}')
        mirrored_pair_checks += 1

counts = Counter(b['kind'] for b in blocks)
variant_counts = Counter(b['variant'] for b in blocks)
if sum(len(b['cells_local']) for b in blocks) != len(raw_cells):
    raise RuntimeError('Footprint cell count does not equal source occupancy.')

# ---- Build BP records. ----
used_guids = set()
used_positions = set()
records = []
for b in blocks:
    x,y,z = b['anchor_global']
    if not (0 <= x <= 99 and 0 <= y <= 99 and 0 <= z <= 99):
        raise RuntimeError(f'Block anchor outside build area: {b["id"]} {b["anchor_global"]}')
    if b['kind'] == '1x1x1':
        template = unit_template
    else:
        typ = TYPE_21 if b['kind'] == '2x1x1' else TYPE_22
        template = large_templates[(typ,b['orientation'])]
    pos = pack_position(x,y,z,b['orientation'],b['ycorr'])
    if pos in used_positions:
        raise RuntimeError(f'Duplicate packed position: {b["id"]} at {pos.hex(" ")}')
    used_positions.add(pos)
    gid = uuid.uuid4().bytes_le
    if gid in used_guids:
        raise RuntimeError('GUID collision.')
    used_guids.add(gid)
    rec = bytearray(template)
    rec[16:32] = gid
    rec[32:36] = pos
    records.append(bytes(rec))
    b['position_bytes_32_35'] = pos.hex(' ').upper()
    b['guid'] = str(uuid.UUID(bytes_le=gid))

# Validate type signatures and record sizes.
if any(len(r) != RECORD_LEN for r in records):
    raise RuntimeError('Record length validation failed.')
if len({r[16:32] for r in records}) != len(records):
    raise RuntimeError('GUID uniqueness validation failed.')
if len({r[32:36] for r in records}) != len(records):
    raise RuntimeError('Packed position uniqueness validation failed.')

save_id = str(uuid.uuid4())
visible_name = 'Rickerts Ship - 40 Zellen - symmetrische Huelle'
bp_path = BASE / f'{save_id}.bp'
meta_path = BASE / f'{save_id}.bpmeta'
meta = {'_name':visible_name,'_folder':'','_version':META_VERSION}
bp_data = header + b''.join(records)
bp_path.write_bytes(bp_data)
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

# ---- Detailed coordinate CSV. ----
csv_path = BASE / 'Rickerts_Ship_40_Symmetrische_Huelle_Blockliste.csv'
with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
    w = csv.writer(f, delimiter=';')
    w.writerow(['block_id','type','variant','orientation_nibble','y_field_correction',
                'anchor_local_x','anchor_local_y','anchor_local_z',
                'anchor_game_x','anchor_game_y','anchor_game_z','bytes_32_35',
                'symmetry_pair','symmetry_status','covered_local_cells','covered_game_cells','guid'])
    for b in blocks:
        w.writerow([b['id'],b['kind'],b['variant'],b['orientation'],b['ycorr'],
                    *b['anchor_local'],*b['anchor_global'],b['position_bytes_32_35'],
                    b['symmetry_pair'],b['symmetry_status'],
                    json.dumps(b['cells_local'],separators=(',',':')),
                    json.dumps(b['cells_global'],separators=(',',':')),b['guid']])

# ---- 3D preview, using exactly the footprints encoded in the BP. ----
color_map = {
    '1x1x1': (0.32,0.63,0.86,0.98),
    '2x1x1': (0.20,0.68,0.48,0.98),
    '2x2x1': (0.92,0.57,0.20,0.98),
    'asymmetric-detail': (0.88,0.25,0.35,0.99),
}
face_ids = [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def block_polys(block_list):
    polys=[]; fcols=[]; edges=[]
    for b in block_list:
        cells=b['cells_global']
        xs=[c[0] for c in cells]; ys=[c[1] for c in cells]; zs=[c[2] for c in cells]
        x0,x1=min(xs),max(xs)+1; y0,y1=min(ys),max(ys)+1; z0,z1=min(zs),max(zs)+1
        v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
           (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        color_key = 'asymmetric-detail' if b['variant'] == 'asymmetric-detail' else b['kind']
        for face in face_ids:
            polys.append([v[j] for j in face]); fcols.append(color_map[color_key])
    return polys,fcols

polys,fcols=block_polys(blocks)
views=[(24,-55,'Isometrisch'),(90,-90,'Draufsicht X/Y'),(0,-90,'Seitenansicht X/Z')]
preview_3d=BASE/'Rickerts_Ship_40_Symmetrische_Huelle_3D.png'
fig=plt.figure(figsize=(18,7.5),dpi=180)
for i,(elev,azim,title) in enumerate(views,1):
    ax=fig.add_subplot(1,3,i,projection='3d')
    pc=Poly3DCollection(polys,facecolors=fcols,edgecolors=(0.06,0.09,0.13,0.78),linewidths=0.20)
    ax.add_collection3d(pc)
    ax.set_xlim(BASE_X,BASE_X+nx); ax.set_ylim(BASE_Y,BASE_Y+ny); ax.set_zlim(BASE_Z,BASE_Z+nz)
    ax.set_box_aspect((nx,ny,nz)); ax.view_init(elev=elev,azim=azim)
    ax.set_title(title)
    if i == 1:
        ax.set_xlabel('X / Breite'); ax.set_ylabel('Y / Länge'); ax.set_zlabel('Z / Höhe')
    elif i == 2:
        ax.set_xlabel('X / Breite'); ax.set_ylabel('Y / Länge'); ax.set_zlabel('')
        ax.set_zticklabels([])
    else:
        ax.set_xlabel('X / Breite'); ax.set_ylabel(''); ax.set_zlabel('Z / Höhe')
        ax.set_yticklabels([])
    ax.grid(True,alpha=.20)
    ax.set_xticks(range(BASE_X,BASE_X+nx+1,5))
    ax.set_yticks(range(BASE_Y,BASE_Y+ny+1,5))
    ax.set_zticks(range(BASE_Z,BASE_Z+nz+1,2))
fig.suptitle(f'{visible_name}\n{len(blocks):,} Blöcke | Raster {nx}×{ny}×{nz} | symmetrieorientierte Blockverteilung'.replace(',', '.'),fontsize=15,y=.98)
legend=[Patch(facecolor=color_map['1x1x1'],edgecolor='black',label=f'1×1×1 ({counts["1x1x1"]})'),
        Patch(facecolor=color_map['2x1x1'],edgecolor='black',label=f'2×1×1 ({counts["2x1x1"]})'),
        Patch(facecolor=color_map['2x2x1'],edgecolor='black',label=f'2×2×1 ({counts["2x2x1"]})'),
        Patch(facecolor=color_map['asymmetric-detail'],edgecolor='black',label=f'Unsymmetrische Details ({len(unmatched_cells)})')]
fig.legend(handles=legend,loc='upper center',bbox_to_anchor=(.5,.90),ncol=4,frameon=False)
fig.text(.5,.035,f'Game-Koordinaten X {BASE_X}–{BASE_X+nx-1} | Y {BASE_Y}–{BASE_Y+ny-1} | Z {BASE_Z}–{BASE_Z+nz-1} · Innenraum leer',ha='center',fontsize=10)
fig.subplots_adjust(left=.015,right=.985,top=.82,bottom=.12,wspace=.06)
fig.savefig(preview_3d,bbox_inches='tight'); plt.close(fig)

preview_iso=BASE/'Rickerts_Ship_40_Symmetrische_Huelle_Isometrisch.png'
fig=plt.figure(figsize=(12,10),dpi=200)
ax=fig.add_subplot(111,projection='3d')
pc=Poly3DCollection(polys,facecolors=fcols,edgecolors=(0.06,0.09,0.13,0.82),linewidths=0.22)
ax.add_collection3d(pc)
ax.set_xlim(BASE_X,BASE_X+nx); ax.set_ylim(BASE_Y,BASE_Y+ny); ax.set_zlim(BASE_Z,BASE_Z+nz)
ax.set_box_aspect((nx,ny,nz)); ax.view_init(elev=25,azim=-55)
ax.set_xlabel('X – links/rechts'); ax.set_ylabel('Y – vorne/hinten'); ax.set_zlabel('Z – unten/oben')
ax.set_title('Rickerts Ship – 40 Zellen\nSymmetrieorientierte gemischte Hüllenblöcke',pad=18)
ax.grid(True,alpha=.22)
ax.legend(handles=legend,loc='upper left')
plt.tight_layout(); fig.savefig(preview_iso,bbox_inches='tight'); plt.close(fig)

# ---- Report, README and ZIP. ----
mirrored_large_counts = defaultdict(int)
for b in blocks:
    if b['kind'] in ('2x1x1','2x2x1'):
        mirrored_large_counts[b['variant']] += 1

report = {
 'name':visible_name,'save_id':save_id,'game_version':META_VERSION,
 'source_stl':STL.name,'source_stl_sha256':hashlib.sha256(STL.read_bytes()).hexdigest(),
 'mesh_bounds':mesh.bounds.tolist(),'mesh_extents':mesh.extents.tolist(),
 'vertices':int(len(mesh.vertices)),'triangles':int(len(mesh.faces)),
 'mesh_watertight':bool(mesh.is_watertight),'connected_components':int(len(mesh.split(only_watertight=False))),
 'longest_stl_axis':'Y','target_long_axis_cells':40,'voxel_pitch_model_units':pitch,
 'voxel_grid_dimensions_X_Y_Z':list(shape),'raw_surface_voxels':len(raw_cells),
 'mirror_axis':'X (ship width)','mirror_plane_local_x':(nx-1)/2,
 'raw_mirror_difference_cell_count':mirror_difference,
 'unmatched_source_voxels_kept_as_single_units':len(unmatched_cells),
 'symmetry_policy':'Keep the exact rasterized STL occupancy. Form large-block placements in mirrored pairs across X whenever matching footprints exist. Keep the 5 unmatched source cells as 1x1x1 rather than invent mirrored geometry.',
 'symmetry_core_cells':len(core_cells),'symmetry_paired_large_block_records':sum(1 for b in blocks if b['kind'] in ('2x1x1','2x2x1') and b['symmetry_status']=='paired'),
 'grid_origin_game_xyz':[BASE_X,BASE_Y,BASE_Z],
 'game_bounds_inclusive':{'min':[BASE_X,BASE_Y,BASE_Z],'max':[BASE_X+nx-1,BASE_Y+ny-1,BASE_Z+nz-1]},
 'counts_by_type':dict(counts),'counts_by_variant':dict(variant_counts),'total_blueprint_blocks':len(blocks),
 'covered_surface_cells':len(covered_set),'interior_filled':False,
 'optimization':'Symmetry-constrained greedy exact-cover heuristic: paired 2x2x1 footprints first, then paired 2x1x1 footprints, then 1x1x1 cells. Not claimed globally optimal.',
 'orientation_map':{k:{'type':'2x1x1' if k.startswith('2x1') else '2x2x1','orientation':v['orientation'],'y_field_correction':v['ycorr'],'offsets':v['offsets']} for k,v in ORIENTATIONS.items()},
 'position_encoding':{'X_field':'(packed >> 2) & 0x1FF','Z_field':'(packed >> 11) & 0x1FF','Y_field':'((packed >> 20) & 0xFF) - 128 - y_field_correction (wrapped to 8 bits)','orientation':'(packed >> 28) & 0x0F','packed':'(X << 2) | (Z << 11) | (((Y + 128 + y_field_correction) & 0xFF) << 20) | (orientation << 28)','byte_order':'little-endian; record bytes 32..35'},
 'templates':{'unit_source':UNIT_SRC.name,'large_source':LARGE_SRC.name,'header_sha256':hashlib.sha256(header).hexdigest()},
 'validations':{'all_source_surface_cells_covered_exactly_once':True,'no_footprint_overlap':True,
  'all_blueprint_guids_unique':len(used_guids)==len(records),'all_position_keys_unique':len(used_positions)==len(records),
  'all_paired_blocks_have_mirrored_partner':all(b['symmetry_status']!='paired' or (b['kind'],b['variant'],canon(mirror_cell(c) for c in b['cells_local'])) in block_by_key for b in blocks),
  'all_game_coordinates_inside_0_to_99':True,'header_size_5044':len(header)==HEADER_LEN,
  'all_records_48_bytes':all(len(r)==RECORD_LEN for r in records),'all_type_signatures_valid':all((r[:16] in (TYPE_1,TYPE_21,TYPE_22)) for r in records),
  'bp_size_matches_records':len(bp_data)==HEADER_LEN+RECORD_LEN*len(records)},
 'user_in_game_import':'Not yet tested for this mixed STL output.'
}
report_path=BASE/'Rickerts_Ship_40_Symmetrische_Huelle_Bericht.json'
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

readme=BASE/'README_Rickerts_Ship_40_Symmetrische_Huelle.txt'
readme.write_text(f'''Approximately Up – Rickerts Ship, 40-cell symmetric mixed-block hull\n\nBlueprint: {bp_path.name}\nVisible name: {visible_name}\n\nSTL surface only; interior remains empty.\nLongest dimension: 40 grid cells.\nGrid dimensions X/Y/Z: {nx} x {ny} x {nz}.\nSurface cells: {len(raw_cells)}.\nTotal BP blocks: {len(blocks)}.\n\nBlock counts:\n- 1x1x1: {counts['1x1x1']}\n- 2x1x1: {counts['2x1x1']}\n- 2x2x1: {counts['2x2x1']}\n\nSymmetry handling:\n- The source mesh is nearly mirrored across its width (X).\n- {len(unmatched_cells)} raster cells have no exact mirror counterpart.\n- These source cells are preserved as 1x1x1 details; no geometry was invented.\n- All feasible larger-block placements in the symmetric core were paired across X.\n\nThe block cover is exact: each rasterized occupied surface cell belongs to exactly one block footprint.\nThe optimization is a deterministic symmetry-constrained greedy heuristic, not a proof of globally minimal block count.\nThe game import of this specific mixed STL blueprint still needs user verification.\n''',encoding='utf-8')

zip_path=BASE/'Rickerts_Ship_40_Symmetrische_Huelle.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as zf:
    for p in [bp_path,meta_path,readme,csv_path,report_path,preview_3d,preview_iso]:
        zf.write(p,p.name)
with zipfile.ZipFile(zip_path) as zf:
    bad=zf.testzip()
    if bad: raise RuntimeError(f'ZIP integrity check failed: {bad}')
    bp_check=zf.read(bp_path.name)
    if bp_check[:HEADER_LEN] != header or len(bp_check) != HEADER_LEN + RECORD_LEN*len(records):
        raise RuntimeError('ZIP BP verification failed.')

print(json.dumps({
 'stl':STL.name,'shape':shape,'raw_voxels':len(raw_cells),'unmatched_mirror_cells':len(unmatched_cells),
 'counts':dict(counts),'variant_counts':dict(variant_counts),'total_blocks':len(blocks),
 'origin':[BASE_X,BASE_Y,BASE_Z],'bounds':[[BASE_X,BASE_Y,BASE_Z],[BASE_X+nx-1,BASE_Y+ny-1,BASE_Z+nz-1]],
 'bp':str(bp_path),'zip':str(zip_path),'preview3d':str(preview_3d),'preview_iso':str(preview_iso),'csv':str(csv_path),'report':str(report_path),
 'mirror_pairs_validated':mirrored_pair_checks,'size_bp':len(bp_data),'size_zip':zip_path.stat().st_size
},indent=2))
