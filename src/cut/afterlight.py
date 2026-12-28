from upgrade import *
expected={'willows':['green','trees'],'threshold':['glide','behind'],'gate':['highrun','slip']}
while expected:
 for tag,groups in list(expected.items()):
  deps={'willows':['willows'],'threshold':['threshold'],'gate':[]}[tag]
  if not all((prod/(t+'.upgrade')).exists() for t in deps):continue
  if upgrade(tag,groups):
   del expected[tag]
 if expected:time.sleep(24)
say('Extra low-altitude frames delivered')

