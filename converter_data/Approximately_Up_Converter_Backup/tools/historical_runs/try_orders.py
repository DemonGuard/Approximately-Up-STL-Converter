import trimesh,numpy as np,itertools
from collections import Counter
m=trimesh.load('/mnt/data/Small Version Rickerts Ship(1).stl',force='mesh'); a=np.asarray(m.voxelized(pitch=float(m.extents[1]/39),method='subdivide').matrix,dtype=bool); a=a|a[::-1,:,:]
occ={(int(x),int(y),int(z)) for x,y,z in np.argwhere(a)}; nx=a.shape[0]
specs={
'XY':(4,[(0,0,0),(1,0,0),(0,1,0),(1,1,0)],6,0),
'XZ':(4,[(0,0,0),(1,0,0),(0,0,1),(1,0,1)],8,0),
'YZ':(4,[(0,0,0),(0,1,0),(0,0,1),(0,1,1)],1,128),
'X':(2,[(0,0,0),(1,0,0)],9,0),
'Y':(2,[(0,0,0),(0,1,0)],6,0),
'Z':(2,[(0,0,0),(0,0,1)],8,0),
}
def mir(c):return(nx-1-c[0],c[1],c[2])
def canon(c):return tuple(sorted(c))
def go(o2,o1):
 rem=set(occ); cnt=Counter()
 for name in o2+o1:
  size,offs,ori,yc=specs[name]; cands=set()
  for x,y,z in occ:
   cells=tuple((x+dx,y+dy,z+dz) for dx,dy,dz in offs)
   if all(c in occ for c in cells):
    ca=canon(cells); ma=canon([mir(c) for c in cells]);
    if ca<=ma:cands.add((ca,ma))
  for ca,ma in sorted(cands):
   cs=set(ca); ms=set(ma)
   if cs==ms:
    if cs<=rem: rem-=cs;cnt[name]+=1
   elif not(cs&ms) and cs<=rem and ms<=rem:
    rem-=cs|ms;cnt[name]+=2
 cnt['1']=len(rem)
 return sum(cnt.values()),cnt
best=[]
for o2 in itertools.permutations(['XY','XZ','YZ']):
 for o1 in itertools.permutations(['X','Y','Z']):
  total,c=go(o2,o1); best.append((total,o2,o1,c))
for a in sorted(best,key=lambda x:(x[0],-x[3]['1']))[:12]: print(a)
print('current',go(('XY','XZ','YZ'),('X','Y','Z')))
