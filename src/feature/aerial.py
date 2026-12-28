from scipy.interpolate import CubicSpline
import numpy as np
from math import sin,cos,radians
# t (s), east, forward, altitude, yaw, pitch, focal length, exposure.
# Local north is the tree-lined axis. All camera motion is in world space.
control=np.array([
[0.,    39.12,-47.24,60.50,-32.76,-35.75,27.25,.535],
[3.,    30.87,-40.18,55.43,-28.38,-37.12,27.25,.530],
[6.6,   13.01,-26.55,43.32,-16.59,-38.35,27.10,.516],
[8.9,   4.003,-19.91,33.82, -6.11,-35.30,27.0, .534],
[11.2,  .76,  -15.77,24.30, -1.82,-30.02,27.0, .552],
[13.2,  .144, -13.34,15.9,  -.53,-23.01,27.0, .634],
[15.3, -.066, -11.46,7.73,  -.08,-11.14,27.4, .983],
[16.9, -.138, -10.57,3.124,   .15, -2.71,28.3,1.408],
[18.3, -.135, -10.115,1.598,  .22,  1.00,29.0,1.579],
[19.7, -.102, -9.663,1.405,   .20,  1.34,29.2,1.676],
[21.,   .038, -9.035,1.493,   .10,   .98,29.2,1.729],
[22.9,  .446, -7.129,1.598,  -.90,   .53,29.3,1.765],
[24.7,  .848, -3.02, 1.65,  -1.17,   .10,29.5,1.671],
[25.9,  .772,  .215, 1.603, -1.02,   .28,29.7,1.511],
[27.8,  .066, 4.679, 1.49,   -.05,   .96,30.5,1.064],
[30.4, -.485, 9.515, 1.562,  1.00,  1.62,31., .696],
[33.,  -.337,12.804, 1.627,   .73,  1.86,31., .611]])
def track():
 curve=CubicSpline(control[:,0],control[:,1:],bc_type='natural')
 frames=[]
 for i in range(33*24):
  t=i/24
  x,y,z,yaw,pitch,lens,ev=curve(t)
  a,b=radians(yaw),radians(pitch)
  p=np.array([x,y,z])
  ray=np.array([cos(b)*sin(a),cos(b)*cos(a),sin(b)])
  # Contracting gate, including a small initial delay, fifth-order ease.
  f=max(0,min(1,(t-18.48)/4.68))
  g=.772-(.772-.353)*(6*f*f-15*f+10)*f*f*f
  bank=curve(t,2)[0]*-.0033
  frames.append(dict(p=p.round(7).tolist(),look=(p+ray*32).round(7).tolist(),
              lens=round(float(lens),6),roll=round(float(bank),7),ev=round(float(ev),7),aspect=2.,
              sky='flight',haze=.000208,gate=round(g,7),foliage=5))
 return frames
if __name__=='__main__':
 t=np.arange(792)/24
 prop=CubicSpline(control[:,0],control[:,1:],bc_type='natural')
 print('height min',prop(t)[:,2].min())
 for derivative in [1,2]:
  a=prop(t,derivative)
  print('maxima',derivative,np.linalg.norm(a[:,:3],axis=1).max(),np.linalg.norm(a[:,3:5],axis=1).max())

