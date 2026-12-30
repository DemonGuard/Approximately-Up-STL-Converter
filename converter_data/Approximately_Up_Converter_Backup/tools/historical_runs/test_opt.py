import trimesh,numpy as np
from collections import Counter
from pathlib import Path
m=trimesh.load('/mnt/data/Small Version Rickerts Ship(1).stl',force='mesh')
pitch=float(m.extents[1]/39)
a=np.asarray(m.voxelized(pitch=pitch,method='subdivide').matrix,dtype=bool)
print('shape',a.shape,'raw',a.sum(),'mirror diff',np.count_nonzero(a!=a[::-1,:,:]),'add',np.count_nonzero(a|a[::-1,:,:])-a.sum())
a=a|a[::-1,:,:]
occ={(int(x),int(y),int(z)) for x,y,z in np.argwhere(a)}
nx,ny,nz=a.shape
remaining=set(occ)
# candidate generate types
specs=[('2x2_XY',4,[(0,0,0),(1,0,0),(0,1,0),(1,1,0)],6,0),('2x2_XZ',4,[(0,0,0),(1,0,0),(0,0,1),(1,0,1)],8,0),('2x2_YZ',4,[(0,0,0),(0,1,0),(0,0,1),(0,1,1)],1,128),('2x1_X',2,[(0,0,0),(1,0,0)],9,0),('2x1_Y',2,[(0,0,0),(0,1,0)],6,0),('2x1_Z',2,[(0,0,0),(0,0,1)],8,0)]
base=34,30,45

def mirror_cell(c): return (nx-1-c[0],c[1],c[2])
def canonical(cells): return tuple(sorted(cells))
counts=Counter()
for kind,size,offs,ori,yc in specs:
 cands=[]
 for x,y,z in sorted(remaining):
  cells=tuple((x+dx,y+dy,z+dz) for dx,dy,dz in offs)
  if all(c in occ for c in cells):
   mir=tuple(mirror_cell(c) for c in cells)
   ca=canonical(cells); ma=canonical(mir)
   if ca<=ma: cands.append((ca,ma,kind,ori,yc))
 # sort by first position
 cands.sort(key=lambda t:(t[0],t[1],t[2]))
 sel=0
 for ca,ma,kind,ori,yc in cands:
  cs=set(ca); ms=set(ma)
  if cs==ms:
   if cs<=remaining:
    remaining-=cs; counts[kind]+=1; sel+=1
  else:
   if not (cs & ms) and cs<=remaining and ms<=remaining:
    remaining-=cs|ms; counts[kind]+=2; sel+=2
 print(kind,'candidate pairs',len(cands),'selected blocks',sel,'remaining',len(remaining))
counts['1x1x1']=len(remaining)
print('counts',counts,'total',sum(counts.values()),'coverage',sum(counts[k]*s for k,s,*_ in specs)+counts['1x1x1'],len(occ))
# symmetry partition leftover verification
print('left symmetry mismatches',sum(1 for c in remaining if mirror_cell(c) not in remaining))
# block distribution symmetry verify each kind placements mirror pairing
