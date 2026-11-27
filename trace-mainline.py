"""Trace a plausible continuous rail line through OSM junctions by heading."""
import json,math,xml.etree.ElementTree as ET
from pathlib import Path
import networkx as nx
import numpy as np
from scipy.ndimage import gaussian_filter1d
root=Path(__file__).parent
osm=ET.parse(root/'castlefield-osm.xml').getroot(); lat,lon=53.4752003,-2.2546817
coords={n.get('id'):np.array([(float(n.get('lon'))-lon)*111320*math.cos(math.radians(lat)),-(float(n.get('lat'))-lat)*111320]) for n in osm.findall('node')}
heights=json.loads((root/'smooth-rail-heights.json').read_text());g=nx.Graph()
for w in osm.findall('way'):
 tags={t.get('k'):t.get('v') for t in w.findall('tag')}
 if tags.get('railway')!='rail' or tags.get('tunnel') in ('yes','building_passage'):continue
 refs=[n.get('ref') for n in w.findall('nd')]
 for a,b in zip(refs,refs[1:]):
  if a in heights and b in heights and np.linalg.norm(coords[b]-coords[a])>.3:g.add_edge(a,b)
paths=[]
for start in [n for n in g if g.degree[n]==1]:
 path=[start];prev=None;cur=start
 while True:
  choices=[n for n in g[cur] if n not in path]
  if not choices:break
  if prev is not None:
   v=coords[cur]-coords[prev];v/=np.linalg.norm(v)
   choices.sort(key=lambda n:np.dot(v,(coords[n]-coords[cur])/np.linalg.norm(coords[n]-coords[cur])),reverse=True)
   vnext=coords[choices[0]]-coords[cur];vnext/=np.linalg.norm(vnext)
   if np.dot(v,vnext)<.75:break
  prev,cur=cur,choices[0];path.append(cur)
 length=sum(np.linalg.norm(coords[b]-coords[a]) for a,b in zip(path,path[1:]))
 paths.append((length,path))
length,path=max(paths,key=lambda x:x[0]); p=np.array([[*coords[n],float(heights[n])] for n in path])[:,[0,2,1]]
dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,[0,2]],axis=0),axis=1))]
grid=np.linspace(0,dist[-1],int(dist[-1]/5)+1);s=np.column_stack([np.interp(grid,dist,p[:,i]) for i in range(3)])
for axis in range(3):s[:,axis]=gaussian_filter1d(s[:,axis],sigma=3,mode='nearest')
# Use a gentle single estimated grade for the first test route.
s[:,1]=np.linspace(s[0,1],s[-1,1],len(s)); controls=s[::5]
if np.linalg.norm(controls[-1]-s[-1])>4:controls=np.vstack([controls,s[-1]])
(root/'mainline-test-route.json').write_text(json.dumps({'points':controls.round(4).tolist(),'note':'Experimental direction-traced route; smoothing and elevations are estimates.'},indent=2))
print('Traced %.1f m; %d map nodes, %d controls'%(length,len(path),len(controls)))
