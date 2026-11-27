"""Create approximate, grouped OSM building blocks for Castlefield."""
from pathlib import Path
import base64, json, math, re, struct, xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

root = Path(__file__).parent
data = ET.parse(root / 'castlefield-osm.xml').getroot()
lat0, lon0 = 53.4752003, -2.2546817
nodes = {n.get('id'): ((float(n.get('lon'))-lon0)*111320*math.cos(math.radians(lat0)),
                       -(float(n.get('lat'))-lat0)*111320) for n in data.findall('node')}
elev = np.asarray(Image.open(root / 'castlefield-dtm-1m.tif'), dtype=np.float32)
groups = {}
for way in data.findall('way'):
    tags = {t.get('k'): t.get('v') for t in way.findall('tag')}
    if tags.get('building') in (None, 'no', 'roof') or tags.get('building:part'):
        continue
    refs = [n.get('ref') for n in way.findall('nd')]
    if len(refs) < 4 or refs[0] != refs[-1] or any(n not in nodes for n in refs):
        continue
    pts = np.array([nodes[n] for n in refs[:-1]])
    center = pts.mean(axis=0)
    if np.any(np.abs(center) > 800):
        continue
    # Align the bounding block with the longest footprint edge.
    edges = np.roll(pts, -1, axis=0) - pts
    edge = edges[np.argmax(np.sum(edges*edges, axis=1))]
    length = np.linalg.norm(edge)
    if length < 1: continue
    u = edge / length
    v = np.array([-u[1], u[0]])
    pu, pv = pts @ u, pts @ v
    lo, hi = np.array([pu.min(), pv.min()]), np.array([pu.max(), pv.max()])
    if np.any(hi-lo < 1) or np.any(hi-lo > 250): continue
    height = None
    for key, scale in [('height', 1), ('building:levels', 3.2)]:
        match = re.match(r'^\s*(\d+(?:\.\d+)?)\s*(?:m)?\s*$', tags.get(key, ''))
        if match:
            height = float(match.group(1))*scale
            break
    height = max(3, min(height or 10, 100))
    cx, cz = np.clip(np.rint(center+805).astype(int), 0, 1609)
    ground = float(elev[cz, cx])-44-1
    corners = [u*a+v*b for a,b in [(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])]]
    tile = (int((center[0]+805)//256), int((center[1]+805)//256))
    groups.setdefault(tile, []).append((corners, ground, height))

out = root / 'building-blockout'
out.mkdir(exist_ok=True)
manifest=[]
for tile, buildings in sorted(groups.items()):
    verts=[]; indices=[]
    for corners, ground, height in buildings:
        start=len(verts)
        verts.extend([(p[0],ground,p[1]) for p in corners]+[(p[0],ground+height,p[1]) for p in corners])
        for i in [0,2,1,0,3,2,4,5,6,4,6,7,0,1,5,0,5,4,1,2,6,1,6,5,2,3,7,2,7,6,3,0,4,3,4,7]: indices.append(start+i)
    a=np.array(verts,dtype='<f4'); low=a.min(axis=0); high=a.max(axis=0); center=(low+high)/2
    a-=center
    ib=np.array(indices,dtype='<u4').tobytes(); vb=a.tobytes(); binary=vb+ib
    doc={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}], 'nodes':[{'mesh':0}],
         'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1,'material':0}]}],
         'materials':[{'pbrMetallicRoughness':{'baseColorFactor':[0.58,0.53,0.49,1], 'metallicFactor':0,'roughnessFactor':1},'doubleSided':True}],
         'buffers':[{'byteLength':len(binary)}], 'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(vb),'target':34962},{'buffer':0,'byteOffset':len(vb),'byteLength':len(ib),'target':34963}],
         'accessors':[{'bufferView':0,'componentType':5126,'count':len(a),'type':'VEC3','min':a.min(axis=0).tolist(),'max':a.max(axis=0).tolist()}, {'bufferView':1,'componentType':5125,'count':len(indices),'type':'SCALAR'}]}
    j=json.dumps(doc,separators=(',',':')).encode(); j+=b' '*((-len(j))%4); binary+=b'\0'*((-len(binary))%4)
    glb=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(binary))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(binary),b'BIN\0')+binary
    name='buildings-%s-%s.glb'%tile; (out/name).write_bytes(glb)
    manifest.append({'name':name,'center':center.tolist(),'size':(high-low).tolist(),'data':base64.b64encode(glb).decode(),'count':len(buildings)})
js="""(function(){var groups=DATA,central=Entities.getEntityProperties('{5304e717-fea4-438f-8c4e-89ab6d786361}',['name','position']);
if(central.name!=='Castlefield basin terrain test'){print('BUILDINGS: central terrain missing');Script.stop();return;}
var chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',i=0,created=0,skipped=0;
function decode(s){var n=s.length,pad=(s[n-1]==='=')+(s[n-2]==='='),out=new Uint8Array(n*3/4-pad),k=0;for(var j=0;j<n;j+=4){var a=chars.indexOf(s[j]),b=chars.indexOf(s[j+1]),c=chars.indexOf(s[j+2]),d=chars.indexOf(s[j+3]);out[k++]=(a<<2)|(b>>4);if(k<out.length)out[k++]=(b<<4)|(c>>2);if(k<out.length)out[k++]=(c<<6)|d;}return out.buffer;}
function next(){if(i>=groups.length){print('BUILDINGS complete created='+created+' skipped='+skipped);Script.stop();return;} var t=groups[i++],o=central.position,p={x:o.x+t.center[0],y:o.y+t.center[1],z:o.z+t.center[2]},name='Castlefield OSM blockout '+t.name;
if(Entities.findEntitiesByName(name,p,5).length){skipped++;next();return;}var path='/castlefield-buildings-20261126/'+t.name;
Assets.putAsset({data:decode(t.data),path:path},function(err){if(err){print('BUILDINGS upload error '+JSON.stringify(err));Script.stop();return;}var id=Entities.addEntity({type:'Model',name:name,modelURL:'atp:'+path,position:p,dimensions:{x:t.size[0],y:t.size[1],z:t.size[2]},collisionless:true,dynamic:false},'domain');if(!id||id===Uuid.NULL){print('BUILDINGS creation failed '+name);Script.stop();return;}created++;print('BUILDINGS placed '+name);Script.setTimeout(next,150);});}next();}());""".replace('DATA',json.dumps(manifest,separators=(',',':')))
(root/'install-building-blockout.js').write_text(js,encoding='utf-8')
print('Prepared',sum(x['count'] for x in manifest),'buildings in',len(manifest),'groups')
