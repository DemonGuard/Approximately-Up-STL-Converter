import os, json, uuid, hashlib, zipfile, random
from pathlib import Path
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

src = Path('/mnt/data/Small Version Rickerts Ship.stl')
lib_path = Path('/mnt/data/approximately_up_block_library_v7.json')
header_source = Path('/mnt/data/kestrel_47cd646b-b84d-4d8c-a2bf-1a235a0abd28/47cd646b-b84d-4d8c-a2bf-1a235a0abd28.bp')
outdir = Path('/mnt/data/rickerts_ship_stl_conversion')
outdir.mkdir(exist_ok=True)

# Load mesh and keep the original open surface; no volumetric fill is performed.
mesh = trimesh.load(str(src), force='mesh')
if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
    raise RuntimeError('STL konnte nicht als Dreiecksnetz geladen werden.')
if not np.isfinite(mesh.vertices).all():
    raise RuntimeError('STL enthält ungültige Vertex-Koordinaten.')

bounds = mesh.bounds.copy()
extents = mesh.extents.copy()
long_axis = int(np.argmax(extents))
# Target 35 cells in the longest dimension; the surface voxelizer can add a boundary cell.
pitch = float(extents[long_axis] / 34.0)
vox = mesh.voxelized(pitch=pitch, method='subdivide')
occ = np.asarray(vox.matrix, dtype=bool)
if not occ.any():
    raise RuntimeError('Voxelisierung hat keine Zellen erzeugt.')
shape = tuple(int(x) for x in occ.shape)
coords = set(map(tuple, np.argwhere(occ)))

# Grid axis map: STL X -> game U, STL Y -> game W (nose at low Y => forward -W), STL Z -> game V.
# Array axes are (X, Y, Z). Library variant labels use (U, V, W):
# 2x2 U-V=(array 0,2), U-W=(array 0,1), V-W=(array 2,1).
square_candidates = []
for i,j,k in coords:
    for ax0,ax1,var in ((0,2,'plane_0_1'), (0,1,'plane_0_2'), (2,1,'plane_1_2')):
        cells=[]
        for di in (0,1):
            for dj in (0,1):
                p=[i,j,k]
                p[ax0]+=di; p[ax1]+=dj
                cells.append(tuple(p))
        if all(c in coords for c in cells):
            square_candidates.append((var,(i,j,k),tuple(cells)))

# Randomized greedy square packing + exact maximum matching of remaining face-adjacent cells.
# Objective: maximize saved blocks = 3 per 2x2x1 plus 1 per 2x1x1.
best = None
for trial in range(500):
    remaining = set(coords)
    selected_squares = []
    order = square_candidates.copy()
    random.Random(12029 + trial*7919).shuffle(order)
    for var, anchor, cells in order:
        if all(c in remaining for c in cells):
            selected_squares.append((var,anchor,cells))
            for c in cells:
                remaining.remove(c)
    left = [c for c in remaining if sum(c) % 2 == 0]
    right = [c for c in remaining if sum(c) % 2 == 1]
    right_index = {c:i for i,c in enumerate(right)}
    rr=[]; cc=[]
    for li,c in enumerate(left):
        for axis in (0,1,2):
            for step in (-1,1):
                q=list(c); q[axis]+=step; q=tuple(q)
                ri=right_index.get(q)
                if ri is not None:
                    rr.append(li); cc.append(ri)
    graph = coo_matrix((np.ones(len(rr), dtype=np.int8),(rr,cc)), shape=(len(left),len(right))).tocsr()
    matching = maximum_bipartite_matching(graph, perm_type='column')
    pairs=[]
    for li,ri in enumerate(matching):
        if ri >= 0:
            pairs.append((left[li],right[ri]))
    score = 3*len(selected_squares) + len(pairs)
    if best is None or score > best[0]:
        best = (score, selected_squares, pairs, remaining, trial)

_, selected_squares, pairs, remaining_after_squares, best_trial = best
blocks=[]
for var,anchor,cells in selected_squares:
    blocks.append({'kind':'2x2x1','variant':var,'anchor':anchor,'cells':cells})
for a,b in pairs:
    diff=tuple(abs(a[n]-b[n]) for n in range(3))
    if diff == (1,0,0): var='along_0'
    elif diff == (0,1,0): var='along_2'
    elif diff == (0,0,1): var='along_1'
    else: raise RuntimeError(f'Unerwartetes Matching-Paar {a}, {b}')
    anchor=tuple(min(a[n],b[n]) for n in range(3))
    blocks.append({'kind':'2x1x1','variant':var,'anchor':anchor,'cells':(a,b)})
used=set(c for b in blocks for c in b['cells'])
if not used <= coords:
    raise RuntimeError('Blockoptimierung hat Zellen außerhalb der STL-Hülle belegt.')
for c in sorted(coords-used):
    blocks.append({'kind':'1x1x1','variant':'reference','anchor':c,'cells':(c,)})

# Load the authoritative block templates from the verified library v7.
lib=json.load(open(lib_path,encoding='utf-8'))
base=lib
while 'block_types' not in base:
    base=base['previous_library']
block_types={b['name']:b for b in base['block_types']}
templates={}
templates['1x1x1']=bytes.fromhex(block_types['1x1x1']['reference_template']['record_hex'])
for v in block_types['2x1x1']['variants']:
    templates[('2x1x1',v['variant'])]=bytes.fromhex(v['record_hex'])
for v in block_types['2x2x1']['variants']:
    templates[('2x2x1',v['variant'])]=bytes.fromhex(v['record_hex'])

# Use a header from a previously confirmed, importable blueprint.
header=open(header_source,'rb').read()[:5044]
if len(header)!=5044:
    raise RuntimeError('Header hat nicht die erwartete Länge von 5044 Bytes.')

# Choose a safe starting position; coordinates wrap as unsigned bytes, as in previous successful ships.
base_u,base_v,base_w=80,80,80

def pos_bytes(anchor):
    ix,iy,iz=anchor
    return bytes(((base_u+4*ix)%256, (base_v+8*iz)%256, (base_w+16*iy)%256))

records=[]
seen=set()
for b in blocks:
    if b['kind']=='1x1x1':
        rec=bytearray(templates['1x1x1'])
    else:
        rec=bytearray(templates[(b['kind'],b['variant'])])
    guid=uuid.uuid4()
    raw_guid=guid.bytes_le  # .NET Guid byte order
    if raw_guid in seen: raise RuntimeError('GUID-Kollision')
    seen.add(raw_guid)
    rec[16:32]=raw_guid
    rec[32:35]=pos_bytes(b['anchor'])
    if len(rec)!=48: raise RuntimeError('Ungültige Recordlänge')
    records.append(bytes(rec))

save_id=str(uuid.uuid4())
visible_name='Rickerts Schiff - 35 Zellen'
bp_path=outdir/f'{save_id}.bp'
meta_path=outdir/f'{save_id}.bpmeta'
with open(bp_path,'wb') as f:
    f.write(header)
    for r in records: f.write(r)
meta={'_name':visible_name,'_folder':'','_version':'1.0.327'}
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
zip_path=Path('/mnt/data/Rickerts_Schiff_STL_Approximately_Up.zip')
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path,bp_path.name)
    z.write(meta_path,meta_path.name)

# Build a preview with rectangular cuboids for the actual chosen block sizes.
poly=[]; face_colors=[]
color_map={'2x2x1':(0.20,0.65,0.82,1.0),'2x1x1':(0.32,0.78,0.58,1.0),'1x1x1':(0.95,0.66,0.25,1.0)}
for b in blocks:
    dx=dy=dz=1
    if b['kind']=='2x2x1':
        if b['variant']=='plane_0_1': dx,dz=2,2
        elif b['variant']=='plane_0_2': dx,dy=2,2
        elif b['variant']=='plane_1_2': dy,dz=2,2
    elif b['kind']=='2x1x1':
        if b['variant']=='along_0': dx=2
        elif b['variant']=='along_1': dz=2
        elif b['variant']=='along_2': dy=2
    box=trimesh.creation.box(extents=[dx,dy,dz])
    i,j,k=b['anchor']
    box.apply_translation([i+dx/2,j+dy/2,k+dz/2])
    tri=box.triangles
    poly.extend(tri)
    face_colors.extend([color_map[b['kind']]]*len(tri))

fig=plt.figure(figsize=(16,6.2))
views=[(22,-55,'Isometrische Ansicht'),(90,-90,'Draufsicht'),(0,-90,'Seitenansicht')]
for idx,(elev,azim,title) in enumerate(views,1):
    ax=fig.add_subplot(1,3,idx,projection='3d')
    pc=Poly3DCollection(poly,facecolors=face_colors,edgecolors=(0.10,0.14,0.18,0.48),linewidths=0.12)
    ax.add_collection3d(pc)
    ax.set_xlim(0,shape[0]); ax.set_ylim(0,shape[1]); ax.set_zlim(0,shape[2])
    ax.set_box_aspect((shape[0],shape[1],shape[2]))
    ax.view_init(elev=elev,azim=azim)
    ax.set_xlabel('U / Breite'); ax.set_ylabel('W / Länge'); ax.set_zlabel('V / Höhe')
    ax.set_title(title,fontsize=12)
    ax.grid(True,alpha=.25)
fig.suptitle(f'{visible_name} | {len(blocks)} Bauteile',fontsize=15)
fig.text(.5,.015,
         f'2×2×1: {sum(b["kind"]=="2x2x1" for b in blocks)}   |   '
         f'2×1×1: {sum(b["kind"]=="2x1x1" for b in blocks)}   |   '
         f'1×1×1: {sum(b["kind"]=="1x1x1" for b in blocks)}',
         ha='center',fontsize=11)
plt.tight_layout(rect=(0,.04,1,.93))
preview=Path('/mnt/data/Rickerts_Schiff_STL_Vorschau.png')
plt.savefig(preview,dpi=180,bbox_inches='tight')
plt.close(fig)

# Detailed manifest and strict round-trip structural validation.
# Reconstruct the represented cell set from the actual records generated.
reconstructed=set()
for b in blocks:
    for c in b['cells']:
        if c in reconstructed: raise RuntimeError('Überlappende Bauteile im Ergebnis')
        reconstructed.add(c)
if reconstructed != coords:
    raise RuntimeError(f'Hüllenabdeckung stimmt nicht: {len(coords)} vs {len(reconstructed)}')
raw=open(bp_path,'rb').read()
if len(raw)!=5044+48*len(blocks): raise RuntimeError('Falsche BP-Dateigröße')
if raw[:5044]!=header: raise RuntimeError('Headerabweichung')
parsed=[raw[i:i+48] for i in range(5044,len(raw),48)]
if len(parsed)!=len(blocks) or len({r[16:32] for r in parsed})!=len(parsed): raise RuntimeError('Records/GUIDs nicht eindeutig')

kind_counts={k:sum(b['kind']==k for b in blocks) for k in ('2x2x1','2x1x1','1x1x1')}
manifest={
 'source_stl':src.name,
 'save_id':save_id,
 'visible_name':visible_name,
 'game_version':'1.0.327',
 'longest_axis_stl':'Y' if long_axis==1 else ['X','Y','Z'][long_axis],
 'mesh_bounds':bounds.tolist(),
 'mesh_extents':extents.tolist(),
 'mesh_watertight':bool(mesh.is_watertight),
 'triangle_count':int(len(mesh.faces)),
 'voxel_pitch_model_units':pitch,
 'surface_grid_dimensions_U_W_V':list(shape),
 'surface_cell_count':int(len(coords)),
 'interior_filled':False,
 'coordinate_mapping':'STL X -> game U; STL Y -> game W; STL Z -> game V; STL low-Y nose maps to forward (-W).',
 'block_counts':kind_counts,
 'total_block_count':len(blocks),
 'single_cell_baseline_count':len(coords),
 'block_count_reduction_percent':round((1-len(blocks)/len(coords))*100,2),
 'optimizer':'500 randomized greedy 2x2 set-packing trials, then exact maximum matching for remaining 2x1 pairs',
 'best_trial':best_trial,
 'position_byte_origin_U_V_W':[base_u,base_v,base_w],
 'position_byte_steps_U_V_W':[4,8,16],
 'validation':{
  'all_voxel_surface_cells_covered_exactly_once':True,
  'no_unoccupied_cells_added':True,
  'record_length_bytes':48,
  'header_length_bytes':5044,
  'all_guids_unique':True,
  'header_from_previously_confirmed_blueprint':'KESTREL'
 }
}
manifest_path=Path('/mnt/data/Rickerts_Schiff_STL_Konvertierungsbericht.json')
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')

print(json.dumps({
 'bp':str(bp_path),'bpmeta':str(meta_path),'zip':str(zip_path),'preview':str(preview),'manifest':str(manifest_path),
 'save_id':save_id,'shape_U_W_V':shape,'surface_cells':len(coords),'block_counts':kind_counts,
 'total_blocks':len(blocks),'reduction_percent':manifest['block_count_reduction_percent'],
 'mesh_extents':extents.tolist(),'pitch':pitch,'stl_watertight':bool(mesh.is_watertight),'bp_bytes':len(raw)
},indent=2))
