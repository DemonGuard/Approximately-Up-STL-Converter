from pathlib import Path
from collections import Counter
import uuid, json, zipfile
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

base = Path('/mnt/data')
source = base / '0ca1588e-a1b3-4ce4-ab6e-4e2a6b0739bb(20261229-220648).bp'
raw = source.read_bytes()
HEADER_SIZE = 5044
RECORD_SIZE = 48
assert (len(raw)-HEADER_SIZE) % RECORD_SIZE == 0
header = raw[:HEADER_SIZE]
records = [raw[i:i+RECORD_SIZE] for i in range(HEADER_SIZE, len(raw), RECORD_SIZE)]

# Build a lookup by the four bytes under investigation.
lookup = {}
for r in records:
    key = r[32:36]
    if key in lookup:
        raise RuntimeError(f'Duplicate full key in source: {key.hex()}')
    lookup[key] = r

base_xyz = bytes.fromhex('3c0130')
# Same known raw-key deltas for each of the four observed 1x1 orientation states.
neighbor_specs = [
    ('Anker', (0, 0, 0)),
    ('Rechts (Byte32 -4)', ( -4, 0, 0)),
    ('Oben (Byte33 +8)', (0, 8, 0)),
    ('Hinten (Byte34 +16)', (0, 0, 16)),
]
codes = [0x81, 0x82, 0x83, 0x84]
selected = []
manifest = []
for ci, code in enumerate(codes):
    for label, delta in neighbor_specs:
        xyz = bytes((base_xyz[i] + delta[i]) & 0xFF for i in range(3))
        key = xyz + bytes([code])
        if key not in lookup:
            raise RuntimeError(f'Missing source record for {key.hex()}')
        r = bytearray(lookup[key])
        new_guid = uuid.uuid4()
        r[16:32] = new_guid.bytes_le
        selected.append(bytes(r))
        manifest.append({
            'state': f'0x{code:02X}',
            'role': label,
            'source_position_bytes': key.hex(' ').upper(),
            'new_guid': str(new_guid),
        })

assert len(selected) == 16
assert len({r[16:32] for r in selected}) == 16
assert len({r[32:36] for r in selected}) == 16

save_id = str(uuid.uuid4())
name = 'POS-4STATE-Diagnosetest'
bp_path = base / f'{save_id}.bp'
meta_path = base / f'{save_id}.bpmeta'
zip_path = base / 'Approximately_Up_Positionsdiagnose_4States.zip'
json_path = base / 'Approximately_Up_Positionsdiagnose_4States.json'
preview_path = base / 'Approximately_Up_Positionsdiagnose_4States_Vorschau.png'

bp_path.write_bytes(header + b''.join(selected))
meta = {'_name': name, '_folder': '', '_version': '1.0.327'}
meta_path.write_text(json.dumps(meta, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path, bp_path.name)
    z.write(meta_path, meta_path.name)

report = {
  'name': name,
  'save_id': save_id,
  'source': source.name,
  'block_count': len(selected),
  'block_type': selected[0][:16].hex(),
  'states': [f'0x{x:02X}' for x in codes],
  'test_design': 'Vier Gruppen mit je vier realen 1x1x1-Datensätzen. Innerhalb jeder Gruppe: gemeinsamer Rohpositions-Anker plus die drei bekannten Rohpositionsänderungen (Byte32 -4, Byte33 +8, Byte34 +16). Alle Quell-Positionsbytes wurden unverändert übernommen; nur GUIDs wurden erneuert.',
  'records': manifest,
  'validation': {
    'bp_size': bp_path.stat().st_size,
    'record_size': RECORD_SIZE,
    'header_size': HEADER_SIZE,
    'record_count_from_file': (bp_path.stat().st_size-HEADER_SIZE)//RECORD_SIZE,
    'unique_guids': len({r[16:32] for r in selected}),
    'unique_position_keys': len({r[32:36] for r in selected}),
  }
}
json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

# Create a hypothesis illustration: each orientation state is shown as a separate,
# color-coded copy of the same four-cell corner pattern. This is a comparison aid,
# not a claim that the four state groups have already been spatially decoded.
fig = plt.figure(figsize=(13, 9), dpi=180)
ax = fig.add_subplot(111, projection='3d')
colors = ['#2878B5', '#E07A2D', '#31966B', '#9467BD']
# In the illustration: U+Right is x=-1, V+Up is y=+1, W+Back is z=+1.
local = [(0,0,0), (-1,0,0), (0,1,0), (0,0,1)]
starts = [(0,0,0), (5,0,0), (10,0,0), (15,0,0)]

def cube_faces(x,y,z,s=0.82):
    x0,y0,z0=x,y,z; x1,y1,z1=x+s,y+s,z+s
    v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
       (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    inds=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return [[v[i] for i in face] for face in inds]

for i,(state,color,start) in enumerate(zip(codes,colors,starts)):
    faces=[]
    for p in local:
        x,y,z=(start[0]+p[0], start[1]+p[1], start[2]+p[2])
        faces.extend(cube_faces(x,y,z))
    poly=Poly3DCollection(faces, facecolors=color, edgecolors='black', linewidths=0.7, alpha=0.9)
    ax.add_collection3d(poly)
    ax.text(start[0]-0.2, 1.8, 0.4, f'0x{state:02X}', fontsize=11, weight='bold', color=color)

# Labels on first group only.
ax.text(-1.35,-0.65,0.2,'Rechts',fontsize=8)
ax.text(-0.2,1.05,0.95,'Oben',fontsize=8)
ax.text(0.1,-0.45,1.25,'Hinten',fontsize=8)
ax.set_xlim(-2,20); ax.set_ylim(-1.4,2.4); ax.set_zlim(-0.5,2.0)
ax.set_box_aspect((22,4,3))
ax.set_xlabel('U / Rechts  ←', labelpad=10)
ax.set_ylabel('V / Oben  ↑', labelpad=10)
ax.set_zlabel('W / Hinten  →', labelpad=10)
ax.view_init(elev=24, azim=-55)
ax.set_title('POS-4STATE – Vorschau der zu prüfenden Positionshypothese', pad=18, fontsize=14)
ax.text2D(0.02,0.02,
          'Je Farbe eine Byte-35-Gruppe. Dargestellt ist die gleiche 4-Zellen-Ecke\n'
          'mit den bekannten Rohänderungen. Die tatsächliche Lage der Gruppen\n'
          'im Spiel soll diesen Vergleich erst bestätigen oder widerlegen.',
          transform=ax.transAxes, fontsize=9, va='bottom')
ax.grid(True, alpha=0.25)
plt.tight_layout()
fig.savefig(preview_path, bbox_inches='tight')
plt.close(fig)

# Basic package checks
with zipfile.ZipFile(zip_path) as z:
    assert len(z.namelist()) == 2
    assert bp_path.name in z.namelist() and meta_path.name in z.namelist()
print(json.dumps({
  'bp': str(bp_path), 'meta': str(meta_path), 'zip': str(zip_path),
  'preview': str(preview_path), 'report': str(json_path),
  'save_id': save_id, 'blocks': len(selected), 'size': bp_path.stat().st_size
}, indent=2))
