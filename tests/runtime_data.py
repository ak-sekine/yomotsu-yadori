"""Check ROM projection tables against every host reference pose."""
import re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from stages import CLOSETS
rom=(ROOT/'build/yomotsu-yadori.gb').read_bytes()
reference=(ROOT/'obj/runtime-reference.bin').read_bytes()
sym={n:(int(b,16),int(a,16)) for b,a,n in re.findall(r'^([0-9a-f]+):([0-9a-f]+) (\S+)$',(ROOT/'obj/yomotsu-yadori.sym').read_text(),re.M)}
def roff(b,a):return b*16384+a-(16384 if b else 0)
def offset(n):return roff(*sym[n])
def word(p):return int.from_bytes(rom[p:p+2],'little')
def ptr(table,i):
 p=offset(table)+3*i
 return roff(rom[p],word(p+1))
def hashkey(key):
 a=b=c=0
 def rot(x,n):return ((x<<n)|(x>>(8-n)))&255
 for byte in key:
  a=rot(a,1)^byte;b=(b+a)&255;c=rot(c,3)^b^byte
 return bytes((a,b,c))
def get_tile(n):
 if n&0x8000:
  p=offset('DemoCommon')+(n&127)*16
 else:
  ch=n//512
  p=roff(rom[offset('DemoRuntimeTileBanks')+ch],word(offset('DemoRuntimeTileBases')+2*ch))+(n%512)*16
 return rom[p:p+16]
cg=[]
for i in range(20):
 p=ptr('DemoGroupPtrs',i);count=rom[p+16];p+=17
 def col(idx):
  ch=idx//512
  q=roff(rom[offset('DemoColumnBanks')+ch],word(offset('DemoColumnBases')+2*ch))+(idx%512)*16
  return [word(q+y*2) for y in range(8)]
 cg.append({rom[p+5*j:p+5*j+3]:col(word(p+5*j+3)) for j in range(count)})
def map_array(region,name):
 b=offset('MapData'+str(region))
 return b+(sym['MapOverlayEnd'][1] if name=='MapWallKinds' else sym[name][1])-sym['MapOverlay'][1]
n=word(offset('DemoGlobalCellCount'));diff=[];nd=0;maxprivate=0
closets=set()
for c in range(n):
 r=rom[offset('DemoGlobalRegions')+c];local=rom[offset('DemoGlobalToLocal')+c]
 facing=rom[map_array(r,'MapClosetFacing')+local]
 if facing!=255:
  assert facing==rom[map_array(r,'MapRoomExits')+local], (c,facing)
  closets.add(c)
assert closets==set(CLOSETS), (closets-set(CLOSETS),set(CLOSETS)-closets)
for c in range(n):
 r=rom[offset('DemoGlobalRegions')+c];local=rom[offset('DemoGlobalToLocal')+c]
 sight=map_array(r,'MapSightNeighbors');wall=map_array(r,'MapWallKinds')
 style=rom[map_array(r,'MapViewStyle')+local]
 if style:assert all(rom[sight+local*4+k]==255 for k in range(4))
 for d in range(4):
  rows=[None]*160;private=set()
  links=[k for k in range(4) if rom[sight+local*4+k]!=255]
  axis=links[0]%2 if links and all(k%2==links[0]%2 for k in links) else d%2
  material=style or int(axis!=d%2)
  front=rom[sight+local*4+d]
  creak=front!=255 and rom[map_array(r,'MapRoomDoorSound')+front]==5
  spans=[]
  def visit(at,geo,lo,hi):
   l,r,gl,gf,gr,far=rom[offset('DemoCellGeometry')+6*geo:offset('DemoCellGeometry')+6*geo+6]
   for rel,u,v,ngeo in ((3,lo,min(hi,l),gl),(0,max(lo,l),min(hi,r),gf),(1,max(lo,r),hi,gr)):
    if u>=v:continue
    edge=at*4+((d+rel)%4);nxt=rom[sight+edge]
    if nxt!=255:
     assert ngeo!=255
     visit(nxt,ngeo,u,v)
    else:
     k=(rom[wall+edge//2]>>(4*(edge%2)))&15
     if far:k=rom[offset('DemoFarDoorKinds')+k]
     spans.append((u,v,geo*3+min(rel,2),k))
  visit(local,0,0,160)
  assert spans[0][0]==0 and spans[-1][1]==160 and all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
  for x in range(20):
   lo,hi=max(0,x*8-1),min(160,x*8+9)
   key=[5 if creak and 8<=x<12 else material]+[v for start,end,face,kind in spans if start<hi and end>lo for v in (min(end,hi),face,kind)]
   ts=cg[x][hashkey(key)]
   for y,t in enumerate(ts):rows[y*20+x]=get_tile(t);private.add(t)
  raw=b''.join(rows)
  expected=reference[(c*4+d)*2560:(c*4+d+1)*2560]
  if raw!=expected:
   diff.append((c,d, sum(a!=b for a,b in zip(raw,expected))));nd+=1
  maxprivate=max(maxprivate,sum(t<0x8000 for t in private))
print('All',n*4,'poses resolved;',nd,'different from reference;', 'max private tiles',maxprivate)
if diff:
 print('first differences',diff[:20], 'total different bytes',sum(k for _,_,k in diff),'max',max(k for _,_,k in diff))

assert not diff, 'all runtime projected views must match the reference'
assert maxprivate<=128
