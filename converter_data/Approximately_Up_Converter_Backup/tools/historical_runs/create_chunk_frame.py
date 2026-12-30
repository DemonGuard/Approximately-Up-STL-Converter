from pathlib import Path
from collections import Counter
import uuid, json, zipfile, hashlib
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BASE = Path('/mnt/data')
source_path = BASE / '0ca1588e-a1b3-4ce4-ab6e-4e2a6b0739bb(20261229-220648).bp'
raw = source_path.read_bytes()
HEADER = 5044
REC = 48
assert len(raw) >= HEADER and (len(raw)-HEADER) % REC == 0
header = raw[:HEADER]
source_records = [raw[i:i+REC] for i in range(HEADER, len(raw), REC)]
lookup = {r[32:36]: r for r in source_records}
assert len(lookup) == len(source_records), 'Reference source has duplicate full position keys'

# Anchor chosen from the filled 64x64x32 reference volume.
# 3C 01 00 82 is the beginning of the 16-step W-range used for this candidate.
base_u, base_v, base_w, base_chunk = 0x3C, 0x01, 0x00, 0x82

def key_at(x, y, z):
    # Verified one-cell steps in the no-wrap region of this 16^3 candidate:
    # U/right: byte32 -4; V/up: byte33 +8; W/back: byte34 +16.
    return bytes(((base_u - 4*x) & 0xFF,
                  (base_v + 8*y) & 0xFF,
                  (base_w + 16*z) & 0xFF,
                  base_chunk))

coords = [(x,y,z) for x in range(16) for y in range(16) for z in range(16)
          if sum(v in (0,15) for v in (x,y,z)) >= 2]
assert len(coords) == 176
selected = []
manifest = []
for x,y,z in coords:
    k = key_at(x,y,z)
    if k not in lookup:
        raise RuntimeError(f'Missing source record at local cell {(x,y,z)}: {k.hex()}')
    r = bytearray(lookup[k])
    old_guid = r[16:32].hex()
    gid = uuid.uuid4()
    r[16:32] = gid.bytes_le
    selected.append(bytes(r))
    manifest.append({'local_xyz': [x,y,z], 'source_key_hex': k.hex(' ').upper(),
                     'source_guid_dotnet_hex': old_guid, 'new_guid': str(gid)})

assert len(selected) == 176
assert len({r[16:32] for r in selected}) == 176
assert len({r[32:36] for r in selected}) == 176
assert all(r[:16] == bytes.fromhex('23372f57ef7420480100000000000000') for r in selected)

save_id = str(uuid.uuid4())
name = 'CHUNK-16x16x16-Referenzrahmen'
bp_path = BASE / f'{save_id}.bp'
meta_path = BASE / f'{save_id}.bpmeta'
zip_path = BASE / 'Approximately_Up_Chunkrahmen_16x16x16.zip'
preview_path = BASE / 'Approximately_Up_Chunkrahmen_16x16x16_Vorschau.png'
report_path = BASE / 'Approximately_Up_Chunkrahmen_16x16x16_Bericht.json'
readme_path = BASE / 'README_CHUNK_16x16x16.txt'

bp_path.write_bytes(header + b''.join(selected))
meta = {'_name': name, '_folder': '', '_version': '1.0.327'}
meta_path.write_text(json.dumps(meta, ensure_ascii=False, separators=(',',':')), encoding='utf-8')

readme = '''Approximately Up – Chunk-Kandidatenrahmen 16x16x16

Import:
- ZIP entpacken.
- .bp und .bpmeta gemeinsam im Save-Ordner ablegen/importieren.
- Beide Dateien haben dieselbe UUID als Dateinamen.

Inhalt:
- 176 echte 1x1x1-Records aus dem vom Nutzer bereitgestellten 64x64x32-Referenzwürfel.
- Nur die 12 Außenkanten eines 16x16x16-Würfels.
- Alle Quell-Positionsbytes 32..35 wurden unverändert übernommen.
- Nur die GUIDs wurden neu vergeben.

Wichtige Einordnung:
Dies ist ein 16x16x16-Geometrie-Test und ein Kandidat für einen kubischen 16er-Chunk.
Die Chunk-Höhe ist durch die bisherigen Messungen noch nicht bewiesen. Bitte im Spiel prüfen,
ob dieser Rahmen genau eine Chunk-Grenze umschließt. Er wurde nicht als bereits bestätigte
Chunk-Geometrie ausgegeben.
'''
readme_path.write_text(readme, encoding='utf-8')

with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path, bp_path.name)
    z.write(meta_path, meta_path.name)
    z.write(readme_path, 'README.txt')

# Simple isometric 3D wireframe preview.
fig = plt.figure(figsize=(9,8), dpi=180)
ax = fig.add_subplot(111, projection='3d')
# Draw the 12 edges of a 16x16x16 cell box.
for a in (0,16):
    for b in (0,16):
        ax.plot([a,a],[b,b],[0,16], linewidth=1.8)
        ax.plot([a,16],[b,b],[0,0], linewidth=1.8)
        ax.plot([a,16],[b,b],[16,16], linewidth=1.8)
        ax.plot([a,a],[b,16],[0,0], linewidth=1.8)
        ax.plot([a,a],[b,16],[16,16], linewidth=1.8)
# Corner markers
corners = [(x,y,z) for x in (0,16) for y in (0,16) for z in (0,16)]
ax.scatter([p[0] for p in corners],[p[1] for p in corners],[p[2] for p in corners], s=18)
ax.set_xlim(0,16); ax.set_ylim(0,16); ax.set_zlim(0,16)
ax.set_box_aspect((1,1,1))
ax.set_xlabel('Rechts / U')
ax.set_ylabel('Hinten / W')
ax.set_zlabel('Oben / V')
ax.set_xticks([0,4,8,12,16]); ax.set_yticks([0,4,8,12,16]); ax.set_zticks([0,4,8,12,16])
ax.view_init(elev=22, azim=-55)
ax.set_title('16 × 16 × 16 – Chunk-Kandidatenrahmen\n176 × 1x1x1-Blöcke · nur Außenkanten', pad=16)
plt.tight_layout()
fig.savefig(preview_path, bbox_inches='tight')
plt.close(fig)

report = {
 'name': name,
 'save_id': save_id,
 'game_version': '1.0.327',
 'source_file': source_path.name,
 'dimensions_cells': [16,16,16],
 'block_count': len(selected),
 'edge_count_expected': 12*16-16,
 'block_type': '1x1x1',
 'anchor_position_bytes': '3C 01 00 82',
 'per_cell_raw_steps': {'right_byte32': -4, 'up_byte33': 8, 'back_byte34': 16},
 'position_bytes_32_to_35_preserved': True,
 'guids_regenerated': True,
 'unique_guids': len({r[16:32] for r in selected}),
 'unique_position_keys': len({r[32:36] for r in selected}),
 'bp_size_bytes': bp_path.stat().st_size,
 'bp_sha256': hashlib.sha256(bp_path.read_bytes()).hexdigest(),
 'records': manifest,
 'caveat': 'Geometrisch 16x16x16; kubische Chunk-Hypothese bleibt im Spiel zu bestätigen.'
}
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

# Validate exported package and binary.
with zipfile.ZipFile(zip_path) as z:
    names = set(z.namelist())
    assert bp_path.name in names and meta_path.name in names and 'README.txt' in names
check = bp_path.read_bytes()
assert (len(check)-HEADER)//REC == 176
assert (len(check)-HEADER)%REC == 0
print(json.dumps({'bp':str(bp_path),'meta':str(meta_path),'zip':str(zip_path),
                  'preview':str(preview_path),'report':str(report_path),
                  'blocks':len(selected),'save_id':save_id,
                  'zip_bytes':zip_path.stat().st_size}, indent=2))
