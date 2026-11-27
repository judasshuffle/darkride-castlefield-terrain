"""Create an approximate visual layout of mapped railway and viaduct routes."""
from pathlib import Path
import base64,json,math,struct,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
root=Path(__file__).parent
tree=ET.parse(root/'castlefield-osm.xml').getroot()
lat0,lon0=53.4752003,-2.2546817
nodes={n.get('id'):((float(n.get('lon'))-lon0)*111320*math.cos(math.radians(lat0)), -(float(n.get('lat'))-lat0)*111320) for n in tree.findall('node')}
elev=np.asarray(Image.open(root/'castlefield-dtm-1m.tif'),dtype=np.float32)
ways=[]; bridge_nodes=set()
for w in tree.findall('way'):
 tags={t.get('k'):t.get('v') for t in w.findall('tag')}
 if tags.get('railway')!='rail' or tags.get('tunnel') in ('yes','building_passage'): continue
 refs=[n.get('ref') for n in w.findall('nd')]
 bridge=tags.get('bridge') in ('yes','viaduct')
 if bridge: bridge_nodes.update(refs)
 ways.append((refs,bridge))
def height(ref):
 x,z=nodes[ref]; ix,iz=np.clip(np.rint([x+805,z+805]).astype(int),0,1609)
 return float(elev[iz,ix])-44+(7 if ref in bridge_nodes else .5)
groups={}; segments=0
def beam(g,a,b,width,thick,offset,colour):
 d=np.array([b[0]-a[0],b[2]-a[2]]); length=np.linalg.norm(d)
 if length<.3:return
 n=np.array([-d[1],d[0]])/length
 start=len(g[colour][0]); vs=g[colour][0]; ids=g[colour][1]
 for p in (a,b):
  for side in (-1,1):
   for h in (0,thick):vs.append((p[0]+n[0]*(offset+side*width/2),p[1]+h,p[2]+n[1]*(offset+side*width/2)))
 ids.extend(start+i for i in (0,4,6,0,6,2,1,3,7,1,7,5,0,1,5,0,5,4,2,6,7,2,7,3,0,2,3,0,3,1,4,5,7,4,7,6))
for refs,bridge in ways:
 for ra,rb in zip(refs,refs[1:]):
  if ra not in nodes or rb not in nodes:continue
  x,z=nodes[ra]; xx,zz=nodes[rb]
  if max(abs(x),abs(z),abs(xx),abs(zz))>805:continue
  mid=((x+xx)/2,(z+zz)/2); tile=(int((mid[0]+805)//256),int((mid[1]+805)//256))
  g=groups.setdefault(tile,{'deck':([],[]),'rail':([],[])})
  a=(x,height(ra),z);b=(xx,height(rb),zz)
  if bridge: beam(g,(a[0],a[1]-.8,a[2]),(b[0],b[1]-.8,b[2]),3.4,.7,0,'deck')
  for offset in (-.7175,.7175):beam(g,a,b,.14,.16,offset,'rail')
  segments+=1
out=root/'rail-blockout';out.mkdir(exist_ok=True);manifest=[]
for tile,g in sorted(groups.items()):
 allverts=[p for name in g for p in g[name][0]]
 if not allverts:continue
 array=np.array(allverts,dtype='<f4'); low=array.min(axis=0); high=array.max(axis=0); center=(low+high)/2
 binary=b''; views=[];access=[];prims=[]
 for mat,name in enumerate(('deck','rail')):
  vs,ids=g[name]
  if not vs:continue
  verts=np.array(vs,dtype='<f4')-center; indexes=np.array(ids,dtype='<u4'); vb=verts.tobytes();ib=indexes.tobytes(); offset=len(binary);binary+=vb+ib
  v=len(views); views.extend([{'buffer':0,'byteOffset':offset,'byteLength':len(vb),'target':34962},{'buffer':0,'byteOffset':offset+len(vb),'byteLength':len(ib),'target':34963}])
  k=len(access);access.extend([{'bufferView':v,'componentType':5126,'count':len(verts),'type':'VEC3','min':verts.min(axis=0).tolist(),'max':verts.max(axis=0).tolist()},{'bufferView':v+1,'componentType':5125,'count':len(indexes),'type':'SCALAR'}]);prims.append({'attributes':{'POSITION':k},'indices':k+1,'material':mat})
 doc={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':prims}],'materials':[{'pbrMetallicRoughness':{'baseColorFactor':c,'metallicFactor':0,'roughnessFactor':1},'doubleSided':True} for c in ([.38,.29,.25,1],[.65,.65,.64,1])],'buffers':[{'byteLength':len(binary)}],'bufferViews':views,'accessors':access}
 j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*((-len(j))%4);binary+=b'\0'*((-len(binary))%4)
 glb=struct.pack('<4sII',b'glTF',2,28+len(j)+len(binary))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(binary),b'BIN\0')+binary
 name='rail-layout-%s-%s.glb'%tile;(out/name).write_bytes(glb)
 manifest.append({'name':name,'center':center.tolist(),'size':(high-low).tolist(),'data':base64.b64encode(glb).decode()})
js="""(function(){var groups=DATA,central=Entities.getEntityProperties('{5304e717-fea4-438f-8c4e-89ab6d786361}',['name','position']);if(central.name!=='Castlefield basin terrain test'){print('RAIL_LAYOUT center missing');Script.stop();return;}var chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',i=0,created=0,skipped=0;
function decode(s){var n=s.length,pad=(s[n-1]==='=')+(s[n-2]==='='),out=new Uint8Array(n*3/4-pad),k=0;for(var j=0;j<n;j+=4){var a=chars.indexOf(s[j]),b=chars.indexOf(s[j+1]),c=chars.indexOf(s[j+2]),d=chars.indexOf(s[j+3]);out[k++]=(a<<2)|(b>>4);if(k<out.length)out[k++]=(b<<4)|(c>>2);if(k<out.length)out[k++]=(c<<6)|d;}return out.buffer;}
function next(){if(i>=groups.length){print('RAIL_LAYOUT complete created='+created+' skipped='+skipped);Script.stop();return;}var t=groups[i++],o=central.position,p={x:o.x+t.center[0],y:o.y+t.center[1],z:o.z+t.center[2]},name='Castlefield railway layout '+t.name;if(Entities.findEntitiesByName(name,p,5).length){skipped++;next();return;}var path='/castlefield-rail-layout-20261126/'+t.name;Assets.putAsset({data:decode(t.data),path:path},function(err){if(err){print('RAIL_LAYOUT upload error '+JSON.stringify(err));Script.stop();return;}var id=Entities.addEntity({type:'Model',name:name,modelURL:'atp:'+path,position:p,dimensions:{x:t.size[0],y:t.size[1],z:t.size[2]},collisionless:true,dynamic:false},'domain');if(!id||id===Uuid.NULL){print('RAIL_LAYOUT creation failed');Script.stop();return;}created++;Script.setTimeout(next,150);});}next();}());""".replace('DATA',json.dumps(manifest,separators=(',',':')))
(root/'install-rail-blockout.js').write_text(js,encoding='utf-8')
print('Prepared',segments,'rail segments in',len(manifest),'groups')
