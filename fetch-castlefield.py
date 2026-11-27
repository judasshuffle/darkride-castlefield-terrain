"""Fetch a first square-mile Castlefield survey, in OS British National Grid metres."""
from pathlib import Path
import requests

out = Path(__file__).parent
out.mkdir(parents=True, exist_ok=True)
centre_e, centre_n = 383194, 397638  # approximate; refine before placing in world
half = 805
coverage = '13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m'
wcs = 'https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m-2022/wcs'
params = [('service','WCS'),('version','2.0.1'),('request','GetCoverage'),('coverageId',coverage),('format','image/tiff'),('subset',f'E({centre_e-half},{centre_e+half})'),('subset',f'N({centre_n-half},{centre_n+half})')]
r = requests.get(wcs, params=params, timeout=120)
r.raise_for_status()
if not r.content[:4] in (b'II*\x00', b'MM\x00*'):
    raise RuntimeError('Service did not return a TIFF: ' + r.text[:500])
(out/'castlefield-dtm-1m.tif').write_bytes(r.content)
print('Elevation TIFF downloaded:', len(r.content), 'bytes')

query = '[out:json][timeout:120];(way["waterway"](53.46795,-2.26683,53.48245,-2.24253);way["natural"="water"](53.46795,-2.26683,53.48245,-2.24253);relation["natural"="water"](53.46795,-2.26683,53.48245,-2.24253);way["railway"](53.46795,-2.26683,53.48245,-2.24253);way["highway"](53.46795,-2.26683,53.48245,-2.24253);way["leisure"="park"](53.46795,-2.26683,53.48245,-2.24253););out body;>;out skel qt;'
r = requests.get('https://overpass.kumi.systems/api/interpreter', params={'data':query}, headers={'User-Agent':'CastlefieldTerrainResearch/1.0 (local virtual-world terrain prototype)'}, timeout=150)
r.raise_for_status()
data = r.json()
if 'elements' not in data: raise RuntimeError('Overpass response missing elements')
(out/'castlefield-openstreetmap.json').write_text(r.text, encoding='utf-8')
print('OpenStreetMap downloaded:', len(data['elements']), 'elements')
