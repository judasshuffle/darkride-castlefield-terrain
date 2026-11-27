"""Resample and smooth a draft rail route without changing the domain."""
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
root=Path(__file__).parent
p=np.array(json.loads((root/'turntable-route-draft.json').read_text())['points'],dtype=float)
dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,[0,2]],axis=0),axis=1))]
# Smooth on an evenly spaced grid so close OSM nodes cannot create spline cusps.
grid=np.linspace(0,dist[-1],int(dist[-1]/5)+1)
sample=np.column_stack([np.interp(grid,dist,p[:,i]) for i in range(3)])
for axis in range(3):sample[:,axis]=gaussian_filter1d(sample[:,axis],sigma=8,mode='nearest')
control=sample[::4]
if np.linalg.norm(control[-1]-sample[-1])>3:control=np.vstack((control,sample[-1]))
out={'points':control.round(4).tolist(),'note':'Estimated route; smoothing can displace it from mapped track. Verify alignment and clearance.'}
(root/'turntable-route-smoothed.json').write_text(json.dumps(out,indent=2))
print('Prepared',len(control),'control points')
