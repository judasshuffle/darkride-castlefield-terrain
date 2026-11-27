"""Add a 4-texel-per-metre map to the existing pilot without changing its voxels."""
import base64, json, math, struct, zlib
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

root=Path(__file__).parent
data=ET.parse(root/'castlefield-osm.xml').getroot()
nodes={n.get('id'):(float(n.get('lat')),float(n.get('lon'))) for n in data.findall('node')}
lat0,lon0=53.4752003,-2.2546817
scale=4
def xy(node):
 lat,lon=nodes[node]
 return (((lon-lon0)*111320*math.cos(math.radians(lat0))+805-677)*scale,(805-(lat-lat0)*111320-677)*scale)
ways=[]
for way in data.findall('way'):
 tags={t.get('k'):t.get('v') for t in way.findall('tag')}
 pts=[xy(n.get('ref')) for n in way.findall('nd') if n.get('ref') in nodes]
 if len(pts)>1: ways.append((tags,pts))
size=256*scale
grass=Image.new('L',(size,size)); road=Image.new('L',(size,size)); water=Image.new('L',(size,size))
g,r,w=ImageDraw.Draw(grass),ImageDraw.Draw(road),ImageDraw.Draw(water)
for tags,pts in ways:
 if tags.get('leisure') in ('park','garden','nature_reserve') or tags.get('landuse') in ('grass','recreation_ground','forest'):
  if len(pts)>2 and pts[0]==pts[-1]: g.polygon(pts,fill=255)
 if 'highway' in tags: r.line(pts,fill=255,width=4*scale)
 if tags.get('natural')=='water' or tags.get('waterway') in ('riverbank','dock'):
  if len(pts)>2 and pts[0]==pts[-1]: w.polygon(pts,fill=255)
 if tags.get('waterway') in ('canal','river','stream'): w.line(pts,fill=255,width=(3 if tags['waterway']=='stream' else 8)*scale)
planes=np.zeros((8,size,size),dtype=np.uint8)
planes[0]=np.asarray(grass);planes[4]=np.asarray(road);planes[5]=np.asarray(water)
original=(root/'castlefield-basin-test.terrain').read_bytes()
assert original[:8]==b'DRKT\x01\x00\x00\x00'
packed=zlib.compress(planes.tobytes(),6)
terrain=original[:4]+struct.pack('<I',2)+original[8:]+struct.pack('<IIII',size,size,scale,len(packed))+packed
path=root/'castlefield-basin-sharp.terrain';path.write_bytes(terrain)
assert zlib.decompress(packed)==planes.tobytes()
print('Generated 4x paint map',size,'x',size,'terrain bytes',len(terrain))
payload=base64.b64encode(terrain).decode('ascii')
js='''(function(){var s=DATA, chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/',n=s.length,pad=(s[n-1]==='=')+(s[n-2]==='='),out=new Uint8Array(n*3/4-pad),k=0;
for(var i=0;i<n;i+=4){var a=chars.indexOf(s[i]),b=chars.indexOf(s[i+1]),c=chars.indexOf(s[i+2]),d=chars.indexOf(s[i+3]);out[k++]=(a<<2)|(b>>4);if(k<out.length)out[k++]=(b<<4)|(c>>2);if(k<out.length)out[k++]=(c<<6)|d;}
var id='{5304e717-fea4-438f-8c4e-89ab6d786361}',p=Entities.getEntityProperties(id,['name','terrainURL','terrainVersion']);
if(p.name!=='Castlefield basin terrain test'){print('CASTLEFIELD_SHARP guard failed');Script.stop();return;}
Assets.putAsset({data:out.buffer,path:'/castlefield-terrain-test-20261126/basin-sharp.terrain'},function(error){if(error){print('CASTLEFIELD_SHARP upload failed '+JSON.stringify(error));Script.stop();return;}Entities.editEntity(id,{terrainURL:'atp:/castlefield-terrain-test-20261126/basin-sharp.terrain',terrainVersion:(p.terrainVersion||0)+1});Script.setTimeout(function(){print('CASTLEFIELD_SHARP result '+JSON.stringify(Entities.getEntityProperties(id,['name','terrainURL','terrainVersion'])));Script.stop();},3000);});}());'''.replace('DATA',json.dumps(payload))
(root/'install-sharp-paint.js').write_text(js,encoding='utf-8')
