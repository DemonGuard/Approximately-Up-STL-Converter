from pathlib import Path
from collections import Counter
import uuid, json, zipfile, hashlib
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BASE = Path('/mnt/data')
src = BASE / '0ca1588e-a1b3-4ce4-ab6e-4e2a6b0739bb(20261230-000724).bp'
raw = src.read_bytes()
HEADER, REC = 5044, 48
assert len(raw) >= HEADER and (len(raw)-HEADER) % REC == 0
header = raw[:HEADER]
records = [raw[i:i+REC] for i in range(HEADER, len(raw), REC)]
assert len(records) == 23436
assert all(r[:16] == bytes.fromhex('23372f57ef7420480100000000000000') for r in records)

# User target: chunk X=2,Y=1,Z=3; local x=4,y=4,z=2
chunk = (2,1,3)
local = (4,4,2)
linear_index = local[0] + 6*local[1] + 36*local[2]  # 100, zero-based
mark_count = 1 + chunk[0] + 6*chunk[1] + 36*chunk[2]  # 117

# Address fields inferred from the complete marker lattice:
# A is X local/chunk field; B is Z field; C is Y field (origin-coded).
A = 16*chunk[0] + local[0]                 # 36
B = (16*chunk[2] + [0,0,1,3,5,8][chunk[2]] + local[2]) # 53
C = 384 + 16*chunk[1] + local[1]           # 404
TOP = 0
K = (A << 2) | (B << 11) | (C << 20) | (TOP << 29)
key = K.to_bytes(4, 'little')
assert key == bytes.fromhex('90 A8 41 19'), key.hex(' ')

matches = [r for r in records if r[32:36] == key]
assert len(matches) == 1, f'Expected exactly one target key, found {len(matches)}'
source_record = matches[0]
assert source_record[:16] == bytes.fromhex('23372f57ef7420480100000000000000')

# Verify local-neighbour evidence in the marker lattice: x-/x+/y-/y+/z- present, z+ absent.
lookup = {r[32:36]: r for r in records}
neighbor_deltas = {
    'x-': -4,
    'x+': 4,
    'y-': -(1 << 20),
    'y+': (1 << 20),
    'z-': -(1 << 11),
    'z+': (1 << 11),
}
neighbor_check = {}
for axis, delta in neighbor_deltas.items():
    nk = ((K + delta) & 0xFFFFFFFF).to_bytes(4, 'little')
    neighbor_check[axis] = {'key': nk.hex(' ').upper(), 'present_in_marker_save': nk in lookup}
# Expected marker prefix: local flat index 100 is included in 117 markers; index154 (z+1) is not.
assert linear_index < mark_count
assert not neighbor_check['z+']['present_in_marker_save']
assert all(neighbor_check[a]['present_in_marker_save'] for a in ('x-','x+','y-','y+','z-'))

new_id = str(uuid.uuid4())
new_guid = uuid.uuid4()
rec = bytearray(source_record)
old_guid = rec[16:32].hex()
rec[16:32] = new_guid.bytes_le
bp_path = BASE / f'{new_id}.bp'
meta_path = BASE / f'{new_id}.bpmeta'
name = 'POS-TEST-X2.4-Y1.4-Z3.2'
meta = {'_name': name, '_folder': '', '_version': '1.0.327'}
bp_path.write_bytes(header + bytes(rec))
meta_path.write_text(json.dumps(meta, ensure_ascii=False, separators=(',',':')), encoding='utf-8')

readme_path = BASE / 'README_POS-TEST-X2.4-Y1.4-Z3.2.txt'
readme = f'''Approximately Up – Ein-Block-Positionstest

Zielkoordinate (Chunk / lokale Zelle):
  X = {chunk[0]}.{local[0]}
  Y = {chunk[1]}.{local[1]}
  Z = {chunk[2]}.{local[2]}

Der Blueprint enthaelt genau einen 1x1x1-Block.

Abgeleiteter Positionsschluessel (Bytes 32–35): {key.hex(' ').upper()}
Dekodierte Zwischenfelder: A={A}, B={B}, C={C}, TOP={TOP}
Lokaler Markierungsindex: {linear_index} (0-basiert)
Markierungsanzahl des Ziel-Chunks nach dem Nutzerschema: {mark_count}

Wichtige Einordnung:
Der Schluessel wurde exakt im vom Nutzer gelieferten 6x6x6-Markierungsblueprint gefunden.
Der lokale Markierungsindex {linear_index} liegt innerhalb der {mark_count} Markierungen des Ziel-Chunks.
Die Nachbarpruefung passt in X-/Y-/Z- Richtung zum erwarteten lokalen Raster.
Die vollstaendige absolute Koordinatenabbildung ist dennoch eine empirisch abgeleitete Arbeitshypothese.
Bitte im Spiel pruefen, ob der einzelne Block tatsaechlich bei X2.4 / Y1.4 / Z3.2 erscheint.
'''
readme_path.write_text(readme, encoding='utf-8')
zip_path = BASE / 'Approximately_Up_POS-TEST_X2.4_Y1.4_Z3.2.zip'
with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path, bp_path.name)
    z.write(meta_path, meta_path.name)
    z.write(readme_path, 'README.txt')

# 3D preview: 16^3 target chunk, local voxel (4,4,2), X/Y/Z axes as defined by user.
fig = plt.figure(figsize=(10,8), dpi=180)
ax = fig.add_subplot(111, projection='3d')
# Chunk wireframe bounds.
for x in (0,16):
    for y in (0,16):
        ax.plot([x,x],[y,y],[0,16], linewidth=1.5)
for z in (0,16):
    for x in (0,16):
        ax.plot([x,x],[0,16],[z,z], linewidth=1.5)
    for y in (0,16):
        ax.plot([0,16],[y,y],[z,z], linewidth=1.5)
# Voxel cube occupying [4,5]x[4,5]x[2,3].
x,y,z = local
verts = [
    (x,y,z),(x+1,y,z),(x+1,y+1,z),(x,y+1,z),
    (x,y,z+1),(x+1,y,z+1),(x+1,y+1,z+1),(x,y+1,z+1)
]
faces = [[verts[i] for i in face] for face in [
    (0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]]
poly = Poly3DCollection(faces, alpha=0.85, linewidths=1.0)
ax.add_collection3d(poly)
ax.text(x+0.5,y+0.5,z+1.2,'X2.4 / Y1.4 / Z3.2',ha='center',va='bottom')
ax.set_xlim(0,16); ax.set_ylim(0,16); ax.set_zlim(0,16)
ax.set_box_aspect((1,1,1))
ax.set_xlabel('X – links/rechts')
ax.set_ylabel('Y – vorne/hinten')
ax.set_zlabel('Z – unten/oben')
ax.set_xticks([0,4,8,12,16]); ax.set_yticks([0,4,8,12,16]); ax.set_zticks([0,4,8,12,16])
ax.view_init(elev=24, azim=-55)
ax.set_title('Zielzelle innerhalb des 16×16×16-Chunks\nChunk X2/Y1/Z3 · lokale Zelle x4/y4/z2', pad=16)
plt.tight_layout()
preview_path = BASE / 'Approximately_Up_POS-TEST_X2.4_Y1.4_Z3.2_Vorschau.png'
fig.savefig(preview_path, bbox_inches='tight')
plt.close(fig)

report = {
    'name': name,
    'save_id': new_id,
    'game_version': '1.0.327',
    'source_file': src.name,
    'block_count': 1,
    'block_type': '1x1x1',
    'requested_coordinate': {'chunk_xyz': list(chunk), 'local_xyz': list(local)},
    'linear_marker_index_zero_based': linear_index,
    'target_chunk_marker_count': mark_count,
    'position_key_bytes_32_35': key.hex(' ').upper(),
    'decoded_intermediate_fields': {'A_X_candidate': A, 'B_Z_candidate': B, 'C_Y_candidate': C, 'top': TOP},
    'source_guid_dotnet_hex': old_guid,
    'new_guid': str(new_guid),
    'neighbor_presence_in_marker_save': neighbor_check,
    'candidate_found_exactly_once_in_marker_save': len(matches) == 1,
    'guid_regenerated': True,
    'header_preserved': True,
    'bp_sha256': hashlib.sha256(bp_path.read_bytes()).hexdigest(),
    'caveat': 'Empirically derived candidate; in-game coordinate must be confirmed by user.'
}
report_path = BASE / 'Approximately_Up_POS-TEST_X2.4_Y1.4_Z3.2_Bericht.json'
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

# Validate final file/package.
check = bp_path.read_bytes()
assert len(check) == HEADER + REC
outrec = check[HEADER:]
assert outrec[32:36] == key
assert outrec[16:32] == new_guid.bytes_le
assert len({outrec[16:32]}) == 1
with zipfile.ZipFile(zip_path) as z:
    assert {bp_path.name, meta_path.name, 'README.txt'} <= set(z.namelist())
    assert len(z.read(bp_path.name)) == HEADER + REC
print(json.dumps({
    'bp': str(bp_path), 'meta': str(meta_path), 'zip': str(zip_path),
    'preview': str(preview_path), 'report': str(report_path),
    'save_id': new_id, 'blocks': 1, 'key': key.hex(' ').upper(),
    'linear_index': linear_index, 'chunk_marker_count': mark_count,
    'neighbors': neighbor_check,
    'sizes': {x.name: x.stat().st_size for x in [bp_path,meta_path,zip_path,preview_path,report_path]}
}, indent=2))
