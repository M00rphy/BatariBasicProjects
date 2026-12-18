#!/usr/bin/env python3
"""Regenerate RAY32 map, DDA and radar tables from an editable project JSON."""
from pathlib import Path
import math, json, sys

def _w(path, text):
    """write UTF-8 with LF line endings on every OS (Windows would otherwise use cp1252 and CRLF)"""
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)
P=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parent.parent/'examples/cripta').resolve()
world=json.loads((P/'original-levels.json').read_text(encoding="utf-8"))
maps=world['maps']
levels=world['levels']
assert len(maps)==len(levels)==3, "RAY32 v0.1 profile reserves exactly three stages"
for m,l in zip(maps,levels):
 assert 3<=len(m)<=12 and 3<=len(m[0])<=12
 assert all(len(r)==len(m[0]) and set(r)<=set('0123') and r[0]!='0' and r[-1]!='0' for r in m)
 assert '0' not in m[0]+m[-1] and m[1][1]=='0'
 assert sum(len(l[k]) for k in 'abc')<=7 and len(l['m'])<=3
 for k in 'abcm':
  for x,y in l[k]:
   assert 1<=int(y)<len(m)-1 and 1<=int(x)<len(m[0])-1 and m[int(y)][int(x)]=='0'
def emit(label, vals, out, align=False):
 if align:out.append(' align 256')
 out.append(label)
 for i in range(0,len(vals),16):out.append(' .byte '+','.join(str(x&255) for x in vals[i:i+16]))
deltas=[6,7,8,9,10,12,14,16,20,24,30,40,56,80,112,127]
def code(v):
 if abs(v)<.03: i=15
 else:i=min(range(16),key=lambda j:abs(math.log(deltas[j]/(8/abs(v)))))
 return i*16|(1 if v<0 else 0)
for bank in range(2):
 o=[];prefix='R'+str(bank)
 ax=[];ay=[]
 for a in range(bank*16,(bank+1)*16):
  t=a*math.tau/32;c=math.cos(t);s=math.sin(t)
  for i in range(32):
   # Kezax fork: 32 equally spaced angular rays; correct perpendicular depth.
   phi=(i-15.5)*math.tau/256
   cam=math.tan(phi)*2
   ax.append(code(c-s*cam*.5));ay.append(code(s+c*cam*.5))
 emit(prefix+'X',ax,o);emit(prefix+'Y',ay,o)
 emit(prefix+'DeltaByCode',[d for d in deltas for _ in range(16)],o)
 emit(prefix+'Pos',[round(v*(16-f)/16) for v in deltas for f in range(16)],o,True)
 emit(prefix+'Neg',[round(v*f/16) for v in deltas for f in range(16)],o,True)
 emit(prefix+'Height',[max(1,min(10,round(64/max(1,t)))) for t in range(256)],o,True)
 masks=[];offset=[]
 for i in range(32):
  group=i//8; j=i%8;offset.append(group*10)
  # PF1, PF2, reflected PF2, reflected PF1. Same bit order as fork.
  masks.append(1<<(7-j) if group in (0,2) else 1<<j)
 emit(prefix+'Mask',masks,o);emit(prefix+'Offset',offset,o)
 emit(prefix+'ColorOffset',[i//8 for i in range(32)],o)
 # actual map table aligned pages. pad outside as walls.
 for j,m in enumerate(maps):
  emit(prefix+'Map'+str(j),[int(m[y][x]) if y<len(m) and x<len(m[y]) else 1 for y in range(16) for x in range(16)],o,True)
 emit(prefix+'MapHi',[],o);o.append(' .byte >'+prefix+'Map0,>'+prefix+'Map1,>'+prefix+'Map2')
 for j,l in enumerate(levels):
  emit(prefix+'Med'+str(j),[(int(y)<<4)|int(x) for x,y in l['m']]+[255]*(3-len(l['m'])),o)
 emit(prefix+'MedLo',[],o);o.append(' .byte <'+prefix+'Med0,<'+prefix+'Med1,<'+prefix+'Med2')
 emit(prefix+'MedHi',[],o);o.append(' .byte >'+prefix+'Med0,>'+prefix+'Med1,>'+prefix+'Med2')
 _w((P/f'raydata{bank}.inc'), '\n'.join(o)+'\n')
o=[]
for j,m in enumerate(maps):
 emit('GMap'+str(j),[int(m[y][x]) if y<len(m) and x<len(m[y]) else 1 for y in range(16) for x in range(16)],o,True)
o.append('GMapHi\n .byte >GMap0,>GMap1,>GMap2')
for j,l in enumerate(levels):
 cells=[];hp=[]
 for k in 'abc':
  for x,y in l[k]:cells.append(int(x)|(int(y)<<4));hp.append({'a':2,'b':3,'c':20}[k])
 emit('GEnemy'+str(j),cells+[255]*(7-len(cells)),o)
 emit('GHP'+str(j),hp+[0]*(7-len(hp)),o)
 emit('GMed'+str(j),[(int(y)<<4)|int(x) for x,y in l['m']]+[255]*(3-len(l['m'])),o)
for k in ['Enemy','HP','Med']:
 o.append('G'+k+'Lo\n .byte '+','.join('<G'+k+str(j) for j in range(3)))
 o.append('G'+k+'Hi\n .byte '+','.join('>G'+k+str(j) for j in range(3)))
emit('GCount',[sum(len(l[k]) for k in 'abc') for l in levels],o)
emit('GMoveX',[round(3.5*math.cos(a*math.tau/32)) for a in range(32)],o)
emit('GMoveY',[round(3.5*math.sin(a*math.tau/32)) for a in range(32)],o)
emit('GRayX',[18+i*4 for i in range(32)],o)
emit('GKind',[0]*5+[1]*2,o) # overridden by level/slot
emit('GReverse',[int(f'{i:08b}'[::-1],2) for i in range(256)],o,True)
_w((P/'gamedata.inc'), '\n'.join(o)+'\n')
# Compact original-map windows for the 5×5 local radar. One padded row
# above and below each map; each entry stores five wall bits in PF1 order.
o=[]
for lev,m in enumerate(maps):
 vals=[]
 for y in range(-1,len(m)+1):
  for x in range(12):
   v=0
   for n in range(5):
    xx=x+n-2
    solid=not(0<=y<len(m) and 0<=xx<len(m[y]) and m[y][xx]=='0')
    v|=int(solid)<<(7-n)
   vals.append(v)
 emit('RadarMap'+str(lev),vals,o)
o.append('RadarLo\n .byte <RadarMap0,<RadarMap1,<RadarMap2')
o.append('RadarHi\n .byte >RadarMap0,>RadarMap1,>RadarMap2')
emit('RadarRow',[12*y for y in range(16)],o)
_w((P/'radar.inc'), '\n'.join(o)+'\n')

