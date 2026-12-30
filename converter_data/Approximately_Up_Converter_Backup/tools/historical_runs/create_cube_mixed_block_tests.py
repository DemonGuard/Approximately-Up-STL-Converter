from pathlib import Path
import json, uuid, zipfile, csv, hashlib, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch

BASE=Path('/mnt/data')
HEADER_LEN=5044
REC_LEN=48

# User-confirmed source saves: authentic records for each component/orientation.
UNIT_SRC=BASE/'251a3804-c168-4ad4-9487-2af19f3c9d41.bp'  # 1x1x1, three user-confirmed positions
LARGE_SRC=BASE/'2x1x1 and 2x2x1 blocks.bp'               # six in-game-authored large-block variants
META_VERSION='1.0.327'

TYPE_1=bytes.fromhex('23372f57ef7420480100000000000000')
TYPE_21=bytes.fromhex('d000f6459a6eba650100000000000000')
TYPE_22=bytes.fromhex('a402a0d04566fe300100000000000000')


def records_from(path):
    data=path.read_bytes()
    if len(data)<HEADER_LEN or (len(data)-HEADER_LEN)%REC_LEN:
        raise ValueError(f'Bad blueprint layout: {path}')
    return data[:HEADER_LEN], [data[i:i+REC_LEN] for i in range(HEADER_LEN,len(data),REC_LEN)]

header1, unit_records=records_from(UNIT_SRC)
header2, large_records=records_from(LARGE_SRC)
if header1 != header2:
    raise RuntimeError('Source headers differ')
header=header1
if not unit_records or any(r[:16]!=TYPE_1 for r in unit_records):
    raise RuntimeError('Bad 1x1 template source')
if len(large_records)!=6:
    raise RuntimeError(f'Expected 6 large block templates, got {len(large_records)}')

# Packed position format established by user-confirmed unit-cell tests:
# bits 2..10 = X, bits 11..19 = Z, bits 20..27 = Y + 128,
# bits 28..31 = orientation nibble.
def pack_position(x,y,z,orientation, y_field_correction=0):
    if not all(isinstance(v,int) for v in (x,y,z,orientation,y_field_correction)):
        raise TypeError('All values must be integers')
    if not (0 <= x <= 511 and 0 <= z <= 511):
        raise ValueError(f'X/Z out of packed field range: {(x,z)}')
    if not 0 <= orientation <= 15:
        raise ValueError('Orientation nibble out of range')
    yraw=(y+128+y_field_correction) & 0xFF
    packed=(x<<2)|(z<<11)|(yraw<<20)|(orientation<<28)
    return packed.to_bytes(4,'little')


def decode_position(b):
    p=int.from_bytes(b,'little')
    return {
        'x':(p>>2)&0x1FF,
        'y':((p>>20)&0xFF)-128,
        'z':(p>>11)&0x1FF,
        'orientation':(p>>28)&0xF,
    }

# Map actual in-game records to the six known variants using their type and orientation.
large_templates={}
for r in large_records:
    ori=(int.from_bytes(r[32:36],'little')>>28)&0xF
    typ=r[:16]
    key=(typ,ori)
    if key in large_templates:
        raise RuntimeError(f'Duplicate large template: {key}')
    large_templates[key]=r

orientations={
    '2x1_X':(TYPE_21,9,0),
    '2x1_Y':(TYPE_21,6,0),
    '2x1_Z':(TYPE_21,8,0),
    '2x2_XY':(TYPE_22,6,0),
    '2x2_XZ':(TYPE_22,8,0),
    '2x2_YZ':(TYPE_22,1,128),  # measured Y-field offset for this face orientation
}
for name,(typ,ori,ycorr) in orientations.items():
    if (typ,ori) not in large_templates:
        raise RuntimeError(f'Missing authentic template for {name}: type={typ.hex()}, ori={ori}')

# Validate each source large record can be reconstructed from its decoded fields.
# For YZ, the known special Y-field shift is preserved as an orientation-specific transform.
source_template_audit=[]
for name,(typ,ori,ycorr) in orientations.items():
    r=large_templates[(typ,ori)]
    actual=r[32:36]
    d=decode_position(actual)
    # The source record's encoded Y already includes the YZ transform when present.
    # Repack the *decoded* position with no extra correction to confirm field layout.
    roundtrip=pack_position(d['x'],d['y'],d['z'],d['orientation'],0)
    if roundtrip != actual:
        raise RuntimeError(f'Position packing roundtrip failed for {name}: {actual.hex()} vs {roundtrip.hex()}')
    source_template_audit.append({'variant':name,'source_position':actual.hex(' ').upper(),'decoded':d})

# Take 1x1 base full record from the user-confirmed three-point test.
unit_template=unit_records[0]
if unit_template[:16]!=TYPE_1:
    raise RuntimeError('Unit template not 1x1x1')
# Preserve the known orientation nibble from that valid 1x1 record.
unit_ori=(int.from_bytes(unit_template[32:36],'little')>>28)&0xF
if unit_ori != 1:
    raise RuntimeError(f'Unexpected confirmed 1x1 orientation {unit_ori}')


def make_cube(N, lo):
    hi=lo+N-1
    blocks=[]
    # 8 corners.
    for x in (lo,hi):
        for y in (lo,hi):
            for z in (lo,hi):
                blocks.append({'kind':'1x1x1','variant':'corner','anchor':(x,y,z),'cells':[(x,y,z)],'orientation':unit_ori,'ycorr':0})
    # 12 edges. Pair up each edge's non-corner cells into 2x1 segments.
    # X-parallel edges.
    for y in (lo,hi):
        for z in (lo,hi):
            for x in range(lo+1,hi,2):
                cells=[(x,y,z),(x+1,y,z)]
                blocks.append({'kind':'2x1x1','variant':'2x1_X','anchor':cells[0],'cells':cells,'orientation':9,'ycorr':0})
    # Y-parallel edges.
    for x in (lo,hi):
        for z in (lo,hi):
            for y in range(lo+1,hi,2):
                cells=[(x,y,z),(x,y+1,z)]
                blocks.append({'kind':'2x1x1','variant':'2x1_Y','anchor':cells[0],'cells':cells,'orientation':6,'ycorr':0})
    # Z-parallel edges.
    for x in (lo,hi):
        for y in (lo,hi):
            for z in range(lo+1,hi,2):
                cells=[(x,y,z),(x,y,z+1)]
                blocks.append({'kind':'2x1x1','variant':'2x1_Z','anchor':cells[0],'cells':cells,'orientation':8,'ycorr':0})
    # Faces perpendicular to Z: 2x2 patches in XY planes.
    for z in (lo,hi):
        for x in range(lo+1,hi,2):
            for y in range(lo+1,hi,2):
                cells=[(x,y,z),(x+1,y,z),(x,y+1,z),(x+1,y+1,z)]
                blocks.append({'kind':'2x2x1','variant':'2x2_XY','anchor':(x,y,z),'cells':cells,'orientation':6,'ycorr':0})
    # Faces perpendicular to Y: 2x2 patches in XZ planes.
    for y in (lo,hi):
        for x in range(lo+1,hi,2):
            for z in range(lo+1,hi,2):
                cells=[(x,y,z),(x+1,y,z),(x,y,z+1),(x+1,y,z+1)]
                blocks.append({'kind':'2x2x1','variant':'2x2_XZ','anchor':(x,y,z),'cells':cells,'orientation':8,'ycorr':0})
    # Faces perpendicular to X: 2x2 patches in YZ planes.
    for x in (lo,hi):
        for y in range(lo+1,hi,2):
            for z in range(lo+1,hi,2):
                cells=[(x,y,z),(x,y+1,z),(x,y,z+1),(x,y+1,z+1)]
                blocks.append({'kind':'2x2x1','variant':'2x2_YZ','anchor':(x,y,z),'cells':cells,'orientation':1,'ycorr':128})

    # Verify exact, unique coverage of the cube's 1-cell-thick boundary.
    occ=[]
    for b in blocks: occ.extend(b['cells'])
    if len(occ)!=len(set(occ)):
        dup=[c for c in set(occ) if occ.count(c)>1]
        raise RuntimeError(f'Overlapping block footprints in N={N}: {dup[:5]}')
    expected={(x,y,z) for x in range(lo,hi+1) for y in range(lo,hi+1) for z in range(lo,hi+1)
              if x in (lo,hi) or y in (lo,hi) or z in (lo,hi)}
    if set(occ)!=expected:
        raise RuntimeError(f'Boundary coverage mismatch N={N}: missing={len(expected-set(occ))}, extra={len(set(occ)-expected)}')
    # Check every block footprint has legal dimensions and belongs to requested types.
    for b in blocks:
        if b['kind']=='1x1x1' and len(b['cells'])!=1: raise RuntimeError('Bad 1x1 footprint')
        if b['kind']=='2x1x1' and len(b['cells'])!=2: raise RuntimeError('Bad 2x1 footprint')
        if b['kind']=='2x2x1' and len(b['cells'])!=4: raise RuntimeError('Bad 2x2 footprint')
    return blocks, expected

# Cube anchors: all inside requested chunks; 16-cube centered on the intersection of 8 chunks.
cube_specs=[
    {'key':'cube4','name':'CUBE-4 Chunk X0 Y0 Z0','N':4,'lo':4,'chunks':'X0/Y0/Z0','desc':'4x4x4 surface shell fully inside chunk X0/Y0/Z0 (local coordinates 4..7).'},
    {'key':'cube8','name':'CUBE-8 Chunk X1 Y1 Z1','N':8,'lo':20,'chunks':'X1/Y1/Z1','desc':'8x8x8 surface shell fully inside chunk X1/Y1/Z1 (local coordinates 4..11).'},
    {'key':'cube16','name':'CUBE-16 Boundary 8 Chunks','N':16,'lo':40,'chunks':'X2..3/Y2..3/Z2..3','desc':'16x16x16 surface shell spanning eight chunks, centered on their common corner at global cell (48,48,48).'},
]

# Use one header, generate three separate test saves.
created=[]
all_manifest=[]
for spec in cube_specs:
    blocks,expected=make_cube(spec['N'],spec['lo'])
    records=[]; used_guids=set(); used_addresses=set(); csv_rows=[]
    for idx,b in enumerate(blocks):
        if b['kind']=='1x1x1':
            template=unit_template
            orient=unit_ori
            ycorr=0
        else:
            typ=TYPE_21 if b['kind']=='2x1x1' else TYPE_22
            template=large_templates[(typ,b['orientation'])]
            orient=b['orientation']; ycorr=b['ycorr']
        x,y,z=b['anchor']
        pos=pack_position(x,y,z,orient,ycorr)
        rec=bytearray(template)
        gid=uuid.uuid4().bytes_le
        if gid in used_guids: raise RuntimeError('GUID collision')
        used_guids.add(gid)
        rec[16:32]=gid
        rec[32:36]=pos
        rec=bytes(rec)
        if pos in used_addresses: raise RuntimeError(f'Duplicate position key in {spec["key"]}: {pos.hex()}')
        used_addresses.add(pos)
        records.append(rec)
        b2={
            'save':spec['key'],'block_index':idx,'kind':b['kind'],'variant':b['variant'],
            'anchor_xyz':list(b['anchor']),'orientation_nibble':orient,'y_field_correction':ycorr,
            'position_bytes_32_35':pos.hex(' ').upper(),'guid':str(uuid.UUID(bytes_le=gid)),
            'covered_cells_xyz':[list(c) for c in b['cells']]
        }
        all_manifest.append(b2)
        for ci,c in enumerate(b['cells']):
            csv_rows.append([idx,b['kind'],b['variant'],*b['anchor'],orient,ycorr,*c,pos.hex(' ').upper(),str(uuid.UUID(bytes_le=gid))])
    # Assertions on expected counts.
    counts={k:sum(1 for b in blocks if b['kind']==k) for k in ['1x1x1','2x1x1','2x2x1']}
    expected_counts={4:{'1x1x1':8,'2x1x1':12,'2x2x1':6},8:{'1x1x1':8,'2x1x1':36,'2x2x1':54},16:{'1x1x1':8,'2x1x1':84,'2x2x1':294}}[spec['N']]
    if counts!=expected_counts: raise RuntimeError(f'Count mismatch {spec["key"]}: {counts} != {expected_counts}')
    if len(records)!=sum(counts.values()): raise RuntimeError('Record count mismatch')
    if len(used_guids)!=len(records) or len(used_addresses)!=len(records): raise RuntimeError('Non-unique GUID/address')
    # Validate that all full records are exactly 48 bytes and source type signatures remain intact.
    for r,b in zip(records,blocks):
        typ={'1x1x1':TYPE_1,'2x1x1':TYPE_21,'2x2x1':TYPE_22}[b['kind']]
        if len(r)!=REC_LEN or r[:16]!=typ: raise RuntimeError('Record size/type mismatch')
    sid=str(uuid.uuid4())
    bp_name=f'{sid}.bp'; meta_name=f'{sid}.bpmeta'
    bp_data=header+b''.join(records)
    meta={'_name':spec['name'],'_folder':'','_version':META_VERSION}
    bp_path=BASE/bp_name; meta_path=BASE/meta_name
    bp_path.write_bytes(bp_data)
    meta_path.write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    # CSV per cube for easier audit.
    csv_path=BASE/f'Approximately_Up_{spec["key"]}_Blockliste.csv'
    with csv_path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f,delimiter=';')
        w.writerow(['block_index','block_type','variant','anchor_x','anchor_y','anchor_z','orientation_nibble','y_field_correction','cell_x','cell_y','cell_z','position_bytes_32_35','guid'])
        w.writerows(csv_rows)
    report={
        'name':spec['name'],'save_id':sid,'game_version':META_VERSION,'cube_edge_cells':spec['N'],
        'chunk_placement':spec['chunks'],'global_bounds_inclusive':{'min':[spec['lo']]*3,'max':[spec['lo']+spec['N']-1]*3},
        'placement_description':spec['desc'],'block_counts':counts,'total_records':len(records),
        'occupied_surface_cells':len(expected),'expected_surface_cells':spec['N']**3-(spec['N']-2)**3,
        'block_encoding':{
            'X_field':'(packed >> 2) & 0x1FF','Z_field':'(packed >> 11) & 0x1FF',
            'Y_field':'((packed >> 20) & 0xFF) - 128','orientation':'(packed >> 28) & 0x0F',
            'packed':'(X << 2) | (Z << 11) | (((Y + 128 + y_field_correction) & 0xFF) << 20) | (orientation << 28)',
            'YZ_face_y_field_correction':128,'large_block_anchor_policy':'Anchor coordinate is the minimum XYZ cell of its covered footprint; no extra Z shift. This matches the paired in-game large-vs-unit reference save.'
        },
        'source_templates':{'unit':UNIT_SRC.name,'large':LARGE_SRC.name,'source_template_roundtrip_checks':source_template_audit},
        'validations':{
            'all_shell_cells_covered_exactly_once':True,'no_footprint_overlap':True,'all_blocks_within_build_area_0_to_99':spec['lo']>=0 and spec['lo']+spec['N']-1<=99,
            'unique_guids':len(used_guids)==len(records),'unique_full_position_keys':len(used_addresses)==len(records),
            'correct_type_signatures':True,'record_size_48':True,'header_size_5044':True
        },
        'warning':'The large-block orientation/address model is built from the six authentic user-saved variants and paired unit footprints. The game import of these new placements still requires user verification.'
    }
    report_path=BASE/f'Approximately_Up_{spec["key"]}_Bericht.json'
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    # Preview: draw geometric block volumes, grouped by block type.
    color_map={'1x1x1':(0.35,0.68,0.88,0.98),'2x1x1':(0.20,0.68,0.50,0.98),'2x2x1':(0.92,0.58,0.22,0.98)}
    polys=[]; fcols=[]
    for b in blocks:
        xs=[c[0] for c in b['cells']]; ys=[c[1] for c in b['cells']]; zs=[c[2] for c in b['cells']]
        x0,x1=min(xs),max(xs)+1; y0,y1=min(ys),max(ys)+1; z0,z1=min(zs),max(zs)+1
        v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        faceids=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        for face in faceids:
            polys.append([v[j] for j in face]); fcols.append(color_map[b['kind']])
    fig=plt.figure(figsize=(12,10),dpi=180)
    ax=fig.add_subplot(111,projection='3d')
    pc=Poly3DCollection(polys,facecolors=fcols,edgecolors=(0.08,0.10,0.13,0.85),linewidths=0.36)
    ax.add_collection3d(pc)
    lo=spec['lo']; hi=lo+spec['N']
    ax.set_xlim(lo,hi); ax.set_ylim(lo,hi); ax.set_zlim(lo,hi)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev=25,azim=-55)
    step=1 if spec['N']==4 else (2 if spec['N']==8 else 4)
    ax.set_xticks(list(range(lo,hi+1,step))); ax.set_yticks(list(range(lo,hi+1,step))); ax.set_zticks(list(range(lo,hi+1,step)))
    ax.set_xlabel('X (links/rechts)'); ax.set_ylabel('Y (vorne/hinten)'); ax.set_zlabel('Z (hoch/runter)')
    ax.set_title(f'{spec["name"]}\n{counts["1x1x1"]} × 1x1x1  |  {counts["2x1x1"]} × 2x1x1  |  {counts["2x2x1"]} × 2x2x1',pad=18)
    ax.legend(handles=[Patch(facecolor=color_map[k],edgecolor='black',label=k) for k in color_map],loc='upper left')
    # For 16 cube, show the chunk boundary planes at coordinate 48.
    if spec['N']==16:
        for x in [48]:
            ax.plot([x,x],[lo,hi],[lo,lo],linestyle='--',linewidth=1.3,color='black',alpha=.7)
            ax.plot([x,x],[lo,hi],[hi,hi],linestyle='--',linewidth=1.3,color='black',alpha=.7)
            ax.plot([lo,hi],[x,x],[lo,lo],linestyle='--',linewidth=1.3,color='black',alpha=.7)
            ax.plot([lo,hi],[x,x],[hi,hi],linestyle='--',linewidth=1.3,color='black',alpha=.7)
            ax.plot([lo,lo],[lo,hi],[x,x],linestyle='--',linewidth=1.3,color='black',alpha=.7)
            ax.plot([hi,hi],[lo,hi],[x,x],linestyle='--',linewidth=1.3,color='black',alpha=.7)
    plt.tight_layout()
    preview_path=BASE/f'Approximately_Up_{spec["key"]}_3D.png'
    fig.savefig(preview_path,bbox_inches='tight'); plt.close(fig)
    created.append({'spec':spec,'save_id':sid,'bp':bp_path,'meta':meta_path,'csv':csv_path,'report':report_path,'preview':preview_path,'counts':counts,'total':len(records),'occupied':len(expected)})

# Combined overview preview.
fig=plt.figure(figsize=(18,6),dpi=170)
for i,item in enumerate(created,1):
    # reuse a 3D axes per cube in its own local bounds
    ax=fig.add_subplot(1,3,i,projection='3d')
    spec=item['spec']; blocks,_=make_cube(spec['N'],spec['lo']); lo=spec['lo']; hi=lo+spec['N']
    color_map={'1x1x1':(0.35,0.68,0.88,0.98),'2x1x1':(0.20,0.68,0.50,0.98),'2x2x1':(0.92,0.58,0.22,0.98)}
    polys=[]; fcols=[]
    for b in blocks:
        xs=[c[0] for c in b['cells']]; ys=[c[1] for c in b['cells']]; zs=[c[2] for c in b['cells']]
        x0,x1=min(xs),max(xs)+1; y0,y1=min(ys),max(ys)+1; z0,z1=min(zs),max(zs)+1
        v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        faceids=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        for face in faceids: polys.append([v[j] for j in face]); fcols.append(color_map[b['kind']])
    ax.add_collection3d(Poly3DCollection(polys,facecolors=fcols,edgecolors=(0.08,0.10,0.13,0.85),linewidths=.22))
    ax.set_xlim(lo,hi); ax.set_ylim(lo,hi); ax.set_zlim(lo,hi); ax.set_box_aspect((1,1,1)); ax.view_init(elev=25,azim=-55)
    ax.set_title(f'{spec["N"]}×{spec["N"]}×{spec["N"]}\n{item["total"]} Blöcke',fontsize=12)
    ax.set_xlabel('X'); ax.set_ylabel('Y'); ax.set_zlabel('Z')
fig.suptitle('Approximately Up – Drei gemischte Oberflächenwürfel\nHellblau: 1×1×1  |  Grün: 2×1×1  |  Orange: 2×2×1',fontsize=15)
plt.tight_layout(rect=(0,0,1,.92))
overview=BASE/'Approximately_Up_Mixed_Cubes_Overview.png'
fig.savefig(overview,bbox_inches='tight'); plt.close(fig)

# Overall manifest.
manifest={
 'title':'Approximately Up – Mixed Block Cube Tests',
 'source_saves':[UNIT_SRC.name,LARGE_SRC.name],
 'cubes':[{ 'key':i['spec']['key'],'name':i['spec']['name'],'save_id':i['save_id'],'edge':i['spec']['N'],'chunk_placement':i['spec']['chunks'],'global_min':[i['spec']['lo']]*3,'global_max':[i['spec']['lo']+i['spec']['N']-1]*3,'block_counts':i['counts'],'total_blocks':i['total'],'occupied_surface_cells':i['occupied']} for i in created],
 'total_across_separate_saves':sum(i['total'] for i in created),
 'orientation_map':{'2x1_X':9,'2x1_Y':6,'2x1_Z':8,'2x2_XY':6,'2x2_XZ':8,'2x2_YZ':1},
 'packing':'packed=(X<<2)|(Z<<11)|(((Y+128+y_field_correction)&0xFF)<<20)|(orientation<<28), little-endian',
 'special_case':'2x2_YZ uses y_field_correction=128, observed in paired in-game save. Other variants use zero correction.',
 'note':'The 4/8/16 cube structures tile each one-cell-thick shell exactly. The 16 cube spans the intersection of chunks 2/3 on all three axes (eight chunks). Import each test independently, starting with the 4 cube.'
}
manifest_path=BASE/'Approximately_Up_Mixed_Cubes_Manifest.json'
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')

readme=BASE/'README_Approximately_Up_Mixed_Cubes.txt'
readme.write_text('''Approximately Up – Mixed Block Cube Tests\n\nThe ZIP contains three separate blueprints; import and test them one at a time, starting with CUBE-4.\n\nBlock types used:\n- 1x1x1 on the 8 corners\n- 2x1x1 along the 12 edges\n- 2x2x1 on the six face interiors\n\nCube placements:\n- CUBE-4: global cell coordinates 4..7 on X/Y/Z, inside chunk X0/Y0/Z0.\n- CUBE-8: global cell coordinates 20..27, inside chunk X1/Y1/Z1.\n- CUBE-16: global cell coordinates 40..55, centered on the intersection at (48,48,48), spanning chunks 2 and 3 on X, Y and Z (8 chunks total).\n\nCounts per cube:\n- 4 cube: 8 x 1x1x1, 12 x 2x1x1, 6 x 2x2x1 = 26 blocks.\n- 8 cube: 8 x 1x1x1, 36 x 2x1x1, 54 x 2x2x1 = 98 blocks.\n- 16 cube: 8 x 1x1x1, 84 x 2x1x1, 294 x 2x2x1 = 386 blocks.\n\nSurface cells are partitioned exactly once. No interiors are filled. All records use authentic in-game templates and fresh GUIDs.\nThe YZ-oriented 2x2x1 face uses the +128 Y-field correction measured in the paired user-saved reference.\nThe coordinate encoding is based on user-confirmed 1x1x1 positions and the six recorded large-block orientations.\n\nPlease import CUBE-4 first. If it loads and appears correct, proceed to CUBE-8, then CUBE-16.\n''',encoding='utf-8')

zip_path=BASE/'Approximately_Up_Mixed_Block_Cube_Tests.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
    z.write(readme,'README.txt')
    z.write(manifest_path,manifest_path.name)
    z.write(overview,overview.name)
    for i in created:
        z.write(i['bp'],i['bp'].name)
        z.write(i['meta'],i['meta'].name)
        z.write(i['csv'],i['csv'].name)
        z.write(i['report'],i['report'].name)
        z.write(i['preview'],i['preview'].name)

# Verify zip and BP byte structure on disk.
with zipfile.ZipFile(zip_path) as z:
    bad=z.testzip()
    if bad: raise RuntimeError(f'ZIP integrity failure: {bad}')
    for item in created:
        bp=z.read(item['bp'].name)
        if bp[:HEADER_LEN]!=header or len(bp)!=HEADER_LEN+REC_LEN*item['total']:
            raise RuntimeError(f'BP file validation failed for {item["spec"]["key"]}')
        parsed=[bp[HEADER_LEN+j*REC_LEN:HEADER_LEN+(j+1)*REC_LEN] for j in range(item['total'])]
        if len({r[16:32] for r in parsed})!=len(parsed): raise RuntimeError('Duplicate GUID in final BP')
        if len({r[32:36] for r in parsed})!=len(parsed): raise RuntimeError('Duplicate record-position key in final BP')
print(json.dumps({'zip':str(zip_path),'overview':str(overview),'cubes':[{ 'name':i['spec']['name'],'bp':str(i['bp']),'preview':str(i['preview']),'counts':i['counts'],'total':i['total'],'occupied':i['occupied']} for i in created],'total_blocks_all_saves':sum(i['total'] for i in created)},indent=2))
