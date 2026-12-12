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
    'Idle': (),
    'IntroKey': ('ははが なくなったあと、', 'みおは ふるい カギを', 'みつけた。', 'カギには ふだが ついていた。'),
    'IntroTag': ('ふだには', '「たまゆらの やどに', ' かえすこと」と', 'かいてあった。'),
    'IntroJourney': ('ちちに ふだを みせた。', '「やまの おくに ある やどだ」', 'みおは カギを かえしに', 'やまみちを たどった。'),
    'IntroWelcome': ('たまゆらの やどに ついた。', '「おかえりなさいませ。', ' いもうとさんは', ' おやすみです」'),
    'IntroSister': ('「いもうと？', ' わたしには いません」', 'おかみは こたえず、', 'みおを へやへ あんないした。'),
    'IntroRoom': ('へやには', 'こどもようの ふとんが', 'ふたくみ しいてあった。', 'どちらにも なふだが あった。'),
    'IntroNames': ('ひとつには「みお」。', 'もう ひとつには「ちよ」。', 'ちよって だれだろう。', 'どうして わたしの なまえが。'),
    'IntroLeave': ('カギを かえすだけの', 'つもりだった。', 'みおは へやを でて、', 'げんかんへ もどった。'),
    'IntroDoor': ('「カギを おかえしします。', ' わたしは かえります」', 'カギを さしだすと、', 'おかみが とびらの まえに。'),
    'IntroLock': ('カチリ。', 'おかみが うちカギを かけた。', '「おかえりは', ' おつれさまと ごいっしょに」'),
    'IntroEscape': ('てくびを つかまれた。', 'みおは てを ふりほどき、', 'ちょうばまで とびのいた。', 'ろうかは すぐ そこだ。'),
    'ArrivalDesk': ('のれんが たれている。', 'ちょうばには だれも いない。'),
    'ArrivalHall': ('ふみだすと', 'ろうかの ゆかが きしむ。'),
    'ArrivalCorner': ('ろうかが おれている。', 'まがりかどの さきは うすぐらい。'),
    'ArrivalRoom': ('たたみが しめっている。', 'ふすまの すきまは まっくらだ。'),
    'ArrivalEntry': ('げんかんは ひえきっている。', 'とびらの むこうは しずかだ。'),
    'Commands': (' しらべる', ' かくれる', ' どうぐ'),
    'NoTargets': ('たいしょうが ありません',),
    'InspectDesk': (' しゅくちょう', ' すず'),
    'InspectCloset': (' おしいれ',),
    'InspectDoor': (' とびら',),
    'HideCloset': (' おしいれ',),
    'Items': (' ははの カギ',),
    'Book': ('しゅくちょうを ひらいた。', 'みお … たいざいちゅう', 'なぜ ここに なまえが。', 'A：とじる'),
    'ChaseStart': ('うしろから カギのおと！', 'ろうかの さきの', 'きゃくしつへ にげよう。'),
    'MenuNear': ('', '', '', 'カチャ… おかみが ちかい！'),
    'ChaseNear': ('カチャ… カチャ…', 'おかみが すぐそこに いる！'),
    'ChaseFar': ('ちかくで カギのおと。',),
    'LookBell': ('ちいさな すずが ある。',),
    'LookCloset': ('おしいれが ある。',),
    'LookDoor': ('とびらに カギが かかっている',),
    'LookKey': ('ははの カギだ。',),
    'NoChase': ('いまは かくれる ひつようが ない',),
    'NoBook': ('しゅくちょうは ひらいたままだ',),
    'Hidden': ('おしいれに かくれた。', '… いきを ひそめる …'),
    'Recovered': ('カギのおとが とおざかった。', 'おしいれから でた。'),
    'Caught': ('「おへやへ おもどりを」', 'おかみに みつかった。', 'A：にげる ところから'),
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
            if neighbor((x,y),heading) != 255:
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
        rect(56,36,59,40,3)
        rect(67,36,70,40,3)
        line(28,56,98,56,2)
    else:
        rect(32,6,95,63,3)
        rect(37,11,90,57,0,2)
        for x in (50,64,78):
            line(x,11,x,57,2)
        for y in (22,34,46):
            line(37,y,90,y,2)
        rect(79,51,83,55,3)
    return im.load()


ART = {(0,0):wall_art('desk'), (3,0):wall_art('closet'), (4,1):wall_art('entrance')}

def view(pos, direction):
    """Perspective view of the first solid map boundary along each column."""
    edges = tuple(wall_edges(pos,direction))
    im = Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT),1)
    dr = ImageDraw.Draw(im)
    dr.rectangle((0,HORIZON,VIEW_WIDTH-1,VIEW_HEIGHT-1),fill=0)
    floor_rows = (VIEW_HEIGHT-13, VIEW_HEIGHT-6, VIEW_HEIGHT)
    for i,(y,end) in enumerate(zip(floor_rows, floor_rows[1:])):
        dr.line((0,y,VIEW_WIDTH-1,y),fill=1)
        for x in range(24+16*i,VIEW_WIDTH,32):
            dr.line((x,y,x,end-1),fill=1)
    previous = None
    for column in range(VIEW_WIDTH):
        cell,heading,distance,front,across = trace(edges,column)
        height = max(1,round(WALL_HALF_HEIGHT/distance))
        top,bottom = HORIZON-height,HORIZON-1+height
        dr.line((column,top,column,bottom),fill=1 if front else 2)
        art = ART.get((cell,heading))
        if front and art is not None:
            u = min(127,int(across*128))
            for py in range(top+1,bottom):
                im.putpixel((column,py),art[u,(py-top)*64//(2*height)])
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


def opening_key():
    """A still of the mother's key and its paper tag on the table."""
    im = Image.new('L', (VIEW_WIDTH, VIEW_HEIGHT), 2)
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,159,7),fill=3)
    d.rectangle((0,56,159,63),fill=3)
    d.rectangle((24,16,71,47),fill=0,outline=3)
    for y in (24,32,40):
        d.line((32,y,55,y),fill=2)
    d.point((65,32),fill=3)
    d.line((65,32,80,32),fill=3)
    d.ellipse((80,24,95,39),fill=1,outline=3)
    d.ellipse((84,28,91,35),fill=2,outline=3)
    d.polygon([(95,30),(127,30),(127,36),(123,36),(123,39),
               (119,39),(119,36),(115,36),(115,39),(111,39),
               (111,36),(95,36)],fill=1,outline=3)
    return im


def opening_bedding():
    """Two children's futons, with matching folds and separate name slips."""
    im = Image.new('L', (VIEW_WIDTH, VIEW_HEIGHT), 1)
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,159,15),fill=2)
    d.line((0,15,159,15),fill=3)
    d.line((0,39,159,39),fill=2)
    d.line((0,63,159,63),fill=2)
    for left in (24,88):
        right = left + 47
        d.rectangle((left,22,right,57),fill=0,outline=3)
        d.rectangle((left+8,24,right-8,31),fill=1,outline=2)
        d.rectangle((left+1,34,right-1,56),fill=2,outline=3)
        d.line((left+2,36,right-2,36),fill=1)
        d.line((left+2,52,right-2,52),fill=1)
        d.rectangle((left+16,9,left+31,18),fill=0,outline=3)
        d.line((left+19,13,left+28,13),fill=2)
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
    cursor=glyph((0,0x40,0x60,0x70,0x60,0x40,0,0))
    captions={}
    for name, lines in TEXT.items():
        if len(lines) > TEXT_LINES:
            raise ValueError(f'{name}: more than {TEXT_LINES} lines')
        mat=[
            [edge(1,1)]+[edge(1,0)]*18+[edge(1,1,right=True)],
            *([[edge(0,1)]+[blank]*18+[edge(0,1,right=True)] for _ in range(TEXT_LINES*2)]),
            [edge(1,1,bottom=True)]+[edge(1,0,bottom=True)]*18+[edge(1,1,bottom=True,right=True,arrow=(name in ('Book','Caught') or name.startswith('Intro')))],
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

    scenes = [scene_tiles(view(p,d)) for p in range(len(CELLS)) for d in range(4)]
    scenes.append([dark]*((VIEW_HEIGHT//TILE_SIZE)*(VIEW_WIDTH//TILE_SIZE)))
    scenes.extend(scene_tiles(im) for im in (opening_key(), opening_bedding()))
    captions_used = {cursor}.union(*map(set, captions.values()))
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
           f'ASSERT DEMO_ROW_WIDTH == {VIEW_WIDTH//TILE_SIZE}',
           f'ASSERT DEMO_VIEW_ROWS == {VIEW_HEIGHT//TILE_SIZE}',
           f'ASSERT DEMO_TEXT_ROWS == {TEXT_LINES*2+2}',
           '; MBC5: the prototype keeps bank 1 mapped at $4000–$7fff.',
           'SECTION "Prototype art", ROMX, BANK[1]',
           'DemoTiles:', db(bitplanes), 'DemoTilesEnd:',
           'DemoTileModes:', db([0x00 if g else 0x10 for g in groups]),
           'DemoViews:', db([remaps[g][k] for g,scene in zip(groups,scenes) for k in scene]),
           'SECTION "Prototype maps and captions", ROM0',
           'DemoNeighbors:', db([neighbor(p,d) for p in CELLS for d in range(4)]),
           'DemoPursuit:',db([next_step(e,p) for e in range(len(CELLS)) for p in range(len(CELLS))])]
    parts += [f'DEF DEMO_MENU_CURSOR EQU ${remaps[0][cursor]:02x}']
    for name, data in captions.items():
        parts += [f'DemoText{name}:',db([remaps[0][k] for k in data])]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(parts)+'\n')
    print(f'{len(tw)} tiles: {len(shared)} shared, banks {list(map(len,separate))}; {len(scenes)} views, {len(captions)} panels')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
