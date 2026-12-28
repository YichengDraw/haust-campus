"""Rooms are an interpretive fit to the overall building volume, not a surveyed floor plan."""
from math import pi
BASE=.36
PITCH=3.65
H=3.45
FR=47.70
A=55.40
B=58.10
BK=65.90
W=37.80
C=12.60
TH=.24
ORDERS=[
 [('nap','午休室'),('class','一年级一班'),('class','一年级二班'),('class','二年级一班'),('office','教师办公室'),('class','二年级二班'),('class','三年级一班'),('class','三年级二班'),('reading','阅览室'),
  ('dining','配餐与就餐室'),('wc','洗手间'),('infirmary','保健室'),('media','多媒体电教室')],
 [('computer','电脑室'),('class','四年级一班'),('class','四年级二班'),('class','五年级一班'),('office','教研办公室'),('class','五年级二班'),('class','六年级一班'),('class','六年级二班'),('art','美术室'),
  ('lab','科学实验室'),('wc','洗手间'),('meeting','会议室'),('music','音乐舞蹈室')]]
# Nine bays per rear row. A double-length room, a small room and a stair on each wing.
def make_rooms():
 out=[]
 for lev in range(2):
  slots=[(-W+i*8.4,-W+(i+1)*8.4,False) for i in range(9)]+[(-W,-21.,True),(-21.,-16.8,True),(16.8,21.,True),(21.,W,True)]
  for i,((a,b,south),(kind,name)) in enumerate(zip(slots,ORDERS[lev])):
   w=round((A-FR if south else BK-B)-TH,3);d=round(b-a-TH,3)
   id=str(101+lev*100+i)
   floor=BASE+lev*PITCH
   # The local blackboard faces -Y and the public corridor is on local +X.
   origin=(b-TH/2,FR+TH/2,floor) if south else (a+TH/2,BK-TH/2,floor)
   rz=pi/2 if south else -pi/2
   half=d<5; wc=kind=='wc'; single=half or kind in ('nap','office','reading','infirmary')
   n=2 if half else (8 if d>12 else 4)
   windows=[[round((j+.5)*d/n,4),1.40,1.76 if wc else .90,1.14 if wc else 2.04] for j in range(n)]
   if kind=='music':windows=[[v[0],1.60,.78,2.20] for v in windows]
   if half:doors=[[1.05,1.0]]
   elif single:doors=[[d-1.1,1.00]]
   else:doors=[[.92,1.00],[d-.92,1.00]]
   if d>12:
    doors=[[1.28,1.10],[d-1.28,1.10]]
    right=[[round(d/2+(j-2.5)*2.12,3),1.6,.93,1.97] for j in range(6)]
   elif half:right=[]
   elif single:right=[[1.10,1.45,1.07,1.83],[3.10,1.45,1.07,1.83],[5.10,1.45,1.07,1.83]]
   else:right=[[d/2-1.20,1.65,.93,1.97],[d/2+1.20,1.65,.93,1.97]]
   out.append(dict(id=id,kind=kind,name=name,w=w,d=d,h=H,floor=lev+1,doors=doors,windows=windows,right_windows=right,doors_end=[],origin=origin,rz=rz,xmin=a,xmax=b,south=south))
 return out
if __name__=='__main__':
 from collections import Counter
 r=make_rooms();print(len(r),Counter(i['kind'] for i in r))
