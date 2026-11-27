"""Rebuild the pilot's canal mask from its unoccluded paint, preserving steep banks."""
from pathlib import Path
import base64,json,struct,zlib
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, minimum_filter

root=Path(__file__).parent
sharp=(root/'castlefield-basin-sharp.terrain').read_bytes()
pos=28
for _ in range(128):
    _,_,_,kind,length=struct.unpack_from('<iiiBI',sharp,pos); assert kind==1
    pos+=17+length
paint_tail=sharp[pos:]
w,h,scale,length=struct.unpack_from('<IIII',paint_tail)
planes=np.frombuffer(zlib.decompress(paint_tail[16:16+length]),dtype=np.uint8).reshape(8,h,w)
water=planes[5].reshape(256,4,256,4).max(axis=(1,3))>127
water=binary_closing(water,structure=np.ones((3,3)),border_value=1)
elev=np.asarray(Image.open(root/'castlefield-dtm-1m.tif'),dtype=np.float32)[677:933,677:933].copy()
# Bridge returns can remain in the terrain model. Follow nearby lowest water
# samples instead of allowing a narrow rise across the channel; retain banks.
nearby_min=minimum_filter(elev,size=11,mode='nearest')
elev[water]=nearby_min[water]-2.0
oldguide=np.asarray(Image.open(root/'castlefield-map-guide.png').convert('RGB'))[677:933,677:933]
grass=(oldguide[:,:,1]>oldguide[:,:,0]*1.1)&(oldguide[:,:,1]>oldguide[:,:,2]*1.1)
road=(oldguide[:,:,0]<105)&(oldguide[:,:,1]<110)
material=np.full((256,256),2,dtype=np.uint8);material[grass]=0;material[road]=4;material[water]=5
chunks=[]
for cz in range(8):
 for cy in range(2):
  for cx in range(8):
   height=elev[cz*32:(cz+1)*32,cx*32:(cx+1)*32]-12
   mat=material[cz*32:(cz+1)*32,cx*32:(cx+1)*32]
   y=np.arange(cy*32,(cy+1)*32,dtype=np.float32)[None,:,None]
   dist=np.clip(np.rint((y-height[:,None,:])*32),-127,127).astype(np.int8)
   mats=np.broadcast_to(mat[:,None,:],(32,32,32)).copy()
   compressed=zlib.compress(dist.tobytes()+mats.tobytes())
   chunks.append(struct.pack('<iiiBI',cx,cy,cz,1,len(compressed))+compressed)
header=struct.pack('<4sIiiiii',b'DRKT',2,256,64,256,32,len(chunks))
result=header+b''.join(chunks)+paint_tail
(root/'castlefield-basin-clear.terrain').write_bytes(result)
payload=base64.b64encode(result).decode('ascii')
js='''(function(){var s=DATA,chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',n=s.length,pad=(s[n-1]==='=')+(s[n-2]==='='),out=new Uint8Array(n*3/4-pad),k=0;
for(var i=0;i<n;i+=4){var a=chars.indexOf(s[i]),b=chars.indexOf(s[i+1]),c=chars.indexOf(s[i+2]),d=chars.indexOf(s[i+3]);out[k++]=(a<<2)|(b>>4);if(k<out.length)out[k++]=(b<<4)|(c>>2);if(k<out.length)out[k++]=(c<<6)|d;}
var id='{5304e717-fea4-438f-8c4e-89ab6d786361}',p=Entities.getEntityProperties(id,['name','terrainURL','terrainVersion']);
if(p.name!=='Castlefield basin terrain test'||p.terrainURL!=='atp:/castlefield-terrain-test-20261126/basin-sharp.terrain'||p.terrainVersion!==1){print('CASTLEFIELD_CLEAR guard: terrain changed; no edits made');Script.stop();return;}
Assets.putAsset({data:out.buffer,path:'/castlefield-terrain-test-20261126/basin-clear.terrain'},function(error){if(error){print('CASTLEFIELD_CLEAR upload failed '+JSON.stringify(error));Script.stop();return;}Entities.editEntity(id,{terrainURL:'atp:/castlefield-terrain-test-20261126/basin-clear.terrain',terrainVersion:2});Script.setTimeout(function(){print('CASTLEFIELD_CLEAR result '+JSON.stringify(Entities.getEntityProperties(id,['name','terrainURL','terrainVersion'])));Script.stop();},3000);});}());'''.replace('DATA',json.dumps(payload))
(root/'install-clear-canals.js').write_text(js,encoding='utf-8')
print('Water cells',int(water.sum()),'terrain bytes',len(result),'sharp paint retained')
