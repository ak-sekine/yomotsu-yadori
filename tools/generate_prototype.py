#!/usr/bin/env python3
"""Build DMG tiles and room/message maps for the playable chase prototype."""
import argparse
import runpy
import unicodedata
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
GLYPHS = runpy.run_path(ROOT / 'assets/prototype_glyphs.py')['GLYPHS']

# The four ASCII letters used in the prototype. Seven visible columns
# plus one spacer, without changing the kana or the 8px tile layout.
ASCII_7PX = {
    'A': (0x38, 0x44, 0x82, 0x82, 0xfe, 0x82, 0x82, 0x00),
    'R': (0xfc, 0x82, 0x82, 0xfc, 0x90, 0x88, 0x86, 0x00),
    'S': (0x7c, 0x82, 0x80, 0x7c, 0x02, 0x82, 0x7c, 0x00),
    'T': (0xfe, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x00),
}
GLYPHS.update(ASCII_7PX)
# Coordinates: desk, corridor elbow, guest room entry, guest room, entrance.
CELLS = [(1, 1), (1, 2), (0, 2), (0, 1), (2, 1)]
DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
MARKS = {'\u3099': (0,0,0,0,0,0,0x12,0x09), '\u309a': (0,0,0,0,0,0x0c,0x12,0x0c)}
TEXT = {
    'Desk': ('ちょうば', 'Aで しゅくちょうを みる', '↑↓ いどう   ←→ むき'),
    'Hall': ('ろうか', 'とを しらべる：A'),
    'Room': ('きゃくしつ', 'おしいれが ある'),
    'Entry': ('げんかん', 'とに カギが かかっている'),
    'Book': ('しゅくちょうを ひらいた。', 'みお … たいざいちゅう', 'A：つぎ'),
    'ChaseStart': ('チリン！', 'カギのおとが ちかづく。', 'きゃくしつに にげよう'),
    'ChaseCloset': ('おしいれが ある', 'Aで かくれる'),
    'ChaseNear': ('カチャ… カチャ…', 'おかみが すぐそこに いる！'),
    'ChaseFar': ('ちかくで カギのおと。', 'きゃくしつに にげよう'),
    'Hidden': ('おしいれに かくれた。', '… いきを ひそめる …'),
    'Clear': ('… おとが とおざかった。', 'おかみを やりすごした。', 'A：もういちど'),
    'Caught': ('「おへやへ おもどりを」', 'おかみに みつかった。', 'A：ちょうばから'),
    'Paused': ('ポーズ', 'START：もどる'),
    'NoHide': ('おかみに みられている！', 'ここでは かくれられない'),
}

def offset(p, direction):
    dx, dy = DIRS[direction % 4]
    return (p[0] + dx, p[1] + dy)

def neighbor(p, d):
    dest = offset(p, d)
    return CELLS.index(dest) if dest in CELLS else 255

def next_step(enemy, player):
    todo = deque([(enemy, enemy)])
    seen = {enemy}
    while todo:
        p, first = todo.popleft()
        if p == player:
            return first
        for d in range(4):
            nxt = neighbor(CELLS[p], d)
            if nxt in seen or nxt == 255:
                continue
            seen.add(nxt)
            todo.append((nxt, nxt if p == enemy else first))
    raise ValueError('disconnected cells')

def view(pos, direction):
    """Draw directly on the DMG's 160×80 exploration area."""
    im = Image.new('L', (160,80), 1)
    dr = ImageDraw.Draw(im)
    point = CELLS[pos]
    depth = 0
    while depth < 2 and neighbor(point, direction) != 255:
        point = offset(point, direction)
        depth += 1

    # Tile-aligned corners and repeated slopes reduce unique edge tiles,
    # without resampling or sacrificing single-dot detail.
    planes = [(0,0,159,79), (16,8,143,71), (48,24,111,55), (64,32,95,47)]
    x0,y0,x1,y1 = planes[depth+1]
    # At the terminal cell a lateral connection can run along the front
    # wall. Extend that wall in its own plane rather than drawing a recess
    # in the corner. A side connection closer to the player stays a recess.
    terminal = neighbor(point, direction) == 255
    front_open = {side: terminal and neighbor(point, direction+side) != 255
                  for side in (-1, 1)}
    front_l = planes[depth][0] if front_open[-1] else x0
    front_r = planes[depth][2] if front_open[1] else x1
    dr.polygon([(0,0),(159,0),(front_r,y0),(front_l,y0)], fill=1)
    dr.polygon([(0,79),(159,79),(front_r,y1),(front_l,y1)], fill=0)
    # Joists and floor-board joints converge with the walls.
    for l,t,r,b in planes[1:depth+1]:
        dr.line((l,t,r,t),fill=2)
        dr.line((l,b,r,b),fill=1)
    for y in (64, 72):
        if y > y1:
            dr.line((0,y,159,y),fill=1)
            for x in range(24 if y == 64 else 40,160,32):
                dr.line((x,y,x,y+7),fill=1)
    dr.rectangle((front_l,y0,front_r,y1), fill=1)
    for y in (y0,y1):
        dr.line((front_l,y,front_r,y),fill=3)
    for y in (y0+3,y1-3):
        dr.line((front_l,y,front_r,y),fill=2)

    for n in range(depth, -1, -1):
        p = CELLS[pos]
        for _ in range(n):
            p = offset(p, direction)
        la,lb,lc,ld = planes[n]
        a,b,c,d = planes[n+1]
        for side in (-1, 1):
            nearx, farx = (la,a) if side < 0 else (lc,c)
            opened = neighbor(p,direction+side) != 255
            if n == depth and front_open[side]:
                continue  # the straight front plane is already drawn
            if opened:
                # The side passage recedes toward the screen edge. Reveal
                # its far wall between a ceiling and floor that continue
                # across the near corner; do not draw a threshold or a
                # vertical line at the edge closest to the player.
                inset = abs(nearx - farx) // 4
                inner_top, inner_bottom = b + inset, d - inset
                dr.polygon([(nearx,lb),(farx,b),(nearx,inner_top)], fill=1)
                dr.polygon([(nearx,inner_top),(farx,b),(farx,d),
                            (nearx,inner_bottom)], fill=2)
                dr.polygon([(nearx,inner_bottom),(farx,d),(nearx,ld)], fill=0)
                dr.line((nearx,inner_top,farx,b), fill=3)
                dr.line((nearx,inner_bottom,farx,d), fill=3)
                dr.line((nearx,inner_bottom-2,farx,d-2), fill=1)
                # Far jamb: one edge only, not a closed rectangular frame.
                dr.line((farx,b,farx,d), fill=3)
            else:
                # Contiguous edge of the current corridor wall.
                dr.polygon([(nearx,lb),(farx,b),(farx,d),(nearx,ld)], fill=2, outline=3)
                rail = ((lb+ld)//2, (b+d)//2)
                dr.line((nearx,rail[0],farx,rail[1]),fill=3)
                dr.line((nearx,rail[0]+1,farx,rail[1]+1),fill=1)

    dest = CELLS.index(point)
    w,h = x1-x0+1,y1-y0+1
    # Use the same motif at each depth, scaled in integer screen coordinates.
    def xy(u,v):
        return (x0+w*u//128, y0+h*v//64)
    def rect(xa,ya,xb,yb,color,edge=None):
        dr.rectangle([xy(xa,ya),xy(xb,yb)],fill=color,outline=edge)
    def line(xa,ya,xb,yb,color):
        dr.line([xy(xa,ya),xy(xb,yb)],fill=color)
    if dest == 0 and direction == 0:
        # Noren, heavy wooden counter, open guest book, and service bell.
        line(23,9,105,9,3)
        for xa,xb in ((25,63),(65,103)):
            rect(xa,10,xb,30,2,3)
            line(xa+2,12,xb-2,12,1)
            line(xa+2,28,xb-2,28,1)
        rect(20,41,108,57,2,3)
        rect(16,38,112,43,1,3)
        for y in (46,50,54):
            line(23,y,105,y,1)
        dr.polygon([xy(51,35),xy(62,36),xy(75,34),xy(79,39),
                    xy(64,41),xy(49,39)],fill=0,outline=3)
        line(63,36,64,40,3)
        line(52,37,60,38,2)
        line(67,38,75,36,2)
        dr.ellipse([xy(88,32),xy(95,39)],fill=0,outline=3)
        line(86,39,97,39,3)
    elif dest == 3 and direction == 0:
        # Recess with a pair of wooden oshiire doors, shelf rail and pulls.
        rect(26,7,100,59,3)
        for xa,xb in ((30,62),(64,96)):
            rect(xa,11,xb,54,1,3)
            rect(xa+3,14,xb-3,31,0,2)
            rect(xa+3,38,xb-3,50,0,2)
            line(xa+4,33,xb-4,33,3)
        rect(56,36,59,40,3)
        rect(67,36,70,40,3)
        line(28,56,98,56,2)
    else:
        # Shoji at the end of the corridor, with visible lattice and rails.
        rect(39,8,88,61,3)
        rect(42,11,85,55,0,2)
        for x in (53,64,75):
            line(x,11,x,54,2)
        for y in (21,32,43):
            line(42,y,85,y,2)
        line(42,56,85,56,1)
        rect(78,47,81,50,3)
    return im


def generate(out):
    tw = {}
    def tile(pixels):
        return tw.setdefault(bytes(pixels),len(tw))
    def solid(n):
        return tile([n]*64)
    def glyph(rows):
        return tile([3 if v & (128>>i) else 0 for v in rows for i in range(8)])
    def edge(horizontal, vertical, bottom=False, right=False, arrow=False):
        im=Image.new('L',(8,8),0)
        d=ImageDraw.Draw(im)
        if horizontal: d.line((0,7 if bottom else 0,7,7 if bottom else 0),fill=3)
        if vertical: d.line((7 if right else 0,0,7 if right else 0,7),fill=3)
        if arrow: d.polygon([(2,2),(5,2),(3,5)],fill=3)
        return tile(im.tobytes())
    blank=solid(0)
    dark=solid(3)
    captions={}
    for name, lines in TEXT.items():
        mat=[
            [edge(1,1)]+[edge(1,0)]*18+[edge(1,1,right=True)],
            *([[edge(0,1)]+[blank]*18+[edge(0,1,right=True)] for _ in range(6)]),
            [edge(1,1,bottom=True)]+[edge(1,0,bottom=True)]*18+[edge(1,1,bottom=True,right=True,arrow=name in ('Book','Caught','Clear'))],
        ]
        for r,line in enumerate(lines):
            i=1
            for ch in unicodedata.normalize('NFD',line):
                if ch in MARKS:
                    mat[r*2+1][i-1]=glyph(MARKS[ch])
                    continue
                if i>18:
                    raise ValueError(f'{name}: line too long: {line}')
                mat[r*2+2][i]=blank if ch==' ' else glyph(GLYPHS[ch])
                i+=1
        captions[name]=sum(mat,[])
    scenes=[]
    for p in range(len(CELLS)):
        for d in range(4):
            im=view(p,d)
            scenes.append([tile(im.crop((x,y,x+8,y+8)).tobytes())
                           for y in range(0,80,8) for x in range(0,160,8)])
    scenes.append([dark]*200)
    captions_used = set().union(*map(set, captions.values()))
    # DMG BG addressing has two 256-tile windows sharing the middle 128
    # slots. Put text + shared art in that middle block; each complete
    # view uses just one window, so we never rewrite live tiles.
    common_mask = sum(1<<i for i in captions_used)
    masks = [sum(1<<i for i in set(scene)) for scene in scenes]
    union_mask = (1<<len(tw))-1
    if len(tw)>384:
        raise ValueError(f'{len(tw)} tiles exceed the DMG BG tile capacity')

    def partition(n, a, b):
        shared = a & b
        if (shared.bit_count()>128 or a.bit_count()>256 or b.bit_count()>256):
            return None
        if n == len(masks):
            spare = 128-shared.bit_count()
            overflow = max(0,(a & ~b).bit_count()-128) + max(0,(b & ~a).bit_count()-128)
            return [] if overflow<=spare and (a|b)==union_mask else None
        mask = masks[n]
        # Prefer the group where the scene requires fewer new tiles.
        choices = sorted((0,1),key=lambda g: (mask & ~(a,b)[g]).bit_count())
        for g in choices:
            rest = partition(n+1,a|mask if not g else a,b|mask if g else b)
            if rest is not None:
                return [g]+rest
        return None

    groups = partition(1, common_mask|masks[0], common_mask)
    if groups is None:
        raise ValueError('The art cannot be packed into the two DMG BG windows')
    groups.insert(0,0)  # the initial view uses unsigned addressing
    used = [set(captions_used),set(captions_used)]
    for group,scene in zip(groups,scenes):
        used[group].update(scene)
    shared = used[0] & used[1]
    separate = [sorted(g-shared) for g in used]
    for bank in separate:
        shared.update(bank[128:])
        del bank[128:]
    shared = sorted(shared)
    assert len(shared)<=128 and all(len(bank)<=128 for bank in separate)
    remaps = [{**{k:i for i,k in enumerate(bank)},
               **{k:128+i for i,k in enumerate(shared)}} for bank in separate]
    gameset = list(tw)
    physical = separate[0]+[blank]*(128-len(separate[0]))+shared+[blank]*(128-len(shared))+separate[1]
    bitplanes = [sum(((px>>b)&1) << (7-j) for j,px in enumerate(gameset[t][row:row+8]))
                 for t in physical for row in range(0,64,8) for b in range(2)]

    def db(values):
        return '\n'.join('    db '+','.join(f'${x:02x}' for x in values[k:k+20]) for k in range(0,len(values),20))
    parts=['; Generated. Do not edit.',
           'DemoTiles:', db(bitplanes), 'DemoTilesEnd:',
           'DemoTileModes:', db([0x00 if g else 0x10 for g in groups]),
           'DemoViews:', db([remaps[g][k] for g,scene in zip(groups,scenes) for k in scene]),
           'DemoNeighbors:', db([neighbor(p,d) for p in CELLS for d in range(4)]),
           'DemoPursuit:',db([next_step(e,p) for e in range(len(CELLS)) for p in range(len(CELLS))])]
    for name, data in captions.items():
        parts += [f'DemoText{name}:',db([remaps[0][k] for k in data])]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(parts)+'\n')
    print(f'{len(tw)} tiles: {len(shared)} shared, banks {list(map(len,separate))}; {len(scenes)} views, {len(captions)} panels')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
