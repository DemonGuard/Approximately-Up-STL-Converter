from pathlib import Path
import json, uuid, zipfile, hashlib, csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

BASE=Path('/mnt/data')
HEADER_LEN=5044
REC_LEN=48

# Confirmed header and current single-cell position model.
HEADER_SOURCE=BASE/'0ca1588e-a1b3-4ce4-ab6e-4e2a6b0739bb(20261230-010256).bp'
# Authentic large-block records from controlled in-game saves.
SRC_2X1=BASE/'2x1x1 blöcke.bp'
SRC_2X2=BASE/'2x2x1 blöcke.bp'
# Same-volume reference: the 1x1 record at each large block's anchor position.
SRC_UNIT_2X1=BASE/'2x1x1 block vorlage aus 1x1x1.bp'
SRC_UNIT_2X2=BASE/'2x2x1 block vorlage aus 1x1x1.bp'

TYPE_2X1=bytes.fromhex('d000f6459a6eba650100000000000000')
TYPE_2X2=bytes.fromhex('a402a0d04566fe300100000000000000')
TYPE_1X1=bytes.fromhex('23372f57ef7420480100000000000000')

# New XYZ model validated by user-confirmed single-cell tests:
# A = global X; B = global Z; C = 384 + global Y.
def encode_game_xyz(x:int,y:int,z:int)->bytes:
    if not all(isinstance(v,int) for v in (x,y,z)):
        raise TypeError('Coordinates must be integers')
    if not all(0 <= v < 128 for v in (x,y,z)):
        raise ValueError(f'Coordinate out of calibrated range: {(x,y,z)}')
    A=x; B=z; C=384+y
    packed=(A<<2)|(B<<11)|(C<<20)
    return packed.to_bytes(4,'little')

# Extract exact 48-byte records from the original, in-game-created template saves.
def records_from(path:Path):
    data=path.read_bytes()
    if len(data)<HEADER_LEN or (len(data)-HEADER_LEN)%REC_LEN:
        raise ValueError(f'Invalid BP structure: {path.name}')
    return [data[i:i+REC_LEN] for i in range(HEADER_LEN,len(data),REC_LEN)]

header_data=HEADER_SOURCE.read_bytes()
assert len(header_data)>=HEADER_LEN
header=header_data[:HEADER_LEN]
for p in (SRC_2X1,SRC_2X2,SRC_UNIT_2X1,SRC_UNIT_2X2):
    assert p.exists(), p
    assert p.read_bytes()[:HEADER_LEN]==header, f'Header differs: {p.name}'

large_2x1=records_from(SRC_2X1)
large_2x2=records_from(SRC_2X2)
unit_2x1=records_from(SRC_UNIT_2X1)
unit_2x2=records_from(SRC_UNIT_2X2)
assert len(large_2x1)==3 and len(large_2x2)==3
assert len(unit_2x1)==6 and len(unit_2x2)==12
assert all(r[:16]==TYPE_2X1 for r in large_2x1)
assert all(r[:16]==TYPE_2X2 for r in large_2x2)
assert all(r[:16]==TYPE_1X1 for r in unit_2x1+unit_2x2)

# Match each large-block template to the unit reference at the same 3-byte anchor.
unit_by_anchor_2x1={r[32:35]:r for r in unit_2x1}
unit_by_anchor_2x2={r[32:35]:r for r in unit_2x2}

def find_template(records, unit_map, b35):
    found=[r for r in records if r[35]==b35]
    if len(found)!=1: raise ValueError(f'Expected unique template b35={b35:02X}, found {len(found)}')
    large=found[0]
    unit=unit_map.get(large[32:35])
    if unit is None: raise ValueError(f'No unit anchor counterpart for {large[32:35].hex()}')
    return large,unit,large[35]^unit[35]

# Storage-axis mapping from the paired footprint saves, translated to user's XYZ:
# U = X (left/right), W = Y (front/back), V = Z (up/down).
# Each delta mask is the byte-35 transformation observed between the true large
# record and its 1x1 same-anchor counterpart. We apply that relative mask to the
# validated 1x1 address at the target anchor. This is the hypothesis under test.
TEMPLATES={}
for name, b35, source, umap in [
    ('2x1_X',0x53,large_2x1,unit_by_anchor_2x1),
    ('2x1_Z',0x83,large_2x1,unit_by_anchor_2x1),
    ('2x1_Y',0x43,large_2x1,unit_by_anchor_2x1),
    ('2x2_XZ',0xBB,large_2x2,unit_by_anchor_2x2),
    ('2x2_XY',0x4B,large_2x2,unit_by_anchor_2x2),
    ('2x2_YZ',0x0B,large_2x2,unit_by_anchor_2x2),
]:
    lr,ur,mask=find_template(source,umap,b35)
    TEMPLATES[name]={'large':lr,'unit':ur,'mask':mask}

# Layout: six blocks in a clean two-row grid, all anchored inside chunk (2,2,2).
# Positions are intentionally separated so their expected footprints do not touch.
# Coordinates are global integer cells, and each record is anchored at the minimum cell.
blocks=[
 {'id':'A','kind':'2x1x1','variant':'along_X','orientation':'2x1_X','anchor':(34,34,34),'cells':[(34,34,34),(35,34,34)],'coord':'X2.2 / Y2.2 / Z2.2'},
 {'id':'B','kind':'2x1x1','variant':'along_Y','orientation':'2x1_Y','anchor':(38,34,34),'cells':[(38,34,34),(38,35,34)],'coord':'X2.6 / Y2.2 / Z2.2'},
 {'id':'C','kind':'2x1x1','variant':'along_Z','orientation':'2x1_Z','anchor':(42,34,34),'cells':[(42,34,34),(42,34,35)],'coord':'X2.10 / Y2.2 / Z2.2'},
 {'id':'D','kind':'2x2x1','variant':'plane_XY','orientation':'2x2_XY','anchor':(34,40,34),'cells':[(34,40,34),(35,40,34),(34,41,34),(35,41,34)],'coord':'X2.2 / Y2.8 / Z2.2'},
 {'id':'E','kind':'2x2x1','variant':'plane_XZ','orientation':'2x2_XZ','anchor':(40,40,34),'cells':[(40,40,34),(41,40,34),(40,40,35),(41,40,35)],'coord':'X2.8 / Y2.8 / Z2.2'},
 {'id':'F','kind':'2x2x1','variant':'plane_YZ','orientation':'2x2_YZ','anchor':(46,40,34),'cells':[(46,40,34),(46,41,34),(46,40,35),(46,41,35)],'coord':'X2.14 / Y2.8 / Z2.2'},
]

# Verify the expected cell footprints are disjoint and stay in the chosen 16^3 chunk.
all_cells=[]
for b in blocks:
    all_cells.extend(b['cells'])
assert len(all_cells)==18 and len(set(all_cells))==18
assert all(32<=v<=47 for c in all_cells for v in c)

# Generate each block from the authentic full record, replacing GUID and address.
records=[]; seen_guids=set(); manifest_blocks=[]
for b in blocks:
    t=TEMPLATES[b['orientation']]
    rec=bytearray(t['large'])
    gid=uuid.uuid4().bytes_le
    if gid in seen_guids: raise RuntimeError('GUID collision')
    seen_guids.add(gid)
    rec[16:32]=gid
    x,y,z=b['anchor']
    base_key=encode_game_xyz(x,y,z)
    # Apply the empirical large-vs-unit byte-35 delta from the paired source save.
    rec[32:36]=base_key
    rec[35]=base_key[3]^t['mask']
    records.append(bytes(rec))
    b['guid']=str(uuid.UUID(bytes_le=gid))
    b['base_unit_key']=base_key.hex(' ').upper()
    b['large_key']=bytes(rec[32:36]).hex(' ').upper()
    b['byte35_xor_mask']=f'0x{t["mask"]:02X}'
    b['source_large_anchor']=t['large'][32:35].hex(' ').upper()
    b['source_large_byte35']=f'0x{t["large"][35]:02X}'
    b['source_unit_byte35']=f'0x{t["unit"][35]:02X}'
    b['absolute_anchor_xyz']=list(b['anchor'])
    b['covered_cells_xyz']=[list(c) for c in b['cells']]
    manifest_blocks.append(b)

# Ensure records are all distinct, proper signatures, and unique addresses.
assert len({r[16:32] for r in records})==len(records)
assert len({r[32:36] for r in records})==len(records)
assert all(len(r)==REC_LEN for r in records)
assert [r[:16] for r in records]==[TYPE_2X1]*3+[TYPE_2X2]*3

save_id=str(uuid.uuid4())
name='BLOCK-TEST 2x1x1 + 2x2x1 – Footprints'
bp_path=BASE/f'{save_id}.bp'
meta_path=BASE/f'{save_id}.bpmeta'
meta={'_name':name,'_folder':'','_version':'1.0.327'}
bp_data=header+b''.join(records)
bp_path.write_bytes(bp_data)
meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

# 3D preview with individual rectangular footprints and block IDs.
colors={
 '2x1x1':(0.20,0.66,0.82,0.92),
 '2x2x1':(0.88,0.55,0.20,0.92),
}
triangles=[]; facecolors=[]
for b in blocks:
    xs=[c[0] for c in b['cells']]; ys=[c[1] for c in b['cells']]; zs=[c[2] for c in b['cells']]
    x0,x1=min(xs),max(xs)+1; y0,y1=min(ys),max(ys)+1; z0,z1=min(zs),max(zs)+1
    verts=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    faces_idx=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    for face in faces_idx:
        triangles.append([verts[i] for i in face])
        facecolors.append(colors[b['kind']])

fig=plt.figure(figsize=(16,8),dpi=180)
views=[(24,-55,'Isometrische Ansicht'),(90,-90,'Draufsicht (X/Y)'),(0,-90,'Seitenansicht (X/Z)')]
for idx,(elev,azim,title) in enumerate(views,1):
    ax=fig.add_subplot(1,3,idx,projection='3d')
    pc=Poly3DCollection(triangles,facecolors=facecolors,edgecolors=(0.07,0.10,0.14,0.95),linewidths=0.9)
    ax.add_collection3d(pc)
    for b in blocks:
        x,y,z=b['anchor']
        ax.text(x+0.6,y+0.6,z+0.6,b['id'],fontsize=9,weight='bold')
    ax.set_xlim(32,48); ax.set_ylim(32,48); ax.set_zlim(32,48)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=azim)
    ax.set_xticks([32,36,40,44,48]); ax.set_yticks([32,36,40,44,48]); ax.set_zticks([32,36,40,44,48])
    ax.set_xlabel('X (links/rechts)'); ax.set_ylabel('Y (vorne/hinten)'); ax.set_zlabel('Z (hoch/runter)')
    ax.set_title(title); ax.grid(True,alpha=.25)
fig.suptitle('Approximately Up – Großblock-Footprint-Test\nBlau: 2×1×1  |  Orange: 2×2×1  |  alle Anker in Chunk X2/Y2/Z2',fontsize=15)
fig.text(.5,.015,'Jede Zelle ist in der Koordinatenliste exakt angegeben. Kein Block überschneidet den Footprint eines anderen.',ha='center',fontsize=10)
plt.tight_layout(rect=(0,.04,1,.92))
preview=BASE/'Approximately_Up_Grossblock_Footprint_Test_3D.png'
fig.savefig(preview,bbox_inches='tight')
plt.close(fig)

# Write manifest as JSON and easy-to-read CSV.
report={
 'name':name,'save_id':save_id,'game_version':'1.0.327',
 'test_purpose':'Empirical verification of large-block occupancy/footprints by replacing every large block with 1x1x1 cells in the same occupied volume.',
 'coordinate_system':{'X':'left/right','Y':'front/back','Z':'up/down','chunk_size':[16,16,16],'test_chunk':[2,2,2]},
 'position_model':'Base anchor bytes come from the user-confirmed single-cell encoder: A=X; B=Z; C=384+Y; packed=(A<<2)|(B<<11)|(C<<20), little-endian. For each large-block variant, byte 35 is adjusted by XOR delta measured between the original large-block record and the 1x1 record at the same anchor in the controlled paired source saves.',
 'important_caveat':'The byte-35 XOR transfer from source templates to the new packed XYZ positions is the hypothesis being tested; user in-game replacement save is needed to validate actual footprint and anchoring.',
 'source_files':[p.name for p in (HEADER_SOURCE,SRC_2X1,SRC_2X2,SRC_UNIT_2X1,SRC_UNIT_2X2)],
 'block_count':6,'covered_unit_cells_if_templates_are_correct':18,
 'counts':{'2x1x1':3,'2x2x1':3},
 'templates':{k:{'byte35_xor_mask':f'0x{v["mask"]:02X}','source_large_byte35':f'0x{v["large"][35]:02X}','source_unit_byte35':f'0x{v["unit"][35]:02X}'} for k,v in TEMPLATES.items()},
 'blocks':manifest_blocks,
 'validation':{
  'header_length_5044':len(header)==HEADER_LEN,
  'all_records_48_bytes':all(len(r)==REC_LEN for r in records),
  'type_signatures_match':True,
  'unique_guids':len(seen_guids)==6,
  'unique_anchor_keys':len({r[32:36] for r in records})==6,
  'non_overlapping_expected_footprints':len(set(all_cells))==18,
  'all_footprints_within_test_chunk':all(32<=v<=47 for c in all_cells for v in c),
  'record_count_matches_file':len(bp_data)==HEADER_LEN+REC_LEN*6
 },
 'bp_sha256':hashlib.sha256(bp_data).hexdigest()
}
report_path=BASE/'Approximately_Up_Grossblock_Footprint_Test_Bericht.json'
report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

csv_path=BASE/'Approximately_Up_Grossblock_Footprint_Test_Koordinaten.csv'
with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f,delimiter=';')
    w.writerow(['ID','Blocktyp','Ausrichtung','Ankerkoordinate','belegte Zellen','Basis_1x1_Key','Großblock_Key','Byte35_XOR'])
    for b in blocks:
        cells=' | '.join(f'X{c[0]//16}.{c[0]%16}/Y{c[1]//16}.{c[1]%16}/Z{c[2]//16}.{c[2]%16}' for c in b['cells'])
        w.writerow([b['id'],b['kind'],b['variant'],b['coord'],cells,b['base_unit_key'],b['large_key'],b['byte35_xor_mask']])

readme=BASE/'README_Approximately_Up_Grossblock_Footprint_Test.txt'
readme.write_text('''Approximately Up – Großblock-Footprint-Test\n\nImportiere diesen Blueprint. Er enthält 3 echte 2x1x1-Blöcke und 3 echte 2x2x1-Blöcke, alle innerhalb Chunk X2/Y2/Z2.\n\nBitte ersetze jeden Großblock im Spiel durch 1x1x1-Blöcke, die exakt denselben Raum belegen. Lass alle anderen Testblöcke unverändert, sofern möglich, und speichere den Blueprint unter neuer ID.\n\nDie CSV/JSON-Dateien enthalten je Block-ID die Ankerkoordinate sowie alle erwarteten 1x1-Zellen. Die Labels A–F entsprechen den Markierungen in der 3D-Vorschau.\n\nWichtig: Die räumliche Position der 1x1-Anker wurde mit der bestätigten XYZ-Formel berechnet. Der byte-35-XOR-Transfer zur Orientierung der großen Blöcke ist die zu prüfende Hypothese. Dieser Test soll genau feststellen, ob die großen Blöcke an diesen Ankern korrekt erscheinen und welche Zellen sie tatsächlich belegen.\n''',encoding='utf-8')

zip_path=BASE/'Approximately_Up_Grossblock_Footprint_Test.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(bp_path,bp_path.name)
    z.write(meta_path,meta_path.name)
    z.write(preview,preview.name)
    z.write(report_path,report_path.name)
    z.write(csv_path,csv_path.name)
    z.write(readme,'README.txt')

# Read-back verification
final=bp_path.read_bytes()
assert final[:HEADER_LEN]==header
assert len(final)==HEADER_LEN+6*REC_LEN
parsed=[final[i:i+REC_LEN] for i in range(HEADER_LEN,len(final),REC_LEN)]
assert all(r[16:32] in seen_guids for r in parsed)
assert len({r[16:32] for r in parsed})==6
assert len({r[32:36] for r in parsed})==6
with zipfile.ZipFile(zip_path) as z: assert z.testzip() is None
print(json.dumps({'bp':str(bp_path),'meta':str(meta_path),'zip':str(zip_path),'preview':str(preview),'report':str(report_path),'csv':str(csv_path),'blocks':len(records),'covered_cells':len(all_cells),'positions':[{'id':b['id'],'anchor':b['coord'],'key':b['large_key'],'mask':b['byte35_xor_mask'],'cells':b['covered_cells_xyz']} for b in blocks]},indent=2))

# Cleaner, larger single isometric preview for in-game comparison.
fig=plt.figure(figsize=(13,10),dpi=200)
ax=fig.add_subplot(111,projection='3d')
pc=Poly3DCollection(triangles,facecolors=facecolors,edgecolors=(0.04,0.07,0.10,1.0),linewidths=1.15)
ax.add_collection3d(pc)
for b in blocks:
    x,y,z=b['anchor']
    ax.text(x+0.65,y+0.65,z+0.65,b['id'],fontsize=12,weight='bold',ha='center',va='center')
# Chunk boundary edges (32..48) to make the containing chunk obvious.
for xx in (32,48):
    for yy in (32,48):
        ax.plot([xx,xx],[yy,yy],[32,48],color='gray',linewidth=0.8,alpha=.55)
for zz in (32,48):
    for xx in (32,48):
        ax.plot([xx,xx],[32,48],[zz,zz],color='gray',linewidth=0.8,alpha=.55)
    for yy in (32,48):
        ax.plot([32,48],[yy,yy],[zz,zz],color='gray',linewidth=0.8,alpha=.55)
ax.set_xlim(32,48);ax.set_ylim(32,48);ax.set_zlim(32,48)
ax.set_box_aspect((1,1,1));ax.view_init(elev=25,azim=-55)
ax.set_xticks([32,36,40,44,48]);ax.set_yticks([32,36,40,44,48]);ax.set_zticks([32,36,40,44,48])
ax.set_xlabel('X – links/rechts',labelpad=10);ax.set_ylabel('Y – vorne/hinten',labelpad=10);ax.set_zlabel('Z – hoch/runter',labelpad=10)
ax.set_title('Großblock-Footprint-Test | Chunk X2 / Y2 / Z2',pad=22,fontsize=16)
ax.grid(True,alpha=.25)
fig.text(.15,.06,'Blau: 2×1×1    Orange: 2×2×1\nA–F: siehe Koordinatenliste im Paket',fontsize=11)
plt.tight_layout(rect=(0,.06,1,1))
preview_iso=BASE/'Approximately_Up_Grossblock_Footprint_Test_Isometrisch.png'
fig.savefig(preview_iso,bbox_inches='tight')
plt.close(fig)

# Add the cleaner preview to the archive.
with zipfile.ZipFile(zip_path,'a',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(preview_iso,preview_iso.name)
print('clean_iso',preview_iso,'bytes',preview_iso.stat().st_size)
