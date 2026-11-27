"""Make an approximate visual guide from OpenStreetMap data, not an engineering survey."""
from pathlib import Path
import math
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
import numpy as np

root = Path(__file__).parent
data = ET.parse(root/'castlefield-osm.xml').getroot()
nodes = {x.get('id'):(float(x.get('lat')),float(x.get('lon'))) for x in data.findall('node')}
side = 1610
lat0, lon0 = 53.4752003, -2.2546817
metres_lon = 111320*math.cos(math.radians(lat0))
def xy(n):
    lat, lon = nodes[n]
    return ((lon-lon0)*metres_lon+side/2, side/2-(lat-lat0)*111320)
features = []
for way in data.findall('way'):
    tags = {t.get('k'):t.get('v') for t in way.findall('tag')}
    points = [xy(n.get('ref')) for n in way.findall('nd') if n.get('ref') in nodes]
    if len(points)>1: features.append((tags,points))
base = np.asarray(Image.open(root/'castlefield-dtm-1m.tif'),dtype=np.float32)
shade = np.uint8(np.clip((base-19)/27*32+142, 0, 255))
image = Image.fromarray(np.stack((shade,shade,shade),axis=2),'RGB')
draw = ImageDraw.Draw(image)
for tags,points in features:
    if tags.get('leisure') in ('park','garden','nature_reserve') or tags.get('landuse') in ('grass','recreation_ground','forest'):
        if len(points)>2 and points[0]==points[-1]: draw.polygon(points, fill='#82aa72')
for tags,points in features:
    if 'highway' in tags:
        draw.line(points, fill='#555c62', width=4)
for tags,points in features:
    if tags.get('natural')=='water' or tags.get('waterway') in ('riverbank','dock'):
        if len(points)>2 and points[0]==points[-1]: draw.polygon(points, fill='#468fc0')
    if tags.get('waterway') in ('canal','river','stream'):
        draw.line(points, fill='#468fc0', width=8 if tags['waterway']!='stream' else 3)
for tags,points in features:
    if tags.get('railway') in ('rail','light_rail','tram','disused','abandoned'):
        draw.line(points, fill='#bd6741', width=2)
image.save(root/'castlefield-map-guide.png')
print('Map guide saved;',len(nodes),'nodes,',len(features),'ways')
