from pathlib import Path
import json, uuid, zipfile, hashlib, csv
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE = Path('/mnt/data')
STL = BASE / 'Small Version Rickerts Ship.stl'
# Use a one-block save whose exact target position the user corrected and confirmed.
REFERENCE_BP = BASE / '0ca1588e-a1b3-4ce4-ab6e-4e2a6b0739bb(20261230-010256).bp'
HEADER_LEN = 5044
RECORD_LEN = 48
TYPE_1X1 = bytes.fromhex('23372f57ef7420480100000000000000')

# Centered location inside the user's 100x100x100 build boundary.
# Grid dimensions from the STL voxelizer: 27 x 35 x 8.
BASE_X, BASE_Y, BASE_Z = 37, 33, 46

# --- Load and voxelize only the STL surface (no interior fill). ---
mesh = trimesh.load(str(STL), force='mesh')
if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
    raise RuntimeError('STL could not be loaded as triangle mesh.')
if not np.isfinite(mesh.vertices).all():
    raise RuntimeError('STL contains non-finite vertices.')
long_axis = int(np.argmax(mesh.extents))
if long_axis != 1:
    raise RuntimeError(f'Expected the longest STL axis to be Y, found axis {long_axis}.')
# 34 intervals -> 35 grid cells along the longest axis, as in the previous visual pass.
pitch = float(mesh.extents[long_axis] / 34.0)
vox = mesh.voxelized(pitch=pitch, method='subdivide')
occupied = np.asarray(vox.matrix, dtype=bool)
if not occupied.any():
    raise RuntimeError('Voxelization produced no surface cells.')
shape = tuple(int(v) for v in occupied.shape)
if shape[1] != 35:
    raise RuntimeError(f'Unexpected long-axis grid dimension: {shape}')
# Axis mapping: STL X -> game X (left/right); STL Y -> game Y (front/back);
# STL Z -> game Z (up/down). The STL nose is at low STL Y, i.e. low game Y.
local_cells = sorted(tuple(int(v) for v in p) for p in np.argwhere(occupied))

# --- Use the empirically validated packed coordinate model. ---
# A = global X; B = global Z; C = 384 + global Y.
# Packed uint32 = (A << 2) | (B << 11) | (C << 20), little-endian in BP bytes 32..35.
def encode_game_xyz(x: int, y: int, z: int) -> bytes:
    if not (0 <= x < 128 and 0 <= z < 128 and 0 <= y < 128):
        raise ValueError(f'Coordinate out of supported calibrated range: {(x,y,z)}')
    A = x
    B = z
    C = 384 + y
    if A >= 512 or B >= 512 or C >= 512:
        raise ValueError(f'Packed field overflow: A={A}, B={B}, C={C}')
    packed = (A << 2) | (B << 11) | (C << 20)
    return packed.to_bytes(4, 'little', signed=False)

# Independently re-check the four known in-game test points.
known = {
    (36, 20, 50): '90 90 41 19',  # corrected X2.4/Y1.4/Z3.2
    (84, 1, 48): '50 81 11 18',
    (34, 67, 84): '88 A0 32 1C',
    (49, 37, 18): 'C4 90 50 1A',
}
for xyz, expected in known.items():
    actual = encode_game_xyz(*xyz).hex(' ').upper()
    if actual != expected:
        raise RuntimeError(f'Calibration regression at {xyz}: {actual} != {expected}')

# Validate bounding box against the claimed build region (0..99 on each axis).
global_cells = [(BASE_X+i, BASE_Y+j, BASE_Z+k) for i,j,k in local_cells]
mins = np.min(np.asarray(global_cells), axis=0)
maxs = np.max(np.asarray(global_cells), axis=0)
if mins.min() < 0 or maxs.max() > 99:
    raise RuntimeError(f'Ship exceeds nominal 100-cell build area: {mins}..{maxs}')
if len(set(global_cells)) != len(global_cells):
    raise RuntimeError('Voxelizer produced duplicate global cells.')

# --- Read importable header and known-correct 1x1x1 record template. ---
ref_data = REFERENCE_BP.read_bytes()
if len(ref_data) != HEADER_LEN + RECORD_LEN:
    raise RuntimeError(f'Reference BP does not contain exactly one record: {len(ref_data)}')
header = ref_data[:HEADER_LEN]
template = bytearray(ref_data[HEADER_LEN:])
if template[:16] != TYPE_1X1:
    raise RuntimeError('Reference record is not a verified 1x1x1 block.')
# Reference record is at confirmed corrected coordinate (36,20,50).
if template[32:36] != bytes.fromhex('90 90 41 19'):
    raise RuntimeError(f'Reference template position differs from corrected save: {template[32:36].hex(" ")}')

records=[]
positions=[]
guids=set()
for lx,ly,lz in local_cells:
    x,y,z = BASE_X+lx, BASE_Y+ly, BASE_Z+lz
    key=encode_game_xyz(x,y,z)
    rec=bytearray(template)
    gid=uuid.uuid4()
    guid_bytes=gid.bytes_le
    if guid_bytes in guids:
        raise RuntimeError('GUID collision')
    guids.add(guid_bytes)
    rec[16:32]=guid_bytes
    rec[32:36]=key
    records.append(bytes(rec))
    positions.append((x,y,z,key.hex(' ').upper(),str(gid)))

if len({p[3] for p in positions}) != len(positions):
    raise RuntimeError('Duplicate packed position keys.')

save_id=str(uuid.uuid4())
visible_name='Rickerts Schiff - Hülle 35 Zellen (1x1)'
bp_path=BASE/f'{save_id}.bp'
meta_path=BASE/f'{save_id}.bpmeta'
meta={'_name':visible_name,'_folder':'','_version':'1.0.327'}
bp_data=header+b''.join(records)
bp_path.write_bytes(bp_data)
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

# --- Create cell-accurate three-view preview. ---
# Use the exact same occupancy matrix as the BP, with visible cell edges.
fig=plt.figure(figsize=(18,7.2),dpi=180)
views=[(24,-55,'Isometrische Ansicht'),(90,-90,'Draufsicht (X/Y)'),(0,-90,'Seitenansicht (X/Z)')]
for idx,(elev,azim,title) in enumerate(views,1):
    ax=fig.add_subplot(1,3,idx,projection='3d')
    # Add a global-positioned occupancy volume. Matplotlib renders each occupied cell as a cube.
    ax.voxels(occupied, facecolors=(0.30,0.66,0.83,0.95), edgecolor=(0.08,0.12,0.16,0.68), linewidth=0.16)
    ax.set_xlim(0,shape[0]); ax.set_ylim(0,shape[1]); ax.set_zlim(0,shape[2])
    ax.set_box_aspect((shape[0],shape[1],shape[2]))
    ax.view_init(elev=elev,azim=azim)
    ax.set_xlabel('X / Breite')
    ax.set_ylabel('Y / Länge')
    ax.set_zlabel('Z / Höhe')
    ax.set_title(title,fontsize=12)
    ax.set_xticks([0,5,10,15,20,25])
    ax.set_yticks([0,5,10,15,20,25,30,35])
    ax.set_zticks([0,2,4,6,8])
    ax.grid(True,alpha=.25)
fig.suptitle(f'{visible_name}\n{len(local_cells):,} einzelne 1×1×1-Hüllenblöcke | Raster {shape[0]}×{shape[1]}×{shape[2]}'.replace(',', '.'),fontsize=15)
fig.text(.5,.015,
         f'Game-Position: X {BASE_X}–{BASE_X+shape[0]-1} | Y {BASE_Y}–{BASE_Y+shape[1]-1} | Z {BASE_Z}–{BASE_Z+shape[2]-1}   ·   Innenraum nicht gefüllt',
         ha='center',fontsize=10)
plt.tight_layout(rect=(0,.045,1,.91))
preview=BASE/'Rickerts_Schiff_STL_1x1_Huelle_3D.png'
fig.savefig(preview,dpi=180,bbox_inches='tight')
plt.close(fig)

# Also create a clean isometric close-up with no multi-panel clutter.
fig=plt.figure(figsize=(11,9),dpi=200)
ax=fig.add_subplot(111,projection='3d')
ax.voxels(occupied,facecolors=(0.27,0.64,0.83,0.97),edgecolor=(0.06,0.10,0.15,0.75),linewidth=0.20)
ax.set_xlim(0,shape[0]); ax.set_ylim(0,shape[1]); ax.set_zlim(0,shape[2])
ax.set_box_aspect((shape[0],shape[1],shape[2]))
ax.view_init(elev=25,azim=-55)
ax.set_xlabel('X – links/rechts'); ax.set_ylabel('Y – vorne/hinten'); ax.set_zlabel('Z – unten/oben')
ax.set_title('Rickerts Ship – voxelgenaue STL-Hülle\nNur einzelne 1×1×1-Blöcke',pad=18)
ax.grid(True,alpha=.25)
plt.tight_layout()
preview_iso=BASE/'Rickerts_Schiff_STL_1x1_Huelle_Isometrisch.png'
fig.savefig(preview_iso,dpi=200,bbox_inches='tight')
plt.close(fig)

# Detailed CSV listing each occupied shell voxel and encoded packed position.
csv_path=BASE/'Rickerts_Schiff_STL_1x1_Huelle_Zellliste.csv'
with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['local_x','local_y','local_z','game_x','game_y','game_z','bytes_32_35','guid'])
    for i,j,k,key,gid in positions:
        w.writerow([i-BASE_X,j-BASE_Y,k-BASE_Z,i,j,k,key,gid])

report={
 'name':visible_name,'save_id':save_id,'game_version':'1.0.327',
 'source_stl':STL.name,
 'mesh_bounds':mesh.bounds.tolist(),'mesh_extents':mesh.extents.tolist(),
 'triangle_count':int(len(mesh.faces)),'vertex_count':int(len(mesh.vertices)),
 'mesh_watertight':bool(mesh.is_watertight),'connected_components':len(mesh.split(only_watertight=False)),
 'longest_axis_stl':'Y','target_long_axis_cells':35,'voxel_pitch_model_units':pitch,
 'voxel_grid_dimensions_X_Y_Z':list(shape),'surface_voxel_count':len(local_cells),
 'interior_filled':False,'block_type':'1x1x1 only','total_blocks':len(records),
 'game_coordinate_origin_X_Y_Z':[BASE_X,BASE_Y,BASE_Z],
 'game_coordinate_bounds_inclusive':{'min':mins.tolist(),'max':maxs.tolist()},
 'coordinate_mapping':'STL X -> game X (left/right); STL Y -> game Y (front/back; low-Y nose at lower game Y); STL Z -> game Z (up/down).',
 'confirmed_position_encoding':{
   'A':'global X','B':'global Z','C':'384 + global Y','packed':'(A << 2) | (B << 11) | (C << 20)','byte_order':'little-endian; bytes 32..35',
   'validated_points':[
     {'xyz':[36,20,50],'bytes':'90 90 41 19','user_confirmed':True},
     {'xyz':[84,1,48],'bytes':'50 81 11 18','user_confirmed':True},
     {'xyz':[34,67,84],'bytes':'88 A0 32 1C','user_confirmed':True},
     {'xyz':[49,37,18],'bytes':'C4 90 50 1A','user_confirmed':True}
   ]
 },
 'block_distribution':{'1x1x1':len(records),'2x1x1':0,'2x2x1':0},
 'bp_header_source':REFERENCE_BP.name,
 'validation':{
   'header_length_5044':len(header)==HEADER_LEN,
   'record_length_48':all(len(r)==RECORD_LEN for r in records),
   'record_type_all_1x1x1':all(r[:16]==TYPE_1X1 for r in records),
   'all_guids_unique':len(guids)==len(records),
   'all_positions_unique':len({p[3] for p in positions})==len(positions),
   'all_voxel_surface_cells_mapped_once':len(global_cells)==len(records),
   'all_positions_inside_0_to_99':bool(mins.min()>=0 and maxs.max()<=99),
   'all_records_copied_from_user_confirmed_1x1_template':True,
   'bp_length_matches_header_plus_records':len(bp_data)==HEADER_LEN+RECORD_LEN*len(records)
 },
 'bp_size_bytes':len(bp_data),'bp_sha256':hashlib.sha256(bp_data).hexdigest()
}
report_path=BASE/'Rickerts_Schiff_STL_1x1_Huelle_Bericht.json'
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

readme=BASE/'README_Rickerts_Schiff_1x1_Huelle.txt'
readme.write_text(f'''Approximately Up – Rickerts Ship STL surface conversion\n\nBlueprint contains {len(records)} individual 1x1x1 blocks.\nThe interior is not filled. No 2x1x1 or 2x2x1 blocks are used.\n\nGrid dimensions X/Y/Z: {shape[0]} x {shape[1]} x {shape[2]}\nGame coordinate origin: X={BASE_X}, Y={BASE_Y}, Z={BASE_Z}\nGame coordinate bounds (inclusive): X={mins[0]}..{maxs[0]}, Y={mins[1]}..{maxs[1]}, Z={mins[2]}..{maxs[2]}\n\nPosition bytes 32..35 use the empirically confirmed encoding described in the JSON report.\nThe STL is an open mesh (watertight={mesh.is_watertight}); no volume fill was performed.\nPlease confirm in-game that the outer hull shape and orientation match the preview.\n''',encoding='utf-8')

zip_path=BASE/'Rickerts_Schiff_STL_1x1_Huelle.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path,bp_path.name)
    z.write(meta_path,meta_path.name)
    z.write(readme,'README.txt')
    z.write(report_path,'Konvertierungsbericht.json')
    z.write(csv_path,csv_path.name)

# Final strict read-back checks.
final=bp_path.read_bytes()
assert final[:HEADER_LEN] == header
assert len(final) == HEADER_LEN + RECORD_LEN*len(records)
parsed=[final[HEADER_LEN+i*RECORD_LEN:HEADER_LEN+(i+1)*RECORD_LEN] for i in range(len(records))]
assert all(r[:16]==TYPE_1X1 for r in parsed)
assert len({r[16:32] for r in parsed})==len(parsed)
assert len({r[32:36] for r in parsed})==len(parsed)
assert [r[32:36] for r in parsed] == [bytes.fromhex(p[3]) for p in positions]
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None
    assert bp_path.name in z.namelist() and meta_path.name in z.namelist()

print(json.dumps({
 'bp':str(bp_path),'meta':str(meta_path),'zip':str(zip_path),
 'preview_3view':str(preview),'preview_iso':str(preview_iso),
 'report':str(report_path),'cell_csv':str(csv_path),
 'save_id':save_id,'shape_xyz':shape,'surface_cells':len(local_cells),
 'game_origin':[BASE_X,BASE_Y,BASE_Z],'game_bounds':[mins.tolist(),maxs.tolist()],
 'block_counts':{'1x1x1':len(records),'2x1x1':0,'2x2x1':0},
 'mesh_watertight':bool(mesh.is_watertight),'pitch':pitch,
 'sizes':{p.name:p.stat().st_size for p in [bp_path,meta_path,zip_path,preview,preview_iso,report_path,csv_path]}
},indent=2))
