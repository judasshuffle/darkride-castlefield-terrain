"""Audit the mapped rail guide; this is not a railway engineering design."""
import json, math, xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image

root=Path(__file__).parent
osm=ET.parse(root/'castlefield-osm.xml').getroot()
lat0,lon0=53.4752003,-2.2546817
nodes={n.get('id'):((float(n.get('lon'))-lon0)*111320*math.cos(math.radians(lat0)), -(float(n.get('lat'))-lat0)*111320) for n in osm.findall('node')}
elev=np.asarray(Image.open(root/'castlefield-dtm-1m.tif'),dtype=np.float32)
ways=[]; bridges=set()
for way in osm.findall('way'):
 tags={t.get('k'):t.get('v') for t in way.findall('tag')}
 if tags.get('railway')!='rail' or tags.get('tunnel') in ('yes','building_passage'): continue
 refs=[n.get('ref') for n in way.findall('nd') if n.get('ref') in nodes]
 if tags.get('bridge') in ('yes','viaduct'): bridges.update(refs)
 ways.append(refs)
def height(ref):
 x,z=nodes[ref]; ix,iz=np.clip(np.rint([x+805,z+805]).astype(int),0,1609)
 return float(elev[iz,ix])-44+(7 if ref in bridges else .5)
edges=[];angles=[]
for refs in ways:
 for a,b in zip(refs,refs[1:]):
  p,q=np.array(nodes[a]),np.array(nodes[b]); length=float(np.linalg.norm(q-p))
  if length>=.3 and max(abs(p[0]),abs(p[1]),abs(q[0]),abs(q[1]))<=805:
   edges.append({'a':a,'b':b,'length':length,'grade':abs(height(b)-height(a))/length})
 for a,b,c in zip(refs,refs[1:],refs[2:]):
  p,q,r=(np.array(nodes[k]) for k in (a,b,c)); x=q-p;y=r-q
  if min(np.linalg.norm(x),np.linalg.norm(y))<.3:continue
  angle=math.degrees(math.acos(float(np.clip(np.dot(x,y)/(np.linalg.norm(x)*np.linalg.norm(y)),-1,1))))
  angles.append(angle)
report={'segments':len(edges),'max_grade_percent':max((x['grade'] for x in edges),default=0)*100,'segments_above_2_percent':sum(x['grade']>.02 for x in edges),'segments_above_5_percent':sum(x['grade']>.05 for x in edges),'largest_map_vertex_turn_degrees':max(angles,default=0),'note':'OSM points are a rough plan, and estimated heights are not surveyed. Vertex angles do not directly measure a smoothed curve radius.'}
(root/'rail-route-audit.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
