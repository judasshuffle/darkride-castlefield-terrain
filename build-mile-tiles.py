"""Prepare the missing Castlefield tiles around the existing central 256m pilot."""
from pathlib import Path
import base64,json,math,struct,zlib
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_closing,minimum_filter

root=Path(__file__).parent
data=ET.parse(root/'castlefield-osm.xml').getroot()
nodes={n.get('id'):(float(n.get('lat')),float(n.get('lon'))) for n in data.findall('node')}
lat0,lon0=53.4752003,-2.2546817
def xy(ref):
 lat,lon=nodes[ref];return ((lon-lon0)*111320*math.cos(math.radians(lat0))+805,805-(lat-lat0)*111320)
ways=[]
for way in data.findall('way'):
 tags={t.get('k'):t.get('v') for t in way.findall('tag')}
 pts=[xy(n.get('ref')) for n in way.findall('nd') if n.get('ref') in nodes]
 if len(pts)>1:ways.append((tags,pts))
size=1610
grass=Image.new('L',(size,size));road=Image.new('L',(size,size));water=Image.new('L',(size,size))
g,r,w=ImageDraw.Draw(grass),ImageDraw.Draw(road),ImageDraw.Draw(water)
for tags,pts in ways:
 if tags.get('leisure') in ('park','garden','nature_reserve') or tags.get('landuse') in ('grass','recreation_ground','forest'):
  if len(pts)>2 and pts[0]==pts[-1]:g.polygon(pts,fill=255)
 if 'highway' in tags:r.line(pts,fill=255,width=4)
 if tags.get('natural')=='water' or tags.get('waterway') in ('riverbank','dock'):
  if len(pts)>2 and pts[0]==pts[-1]:w.polygon(pts,fill=255)
 if tags.get('waterway') in ('canal','river','stream'):w.line(pts,fill=255,width=3 if tags['waterway']=='stream' else 8)
gm,rm,wm=(np.asarray(v)>127 for v in (grass,road,water))
wm=binary_closing(wm,structure=np.ones((3,3)),border_value=1)
elev=np.asarray(Image.open(root/'castlefield-dtm-1m.tif'),dtype=np.float32).copy()
low=minimum_filter(elev,size=11,mode='nearest');elev[wm]=low[wm]-2
mat=np.full((size,size),2,dtype=np.uint8);mat[gm]=0;mat[rm]=4;mat[wm]=5
edges=[0,165,421,677,933,1189,1445,1610]
out=root/'mile-tiles';out.mkdir(exist_ok=True)
manifest=[]
for iz in range(7):
 for ix in range(7):
  if ix==3 and iz==3:continue
  x0,x1=edges[ix:ix+2];z0,z1=edges[iz:iz+2];nx,nz=x1-x0,z1-z0;chunks=[]
  for cz in range((nz+31)//32):
   for cy in range(2):
    for cx in range((nx+31)//32):
     xs=np.minimum(x0+cx*32+np.arange(32),x1-1);zs=np.minimum(z0+cz*32+np.arange(32),z1-1)
     height=elev[np.ix_(zs,xs)]-12;materials=mat[np.ix_(zs,xs)]
     yy=np.arange(cy*32,cy*32+32,dtype=np.float32)[None,:,None]
     d=np.clip(np.rint((yy-height[:,None,:])*32),-127,127).astype(np.int8)
     m=np.broadcast_to(materials[:,None,:],(32,32,32)).copy()
     packed=zlib.compress(d.tobytes()+m.tobytes(),1)
     chunks.append(struct.pack('<iiiBI',cx,cy,cz,1,len(packed))+packed)
  name=f'tile-{ix}-{iz}.terrain';payload=struct.pack('<4sIiiiii',b'DRKT',1,nx,64,nz,32,len(chunks))+b''.join(chunks)
  (out/name).write_bytes(payload)
  manifest.append({'name':name,'x0':x0,'z0':z0,'width':nx,'depth':nz,'bytes':len(payload)})
 print('Generated row',iz,flush=True)
(out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Prepared',len(manifest),'tiles;',sum(t['bytes'] for t in manifest),'bytes',flush=True)
