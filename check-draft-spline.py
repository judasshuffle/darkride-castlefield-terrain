"""Sample the draft with the viewer's centripetal Catmull-Rom interpolation."""
import json,math,sys
from pathlib import Path
import numpy as np
root=Path(__file__).parent
p=np.array(json.loads((root/(sys.argv[1] if len(sys.argv)>1 else 'turntable-route-draft.json')).read_text())['points'],dtype=float)
def point(i):
 if i<0:return 2*p[0]-p[1]
 if i>=len(p):return 2*p[-1]-p[-2]
 return p[i]
samples=[]
for i in range(len(p)-1):
 a,b,c,d=[point(i+j) for j in (-1,0,1,2)]
 t=[0.]
 for v,w in ((a,b),(b,c),(c,d)):t.append(t[-1]+max(np.linalg.norm(w-v)**.5,1e-4))
 count=max(4,math.ceil(np.linalg.norm(c-b)/2))
 for u in np.linspace(0,1,count,endpoint=False):
  x=t[1]+u*(t[2]-t[1])
  interp=lambda v,w,lo,hi:((hi-x)*v+(x-lo)*w)/(hi-lo)
  a1=interp(a,b,t[0],t[1]);a2=interp(b,c,t[1],t[2]);a3=interp(c,d,t[2],t[3])
  b1=interp(a1,a2,t[0],t[2]);b2=interp(a2,a3,t[1],t[3])
  samples.append(interp(b1,b2,t[1],t[2]))
samples.append(p[-1]);s=np.array(samples);delta=np.diff(s,axis=0);horizontal=np.linalg.norm(delta[:,[0,2]],axis=1)
grade=np.abs(delta[:,1])/np.maximum(horizontal,1e-6)
turns=[]
for a,b,c in zip(s[:-2],s[1:-1],s[2:]):
 x,y,z=a[[0,2]],b[[0,2]],c[[0,2]];ab=np.linalg.norm(y-x);bc=np.linalg.norm(z-y);ac=np.linalg.norm(z-x);cross=abs(np.cross(y-x,z-x))
 if min(ab,bc,ac)>.001 and cross>1e-8:turns.append(ab*bc*ac/(2*cross))
report={'points':len(p),'samples':len(s),'length_metres':round(float(np.linalg.norm(delta,axis=1).sum()),1),'max_gradient_percent':round(float(grade.max())*100,2),'smallest_sampled_radius_metres':round(float(min(turns)),2) if turns else None,'note':'Numerical first-pass only; interpolation may deviate slightly from the running viewer.'}
(root/'draft-spline-audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
