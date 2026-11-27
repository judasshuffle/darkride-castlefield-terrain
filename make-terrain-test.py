"""Generate a 256 m Darkride terrain pilot from the centre of the acquired map.

The map-to-height alignment is approximate; water depths are artistic placeholders.
"""
from pathlib import Path
import struct, zlib
import numpy as np
from PIL import Image

root = Path(__file__).parent
elev = np.asarray(Image.open(root/'castlefield-dtm-1m.tif'), dtype=np.float32)
colours = np.asarray(Image.open(root/'castlefield-map-guide.png').convert('RGB'))
start, side, vertical = 677, 256, 64
elev = elev[start:start+side, start:start+side].copy()
colours = colours[start:start+side, start:start+side]
# Keep map waterways recessed for a separate water surface. The guide is approximate.
water = (colours[:,:,2] > colours[:,:,0]*1.25) & (colours[:,:,2] > 140)
grass = (colours[:,:,1] > colours[:,:,0]*1.1) & (colours[:,:,1] > colours[:,:,2]*1.1)
road = (colours[:,:,0] < 105) & (colours[:,:,1] < 110)
elev[water] -= 2.0
base = 12.0
height = elev-base
# Default Darkride material slots: grass, rock and gravel. Water bed uses mud.
materials = np.full((side,side), 2, dtype=np.uint8)
materials[grass] = 0
materials[road] = 4
materials[water] = 5
chunks=[]
for cz in range(side//32):
    for cy in range(vertical//32):
        for cx in range(side//32):
            h=height[cz*32:(cz+1)*32,cx*32:(cx+1)*32]
            mat=materials[cz*32:(cz+1)*32,cx*32:(cx+1)*32]
            y=np.arange(cy*32,(cy+1)*32,dtype=np.float32)[None,:,None]
            distance=np.clip(np.rint((y-h[:,None,:])*32),-127,127).astype(np.int8)
            material=np.broadcast_to(mat[:,None,:],(32,32,32)).copy()
            blob=zlib.compress(distance.tobytes()+material.tobytes())
            chunks.append(struct.pack('<iiiBI',cx,cy,cz,1,len(blob))+blob)
header=struct.pack('<4sIiii i I',b'DRKT',1,side,vertical,side,32,len(chunks))
path=root/'castlefield-basin-test.terrain'
path.write_bytes(header+b''.join(chunks))
print('Generated',path,'bytes',path.stat().st_size,'chunks',len(chunks),'water cells',int(water.sum()),'height range',float(elev.min()),float(elev.max()))
# Check every chunk is readable and has the expected two voxel planes.
raw=path.read_bytes(); offset=28
for _ in range(len(chunks)):
    cx,cy,cz,kind,length=struct.unpack_from('<iiiBI',raw,offset);offset+=17
    assert kind==1 and len(zlib.decompress(raw[offset:offset+length]))==65536
    offset+=length
assert offset==len(raw)
print('All chunks verified')
