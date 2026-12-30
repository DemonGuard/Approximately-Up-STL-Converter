from pathlib import Path
import uuid, json, zipfile, hashlib
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BASE = Path('/mnt/data')
source = BASE / '0ca1588e-a1b3-4ce4-ab6e-4e2a6b0739bb(20261230-010256).bp'
raw = source.read_bytes()
HEADER, REC = 5044, 48
assert len(raw) == HEADER + REC, (len(raw), HEADER + REC)
header = raw[:HEADER]
template = bytearray(raw[HEADER:])
assert template[:16] == bytes.fromhex('23372f57ef7420480100000000000000')
assert template[32:36] == bytes.fromhex('90 90 41 19'), template[32:36].hex(' ')

# Coordinate convention: X=left/right, Y=front/back, Z=up/down.
# Chunk coords are 0..5; local coords are 0..15.
targets = [
    {'label':'A', 'coord':'X5.4 / Y0.1 / Z3.0', 'chunk':(5,0,3), 'local':(4,1,0)},
    {'label':'B', 'coord':'X2.2 / Y4.3 / Z5.4', 'chunk':(2,4,5), 'local':(2,3,4)},
    {'label':'C', 'coord':'X3.1 / Y2.5 / Z1.2', 'chunk':(3,2,1), 'local':(1,5,2)},
]

def encode(chunk, local):
    cx, cy, cz = chunk
    lx, ly, lz = local
    assert all(0 <= v < 6 for v in chunk)
    assert all(0 <= v < 16 for v in local)
    A = 16*cx + lx
    B = 16*cz + lz
    C = 384 + 16*cy + ly
    TOP = 0
    packed = (A << 2) | (B << 11) | (C << 20) | (TOP << 29)
    return packed.to_bytes(4, 'little'), {'A_X':A, 'B_Z':B, 'C_Y':C, 'TOP':TOP}

records=[]
report_targets=[]
new_ids=[]
for t in targets:
    key, fields = encode(t['chunk'], t['local'])
    r=bytearray(template)
    old_guid = r[16:32].hex()
    gid=uuid.uuid4()
    r[16:32]=gid.bytes_le
    r[32:36]=key
    records.append(bytes(r))
    new_ids.append(str(gid))
    cx,cy,cz=t['chunk']; lx,ly,lz=t['local']
    global_pos=(16*cx+lx, 16*cy+ly, 16*cz+lz)
    report_targets.append({
        'label':t['label'], 'coordinate':t['coord'],
        'chunk_xyz':list(t['chunk']), 'local_xyz':list(t['local']),
        'global_cell_xyz':list(global_pos),
        'position_bytes_32_35':key.hex(' ').upper(),
        'intermediate_fields':fields,
        'new_guid':str(gid), 'template_guid':old_guid,
    })

save_id=str(uuid.uuid4())
name='POS-TEST-3-Koordinaten'
bp_path=BASE/f'{save_id}.bp'
meta_path=BASE/f'{save_id}.bpmeta'
meta={'_name':name,'_folder':'','_version':'1.0.327'}
bp_data=header+b''.join(records)
bp_path.write_bytes(bp_data)
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

# Three target chunk cages with the target cell emphasized.
fig=plt.figure(figsize=(12,9),dpi=180)
ax=fig.add_subplot(111,projection='3d')
# Draw each target chunk as a thin wireframe cube; separate chunks have distinct geometry locations.
for t, info in zip(targets, report_targets):
    gx,gy,gz=info['global_cell_xyz']
    cx,cy,cz=t['chunk']
    ox,oy,oz=16*cx,16*cy,16*cz
    # 12 cube edges for this chunk
    for yy in (oy,oy+16):
        for zz in (oz,oz+16): ax.plot([ox,ox+16],[yy,yy],[zz,zz],linewidth=0.9)
    for xx in (ox,ox+16):
        for zz in (oz,oz+16): ax.plot([xx,xx],[oy,oy+16],[zz,zz],linewidth=0.9)
    for xx in (ox,ox+16):
        for yy in (oy,oy+16): ax.plot([xx,xx],[yy,yy],[oz,oz+16],linewidth=0.9)
    verts=[(gx,gy,gz),(gx+1,gy,gz),(gx+1,gy+1,gz),(gx,gy+1,gz),
           (gx,gy,gz+1),(gx+1,gy,gz+1),(gx+1,gy+1,gz+1),(gx,gy+1,gz+1)]
    faces=[[verts[i] for i in face] for face in [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]]
    ax.add_collection3d(Poly3DCollection(faces,alpha=0.85,linewidths=0.8))
    ax.text(gx+0.5,gy+0.5,gz+1.5,t['label']+'\n'+t['coord'],ha='center',va='bottom',fontsize=8)

ax.set_xlim(0,96); ax.set_ylim(0,96); ax.set_zlim(0,96)
ax.set_box_aspect((1,1,1))
ax.set_xlabel('X – links/rechts')
ax.set_ylabel('Y – vorne/hinten')
ax.set_zlabel('Z – unten/oben')
ax.set_xticks([0,16,32,48,64,80,96]); ax.set_yticks([0,16,32,48,64,80,96]); ax.set_zticks([0,16,32,48,64,80,96])
ax.view_init(elev=25,azim=-55)
ax.set_title('Approximately Up – Drei Koordinaten-Prüfpunkte\nChunk-Rahmen und einzelne Zielzellen',pad=18)
plt.tight_layout()
preview=BASE/'Approximately_Up_POS-TEST_3_Koordinaten_Vorschau.png'
fig.savefig(preview,bbox_inches='tight')
plt.close(fig)

report={
    'name':name,'save_id':save_id,'game_version':'1.0.327',
    'source_template':source.name,'header_preserved':True,
    'block_count':len(records),'block_type':'1x1x1',
    'coordinate_model':'A=16*chunkX+localX; B=16*chunkZ+localZ; C=384+16*chunkY+localY; packed=(A<<2)|(B<<11)|(C<<20)',
    'targets':report_targets,
    'validation':{
       'record_length':REC,'file_size':len(bp_data),
       'all_unique_guids':len({r[16:32] for r in records})==len(records),
       'all_unique_position_keys':len({r[32:36] for r in records})==len(records),
       'all_records_same_type':all(r[:16]==template[:16] for r in records),
       'all_records_same_non_position_payload':all(r[36:]==template[36:] for r in records),
    },
    'sha256':hashlib.sha256(bp_data).hexdigest(),
    'caveat':'Position formula is calibrated by the corrected X2.4/Y1.4/Z3.2 save; these three positions are an out-of-sample in-game validation.'
}
report_path=BASE/'Approximately_Up_POS-TEST_3_Koordinaten_Bericht.json'
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
readme=BASE/'README_POS-TEST_3_Koordinaten.txt'
readme.write_text('''Approximately Up – Drei-Punkte-Koordinatentest\n\nEnthalten sind genau drei 1x1x1-Bloecke.\n\nA: X5.4 / Y0.1 / Z3.0\nB: X2.2 / Y4.3 / Z5.4\nC: X3.1 / Y2.5 / Z1.2\n\nDie Positionen wurden nach dem am korrigierten Referenzsave bestaetigten Modell berechnet.\nDie Bytes 32–35 stehen im beiliegenden Analysebericht.\nBitte im Spiel alle drei Positionen kontrollieren.\n''',encoding='utf-8')
zip_path=BASE/'Approximately_Up_POS-TEST_3_Koordinaten.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path,bp_path.name)
    z.write(meta_path,meta_path.name)
    z.write(readme,'README.txt')
    z.write(report_path,'Analysebericht.json')

# Reopen & verify package and bytes.
check=bp_path.read_bytes()
assert check[:HEADER]==header
assert len(check)==HEADER+3*REC
parsed=[check[HEADER+i*REC:HEADER+(i+1)*REC] for i in range(3)]
assert [r[32:36].hex(' ').upper() for r in parsed]==[x['position_bytes_32_35'] for x in report_targets]
assert len({r[16:32] for r in parsed})==3
with zipfile.ZipFile(zip_path) as z:
    assert len(z.namelist())==4
    assert z.testzip() is None
print(json.dumps({'bp':str(bp_path),'meta':str(meta_path),'zip':str(zip_path),'preview':str(preview),'report':str(report_path),'save_id':save_id,'targets':report_targets,'validation':report['validation'],'sizes':{p.name:p.stat().st_size for p in (bp_path,meta_path,zip_path,preview,report_path)}},indent=2))
