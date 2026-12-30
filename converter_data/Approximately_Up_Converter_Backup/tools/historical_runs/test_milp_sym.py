import trimesh,numpy as np,itertools,time
from scipy.optimize import milp,LinearConstraint,Bounds
from scipy.sparse import lil_matrix,csc_matrix
from collections import Counter
m=trimesh.load('/mnt/data/Small Version Rickerts Ship(1).stl',force='mesh')
pitch=float(m.extents[1]/39); a=np.asarray(m.voxelized(pitch=pitch,method='subdivide').matrix,dtype=bool)
raw={(int(x),int(y),int(z)) for x,y,z in np.argwhere(a)}
nx,ny,nz=a.shape
mir=lambda c:(nx-1-c[0],c[1],c[2])
occ=raw|{mir(c) for c in raw}
print('shape',a.shape,'raw',len(raw),'sym',len(occ),'added',len(occ-raw))
# Assign each occupied cell to row index.
cells=sorted(occ); row={c:i for i,c in enumerate(cells)}
# specs orientation
specs=[('2x2_XY','2x2x1',6,0,[(0,0,0),(1,0,0),(0,1,0),(1,1,0)]),('2x2_XZ','2x2x1',8,0,[(0,0,0),(1,0,0),(0,0,1),(1,0,1)]),('2x2_YZ','2x2x1',1,128,[(0,0,0),(0,1,0),(0,0,1),(0,1,1)]),('2x1_X','2x1x1',9,0,[(0,0,0),(1,0,0)]),('2x1_Y','2x1x1',6,0,[(0,0,0),(0,1,0)]),('2x1_Z','2x1x1',8,0,[(0,0,0),(0,0,1)])]
def canon(s):return tuple(sorted(s))
columns=[]; meta=[]
for name,kind,ori,yc,offs in specs:
 cands=set()
 # enumerate valid anchor range
 for x in range(nx):
  for y in range(ny):
   for z in range(nz):
    cs=canon((x+dx,y+dy,z+dz) for dx,dy,dz in offs)
    if not all(c in occ for c in cs): continue
    ms=canon(mir(c) for c in cs)
    if cs>ms: continue
    setc=set(cs); setm=set(ms)
    if setc & setm and cs!=ms: continue
    key=(cs,ms)
    cands.add(key)
 for cs,ms in sorted(cands):
  cover=tuple(sorted(set(cs)|set(ms)))
  blocks=[cs] if cs==ms else [cs,ms]
  columns.append([row[c] for c in cover])
  meta.append({'kind':kind,'variant':name,'orientation':ori,'ycorr':yc,'block_cells':blocks,'cost':len(blocks)})
# singleton pair columns
for c in cells:
 mc=mir(c)
 if c>mc: continue
 if c==mc:
  columns.append([row[c]]);meta.append({'kind':'1x1x1','variant':'unit','orientation':1,'ycorr':0,'block_cells':[(c,)],'cost':1})
 else:
  columns.append(sorted([row[c],row[mc]]));meta.append({'kind':'1x1x1','variant':'unit','orientation':1,'ycorr':0,'block_cells':[(c,),(mc,)],'cost':2})
print('columns',len(columns),'cover sizes',Counter(map(len,columns)))
# sparse constraint cell each once
rr=[]; cc=[]; dd=[]
for j,rs in enumerate(columns):
 for r in rs: rr.append(r);cc.append(j);dd.append(1)
from scipy.sparse import coo_matrix
A=coo_matrix((dd,(rr,cc)),shape=(len(cells),len(columns))).tocsc()
cost=np.array([m['cost'] for m in meta],float)
print('matrix',A.shape,'nnz',A.nnz)
t0=time.time(); res=milp(c=cost,integrality=np.ones(len(columns)),bounds=Bounds(np.zeros(len(columns)),np.ones(len(columns))),constraints=LinearConstraint(A, np.ones(len(cells)),np.ones(len(cells))),options={'time_limit':45,'mip_rel_gap':0.001})
print('time',time.time()-t0,'success',res.success,'status',res.status,'message',res.message,'fun',res.fun,'gap',getattr(res,'mip_gap',None))
if res.x is not None:
 picked=np.where(res.x>.5)[0]; cnt=Counter()
 for j in picked:
  mm=meta[j];cnt[mm['kind']]+=mm['cost'] if mm['kind']!='1x1x1' else mm['cost']
 print('picked cols',len(picked),'blockcounts',cnt,'total blocks',sum(cnt.values()))
 # verify each row covered
 cover=np.asarray(A[:,picked].sum(axis=1)).ravel();print('cover minmax',cover.min(),cover.max())
