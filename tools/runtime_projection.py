"""One grid-cell visible-wall renderer for every map cell.

Room cells have four closed sight edges, including their closed doors.
Surface style, wall kind and clipped angular interval are the only
projection inputs. The ROM never stores or selects complete room images.
"""
from fractions import Fraction
from bisect import bisect_left,bisect_right

def material_kinds(g):
    cells,rooms=g['CELLS'],g['ROOM_SPECS']
    kinds=[];edge={}
    for c in range(len(cells)):
        for d in range(4):
            if g['sight_neighbor'](cells[c],d)!=g['NO_CELL']:continue
            if c in rooms:
                # A room's wall descriptor is its actual fixed fixtures.
                # The same cell traversal clips the four closed boundaries.
                kind=('room',tuple(k for h,k in g['room_fixtures'](c) if h==d))
            else:
                a=g['ART'].get((c,d))
                pixels=bytes(a[x,y] for y in range(64) for x in range(128)) if a else None
                kind=('wall',pixels,(c,d) in g['SHOJI_WALLS'],
                      a is not None and (c,d) not in g['DOOR_ART'],
                      (c,d) in g['DOOR_ART'],(c,d) in g['FUSUMA_EDGES'])
            if kind not in kinds:kinds.append(kind)
            edge[c,d]=kinds.index(kind)
    assert len(kinds)<=16, len(kinds)
    far=list(range(16));canonical={}
    for i,k in enumerate(kinds):
        if k[0]=='wall' and k[4]:
            far[i]=canonical.setdefault(k[2:4],i)
    print('Unified wall kinds',len(kinds))
    return edge,far

def surface_style(g,c):
    if c not in g['ROOM_SPECS']:return 0
    return 3 if c==g['HUB_HOST'] else 2 if c in g['TATAMI_ROOMS'] else 4

def view_style(g,c,d):
    style=surface_style(g,c)
    if style:return style
    links=[n for n in range(4) if g['sight_neighbor'](g['CELLS'][c],n)!=g['NO_CELL']]
    axis=links[0]%2 if links and all(n%2==links[0]%2 for n in links) else d%2
    return int(axis!=d%2)

def cell_spans(g,edge,far_kinds):
    """Walk a cell once per visible angular interval. No per-column ray traversal."""
    near={c:[g['sight_neighbor'](p,d) for d in range(4)] for c,p in enumerate(g['CELLS'])}
    samples=[Fraction(2*i+1-160,120) for i in range(160)]
    coords={(0,0):0}
    def ident(x,z):
        return coords.setdefault((x,z),len(coords))
    def cuts(x,z):
        return (bisect_right(samples,Fraction(2*x-1,1)/(2*z+1+Fraction(g['CAMERA_BACK']))) if x<=0 else 0,
                bisect_left(samples,Fraction(2*x+1,1)/(2*z+1+Fraction(g['CAMERA_BACK']))) if x>=0 else 160)
    spans={}
    for c in range(len(near)):
        for d in range(4):
            out=[]
            def visit(at,x,z,lo,hi):
                geo=ident(x,z); l,r=cuts(x,z)
                for rel,u,v,dx,dz in ((3,lo,min(hi,l),-1,0),(0,max(lo,l),min(hi,r),0,1),(1,max(lo,r),hi,1,0)):
                    if u>=v:continue
                    k=(d+rel)%4; nxt=near[at][k]
                    if nxt!=g['NO_CELL']:visit(nxt,x+dx,z+dz,u,v)
                    else:
                        kind=edge[at,k]
                        if z>=g['DOOR_FAR_DEPTH']:kind=far_kinds[kind]
                        out.append((u,v,geo*3+min(rel,2),kind))
            visit(c,0,0,0,160)
            assert out[0][0]==0 and out[-1][1]==160 and all(a[1]==b[0] for a,b in zip(out,out[1:]))
            spans[c,d]=out
    # Three visible faces per cell (front, right, left) rather than
    # four headings; this leaves room for up to 85 geometry nodes
    # while keeping each span and key byte-sized.
    assert len(coords)<=85
    data=[]
    for x,z in coords:
        data.append((*cuts(x,z),coords.get((x-1,z),255),coords.get((x,z+1),255),coords.get((x+1,z),255),int(z>=g['DOOR_FAR_DEPTH'])))
    print('Cell projection coordinates',len(data), 'max spans',max(map(len,spans.values())))
    return data,spans

def group_key(spans,axis,i):
    lo,hi=max(0,i*8-1),min(160,i*8+9)
    return bytes([axis]+[v for start,end,face,kind in spans if start<hi and end>lo
                         for v in (min(end,hi),face,kind)])


def projection_data(g,shared_raw,room_popup_counts,reference_scenes):
    edge,far=material_kinds(g)
    geometry,spans=cell_spans(g,edge,far)
    atlas={};groups=[{} for _ in range(20)]
    def tile(raw):
        if raw in shared_raw:return 0x8000|shared_raw[raw]
        return atlas.setdefault(raw,len(atlas))
    def hashkey(key):
        a=b=c=0
        def rot(x,n):return ((x<<n)|(x>>(8-n)))&255
        for p in key:
            a=rot(a,1)^p;b=(b+a)&255;c=rot(c,3)^b^p
        return a,b,c
    max_tiles=0
    for (c,d),wall_spans in spans.items():
        raw=reference_scenes[c*4+d]
        style=view_style(g,c,d)
        private=set();outside=set()
        creak=g['sight_neighbor'](g['CELLS'][c],d) in g['CREAKY_FLOORS']
        if creak:assert style==0
        for i in range(20):
            key=group_key(wall_spans,5 if creak and 8<=i<12 else style,i)
            vals=[]
            for y in range(8):
                at=y*20+i
                vals.append(tile(raw[at*16:at*16+16]))
            if key in groups[i]:
                assert groups[i][key]==vals,(c,d,i,style,key)
            else:groups[i][key]=vals
            private.update(t for t in vals if t<0x8000)
            outside.update(t for y,t in enumerate(vals) if t<0x8000 and g['outside_popup'](y*20+i))
        max_tiles=max(max_tiles,len(private))
        assert len(private)<=128,(c,d,len(private))
        if c in g['ROOM_SPECS']:
            reserve=room_popup_counts.get((c,d),0)
            assert len(outside)+reserve<=128,(c,d,len(outside),reserve)
    hashed=[]
    for data in groups:
        row={hashkey(k):v for k,v in data.items()}
        assert len(row)==len(data),'projection key hash collision'
        assert len(row)<=255,'column bucket needs wider indices'
        hashed.append(row)
    print('Unified projection:',sum(map(len,hashed)),'components;',len(atlas),'private tiles; max private',max_tiles)
    return edge,geometry,far,hashed,list(atlas)
