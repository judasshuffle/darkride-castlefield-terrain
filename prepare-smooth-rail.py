"""Fit bounded grades to the temporary OSM rail guide and prepare a guarded update."""
from pathlib import Path
import json,math,xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from scipy.optimize import linprog
from scipy.sparse import lil_matrix

root=Path(__file__).parent
osm=ET.parse(root/'castlefield-osm.xml').getroot()
lat0,lon0=53.4752003,-2.2546817
nodes={n.get('id'):((float(n.get('lon'))-lon0)*111320*math.cos(math.radians(lat0)), -(float(n.get('lat'))-lat0)*111320) for n in osm.findall('node')}
elev=np.asarray(Image.open(root/'castlefield-dtm-1m.tif'),dtype=np.float32)
ways=[]; bridges=set(); edges=[]
for way in osm.findall('way'):
 tags={t.get('k'):t.get('v') for t in way.findall('tag')}
 if tags.get('railway')!='rail' or tags.get('tunnel') in ('yes','building_passage'):continue
 refs=[n.get('ref') for n in way.findall('nd')]
 if tags.get('bridge') in ('yes','viaduct'): bridges.update(refs)
 ways.append(refs)
for refs in ways:
 for a,b in zip(refs,refs[1:]):
  if a not in nodes or b not in nodes:continue
  p,q=nodes[a],nodes[b];dist=math.dist(p,q)
  if dist>=.3 and max(*map(abs,p),*map(abs,q))<=805:edges.append((a,b,dist))
refs=sorted({r for a,b,_ in edges for r in (a,b)}); ix={r:i for i,r in enumerate(refs)}; n=len(refs)
targets=[]
for ref in refs:
 x,z=nodes[ref]; px,pz=np.clip(np.rint([x+805,z+805]).astype(int),0,1609)
 targets.append(float(elev[pz,px])-44+(7 if ref in bridges else .5))
# L1 fit with a hard 2% bound on every connected mapped segment.
matrix=lil_matrix((2*n+2*len(edges),2*n)); bounds=[]
for i,h in enumerate(targets):
 matrix[2*i,i]=1;matrix[2*i,n+i]=-1;bounds.append(h)
 matrix[2*i+1,i]=-1;matrix[2*i+1,n+i]=-1;bounds.append(-h)
for k,(a,b,d) in enumerate(edges):
 row=2*n+2*k;matrix[row,ix[a]]=1;matrix[row,ix[b]]=-1
 matrix[row+1,ix[a]]=-1;matrix[row+1,ix[b]]=1;bounds.extend((.02*d,.02*d))
fit=linprog(np.r_[np.zeros(n),np.ones(n)],A_ub=matrix.tocsr(),b_ub=bounds,bounds=[(None,None)]*n+[(0,None)]*n,method='highs')
if not fit.success:raise RuntimeError(fit.message)
heights={r:round(float(fit.x[i]),6) for i,r in enumerate(refs)}
maxgrade=max(abs(heights[a]-heights[b])/d for a,b,d in edges)
assert maxgrade<=.02001
(root/'smooth-rail-heights.json').write_text(json.dumps(heights))
print('Fitted',n,'nodes,',len(edges),'segments; maximum grade %.3f%%'%(100*maxgrade))
# Reuse the established temporary geometry generator, with separate output and installer.
source=(root/'build-rail-blockout.py').read_text(encoding='utf-8')
source=source.replace("def height(ref):\n x,z=nodes[ref]; ix,iz=np.clip(np.rint([x+805,z+805]).astype(int),0,1609)\n return float(elev[iz,ix])-44+(7 if ref in bridge_nodes else .5)","fitted=json.loads((root/'smooth-rail-heights.json').read_text())\ndef height(ref):\n return fitted[ref]")
source=source.replace("out=root/'rail-blockout'","out=root/'rail-blockout-smoothed'")
source=source.replace("(root/'install-rail-blockout.js').write_text(js,encoding='utf-8')", "(root/'install-rail-smoothed-raw.js').write_text(js,encoding='utf-8')")
exec(compile(source,str(root/'build-rail-blockout.py'),'exec'),{'__file__':str(root/'build-rail-blockout.py')})
js=(root/'install-rail-smoothed-raw.js').read_text(encoding='utf-8')
start=js.index('function next(){'); end=js.index('next();}());',start)
js=js[:start]+'''function next(){if(i>=groups.length){print('RAIL_SMOOTH complete updated='+created+' skipped='+skipped);Script.stop();return;}var t=groups[i++],o=central.position,p={x:o.x+t.center[0],y:o.y+t.center[1],z:o.z+t.center[2]},name='Castlefield railway layout '+t.name,ids=Entities.findEntitiesByName(name,p,300);if(ids.length!==1){print('RAIL_SMOOTH guard no unique entity '+name);skipped++;next();return;}var id=ids[0],old=Entities.getEntityProperties(id,['name','modelURL']);if(old.name!==name||old.modelURL!=='atp:/castlefield-rail-layout-20261126/'+t.name){print('RAIL_SMOOTH guard changed '+name);skipped++;next();return;}var path='/castlefield-rail-smooth-20261126/'+t.name;Assets.putAsset({data:decode(t.data),path:path},function(err){if(err){print('RAIL_SMOOTH upload error '+JSON.stringify(err));Script.stop();return;}var result=Entities.editEntity(id,{modelURL:'atp:'+path,position:p,dimensions:{x:t.size[0],y:t.size[1],z:t.size[2]}});if(!result||result===Uuid.NULL){print('RAIL_SMOOTH edit failed '+name);Script.stop();return;}created++;Script.setTimeout(next,150);});}''' + js[end:]
(root/'install-rail-smoothed.js').write_text(js,encoding='utf-8')
