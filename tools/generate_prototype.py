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
    im = Image.new('L', (160,80), 3)
    dr = ImageDraw.Draw(im)
    dr.polygon([(0,0),(159,0),(108,29),(52,29)], fill=1)
    dr.polygon([(0,79),(159,79),(108,51),(52,51)], fill=1)
    # Floor board seams lead to the vanishing point.
    for x in (0, 32, 64, 96, 128, 159):
        dr.line((x,79,80+(x-80)//5,47), fill=2)
    for y in (55,62,72):
        dr.line((0,y,159,y), fill=2)
    point = CELLS[pos]
    depth = 0
    while depth < 2 and neighbor(point,direction) != 255:
        point = offset(point,direction)
        depth += 1
    levels = [(14,8,145,71),(40,17,119,62),(58,25,101,54),(70,32,89,47)]
    x0,y0,x1,y1 = levels[depth]
    dr.rectangle((x0,y0,x1,y1), fill=1, outline=3, width=2)
    dr.line((x0,y1-4,x1,y1-4), fill=2)
    # Project the walkable corridor and side openings.
    for n in range(depth, -1, -1):
        p = CELLS[pos]
        for _ in range(n):
            p = offset(p,direction)
        a,b,c,d = levels[n]
        la,lb,lc,ld = (0,0,159,79) if n == 0 else levels[n-1]
        for side in (-1,1):
            nearx, farx = (la,a) if side < 0 else (lc,c)
            boundary = [(nearx,lb),(farx,b),(farx,d),(nearx,ld)]
            opened = neighbor(p,direction+side) != 255
            dr.polygon(boundary, fill=3 if opened else 2, outline=3)
            if opened:
                dr.line((nearx,ld,farx,d), fill=0)
                dr.line((farx,b,farx,d), fill=1, width=2)
            else:
                mid1, mid2 = (lb*2+ld)//3, (b*2+d)//3
                dr.line((nearx,mid1,farx,mid2), fill=1)
                dr.line((nearx,ld-4,farx,d-4), fill=1)
    # Details on the wall ahead: door, account desk, shoji and wardrobe.
    dest = CELLS.index(point)
    width, height = x1-x0, y1-y0
    def xy(u,v):
        return (x0+width*u//100, y0+height*v//100)
    def rect(uv1, uv2, color, edge=None):
        dr.rectangle([xy(*uv1),xy(*uv2)], fill=color, outline=edge)
    if dest == 0 and direction == 0:
        rect((29,12),(71,48),0,3)
        for u in (43,57):
            dr.line([xy(u,13),xy(u,47)], fill=2)
        rect((19,58),(81,88),2,3)
        rect((14,55),(86,64),1,3)
        rect((46,49),(58,59),0,3)
        dr.line([xy(52,49),xy(52,58)],fill=2)
    elif dest == 3 and direction == 0:
        rect((12,10),(88,88),2,3)
        rect((17,16),(83,80),1,3)
        dr.line([xy(17,42),xy(83,42)], fill=3, width=2)
        dr.line([xy(50,16),xy(50,80)], fill=3)
        rect((45,59),(48,63),3)
        rect((53,59),(56,63),3)
    else:
        rect((28,12),(72,92),2,3)
        rect((32,19),(68,54),1,3)
        for u in (44,56):
            dr.line([xy(u,20),xy(u,53)], fill=3)
        dr.line([xy(32,37),xy(68,37)], fill=3)
        rect((57,68),(60,73),3)
    # Draw the joined plane edges on the final low-resolution grid.
    # If these edges are drawn before sampling, single-pixel seams can
    # disappear in the reduction and leave disconnected corners.
    logical = im.resize((80, 20), Image.Resampling.NEAREST)
    outline = ImageDraw.Draw(logical)
    bends = levels[:depth+1]
    for ceiling in (True, False):
        outer = 0 if ceiling else 79
        edge_y = 1 if ceiling else 3
        points = ([(0, outer)] + [(r[0], r[edge_y]) for r in bends]
                  + [(r[2], r[edge_y]) for r in reversed(bends)] + [(159, outer)])
        outline.line([(x//2, y//4) for x, y in points], fill=3)
    return logical.resize((160, 80), Image.Resampling.NEAREST)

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
    if len(tw)>256:
        raise ValueError(f'{len(tw)} tiles exceed ROM renderer budget')
    def db(values):
        return '\n'.join('    db '+','.join(f'${x:02x}' for x in values[k:k+20]) for k in range(0,len(values),20))
    parts=['; Generated. Do not edit.', f'DEF DemoBlankTile EQU {blank}',
           'DemoTiles:', db([sum(((px>>b)&1) << (7-j) for j,px in enumerate(pixels[row:row+8]))
                              for pixels in tw for row in range(0,64,8) for b in range(2)]), 'DemoTilesEnd:',
           'DemoViews:', db(sum(scenes,[])), 'DemoNeighbors:',
           db([neighbor(p,d) for p in CELLS for d in range(4)]),
           'DemoPursuit:',db([next_step(e,p) for e in range(len(CELLS)) for p in range(len(CELLS))])]
    for name, data in captions.items():
        parts += [f'DemoText{name}:',db(data)]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(parts)+'\n')
    print(f'{len(tw)} unique tiles, {len(scenes)} views, {len(captions)} message panels')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
