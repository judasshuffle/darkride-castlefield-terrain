"""Prepare a one-column seam test joining tiles 4-2 and 5-2; keep source backups."""
from pathlib import Path
import base64,json,struct,zlib
import numpy as np
root=Path(__file__).parent
def read_tile(path):
 data=path.read_bytes(); magic,version,nx,ny,nz,cs,count=struct.unpack_from('<4sIiiiii',data);assert magic==b'DRKT' and version==1
 dist=np.full((nz,ny,nx),127,dtype=np.int8);mat=np.zeros((nz,ny,nx),dtype=np.uint8);off=28
 for _ in range(count):
  cx,cy,cz,kind,length=struct.unpack_from('<iiiBI',data,off);off+=17;raw=zlib.decompress(data[off:off+length]);off+=length
  a=np.frombuffer(raw,dtype=np.int8,count=32768).reshape(32,32,32);b=np.frombuffer(raw,dtype=np.uint8,count=32768,offset=32768).reshape(32,32,32)
  x,y,z=cx*32,cy*32,cz*32;dx=min(32,nx-x);dy=min(32,ny-y);dz=min(32,nz-z)
  dist[z:z+dz,y:y+dy,x:x+dx]=a[:dz,:dy,:dx];mat[z:z+dz,y:y+dy,x:x+dx]=b[:dz,:dy,:dx]
 return dist,mat
folder=root/'mile-tiles';a,am=read_tile(folder/'tile-4-2.terrain');b,bm=read_tile(folder/'tile-5-2.terrain')
assert a.shape==b.shape==(256,64,256)
dist=np.concatenate((a,b[:,:,:1]),axis=2);mat=np.concatenate((am,bm[:,:,:1]),axis=2)
chunks=[]
for cz in range(8):
 for cy in range(2):
  for cx in range(9):
   xs=np.minimum(np.arange(cx*32,cx*32+32),256); zs=slice(cz*32,cz*32+32);ys=slice(cy*32,cy*32+32)
   packed=zlib.compress(dist[zs,ys,:][:,:,xs].tobytes()+mat[zs,ys,:][:,:,xs].tobytes())
   chunks.append(struct.pack('<iiiBI',cx,cy,cz,1,len(packed))+packed)
result=struct.pack('<4sIiiiii',b'DRKT',1,257,64,256,32,len(chunks))+b''.join(chunks)
(root/'mile-tiles'/'seam-test-4-2.terrain').write_bytes(result)
encoded=base64.b64encode(result).decode('ascii')
js='''(function(){var center=Entities.getEntityProperties('{5304e717-fea4-438f-8c4e-89ab6d786361}',['name','position']);if(center.name!=='Castlefield basin terrain test'){print('SEAM_TEST no centre');Script.stop();return;}
var pos={x:center.position.x+256,y:center.position.y,z:center.position.z-256},ids=Entities.findEntitiesByName('Castlefield mile tile-4-2.terrain',pos,10);if(ids.length!==1){print('SEAM_TEST tile not found');Script.stop();return;}
var id=ids[0],p=Entities.getEntityProperties(id,['name','terrainURL','terrainVersion','dimensions','position']);if(p.terrainURL!=='atp:/castlefield-mile-20261126/tile-4-2.terrain'||p.terrainVersion!==0){print('SEAM_TEST tile has changed; no edit');Script.stop();return;}
var s=DATA,chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',n=s.length,pad=(s[n-1]==='=')+(s[n-2]==='='),out=new Uint8Array(n*3/4-pad),k=0;
for(var i=0;i<n;i+=4){var a=chars.indexOf(s[i]),b=chars.indexOf(s[i+1]),c=chars.indexOf(s[i+2]),d=chars.indexOf(s[i+3]);out[k++]=(a<<2)|(b>>4);if(k<out.length)out[k++]=(b<<4)|(c>>2);if(k<out.length)out[k++]=(c<<6)|d;}
Assets.putAsset({data:out.buffer,path:'/castlefield-mile-20261126/seam-test-4-2.terrain'},function(error){if(error){print('SEAM_TEST upload failed '+error);Script.stop();return;}Entities.editEntity(id,{position:{x:p.position.x+0.5,y:p.position.y,z:p.position.z},dimensions:{x:257,y:64,z:256},terrainURL:'atp:/castlefield-mile-20261126/seam-test-4-2.terrain',terrainVersion:1});Script.setTimeout(function(){print('SEAM_TEST result '+JSON.stringify(Entities.getEntityProperties(id,['name','position','terrainURL','terrainVersion'])));Script.stop();},3000);});}());'''.replace('DATA',json.dumps(encoded))
(root/'install-seam-test.js').write_text(js,encoding='utf-8');print('Prepared one-tile seam test',len(result))
