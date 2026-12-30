import trimesh, numpy as np
from collections import Counter
from scipy import ndimage as ndi
p='/mnt/data/krait_mk2(1).stl'
m=trimesh.load(p,force='mesh')
pitch=float(m.extents[1]/64)
shift=-0.518318697810173
mm=m.copy(); mm.apply_translation([shift,0,0])
vox=mm.voxelized(pitch=pitch,method='subdivide')
occ=np.asarray(vox.matrix,dtype=bool)
print('shape/raw',occ.shape,occ.sum())
nx,ny,nz=occ.shape
vis=np.zeros_like(occ,dtype=np.uint8)
# all 26 directions
for dx in (-1,0,1):
 for dy in (-1,0,1):
  for dz in (-1,0,1):
   if (dx,dy,dz)==(0,0,0):continue
   starts=[]
   for x in range(nx):
    for y in range(ny):
     for z in range(nz):
      px=x-dx;py=y-dy;pz=z-dz
      if px<0 or px>=nx or py<0 or py>=ny or pz<0 or pz>=nz:
       starts.append((x,y,z))
   for x,y,z in starts:
    while 0<=x<nx and 0<=y<ny and 0<=z<nz:
     if occ[x,y,z]:
      vis[x,y,z]+=1
      break
     x+=dx;y+=dy;z+=dz
print('vis counts',Counter(vis[occ].tolist()))
for th in range(1,8):
 print('threshold',th, int(np.sum((vis>=th)&occ)))
# fill mesh voxel and boundary
vfill=vox.copy();vfill.fill(); filled=np.asarray(vfill.matrix,dtype=bool)
bnd=filled & ~ndi.binary_erosion(filled,structure=ndi.generate_binary_structure(3,1),border_value=0)
print('filled',filled.sum(),'boundary',bnd.sum(),'raw in boundary',np.sum(occ&bnd))
print('raw not boundary',np.sum(occ&~bnd))
for th in [1,2,3,4]:
 mask=occ & (vis>=th) & bnd
 print('intersection bnd+vis',th,mask.sum())
# save projections images
import matplotlib.pyplot as plt
fig,axs=plt.subplots(2,3,figsize=(18,10))
for ax,arr,title in zip(axs.ravel(), [occ.any(axis=2),occ.any(axis=0).T,occ.any(axis=1).T,(vis>=2).any(axis=2),(vis>=2).any(axis=0).T,(vis>=2).any(axis=1).T], ['raw XY','raw YZ','raw XZ','vis>=2 XY','vis>=2 YZ','vis>=2 XZ']):
 ax.imshow(arr.T if arr.ndim==2 and arr.shape[0] == nx else arr,origin='lower',cmap='gray_r');ax.set_title(title)
fig.tight_layout();fig.savefig('/mnt/data/Krait_visibility_projection.png',dpi=180)
