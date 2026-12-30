from pathlib import Path
import json, uuid, zipfile, csv, hashlib
from collections import Counter, defaultdict
import numpy as np
import trimesh
from scipy import ndimage as ndi
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch

BASE = Path('/mnt/data')
STL = BASE / 'krait_mk2(1).stl'
UNIT_SRC = BASE / '251a3804-c168-4ad4-9487-2af19f3c9d41.bp'
LARGE_SRC = BASE / '2x1x1 and 2x2x1 blocks.bp'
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
for args, expected in regression.items():
    got=pack_position(*args).hex(' ').upper()
    if got != expected: raise RuntimeError(f'Position encoder regression failed: {args}: {got} != {expected}')

# Load mesh and reproduce exact symmetry alignment + 65-cell pitch from first Krait run.
mesh = trimesh.load(str(STL), force='mesh')
if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces)==0:
    raise RuntimeError('STL did not load as a triangle mesh.')
if not np.isfinite(mesh.vertices).all():
    raise RuntimeError('STL has non-finite vertices.')
long_axis=int(np.argmax(mesh.extents))
if long_axis != 1:
    raise RuntimeError(f'Expected STL Y to be longest axis, got {long_axis}.')
if not mesh.is_watertight:
    raise RuntimeError('Mesh is no longer watertight; conservative cavity filling requires a closed mesh.')
pitch=float(mesh.extents[1]/64.0)
# Preserve the previous voxel lattice alignment, which gave a 64x65x13 raster.
X_ALIGNMENT_SHIFT=-0.518318697810173
mesh_aligned=mesh.copy()
mesh_aligned.apply_translation([X_ALIGNMENT_SHIFT,0,0])
vox=mesh_aligned.voxelized(pitch=pitch,method='subdivide')
raw=np.asarray(vox.matrix,dtype=bool)
shape=tuple(int(a) for a in raw.shape)
nx,ny,nz=shape
if ny != 65:
    raise RuntimeError(f'Expected 65 cells along Y, got {shape}.')
raw_cells={(int(x),int(y),int(z)) for x,y,z in np.argwhere(raw)}

# Cavity cleanup stage 1: fill the closed solid volume, then keep only its true
# 6-neighbour boundary cells. Any triangle-voxel embedded inside the closed
# body is removed. Since the STL is watertight, this is a reliable interior test.
filled_vox=vox.copy()
filled_vox.fill()
solid=np.asarray(filled_vox.matrix,dtype=bool)
if solid.shape != raw.shape:
    raise RuntimeError('Filled volume grid shape changed unexpectedly.')
external_boundary=solid & ~ndi.binary_erosion(
    solid, structure=ndi.generate_binary_structure(3,1), border_value=0)
boundary_surface=raw & external_boundary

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

# Symmetry around width X. Keep all unmatched source cells but force them to units.
def mirror_cell(c): return (nx-1-c[0],c[1],c[2])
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
visible_name='Krait Mk II - 65 Zellen - bereinigte symmetrische Aussenhuelle'
bp_path=BASE/f'{new_id}.bp'; meta_path=BASE/f'{new_id}.bpmeta'
bp_data=header+b''.join(records)
bp_path.write_bytes(bp_data)
meta={'_name':visible_name,'_folder':'','_version':META_VERSION}
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

# Per-block CSV with occupied cells.
csv_path=BASE/'Krait_Mk2_65_Bereinigte_Huelle_Blockliste.csv'
with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['block_id','type','variant','orientation','y_field_correction','anchor_local_x','anchor_local_y','anchor_local_z','anchor_game_x','anchor_game_y','anchor_game_z','bytes_32_35','symmetry_pair','symmetry_status','covered_local_cells','covered_game_cells','guid'])
    for b in blocks:
        w.writerow([b['id'],b['kind'],b['variant'],b['orientation'],b['ycorr'],*b['anchor_local'],*b['anchor_global'],b['position_bytes_32_35'],b['symmetry_pair'],b['symmetry_status'],json.dumps(b['cells_local'],separators=(',',':')),json.dumps(b['cells_global'],separators=(',',':')),b['guid']])

# Create block-based preview using actual footprints.
color_map={'1x1x1':(0.30,0.62,0.86,0.98),'2x1x1':(0.20,0.67,0.47,0.98),'2x2x1':(0.91,0.56,0.19,0.98),'asymmetric-detail':(0.86,0.22,0.32,0.99)}
face_ids=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
polys=[];facecols=[]
for b in blocks:
    cs=b['cells_global']; xs=[c[0] for c in cs];ys=[c[1] for c in cs];zs=[c[2] for c in cs]
    x0,x1=min(xs),max(xs)+1;y0,y1=min(ys),max(ys)+1;z0,z1=min(zs),max(zs)+1
    vv=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    ck='asymmetric-detail' if b['variant']=='asymmetric-detail' else b['kind']
    for face in face_ids:polys.append([vv[j] for j in face]);facecols.append(color_map[ck])

legend=[Patch(facecolor=color_map['1x1x1'],edgecolor='black',label=f'1×1×1 ({counts["1x1x1"]})'),Patch(facecolor=color_map['2x1x1'],edgecolor='black',label=f'2×1×1 ({counts["2x1x1"]})'),Patch(facecolor=color_map['2x2x1'],edgecolor='black',label=f'2×2×1 ({counts["2x2x1"]})'),Patch(facecolor=color_map['asymmetric-detail'],edgecolor='black',label=f'Asymmetrische Details ({len(unmatched_cells)})')]
preview3=BASE/'Krait_Mk2_65_Bereinigte_Huelle_3D.png'
views=[(24,-55,'Isometrisch'),(90,-90,'Draufsicht X/Y'),(0,-90,'Seitenansicht X/Z')]
fig=plt.figure(figsize=(18,7.5),dpi=180)
for i,(el,az,t) in enumerate(views,1):
    ax=fig.add_subplot(1,3,i,projection='3d')
    ax.add_collection3d(Poly3DCollection(polys,facecolors=facecols,edgecolors=(.05,.08,.12,.8),linewidths=.19))
    ax.set_xlim(BASE_X,BASE_X+nx);ax.set_ylim(BASE_Y,BASE_Y+ny);ax.set_zlim(BASE_Z,BASE_Z+nz);ax.set_box_aspect((nx,ny,nz));ax.view_init(elev=el,azim=az);ax.set_title(t)
    if i==1:ax.set_xlabel('X / Breite');ax.set_ylabel('Y / Länge');ax.set_zlabel('Z / Höhe')
    elif i==2:ax.set_xlabel('X / Breite');ax.set_ylabel('Y / Länge');ax.set_zticklabels([])
    else:ax.set_xlabel('X / Breite');ax.set_zlabel('Z / Höhe');ax.set_yticklabels([])
    ax.grid(True,alpha=.2);ax.set_xticks(range(BASE_X,BASE_X+nx+1,8));ax.set_yticks(range(BASE_Y,BASE_Y+ny+1,8));ax.set_zticks(range(BASE_Z,BASE_Z+nz+1,2))
fig.suptitle(f'{visible_name}\n{len(blocks):,} Blöcke | {len(final_cells):,} Hüllzellen | 64×65×13'.replace(',','.'),fontsize=14,y=.98)
fig.legend(handles=legend,loc='upper center',bbox_to_anchor=(.5,.90),ncol=4,frameon=False)
fig.text(.5,.035,f'Game XYZ: X {BASE_X}–{BASE_X+nx-1} | Y {BASE_Y}–{BASE_Y+ny-1} | Z {BASE_Z}–{BASE_Z+nz-1} · Innenraum leer',ha='center',fontsize=10)
fig.subplots_adjust(left=.01,right=.99,top=.82,bottom=.12,wspace=.06);fig.savefig(preview3,bbox_inches='tight');plt.close(fig)

preview_iso=BASE/'Krait_Mk2_65_Bereinigte_Huelle_Isometrisch.png'
fig=plt.figure(figsize=(12,10),dpi=200);ax=fig.add_subplot(111,projection='3d')
ax.add_collection3d(Poly3DCollection(polys,facecolors=facecols,edgecolors=(.05,.08,.12,.82),linewidths=.2))
ax.set_xlim(BASE_X,BASE_X+nx);ax.set_ylim(BASE_Y,BASE_Y+ny);ax.set_zlim(BASE_Z,BASE_Z+nz);ax.set_box_aspect((nx,ny,nz));ax.view_init(elev=25,azim=-55)
ax.set_xlabel('X – links/rechts');ax.set_ylabel('Y – vorne/hinten');ax.set_zlabel('Z – unten/oben');ax.set_title('Krait Mk II – 65 Zellen\nBereinigte, symmetrieorientierte Aussenhuelle',pad=18);ax.grid(True,alpha=.22);ax.legend(handles=legend,loc='upper left');plt.tight_layout();fig.savefig(preview_iso,bbox_inches='tight');plt.close(fig)

# Detailed diagnostic projections: raw surface / retained shell / removed raw candidates.
proj_path=BASE/'Krait_Mk2_65_Filtervergleich.png'
fig,axs=plt.subplots(2,3,figsize=(17,9))
arrs=[raw.any(axis=2),final_mask.any(axis=2),(raw&~final_mask).any(axis=2),raw.any(axis=1),final_mask.any(axis=1),(raw&~final_mask).any(axis=1)]
titles=['Rohoberfläche XY','Neue Hülle XY','Entfernt XY','Rohoberfläche XZ','Neue Hülle XZ','Entfernt XZ']
for ax,arr,title in zip(axs.ravel(),arrs,titles):ax.imshow(arr.T,origin='lower',cmap='gray_r',interpolation='nearest');ax.set_title(title);ax.set_aspect('equal')
fig.tight_layout();fig.savefig(proj_path,dpi=180);plt.close(fig)

# Report and README.
mirror_diff=int(np.count_nonzero(final_mask!=final_mask[::-1,:,:]))
report={
 'name':visible_name,'save_id':new_id,'game_version':META_VERSION,'source_stl':STL.name,
 'source_stl_sha256':hashlib.sha256(STL.read_bytes()).hexdigest(),
 'mesh_bounds':mesh.bounds.tolist(),'mesh_extents':mesh.extents.tolist(),'vertices':int(len(mesh.vertices)),'triangles':int(len(mesh.faces)),
 'mesh_watertight':bool(mesh.is_watertight),'winding_consistent':bool(mesh.is_winding_consistent),'connected_mesh_components':int(len(mesh.split(only_watertight=False))),
 'longest_stl_axis':'Y','target_long_axis_cells':65,'voxel_pitch_model_units':pitch,
 'x_symmetry_alignment_shift_model_units':X_ALIGNMENT_SHIFT,'voxel_grid_dimensions_X_Y_Z':list(shape),
 'raw_surface_voxels':int(raw.sum()),'filled_solid_voxels':int(solid.sum()),
 'true_boundary_surface_candidates':int(boundary_surface.sum()),
 'raw_surface_voxels_removed_as_embedded_or_internal':int(raw.sum()-boundary_surface.sum()),
 'cells_removed_by_26_direction_visibility_filter':int(boundary_surface.sum()-final_mask.sum()),
 'visibility_rule':'Keep only raw surface voxels on the boundary of the filled watertight solid, and require first-hit visibility from at least 2 of 26 lattice directions. This is a conservative discrete visibility proxy, not a continuous camera-ray proof.',
 'final_outer_surface_cells':int(len(final_cells)),
 'mirror_axis':'X (ship width)','mirror_plane_local_x':(nx-1)/2,'mirror_difference_cell_count':mirror_diff,
 'unmatched_source_voxels_kept_as_single_units':int(len(unmatched_cells)),'symmetry_core_cells':int(len(core_cells)),
 'symmetry_policy':'Exact retained raster geometry preserved. Large-block candidates in the exactly mirrored core are committed in mirrored pairs. Unmatched source cells remain 1x1x1; no counterpart geometry is invented.',
 'grid_origin_game_xyz':[BASE_X,BASE_Y,BASE_Z],'game_bounds_inclusive':{'min':[BASE_X,BASE_Y,BASE_Z],'max':[BASE_X+nx-1,BASE_Y+ny-1,BASE_Z+nz-1]},
 'counts_by_type':dict(counts),'counts_by_variant':dict(variants),'total_blueprint_blocks':len(blocks),
 'covered_surface_cells':len(covered_set),'interior_filled':False,
 'optimization':'Symmetry-constrained deterministic greedy exact cover: 2x2 tiles, then 2x1 strips, then 1x1 units. Not guaranteed globally minimal.',
 'orientation_map':{k:{'type':'2x1x1' if k.startswith('2x1') else '2x2x1','orientation':v['orientation'],'y_field_correction':v['ycorr'],'offsets':v['offsets']} for k,v in ORIENTATIONS.items()},
 'position_encoding':{'X_field':'(packed >> 2) & 0x1FF','Z_field':'(packed >> 11) & 0x1FF','Y_field':'((packed >> 20) & 0xFF) - 128 - y_field_correction (wrapped to 8 bits)','orientation':'(packed >> 28) & 0x0F','packed':'(X << 2) | (Z << 11) | (((Y + 128 + y_field_correction) & 0xFF) << 20) | (orientation << 28)','byte_order':'little-endian; record bytes 32..35'},
 'templates':{'unit_source':UNIT_SRC.name,'large_source':LARGE_SRC.name,'header_sha256':hashlib.sha256(header).hexdigest()},
 'validations':{'all_final_surface_cells_covered_exactly_once':covered_set==final_cells,'no_footprint_overlap':len(covered)==len(covered_set),'all_blueprint_guids_unique':len(used_guids)==len(records),'all_position_keys_unique':len(used_positions)==len(records),'all_paired_blocks_have_mirrored_partner':all(b['symmetry_status']!='paired' or (b['kind'],b['variant'],canon(mirror_cell(c) for c in b['cells_local'])) in block_by_key for b in blocks),'all_game_coordinates_inside_0_to_99':all(all(0<=v<=99 for v in b['anchor_global']) for b in blocks),'header_size_5044':len(header)==HEADER_LEN,'all_records_48_bytes':all(len(r)==RECORD_LEN for r in records),'all_type_signatures_valid':all(r[:16] in (TYPE_1,TYPE_21,TYPE_22) for r in records),'bp_size_matches_records':len(bp_data)==HEADER_LEN+RECORD_LEN*len(records)},
 'user_in_game_import':'Not yet tested; user should verify in game.'
}
report_path=BASE/'Krait_Mk2_65_Bereinigte_Huelle_Bericht.json'
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
readme_path=BASE/'README_Krait_Mk2_65_Bereinigte_Huelle.txt'
readme_path.write_text(f'''Approximately Up – Krait Mk II – 65 cells – cleaned outer hull\n\nBlueprint: {bp_path.name}\nVisible name: {visible_name}\nSource STL: {STL.name}\n\nRaster: {nx} x {ny} x {nz}; longest axis: 65 cells.\nRaw surface voxels: {raw.sum()}\nEmbedded/internal surface candidates removed: {raw.sum()-boundary_surface.sum()}\nAdditional low-visibility cells removed: {boundary_surface.sum()-final_mask.sum()}\nFinal surface cells: {len(final_cells)}\n\nBlock counts:\n- 1x1x1: {counts['1x1x1']}\n- 2x1x1: {counts['2x1x1']}\n- 2x2x1: {counts['2x2x1']}\n- total blocks: {len(blocks)}\n\nThe mesh is watertight. Cleanup fills the closed solid volume and keeps only its true boundary. A secondary 26-direction first-hit visibility filter removes cells visible from fewer than two sampled directions. This is a discrete visibility heuristic, not a proof of visibility from all possible viewpoints.\n\nThe exact filtered voxel occupancy is covered once each by the emitted block footprints. Symmetric large-block placements are paired across ship width whenever possible.\nIn-game import has not yet been confirmed.\n''',encoding='utf-8')

zip_path=BASE/'Krait_Mk2_65_Bereinigte_Huelle.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as zf:
    for pth in [bp_path,meta_path,readme_path,csv_path,report_path,preview3,preview_iso,proj_path]:zf.write(pth,pth.name)
with zipfile.ZipFile(zip_path) as zf:
    bad=zf.testzip()
    if bad:raise RuntimeError(f'ZIP integrity check failed: {bad}')
    testbp=zf.read(bp_path.name)
    if testbp!=bp_data:raise RuntimeError('BP bytes differ inside ZIP.')

print(json.dumps({
 'save_id':new_id,'bp':str(bp_path),'zip':str(zip_path),'preview3d':str(preview3),'preview_iso':str(preview_iso),'filter_compare':str(proj_path),'csv':str(csv_path),'report':str(report_path),
 'grid':shape,'raw_surface':int(raw.sum()),'filled_solid':int(solid.sum()),'boundary_candidates':int(boundary_surface.sum()),'removed_embedded':int(raw.sum()-boundary_surface.sum()),'removed_low_visibility':int(boundary_surface.sum()-final_mask.sum()),'final_cells':len(final_cells),'mirror_diff':mirror_diff,'unmatched':len(unmatched_cells),'blocks':dict(counts),'variants':dict(variants),'total_blocks':len(blocks),'bytes':len(bp_data),'zip_size':zip_path.stat().st_size
},indent=2))
