#!/usr/bin/env python3
"""Build DMG tiles and room/message maps for the playable chase prototype."""
import argparse
import runpy
import unicodedata
from collections import Counter, deque
from stages import CELLS, CLOSETS, PROPS, REGIONS, SPAWNS, TEXT, LANDMARKS, AT, DOORS, ROOM_SPECS, RESIDENTS, THREAT_ROWS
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
DIRS = [(0,-1),(1,0),(0,1),(-1,0)]
MARKS = {'\u3099': (0,0,0,0,0,0,0x12,0x09), '\u309a': (0,0,0,0,0,0x0c,0x12,0x0c)}


def offset(p, direction):
    dx, dy = DIRS[direction % 4]
    return (p[0] + dx, p[1] + dy)

def neighbor(p, d):
    dest = offset(p, d)
    nxt = AT.get(dest,255)
    if nxt == 255:
        return nxt
    if AT[p] in ROOM_SPECS or nxt in ROOM_SPECS:
        return nxt if frozenset((p,dest)) in DOORS else 255
    return nxt

def sight_neighbor(p, d):
    return 255 if frozenset((p,offset(p,d))) in DOORS else neighbor(p,d)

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

def search_candidates(anchor):
    """Check rooms behind visible doors and corridor bends/junctions.

    At the loss cell the ghost can look in all four directions. Each ray
    ends at a wall/door (or five squares), not around the next corner.
    """
    if anchor in ROOM_SPECS:
        return []
    seen = {anchor}
    for d in range(4):
        p = anchor
        for _ in range(5):
            p = sight_neighbor(CELLS[p], d)
            if p == 255:
                break
            seen.add(p)
    checks = set()
    for p in seen:
        links = [d for d in range(4) if sight_neighbor(CELLS[p],d) != 255]
        for d in range(4):
            nxt = neighbor(CELLS[p],d)
            if nxt in ROOM_SPECS:
                checks.add(nxt)
        if p != anchor and (len(links) > 2 or (len(links)==2 and
                                               (links[1]-links[0])%2==1)):
            checks.add(p)
    return sorted(checks)


# Coordinates in the renderer use twice the grid units, so every
# cell centre is even and every edge is odd.
PROJECTION = 120
VIEW_WIDTH = 160
VIEW_HEIGHT = 64
TEXT_LINES = 4
TILE_SIZE = 8
HORIZON = VIEW_HEIGHT // 2
WALL_HALF_HEIGHT = 26

def wall_edges(pos, direction):
    origin = CELLS[pos]
    fx,fy = DIRS[direction]
    rx,ry = DIRS[(direction+1)%4]

    def camera(x,y):
        x,y = x-2*origin[0],y-2*origin[1]
        return (x*rx+y*ry,x*fx+y*fy)

    for index,(x,y) in enumerate(CELLS):
        for heading,(dx,dy) in enumerate(DIRS):
            if (origin[0]-x)*dx+(origin[1]-y)*dy > 0:
                continue  # see the partition from the side facing the camera
            if sight_neighbor((x,y),heading) != 255:
                continue  # an open map edge cannot occlude the view
            cx,cy = 2*x+dx,2*y+dy
            a,b = sorted((camera(cx-dy,cy+dx),camera(cx+dy,cy-dx)))
            yield (index,heading,a,b)


def trace(edges, column):
    scan = (2*column+1-VIEW_WIDTH)/PROJECTION
    nearest = None
    for cell,heading,(ax,az),(bx,bz) in edges:
        front = az == bz
        if front:
            distance = az
            u = scan*distance
            if distance<=0 or not ax<=u<=bx:
                continue
            across = (u-ax)/(bx-ax)
        else:
            if not scan:
                continue
            distance = ax/scan
            if distance<=0 or not az<=distance<=bz:
                continue
            across = (distance-az)/(bz-az)
        if nearest is None or distance < nearest[2]:
            nearest = (cell, heading, distance, front, across)
    if nearest is None:
        raise ValueError(f'Unbounded view at column {column}')
    return nearest


def wall_art(kind):
    im = Image.new('L', (128,64), 1)
    dr = ImageDraw.Draw(im)
    def rect(xa,ya,xb,yb,color,edge=None):
        dr.rectangle((xa,ya,xb,yb),fill=color,outline=edge)
    def line(xa,ya,xb,yb,color):
        dr.line((xa,ya,xb,yb),fill=color)
    def grain(x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1, 5):
            x = x0 + (y * 7) % max(1, x1 - x0 - 7)
            line(x,y,min(x+6,x1),y,color)

    if kind == 'desk':
        line(23,9,105,9,3)
        for xa,xb in ((25,63),(65,103)):
            rect(xa,10,xb,30,2,3)
            line(xa+2,12,xb-2,12,1)
            line(xa+2,28,xb-2,28,1)
        rect(20,41,108,57,2,3)
        rect(16,38,112,43,1,3)
        for y in (46,50,54):
            line(23,y,105,y,1)
            line(27,y+1,100,y+1,3)
        grain(23,44,104,55,1)
        dr.polygon([(51,35),(62,36),(75,34),(79,39),(64,41),(49,39)],fill=0,outline=3)
        line(63,36,64,40,3)
        line(52,37,60,38,2)
        line(67,38,75,36,2)
        dr.ellipse((88,32,95,39),fill=0,outline=3)
        line(86,39,97,39,3)
    elif kind == 'closet':
        rect(26,7,100,59,3)
        for xa,xb in ((30,62),(64,96)):
            rect(xa,11,xb,54,1,3)
            rect(xa+3,14,xb-3,31,0,2)
            rect(xa+3,38,xb-3,50,0,2)
            line(xa+4,33,xb-4,33,3)
            grain(xa+5,16,xb-5,28,1)
            grain(xa+5,40,xb-5,48,1)
        rect(56,36,59,40,3)
        rect(67,36,70,40,3)
        line(28,56,98,56,2)
    elif kind == 'futa':
        dr.polygon([(14,60),(37,30),(84,30),(111,60)], fill=0, outline=3)
        rect(48,24,78,33,0,3)
        dr.polygon([(19,59),(33,40),(86,40),(104,59)], fill=1)
        for y, inset in ((43,7),(49,4),(55,0)):
            line(30+inset,y,92-inset,y,2)
        line(50,27,74,27,1)
        line(17,61,110,61,2)
    elif kind in ('notice','bolt'):
        rect(38,9,89,52,0 if kind == 'notice' else 2,3)
        for y in (17,24,31,38,45): line(44,y,80 if y != 38 else 69,y,2)
        if kind == 'bolt':
            rect(31,25,102,40,3)
            rect(45,28,92,35,0,3)
    elif kind == 'linen':
        rect(13,16,116,20,3)
        rect(28,18,56,54,0,3)
        rect(68,18,97,54,0,3)
        for x in (34,41,48): line(x,21,x,51,2)
    elif kind in ('jars','hearth'):
        for x in (23,70):
            dr.ellipse((x,25,x+34,58),fill=2,outline=3)
            dr.ellipse((x+5,23,x+29,32),fill=0,outline=3)
            if x == 23:
                dr.line([(x+8,46),(x+16,37),(x+24,46)], fill=3,width=2)
            else:
                dr.line([(x+7,43),(x+12,40),(x+18,44),(x+23,41)],fill=3,width=2)
    elif kind == 'bottle':
        rect(10,53,118,59,3)
        rect(56,21,72,32,0,3)
        dr.polygon([(56,31),(72,31),(81,39),(81,52),(48,52),(48,39)],fill=0,outline=3)
        rect(53,42,76,48,2,3)
    elif kind == 'lantern':
        rect(37,10,91,55,3)
        rect(44,18,84,51,0,3)
        rect(47,20,81,49,1,2)
        dr.polygon([(58,44),(62,33),(67,27),(70,37),(75,44)],fill=0,outline=3)
        line(48,59,81,59,3)
    elif kind == 'resident':
        # A seated person in a pale kimono, distinct from the standing spirit.
        rect(36,53,94,59,2,3)
        dr.ellipse((53,13,73,37), fill=3)
        dr.ellipse((57,19,69,33), fill=0,outline=2)
        dr.polygon([(56,32),(70,32),(80,42),(91,53),(40,53),(49,42)],fill=0,outline=3)
        line(57,33,68,46,2)
        line(70,33,59,46,2)
        line(61,26,66,26,2)
        line(49,48,77,48,2)
    elif kind == 'fusuma':
        dr.rectangle((5,2,122,63),fill=3)
        for left,right in ((9,62),(65,118)):
            rect(left,5,right,61,0,2)
            # A continuous ink-wash mountain, interrupted only at the seam.
            peaks=[(6,54),(23,44),(37,49),(56,40),(76,49),(94,44),(120,53)]
            for (x0,y0),(x1,y1) in zip(peaks,peaks[1:]):
                for x in range(max(left+1,x0),min(right,x1+1)):
                    y=y0+(y1-y0)*(x-x0)//(x1-x0)
                    line(x,y,x,59,1)
            line(left+2,7,right-2,7,1)
            line(left+2,60,right-2,60,2)
        dr.ellipse((54,32,60,39), fill=3)
        dr.ellipse((67,32,73,39), fill=3)
    elif kind == 'wooddoor':
        rect(20,2,107,63,3)
        rect(24,6,103,63,1,3)
        for x in (39,55,71,87):
            line(x,7,x,62,2)
            line(x+1,7,x+1,62,0)
            dr.line([(x-8,12),(x-7,22),(x-9,39),(x-8,53)],fill=2)
        for y in (15,49):
            rect(25,y,102,y+3,2,3)
        rect(87,32,95,39,3)
        rect(89,33,92,35,1)
    elif kind == 'shelf':
        rect(23,12,105,57,2,3)
        for y in (28,52):
            rect(24,y,104,y+3,3)
        for x in (32,54,74):
            rect(x,17,x+12,27,0,3)
            rect(x+3,39,x+18,51,1,3)
    elif kind == 'alcove':
        rect(31,6,97,57,3)
        rect(36,10,92,54,0,2)
        rect(53,17,75,41,1,3)
        line(48,49,81,49,3)
    else:
        rect(32,6,95,63,3)
        rect(37,11,90,57,0,2)
        for x in (50,64,78):
            line(x,11,x,57,2)
        for y in (22,34,46):
            line(37,y,90,y,2)
        rect(79,51,83,55,3)
    return im.load()


def wall_for(cell, start):
    return next((d % 4 for d in range(start, start+4)
                 if neighbor(CELLS[cell], d) == 255), None)

PROP_FACES = {cell: wall_for(cell, 0) for cell in PROPS}
HIDE_FACES = {cell: wall_for(cell, start) for cell, start in CLOSETS.items()}
for cell in CLOSETS.keys() & PROPS.keys():
    if HIDE_FACES[cell] == PROP_FACES[cell]:
        HIDE_FACES[cell] = wall_for(cell, HIDE_FACES[cell]+1)
assert all(d is not None for d in (*PROP_FACES.values(), *HIDE_FACES.values()))
ART = {(c,PROP_FACES[c]):wall_art(kind) for c,(_,kind) in PROPS.items()}
ART.update({(c,d):wall_art('closet') for c,d in HIDE_FACES.items()})
for coord,(facing,kind) in LANDMARKS.items():
    cell = AT[coord]
    assert sight_neighbor(coord,facing) == 255 and (cell,facing) not in ART
    if neighbor(coord,facing) == 255:
        ART[cell,facing] = wall_art(kind)

# The concept scene is material reference, not a camera image. Project
# this door onto the real north face of corridor cell (4,0), just like
# every other door. In particular there are no walls down either side of
# a fictional passage in front of this doorway.
NORTH_CORRIDOR_FUSUMA = (AT[(4,0)],0)


def photo_fusuma():
    name = 'honkan-north-fusuma.png'
    with Image.open(ROOT / 'assets' / 'views' / name) as source:
        if source.size != (VIEW_WIDTH,VIEW_HEIGHT):
            raise ValueError(f'{name}: expected {VIEW_WIDTH}×{VIEW_HEIGHT} pixels')
        luminance = source.convert('L')
        tones = sorted(set(luminance.tobytes()), reverse=True)
        if len(tones) != 4:
            raise ValueError(f'{name}: expected exactly four distinct grayscale levels')
        levels = {tone: level for level,tone in enumerate(tones)}
        concept = luminance.point([levels.get(tone,0) for tone in range(256)])

    im = Image.new('L',(128,64),1)
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,127,5),fill=3)
    d.line((0,7,127,7),fill=2)
    d.rectangle((0,44,127,62),fill=2)
    d.line((0,43,127,43),fill=3)
    d.line((0,46,127,46),fill=1)
    for x in range(0,128,7):
        d.line((x,48,x,60),fill=3)
    # Retain the original painted paper, mountains, pulls and seam.
    # Pin their rectangular frame to the visible one-cell wall plane.
    d.rectangle((31,6,97,61),fill=3)
    d.rectangle((33,8,95,59),outline=2)
    im.paste(concept.crop((60,25,100,51)).resize((59,48),Image.Resampling.NEAREST),(35,10))
    # Keep the paper lantern on the post beside the doorway, rather than
    # inventing a second side wall to hang it on.
    d.rectangle((23,14,30,40),fill=3)
    d.line((24,15,24,39),fill=2)
    d.rectangle((22,19,30,32),fill=3)
    d.rectangle((23,20,29,31),fill=0)
    d.line((26,20,26,31),fill=2)
    d.line((23,24,29,24),fill=2)
    d.line((23,28,29,28),fill=2)
    return im.load()


DOOR_ART = {}
for room,(entry,kind) in ROOM_SPECS.items():
    pos = CELLS[room]
    dr = DIRS.index((entry[0]-pos[0],entry[1]-pos[1]))
    for key in ((room,dr),(AT[entry],(dr+2)%4)):
        assert key not in ART
        DOOR_ART[key] = photo_fusuma() if key == NORTH_CORRIDOR_FUSUMA else wall_art(kind)
ART.update(DOOR_ART)
for cell,(_,d) in RESIDENTS.items():
    assert cell in ROOM_SPECS and sight_neighbor(CELLS[cell],d)==255 and (cell,d) not in ART
    ART[cell,d] = wall_art('resident')

def room_scene(cell, *, opening_host=False):
    """View into the room, with the entrance behind the player."""
    assert not opening_host or cell == 0
    im = Image.new('L', (VIEW_WIDTH,VIEW_HEIGHT), 1)
    dr = ImageDraw.Draw(im)
    dr.polygon(((0,0),(18,7),(18,48),(0,63)),fill=2,outline=3)
    dr.polygon(((159,0),(141,7),(141,48),(159,63)),fill=2,outline=3)
    dr.polygon(((18,7),(141,7),(159,0),(0,0)),fill=2,outline=3)
    for x in (30,63,96,129):
        dr.line((x,0,round(x*.78+18),7),fill=1)
    dr.rectangle((18,7,141,48),fill=1,outline=3)
    dr.rectangle((20,9,139,12),fill=2)
    dr.line((20,13,139,13),fill=0)
    dr.rectangle((20,40,139,47),fill=2)
    dr.line((20,39,139,39),fill=3)
    dr.line((20,41,139,41),fill=1)
    for x in (53,106):
        dr.line((x,13,x,47),fill=3)
        dr.line((x+1,14,x+1,38),fill=2)
    dr.line((0,50,17,39),fill=3)
    dr.line((142,39,159,50),fill=3)
    dr.line((0,52,17,41),fill=1)
    dr.line((142,41,159,52),fill=1)
    dr.polygon(((0,63),(18,48),(141,48),(159,63)),fill=1,outline=3)
    # Subtle woven highlights; the larger lines are tatami borders.
    for y in (52,56,61):
        inset=max(0,18-(y-48)*2)
        for x in range(inset+2+y%7,159-inset-4,12):
            dr.line((x,y,x+2,y),fill=2)
    for x, van in ((33,47),(81,81),(127,115)):
        dr.line((x,63,van,49),fill=2)
    dr.line((4,59,155,59),fill=2)

    def place(kind, box):
        pixels = wall_art(kind)
        art = Image.frombytes('L',(128,64),bytes(pixels[x,y] for y in range(64) for x in range(128)))
        bounds = art.point(lambda p: 255 if p != 1 else 0).getbbox()
        x,y,w,h = box
        art = art.crop(bounds).resize((w,h), Image.Resampling.NEAREST)
        im.paste(art,(x,y))

    # A low display shelf, not the doorway, sits against the left wall.
    dr.rectangle((22,31,48,32),fill=3)
    dr.rectangle((24,33,25,39),fill=2)
    dr.rectangle((45,33,46,39),fill=2)
    # Paper lamp: cap, bright paper and narrow ribs.
    dr.rectangle((30,19,41,30),fill=0,outline=3)
    dr.line((29,18,42,18),fill=3)
    dr.line((31,23,40,23),fill=1)
    dr.line((31,27,40,27),fill=1)
    dr.line((35,20,35,29),fill=2)
    if cell in PROPS:
        place(PROPS[cell][1], (57,18 if cell == 1 else 24,51,32))
    elif cell not in RESIDENTS:
        place('shoji', (67,12,30,34))
    if cell in CLOSETS:
        place('closet', (109,11,31,38))
    if cell == 1 or cell in RESIDENTS:
        place('resident', (112,25,26,30) if cell not in CLOSETS else (66,25,34,32))
    if opening_host:
        place('resident', (23,34,28,23))
    return im


def view(pos, direction):
    """Perspective view of the first solid map boundary along each column."""
    edges = tuple(wall_edges(pos,direction))
    im = Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT),1)
    dr = ImageDraw.Draw(im)
    # Project plank seams toward the vanishing point. Walls are painted
    # over this layer, so detail cannot create or close a passage.
    for y in range(VIEW_HEIGHT):
        rise = abs(y+0.5-HORIZON)
        ceiling = y < HORIZON
        depth = WALL_HALF_HEIGHT / rise
        cross_seam = int(depth*.62) != int(WALL_HALF_HEIGHT/(rise+1)*.62)
        for x in range(VIEW_WIDTH):
            lateral = (2*x+1-VIEW_WIDTH)*depth/PROJECTION
            seam = abs(lateral%1.1-.55) < .014*depth
            if ceiling:
                tone = 2 if y<18 else 1
                if seam or (cross_seam and rise>=10):
                    tone = 3 if y<18 else 2
            else:
                tone = 1 if ((int(depth*.62)+(lateral//1.1))%2) else 0
                if seam or (cross_seam and rise>=10):
                    tone = 2
            im.putpixel((x,y),tone)
    previous = None
    for column in range(VIEW_WIDTH):
        cell,heading,distance,front,across = trace(edges,column)
        height = max(1,round(WALL_HALF_HEIGHT/distance))
        top,bottom = HORIZON-height,HORIZON-1+height
        dr.line((column,top,column,bottom),fill=1 if front else 2)
        art = ART.get((cell,heading))
        u = min(127,int(across*128))
        if art is not None and (front or (cell,heading) in DOOR_ART):
            for py in range(max(0,top+1),min(VIEW_HEIGHT,bottom)):
                im.putpixel((column,py),art[u,(py-top)*64//(2*height)])
        elif height >= 6:
            for py in range(max(0,top+1),min(VIEW_HEIGHT,bottom)):
                v=(py-top)*64//(2*height)
                if v in (7,45,60) or u<4 or u>123:
                    tone=3
                elif v in (9,47,58):
                    tone=0 if front else 1
                elif v>45:
                    tone=2
                    if height>=15 and (u%16 in (4,5) or (v==55 and u%31<9)):
                        tone=1 if front else 3
                else:
                    tone=1 if front else 2
                im.putpixel((column,py),tone)
        dr.point((column,top),fill=3)
        dr.point((column,bottom),fill=3)
        if height >= 12:
            dr.point((column,top+3),fill=2)
            dr.point((column,bottom-3),fill=2 if front else 1)
        # The heading identifies the normal, not the plane: parallel
        # walls can be separated by a passage. The normal and the cell
        # coordinate along it uniquely identify the wall plane.
        plane = (heading, CELLS[cell][0 if heading % 2 else 1])
        if previous is not None:
            prev_plane,prev_distance,prev_top,prev_bottom = previous
            # Outline the nearer silhouette, never a seam on one plane.
            if plane != prev_plane:
                if distance <= prev_distance:
                    dr.line((column,top,column,bottom),fill=3)
                else:
                    dr.line((column-1,prev_top,column-1,prev_bottom),fill=3)
        previous = (plane,distance,top,bottom)
    return im


def mountain():
    im=Image.new('L',(160,64),0)
    d=ImageDraw.Draw(im)
    d.polygon([(0,42),(28,16),(52,36),(77,9),(119,39),(143,23),(159,38),
               (159,63),(0,63)],fill=2,outline=3)
    d.polygon([(34,63),(91,36),(115,39),(86,63)],fill=0,outline=3)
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
    cursor=glyph((0,0x40,0x60,0x70,0x60,0x40,0,0))
    captions={}
    for name, lines in TEXT.items():
        if len(lines) > TEXT_LINES:
            raise ValueError(f'{name}: more than {TEXT_LINES} lines')
        mat=[
            [edge(1,1)]+[edge(1,0)]*18+[edge(1,1,right=True)],
            *([[edge(0,1)]+[blank]*18+[edge(0,1,right=True)] for _ in range(TEXT_LINES*2)]),
            [edge(1,1,bottom=True)]+[edge(1,0,bottom=True)]*18+[edge(1,1,bottom=True,right=True,arrow=(name == 'Caught' or name.startswith('Intro')))],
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
    def scene_tiles(im):
        return [tile(im.crop((x,y,x+TILE_SIZE,y+TILE_SIZE)).tobytes())
                for y in range(0,VIEW_HEIGHT,TILE_SIZE) for x in range(0,VIEW_WIDTH,TILE_SIZE)]

    scenes = [scene_tiles(room_scene(p) if p in ROOM_SPECS else view(p,d))
              if p not in ROOM_SPECS or d == 0 else None
              for p in range(len(CELLS)) for d in range(4)]
    scenes.extend(scene_tiles(im) for im in
                  (Image.new('L',(160,64),3), mountain(), room_scene(0,opening_host=True), room_scene(0)))
    figure=Image.new('L',(16,24),1)
    pen=ImageDraw.Draw(figure)
    pen.ellipse((5,1,10,8),fill=3)
    pen.polygon([(1,22),(3,12),(6,9),(10,9),(13,12),(15,22)],fill=3)
    pen.line((7,11,8,21),fill=2)
    figure_tiles=[tile(figure.crop((x,y,x+8,y+8)).tobytes())
                  for y in range(0,24,8) for x in range(0,16,8)]
    # A boxed one-kanji label; the fourth byte pads each lookup entry.
    compass = [t for name in '北東南西' for t in
               (edge(0,1),glyph(GLYPHS[name]),edge(0,1,right=True),blank)]
    def gauge_tile(fill):
        im = Image.new('L',(8,8),0)
        d = ImageDraw.Draw(im)
        for part in range(2):
            x = part*4
            d.rectangle((x,1,x+2,6),outline=3,fill=3 if part<fill else 0)
        return tile(im.tobytes())
    stamina_cells = [gauge_tile(i) for i in range(3)]
    stamina_label = [glyph(GLYPHS[ch]) for ch in 'たいりょく']+[blank]
    stamina = [*stamina_cells,*stamina_label]
    def orb_quadrants(level):
        # Sprite color 0 is transparent, preserving the scene at the corners.
        im = Image.new('L',(16,16),0)
        d = ImageDraw.Draw(im)
        d.ellipse((0,0,15,15),fill=3)
        d.ellipse((1,1,14,14),fill=1)
        d.ellipse((2,2,13,13),fill=level)
        return [tile(im.crop((x,y,x+8,y+8)).tobytes()) for y in (0,8) for x in (0,8)]

    crystal_tiles = [part for level in (3,1,2) for part in orb_quadrants(level)]
    # Rotate absolute bearings clockwise with Mio's facing (N/E/S/W).
    # Mask bits are top-left, top-right, bottom-left, bottom-right.
    relative_masks = {(x,y): sum(1<<i for i,(cx,cy) in
                                  enumerate(((-1,-1),(1,-1),(-1,1),(1,1)))
                                  if (not x or cx==x) and (not y or cy==y))
                      for y in (-1,0,1) for x in (-1,0,1)}
    relative_masks[0,0] = 0
    crystal_masks = []
    for facing in range(4):
        for y in (0,-1,1):
            for x in (0,-1,1):
                rx, ry = x, y
                for _ in range(facing):
                    rx, ry = ry, -rx
                crystal_masks.append(relative_masks[rx,ry])

    captions_used = {cursor,*figure_tiles,*compass,*stamina,*crystal_tiles}.union(*map(set, captions.values()))
    assert len(captions_used)<=128
    freq=Counter(t for scene in scenes if scene is not None for t in set(scene))
    common=sorted(captions_used)
    common.extend(t for t,_ in freq.most_common() if t not in captions_used)
    common=common[:128]
    shared={t:128+i for i,t in enumerate(common)}
    pixels=list(tw)

    def encode(indices):
        return [sum(((px>>b)&1) << (7-j) for j,px in enumerate(pixels[t][r:r+8]))
                for t in indices for r in range(0,64,8) for b in range(2)]
    def db(values):
        return '\n'.join('    db '+','.join(f'${x:02x}' for x in values[k:k+20]) for k in range(0,len(values),20))
    def dw(values):
        return '\n'.join('    dw '+','.join(values[k:k+10]) for k in range(0,len(values),10))
    parts=['; Generated. Do not edit.',
           f'ASSERT DEMO_CELL_COUNT == {len(CELLS)}',
           f'ASSERT DEMO_ROW_WIDTH == {VIEW_WIDTH//TILE_SIZE}',
           f'ASSERT DEMO_VIEW_ROWS == {VIEW_HEIGHT//TILE_SIZE}',
           f'ASSERT DEMO_TEXT_ROWS == {TEXT_LINES*2+2}',
           'SECTION "Prototype panels", ROMX, BANK[1]',
           'DemoCommon:',db(encode(common)),'DemoCommonEnd:',
           f'DEF DEMO_MENU_CURSOR EQU ${shared[cursor]:02x}']
    for name,data in captions.items():
        if not name.startswith(('Arrival','Threat')):
            parts += [f'DemoText{name}:',db([shared[k] for k in data])]
    parts += ['DemoThreatRows:']
    cols = VIEW_WIDTH//TILE_SIZE
    for i in range(len(THREAT_ROWS)):
        parts += [db([shared[k] for k in captions[f'ThreatRow{i}'][7*cols:9*cols]])]
    parts += ['DemoSpottedRow:', db([shared[k] for k in captions['ThreatSpotted'][7*cols:9*cols]])]
    parts += ['SECTION "Arrival captions", ROMX, BANK[2]']
    for name,data in captions.items():
        if name.startswith('Arrival'):
            parts += [f'DemoText{name}:',db([shared[k] for k in data])]
    counts=[]
    scene_names = []
    for idx,scene in enumerate(scenes):
        if scene is None:
            scene_names.append(scene_names[idx-idx%4])
            counts.append(counts[idx-idx%4])
            continue
        scene_names.append(f'DemoView{idx}')
        local=sorted(set(scene)-shared.keys())
        assert len(local)<=128,(idx,len(local))
        counts.append(len(local))
        owners={**shared, **{t:i for i,t in enumerate(local)}}
        parts += [f'SECTION "View {idx}", ROMX',f'DemoView{idx}:',
                  db([owners[k] for k in scene]),db(encode(local))]
    parts += ['SECTION "Prototype map", ROM0',
              'DemoViewBanks:', '    db '+','.join(f'BANK({name})' for name in scene_names),
              'DemoViews:',dw(scene_names),
              'DemoViewCounts:',db(counts),'DemoFigure:',db([shared[t] for t in figure_tiles]),
              'DemoCompass:',db([shared[t] for t in compass]),
              'DemoCrystalTiles:',db([shared[t] for t in crystal_tiles]),
              'DemoCrystalMasks:',db(crystal_masks),
              'DemoCrystalXY:',db([v+1 for point in CELLS for v in point]),
              'ASSERT STAMINA_MAX == 10 && STAMINA_HUD_WIDTH == 11',
              'DemoStaminaRows:', db([shared[t] for amount in range(11)
                 for t in stamina_label + [stamina_cells[max(0,min(2,amount-i*2))] for i in range(5)]]),
              'DemoRoomExits:',db([next((d for d in range(4) if neighbor(CELLS[c],d) != 255),255)
                                   if c in ROOM_SPECS else 255 for c in range(len(CELLS))]),
              'ResidentPanels:',dw([f'DemoText{RESIDENTS[c][0]}' if c in RESIDENTS else '0' for c in range(len(CELLS))]),
              'DemoNeighbors:',db([neighbor(p,d) for p in CELLS for d in range(4)]),
              'DemoSightNeighbors:',db([sight_neighbor(p,d) for p in CELLS for d in range(4)]),
              'DemoRegions:',db(REGIONS),'DemoSpawns:',db(SPAWNS),
              'DemoPursuit:',dw([f'DemoPath{i}' for i in range(len(CELLS))])]
    for e in range(len(CELLS)):
        parts.extend((f'DemoPath{e}:',db([next_step(e,p) for p in range(len(CELLS))])))
    parts += ['LocationTargets:']
    for c in range(len(CELLS)):
        inspect = 'MENU_'+PROPS[c][0].upper() if c in PROPS else 'MENU_EMPTY'
        if c in RESIDENTS:
            assert inspect in ('MENU_EMPTY','MENU_LAUNDRY'), 'resident shares an unsupported menu'
            inspect = 'MENU_GUEST' if inspect == 'MENU_EMPTY' else 'MENU_LAUNDRY_GUEST'
        hide = 'MENU_HIDE_CLOSET' if c in CLOSETS else 'MENU_EMPTY'
        parts += ['    db '+inspect+', '+hide]
    parts += ['ArrivalPanels:',dw([f'DemoTextArrival{i}' for i in range(len(CELLS))])]
    parts += ['SECTION "Ghost search", ROMX',
              'DemoSearchLists:',dw([f'DemoSearch{i}' for i in range(len(CELLS))])]
    for i in range(len(CELLS)):
        checks = search_candidates(i)
        parts += [f'DemoSearch{i}:', db([len(checks),*checks])]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(parts)+'\n')
    print(f'{len(common)} shared tiles and up to {max(counts)} per view; {len(scenes)} views, {len(captions)} panels')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
