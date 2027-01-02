#!/usr/bin/env python3
"""Build DMG tiles and room/message maps for the playable chase prototype."""
import argparse
import runpy
import unicodedata
from collections import Counter, deque
from functools import lru_cache
from puzzles import ROOM_TARGETS, PUZZLES, CLUES, TOOL_LABELS, EXCHANGES, NEW_REWARDS, LOCKED_REFUGES, CANCELLABLE_PUZZLES, PUZZLE_CANCEL_LABEL
from stages import CREAKY_FLOORS, ADDITIONAL_LOCKED_REFUGES, REGION_TURNS, WORLD_CELLS, CELLS, CLOSETS, PROPS, REGIONS, SPAWNS, TEXT, LANDMARKS, SHOJI_EDGES, AT, DOORS, ROOM_SPECS, RESIDENTS, HUB_START, HUB_HOST, PORTALS, GUEST_ROOMS, ARRIVALS, ANNEX_GUEST_ROOMS, ANNEX_GUEST_ART, floor_map_names
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from boundary_trim import WAIST_Y, ambient_surface, ambient_wall, shade_fixture, shade_door, room_ceiling, room_floor
from photo_art import ryokan_locked, photo, teacup_photo, writing_desk_photo, bucket_photo, inspection_prop_photo, wooddoor, closet_photo, shoji_window, seated_character, face_portrait, spirit_closeup, guest_room_background, reception_background, service_room_background, guest_corridor_material, mountain as photo_mountain

ROOT = Path(__file__).resolve().parents[1]
GLYPHS = runpy.run_path(ROOT / 'assets/prototype_glyphs.py')['GLYPHS']

# The ASCII letters used in the prototype. Seven visible columns
# plus one spacer, without changing the kana or the 8px tile layout.
ASCII_7PX = {
    'A': (0x38, 0x44, 0x82, 0x82, 0xfe, 0x82, 0x82, 0x00),
    'C': (0x7c, 0x82, 0x80, 0x80, 0x80, 0x82, 0x7c, 0x00),
    'E': (0xfe, 0x80, 0x80, 0xfc, 0x80, 0x80, 0xfe, 0x00),
    'L': (0x80, 0x80, 0x80, 0x80, 0x80, 0x80, 0xfe, 0x00),
    'R': (0xfc, 0x82, 0x82, 0xfc, 0x90, 0x88, 0x86, 0x00),
    'S': (0x7c, 0x82, 0x80, 0x7c, 0x02, 0x82, 0x7c, 0x00),
    'T': (0xfe, 0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x00),
}
GLYPHS.update(ASCII_7PX)
DIRS = [(0,-1),(1,0),(0,1),(-1,0)]
NO_CELL = 65535
LOCAL_CELL_COUNT = 104
BASE_CELL_COUNT = 104
MARKS = {'\u3099': (0,0,0,0,0,0,0x12,0x09), '\u309a': (0,0,0,0,0,0x0c,0x12,0x0c)}


def compress_tiles(raw):
    """Byte LZ: literal count 1–126, or match length 3–130/8-bit distance.
    Opcode 127 is reserved for globally shared private tiles.
    The zero byte terminates the stream. References may overlap."""
    raw=bytes(raw)
    prefixes={}
    output=bytearray()
    literals=bytearray()
    def flush():
        if literals:
            output.append(len(literals))
            output.extend(literals)
            literals.clear()
    i=0
    while i<len(raw):
        key=raw[i:i+3]
        best=distance=0
        if len(key)==3:
            for previous in reversed(prefixes.get(key,())):
                if i-previous>255: break
                n=3
                while n<130 and i+n<len(raw) and raw[previous+n]==raw[i+n]: n+=1
                if n>best:
                    best,distance=n,i-previous
                    if n==130: break
        if best>=3:
            flush()
            output.extend((128+best-3,distance))
            step=best
        else:
            literals.append(raw[i])
            step=1
            if len(literals)==126: flush()
        for j in range(i,i+step):
            if j+3<=len(raw): prefixes.setdefault(raw[j:j+3],[]).append(j)
        i+=step
    flush()
    output.append(0)
    return output

def offset(p, direction):
    dx, dy = DIRS[direction % 4]
    return (p[0] + dx, p[1] + dy)

def neighbor(p, d):
    dest = offset(p, d)
    nxt = AT.get(dest,NO_CELL)
    if nxt == NO_CELL or REGIONS[AT[p]] != REGIONS[nxt]:
        return NO_CELL
    if AT[p] in ROOM_SPECS or nxt in ROOM_SPECS:
        return nxt if frozenset((p,dest)) in DOORS else NO_CELL
    return nxt

def sight_neighbor(p, d):
    return NO_CELL if frozenset((p,offset(p,d))) in DOORS else neighbor(p,d)

def next_step(enemy, player):
    todo = deque([(enemy, enemy)])
    seen = {enemy}
    while todo:
        p, first = todo.popleft()
        if p == player:
            return first
        for d in range(4):
            nxt = neighbor(CELLS[p], d)
            if nxt in seen or nxt == NO_CELL:
                continue
            seen.add(nxt)
            todo.append((nxt, nxt if p == enemy else first))
    if REGIONS[enemy] == REGIONS[player]:
        raise ValueError(f'disconnected cells in region: {enemy}, {player}')
    return NO_CELL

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
            if p == NO_CELL:
                break
            seen.add(p)
    checks = set()
    for p in seen:
        links = [d for d in range(4) if sight_neighbor(CELLS[p],d) != NO_CELL]
        for d in range(4):
            nxt = neighbor(CELLS[p],d)
            if nxt in ROOM_SPECS:
                checks.add(nxt)
        if p != anchor and (len(links) > 2 or (len(links)==2 and
                                               (links[1]-links[0])%2==1)):
            checks.add(p)
    return sorted(checks)


REGION_CELLS = [[c for c,r in enumerate(REGIONS) if r==region] for region in range(5)]
LOCAL_TO_GLOBAL=[]
GLOBAL_TO_LOCAL={}
for cells in REGION_CELLS:
    local=[NO_CELL]*LOCAL_CELL_COUNT
    for c in cells:
        if c<BASE_CELL_COUNT:
            local[c]=c
            GLOBAL_TO_LOCAL[c]=c
    free=iter(i for i,c in enumerate(local) if c==NO_CELL)
    for c in cells:
        if c>=BASE_CELL_COUNT:
            index=next(free)
            local[index]=c
            GLOBAL_TO_LOCAL[c]=index
    LOCAL_TO_GLOBAL.append(local)
assert all(len(c)<LOCAL_CELL_COUNT for c in REGION_CELLS)
def local_id(global_id):
    return 255 if global_id==NO_CELL else GLOBAL_TO_LOCAL[global_id]

# Coordinates in the renderer use twice the grid units, so every
# cell centre is even and every edge is odd.
PROJECTION = 120
VIEW_WIDTH = 160
VIEW_HEIGHT = 64
TEXT_LINES = 4
TILE_SIZE = 8
HORIZON = VIEW_HEIGHT // 2
WALL_HALF_HEIGHT = 26
# Camera sits one quarter of a cell behind its logical centre.
CAMERA_BACK = .5
ROOM_SIDE_COLUMNS = 5 # front wall projects to x=40..119 (tile aligned)

def wall_edges(pos, direction):
    origin = CELLS[pos]
    fx,fy = DIRS[direction]
    rx,ry = DIRS[(direction+1)%4]

    def camera(x,y):
        x,y = x-2*origin[0],y-2*origin[1]
        return (x*rx+y*ry,x*fx+y*fy+CAMERA_BACK)

    for index,(x,y) in enumerate(CELLS):
        if REGIONS[index] != REGIONS[pos]:
            continue
        for heading,(dx,dy) in enumerate(DIRS):
            if (origin[0]-x)*dx+(origin[1]-y)*dy > 0:
                continue  # see the partition from the side facing the camera
            if sight_neighbor((x,y),heading) != NO_CELL:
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


# Every prop has a photographic plate. Its placement/geometry is still
# defined by the room or wall, never by a layout in the reference photo.
PROP_BOX = {
    'desk': (19,9,111,59), 'closet': (26,6,102,59),
    'futa': (16,22,112,62), 'notice': (37,8,90,56),
    'bolt': (28,19,102,44), 'linen': (17,14,111,58),
    'jars': (18,17,111,61), 'hearth': (19,18,111,61),
    'bottle': (41,17,87,59), 'lantern': (39,9,91,58),
    'fusuma': (15,4,112,62),
    'wooddoor': (20,4,108,62), 'shelf': (23,12,105,58),
    'alcove': (30,5,98,59), 'shoji': (30,6,98,59),
    'matches': (30,21,101,46), 'key': (51,31,109,55),
}

@lru_cache(maxsize=2)
def locked_slider(exterior=True):
    # Transparent around the jamb so the original corridor wall continues
    # at the same height. The cedar is sampled from the existing photo.
    im = Image.new('L',(128,64),255 if exterior else 1)
    d = ImageDraw.Draw(im)
    d.rectangle((31,5,97,60),fill=3)
    d.rectangle((33,8,95,58),outline=2)
    texture=ryokan_locked((57,46))
    im.paste(texture,(36,11))
    d.rectangle((35,10,94,57),outline=3)
    # Left leaf slides along the track. The narrow right leaf and lock
    # plate make the join and the lock readable in the DMG palette.
    d.line((64,11,64,56),fill=3,width=1)
    d.rectangle((40,34,42,42),fill=3)
    d.rectangle((88,34,90,42),fill=3)
    d.line((35,55,94,55),fill=3)
    d.rounded_rectangle((64,32,73,44),radius=1,fill=0,outline=3)
    if exterior:
        d.ellipse((67,35,70,38),fill=3)
        d.polygon(((68,37),(69,37),(70,41),(67,41)),fill=3)
    else:
        d.line((67,40,70,36),fill=3,width=2)
    return im.load()


def oil_jar_art():
    # One photographic vessel from the left side of the atlas, with
    # its attached cap and tap. No identifying mountain or wave mark.
    art = photo('jars',(90,41)).crop((2,8,51,41)).resize((47,39),Image.Resampling.NEAREST)
    im = Image.new('L',(60,44),1)
    mask = Image.new('L',im.size,0)
    silhouette = ((10,0),(35,0),(40,8),(46,16),(45,35),(39,38),(6,38),(0,33),(0,16),(6,8))
    local_mask = Image.new('L',(47,39),0)
    ImageDraw.Draw(local_mask).polygon(silhouette,fill=255)
    im.paste(art,(0,5),local_mask)
    mask.paste(local_mask,(0,5))
    d = ImageDraw.Draw(im)
    m = ImageDraw.Draw(mask)
    for draw,fill,outline in ((d,2,3),(m,255,255)):
        draw.rectangle((26,4,30,8),fill=fill,outline=outline)
        draw.line((28,1,28,4),fill=outline,width=2)
        draw.rectangle((43,30,55,35),fill=fill,outline=outline)
        draw.rectangle((52,34,57,39),fill=fill,outline=outline)
        draw.line((48,27,48,30),fill=outline,width=2)
    return im,mask


def wall_art(kind):
    if kind == 'lock-slider':
        return locked_slider(False)
    im = Image.new('L',(128,64),1)
    d = ImageDraw.Draw(im)
    x0,y0,x1,y1 = PROP_BOX[kind]
    d.rectangle((x0,y0,x1,y1),fill=3)
    size = (x1-x0-3,y1-y0-3)
    # The wood, battens and iron pull all come from the same image; only
    # the dark jamb is drawn as part of the map-aligned boundary.
    if kind == 'matches':
        # Resting matchbox: striped sleeve and an exposed match with a dark tip.
        d.rectangle((35,24,92,42),fill=1,outline=2)
        for x in range(41,80,9):
            d.line((x,25,x-4,41),fill=2,width=3)
        d.rectangle((82,26,95,42),fill=0,outline=2)
        d.line((86,37,97,30),fill=2,width=2)
        d.ellipse((94,26,99,31),fill=3)
    elif kind == 'key':
        d.rectangle((52,32,108,54),fill=2,outline=3)
        d.ellipse((60,36,75,49),fill=3)
        d.ellipse((64,39,70,45),fill=2)
        d.rectangle((73,41,100,45),fill=3)
        d.rectangle((89,45,93,49),fill=3)
        d.rectangle((97,45,100,50),fill=3)
        d.line((75,42,98,42),fill=1)
    elif kind == 'jars':
        art,mask = oil_jar_art()
        im.paste(art,(40,19),mask)
    elif kind == 'closet':
        # The texture includes the raised sill, upper storage and the
        # opening in the lower doors. Geometry still comes from the map.
        im.paste(closet_photo(size),(x0+2,y0+2))
        # Outline the lower sliding leaf, not the dark opening or whole
        # cabinet. Follow the panel edges in the cropped photograph.
        w,h = size
        left = x0+2+round((w-1)*.027)
        right = x0+2+round((w-1)*.571)
        top = y0+2+round((h-1)*.245)
        bottom = y0+2+round((h-1)*.909)
        d.rectangle((left,top,right,bottom),outline=3,width=2)
        # A lighter inner lip keeps the edge legible against the opening.
        d.line((right-2,top+2,right-2,bottom-2),fill=1,width=2)
    else:
        plate = wooddoor(size) if kind == 'wooddoor' else photo(kind,size)
        if kind == 'fusuma':plate=plate.point([0,0,1,2]+[2]*252)
        im.paste(plate,(x0+2,y0+2))
    if kind == 'fusuma':
        d.line((x0+1,3,x1-1,3),fill=3)
        d.line((63,y0+2,63,y1-2),fill=3)
        for cx in (x0+14,x1-14):
            d.ellipse((cx-3,29,cx+3,35),fill=3)
    return im.load()


def wall_for(cell, start):
    return next((d % 4 for d in range(start, start+4)
                 if neighbor(CELLS[cell], d) == NO_CELL), None)

HIDE_FACES = dict(CLOSETS)
assert all(neighbor(CELLS[cell],d)==NO_CELL for cell,d in HIDE_FACES.items())
PROP_FACES = {cell: next((d for d in range(4)
                        if neighbor(CELLS[cell],d)==NO_CELL and d!=HIDE_FACES.get(cell)), None)
              for cell in PROPS}
assert all(d is not None for d in (*PROP_FACES.values(), *HIDE_FACES.values()))
ART = {(c,PROP_FACES[c]):wall_art(kind) for c,(_,kind) in PROPS.items()}
ART.update({(c,d):wall_art('closet') for c,d in HIDE_FACES.items()})
for coord,(facing,kind) in LANDMARKS.items():
    cell = AT[coord]
    assert sight_neighbor(coord,facing) == NO_CELL and (cell,facing) not in ART
    if neighbor(coord,facing) == NO_CELL:
        ART[cell,facing] = wall_art(kind)
SHOJI_WALLS = {(AT[coord], facing) for coord, facing in SHOJI_EDGES}
assert SHOJI_WALLS.isdisjoint(ART)
assert all(cell not in ROOM_SPECS and neighbor(CELLS[cell],facing)==NO_CELL
           for cell,facing in SHOJI_WALLS)

# Every fusuma uses the same photographic two-leaf panel, whether
# viewed from inside a room, straight on, or from the corridor.
FUSUMA_ART = wall_art('fusuma')

DOOR_ART = {}
FUSUMA_EDGES = set()
for room,(entry,kind) in ROOM_SPECS.items():
    pos = CELLS[room]
    dr = DIRS.index((entry[0]-pos[0],entry[1]-pos[1]))
    for key in ((room,dr),(AT[entry],(dr+2)%4)):
        assert key not in ART
        if kind == 'fusuma': FUSUMA_EDGES.add(key)
        if kind == 'lock-slider':
            DOOR_ART[key] = locked_slider(key[0] != room)
        elif kind == 'fusuma':
            DOOR_ART[key] = FUSUMA_ART
        else:
            DOOR_ART[key] = wall_art(kind)
# Portals are drawn on a solid boundary, but aren't ordinary neighbors:
# only deliberate player movement can transfer between maps.
for cell,heading in PORTALS:
    assert neighbor(CELLS[cell],heading) == NO_CELL
    assert (cell,heading) not in ART and (cell,heading) not in SHOJI_WALLS
    DOOR_ART[cell,heading] = wall_art('wooddoor')
ART.update(DOOR_ART)
ROOM_CHARACTERS = {HUB_HOST:'host',4:'laundry_guest',20:'staff_guest',23:'old_guest',
                   102:'hub_hide_guest',103:'hub_noise_guest'}
ROOM_CHARACTERS.update({room:ANNEX_GUEST_ART[i%3] for i,room in enumerate(ANNEX_GUEST_ROOMS)})
assert ROOM_CHARACTERS.keys() == RESIDENTS.keys() | {HUB_HOST}


# Empty guest rooms keep their tatami; utility and ritual rooms use
# the quieter timber-and-plaster plate instead of the old flat drawing.
TATAMI_ROOMS = GUEST_ROOMS | {cell for cell in ROOM_SPECS if ARRIVALS[cell] == 'あきべや。'}


def projection_coordinates(hit,facing):
    """Resolve the same wall-local sampling coordinates for every cell."""
    _,heading,depth,front,across=hit
    rel=(heading-facing)%4
    u=min(127,int(across*128))
    if not front and rel==1:u=127-u
    return rel,depth,u,max(1,round(WALL_HALF_HEIGHT/depth))

@lru_cache(maxsize=1)
def room_projection():
    # Photographic material plate preparation uses the same geometric
    # wall projection as the corridors. All rooms are one closed cell.
    edges=tuple(wall_edges(HUB_START,0))
    return [projection_coordinates(trace(edges,x),0) for x in range(VIEW_WIDTH)]

@lru_cache(maxsize=8)
def flat_room_background(kind):
    # Warp the original photographic empty-room plate onto the same
    # camera geometry as the corridor. Keep the low wainscot and
    # current fixture positions; do not stamp hand-drawn grain over it.
    name={'guest':'guest-room-photo','reception':'reception-photo','service':'service-room-photo'}[kind]
    src=Image.open(ROOT/'assets'/'views'/(name+'.png')).convert('L')
    src=src.resize((160,64),Image.Resampling.BOX)
    im=Image.new('L',(160,64))
    # Original photograph has corners near x18 and x142. Align these
    # to the actual projection, including the ceiling and floor feet.
    for x,(rel,depth,u,height) in enumerate(room_projection()):
        if x<40: sx=round(x*18/40)
        elif x>=120:sx=round(142+(x-120)*17/39)
        else:sx=round(18+(x-40)*123/79)
        top,bottom=32-height,31+height
        side=max(0,18-min(sx,159-sx))/18
        photo_top=8-round(7*side)
        photo_bottom=48+round(8*side)
        photo_rail=(35 if kind=='guest' else 30)+round(3*side)
        rail=round(32+(2*WAIST_Y/64-1)*WALL_HALF_HEIGHT/depth)
        bounds=(0,top,rail,bottom,64)
        photo_bounds=(0,photo_top,photo_rail,photo_bottom,64)
        for y in range(64):
            i=next(i for i in range(4) if y<bounds[i+1])
            start,end=bounds[i:i+2];a,b=photo_bounds[i:i+2]
            sy=max(0,min(63,round(a+(y-start+.5)*(b-a)/max(1,end-start)-.5)))
            n=src.getpixel((sx,sy))
            # The photo determines brightness; reserve black for structural
            # shadows and the actual architectural outline.
            if i==0:tone=3 if n<23 else 2 if n<68 else 1
            elif i==1:tone=2 if n<45 else 1 if n<88 else 0
            elif i==2:tone=3 if n<25 else 2 if n<66 else 1
            else:tone=2 if n<49 else 1 if n<92 else 0
            if y in (top,bottom,rail) or (x in (39,120) and top<=y<=bottom):tone=3
            im.putpixel((x,y),tone)
    return im


def room_scene(cell, *, opening_host=False, inspected=True, default_window=True):
    """View into the room, with the entrance behind the player."""
    assert not opening_host or cell == HUB_START
    if cell == HUB_HOST:
        im = flat_room_background('reception').copy()
    elif cell in TATAMI_ROOMS:
        im = flat_room_background('guest').copy()
    else:
        im = flat_room_background('service').copy()
    dr = ImageDraw.Draw(im)

    def place(kind, box):
        pixels = wall_art(kind)
        art = Image.frombytes('L',(128,64),bytes(pixels[x,y] for y in range(64) for x in range(128)))
        bounds = art.point(lambda p: 255 if p != 1 else 0).getbbox()
        x,y,w,h = box
        art = art.crop(bounds).resize((w,h), Image.Resampling.NEAREST)
        if kind == 'futa':
            mask = Image.new('L',(w,h),0)
            pen = ImageDraw.Draw(mask)
            pen.polygon(((w*2//5,0),(w*4//5,0),(w-1,h-1),(0,h-1),(w//5,h//3)),fill=255)
            im.paste(art,(x,y),mask)
        else:
            im.paste(art,(x,y))

    # Architectural surfaces remain visible; the furnishings and people
    # are revealed only on examining, except in the scripted opening.
    if not inspected:
        if default_window and cell not in PROPS and cell not in ROOM_CHARACTERS and cell not in (0,HUB_START):
            place('shoji', (67,12,30,34))
        return im
    # A low display shelf, not the doorway, sits against the left wall.
    dr.rectangle((22,31,48,32),fill=3)
    dr.rectangle((24,33,25,39),fill=2)
    dr.rectangle((45,33,46,39),fill=2)
    im.paste(photo('paperlight',(14,15)),(29,16))
    character = 'host' if opening_host else ROOM_CHARACTERS.get(cell)
    if not opening_host:
        if cell in PROPS:
            # Keep the desk/linen visible and inspectable beside the person.
            box = (109,27,31,29) if character else (57,24,51,32)
            place(PROPS[cell][1], box)
        elif cell == 0:
            place('futa', (57,24,51,32))
        elif not character and cell != HUB_START:
            place('shoji', (67,12,30,34))
    if cell in CLOSETS:
        place('closet', (109,11,31,38))
    if character:
        figure,mask = seated_character(character, 34)
        # Same scale and floor contact as the opening scene.
        im.paste(figure, ((VIEW_WIDTH-figure.width)//2, 56-figure.height), mask)
    return im


def doorway_heading(cell):
    origin = CELLS[cell]
    entry, _ = ROOM_SPECS[cell]
    return DIRS.index((entry[0]-origin[0],entry[1]-origin[1]))


@lru_cache(maxsize=None)
def room_fixture(kind):
    pixels = FUSUMA_ART if kind == 'fusuma' else wall_art(kind)
    im = Image.frombytes('L',(128,64), bytes(pixels[x,y] for y in range(64) for x in range(128)))
    return im.crop(im.point(lambda px: 255 if px != 1 else 0).getbbox())


def room_fixtures(cell):
    # Building fixtures belong to the room and stay on their mapped walls.
    door = doorway_heading(cell)
    fixtures = [(door, ROOM_SPECS[cell][1])]
    if cell in CLOSETS:
        fixtures.append((CLOSETS[cell], 'closet'))
    # A shoji listed as an inspectable furnishing is always an actual
    # window on a fixed wall. Hidden notes are not drawn until inspection.
    labels={label for label,_,_ in ROOM_TARGETS.get(cell,())}
    available=[d for d in ((door+2)%4,(door+1)%4,(door+3)%4)
               if d not in {heading for heading,_ in fixtures}]
    if 'しょうじ' in labels or (cell not in PROPS and cell not in ROOM_CHARACTERS and cell not in (0,HUB_START)):
        if available:
            fixtures.append((available.pop(0),'shoji'))
    if 'かけじく' in labels and cell != HUB_HOST:
        if available:
            fixtures.append((available.pop(0),'notice'))
    return fixtures

# Physical fixture bounds on each room wall, in normalized 128x64
# coordinates. Centre locations are fixed; only the in-frustum part draws.
ROOM_FIXTURE_BOUNDS={
    'wooddoor':(20,4,108,64), 'fusuma':(28,4,100,64),
    'lock-slider':(20,4,108,64), 'closet':(14,7,114,60),
    'shoji':(34,8,94,30), 'notice':(49,10,79,44),
}

def physical_room_fixtures(kinds):
    result=[]
    for i,kind in enumerate(kinds):
        x0,y0,x1,y1=ROOM_FIXTURE_BOUNDS[kind]
        if len(kinds)>1:
            # Door and closet share two mapped walls: allocate actual
            # separate halves, never re-centre them to fit the screen.
            x0=5+i*64; x1=59+i*64
        result.append((kind,x0,y0,x1,y1))
    return result


def direction_room(cell, facing):
    im=room_scene(cell,inspected=False,default_window=False)
    visible={0:[],1:[],3:[]}
    for heading,kind in room_fixtures(cell):
        rel=(heading-facing)%4
        if rel in visible:visible[rel].append(kind)
    visible={rel:physical_room_fixtures(kinds) for rel,kinds in visible.items()}
    for x,(rel,depth,u,height) in enumerate(room_projection()):
        top,bottom=HORIZON-height,HORIZON-1+height
        for kind,x0,y0,x1,y1 in visible[rel]:
            if not x0<=u<x1:continue
            art=room_fixture(kind)
            au=min(art.width-1,(u-x0)*art.width//(x1-x0))
            for y in range(max(0,top+1),min(64,bottom)):
                v=(y-top)*64//(2*height)
                if not y0<=v<y1:continue
                if kind=='fusuma':
                    # Match the corridor's physical opening and source
                    # sampling on both faces of every sliding partition.
                    # Where a closet shares the wall, retain the mapped
                    # half-width opening but sample the same door plate.
                    uu=28+(u-x0)*72//(x1-x0)
                    tone=projected_door_sample(lambda a,b:FUSUMA_ART[a,b],uu,v,0,rel==0,True)
                    if tone!=255:im.putpixel((x,y),tone)
                    continue
                av=min(art.height-1,(v-y0)*art.height//(y1-y0))
                # The real edge is projected across both front and side
                # views using the same source coordinates.
                tone=art.getpixel((au,av))
                if min(u-x0,x1-1-u,v-y0,y1-1-v)<=2:tone=3
                im.putpixel((x,y),tone)
    return im


def intro_room_scene(show_host):
    # Host-side preview of exactly the same room and portrait popup
    # that the ROM uses during ordinary exploration.
    heading=(doorway_heading(HUB_START)+2)%4
    if show_host:return inspection_preview(HUB_START,'person:host',heading)
    return direction_room(HUB_START,heading)


def room_subjects(cell):
    return [art for _,_,art in ROOM_TARGETS.get(cell, ())]


def canonical_subject(subject):
    return {'note-desk':'desk','note-shelf':'shelf','note-shoji':'shoji',
            'note-scroll':'notice','note-cup':'teacup','note-tray':'tray'}.get(subject,subject)

@lru_cache(maxsize=None)
def subject_art(subject):
    # Transparent foreground; pixels 0..3 are the actual art.
    # Keep the appearance of the ordinary furniture identical whether
    # it contains a clue or not.
    im = Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT),255)
    def place(kind,size,baseline=56):
        art,mask=inspection_prop_photo(kind,size)
        im.paste(art,((VIEW_WIDTH-art.width)//2,baseline-art.height),mask)

    # Simple articles use photographic silhouettes; puzzle props below
    # keep the readable marks, knobs and fittings over the photo base.
    prop_sizes={'tray':(64,27), 'linen-basket':(57,34), 'comb-basket':(57,34),
                'soap-basket':(57,34), 'key-basket':(57,34), 'weight':(30,38),
                'bells':(65,42), 'windbreak':(62,42), 'altar':(54,48),
                'wick':(61,23), 'weight-box':(61,41)}
    if subject in prop_sizes:
        place(subject,prop_sizes[subject])
        return im
    if subject == 'teacup':
        cup,mask=teacup_photo()
        im.paste(cup,((VIEW_WIDTH-cup.width)//2,54-cup.height),mask)
        return im
    if subject in ('desk','wick-desk'):
        art,mask = writing_desk_photo()
        im.paste(art,((VIEW_WIDTH-art.width)//2,57-art.height),mask)
        if subject == 'wick-desk':
            d=ImageDraw.Draw(im)
            d.line(((68,36),(75,35),(84,37),(92,36)),fill=3,width=2)
        return im
    if subject == 'bottle-cabinet':
        im.paste(room_fixture('shelf').resize((58,43),Image.Resampling.NEAREST),(51,13))
        bottle=room_fixture('bottle').resize((17,24),Image.Resampling.NEAREST)
        im.paste(bottle,(72,28))
        return im
    if subject == 'keybox':
        # Wood from the existing photographic materials, with a round tag
        # socket and the three knobs visibly belonging to one apparatus.
        d = ImageDraw.Draw(im)
        place('keybox',(70,39),55)
        d.ellipse((79,27,91,37),fill=3)
        d.ellipse((82,30,88,35),fill=1)
        for x in (63,85,107):
            d.ellipse((x-5,39,x+5,47),fill=3)
            d.line((x-2,41,x+2,41),fill=0)
        return im
    if subject in ('weighted-cabinet','locked-cabinet'):
        # A cabinet, with the cord/weight mechanism attached to its door.
        d = ImageDraw.Draw(im)
        place('cabinet',(40,48),57)
        if subject == 'weighted-cabinet':
            for x,tone in ((64,0),(70,3),(76,2)):
                d.line((x,12,x,33),fill=tone,width=2)
            d.ellipse((66,34,74,42),outline=3,width=2)
            d.line((70,33,70,35),fill=3)
        else:
            d.rectangle((75,29,85,37),fill=2,outline=3)
            d.ellipse((79,32,81,34),fill=3)
        return im
    if subject == 'bucket':
        art,mask = bucket_photo()
        im.paste(art,((VIEW_WIDTH-art.width)//2,56-art.height),mask)
        return im
    if subject in ('ritual-stand','ritual-placed'):
        place('stand',(56,24),55)
        d = ImageDraw.Draw(im)
        d.ellipse((68,33,91,39),outline=3)
        if subject == 'ritual-placed':
            place('lantern',(25,27),37)
        return im
    if subject == 'drawer':
        with Image.open(Path(__file__).resolve().parents[1]/'assets/views/drawer-photo.png') as source:
            small = source.convert('L').resize((56,53),Image.Resampling.BOX)
            # The reference is dim; lift the cedar and preserve the small
            # brass latch at the right edge of the middle drawer.
            plate = small.point([3 if n<20 else 2 if n<34 else 1 if n<62 else 0
                                 for n in range(256)])
            ImageDraw.Draw(plate).line((42,21,42,24),fill=0)
        im.paste(plate,(52,7))
        return im
    if subject.startswith('person:'):
        figure,mask = seated_character(subject.split(':',1)[1],38)
        im.paste(figure,((VIEW_WIDTH-figure.width)//2,56-figure.height),mask)
        return im
    if subject == 'box:striped':
        # A long wooden chest viewed from above, with bands across the lid.
        # Strong edges distinguish lid, front, and shaded right side.
        d = ImageDraw.Draw(im)
        d.polygon(((48,30),(63,19),(112,19),(112,44),(98,55),(48,55)),fill=3)
        d.polygon(((50,30),(63,21),(110,21),(97,30)),fill=0)
        d.polygon(((99,32),(110,23),(110,43),(99,52)),fill=2)
        grain=photo('wainscot',(48,20)).point([1,1,2,2]+[2]*252)
        im.paste(grain,(50,33))
        for x in (57,70,83):
            d.polygon(((x,29),(x+12,21),(x+16,21),(x+4,29)),fill=2)
            d.rectangle((x,33,x+4,37),fill=2)
        d.line((49,38,97,38),fill=3)
        d.line((100,37,110,29),fill=3)
        d.rectangle((70,40,78,49),fill=3)
        d.rectangle((71,41,77,47),fill=0)
        d.ellipse((73,42,75,44),fill=3)
        d.line((74,44,74,46),fill=3)
        return im
    if subject == 'match-packet':
        # Use the existing isolated photograph of the paper matchbox.
        # Keep its aspect ratio and translucent silhouette while
        # converting to the native four-tone inspection window.
        place('matchbox',(58,28),50)
        return im
    if subject in ('closet','shoji','notice'):
        return im
    if subject == 'oil-jar':
        art,mask = oil_jar_art()
        im.paste(art,((VIEW_WIDTH-art.width)//2,56-art.height),mask)
        return im
    if subject == 'ritual-lantern':
        place('lantern',(48,45),56)
        return im
    art = room_fixture(subject)
    im.paste(art.resize((60,38),Image.Resampling.NEAREST),(50,18))
    return im


@lru_cache(maxsize=2)
def fixture_closeup(kind):
    # A framed detail of the installed fixture, not a second loose prop.
    # A light inner edge separates its dark frame from the room.
    size = (66,42) if kind == 'shoji' else (40,49)
    art = room_fixture(kind).resize(size,Image.Resampling.NEAREST)
    if kind == 'notice':
        # The wall thumbnail cannot show the misty mountain described by
        # the inspection text. Show it on the paper and keep silk borders.
        art.paste(photo_mountain((28,25)).point([0,0,1,2]+[2]*252),(6,9))
        draw=ImageDraw.Draw(art)
        draw.line((3,4,36,4),fill=2,width=2)
        draw.line((3,44,36,44),fill=3,width=2)
    panel = Image.new('L',(size[0]+4,size[1]+4),3)
    ImageDraw.Draw(panel).rectangle((1,1,panel.width-2,panel.height-2),outline=0)
    panel.paste(art,(2,2))
    return panel


@lru_cache(maxsize=None)
def centered_subject(subject):
    art_canvas_size=(VIEW_WIDTH,VIEW_HEIGHT)
    art = subject_art(subject)
    mask = art.point(lambda px: 0 if px==255 else 255)
    box = mask.getbbox()
    if box is None:
        return None,None
    # An examination is a centered view of its subject, regardless of
    # which fixed door or other feature happens to be behind it.
    art,mask=art.crop(box),mask.crop(box)
    centered=Image.new('L',art_canvas_size,0)
    silhouette=Image.new('L',art_canvas_size,0)
    at=((VIEW_WIDTH-art.width)//2,box[1])
    centered.paste(art,at)
    silhouette.paste(mask,at)
    return centered,silhouette


# The examination is a self-contained close-up, not a composited room.
# Leave the HUD row and crystal at the right outside the frame.
# Exact tile alignment enables replacement without pixel compositing.
POPUP_X,POPUP_Y,POPUP_W,POPUP_H=6,1,8,6
INSPECTION_FRAME=(POPUP_X*8,POPUP_Y*8,(POPUP_X+POPUP_W)*8-1,(POPUP_Y+POPUP_H)*8-1)
INSPECTION_INNER=(INSPECTION_FRAME[0]+1,INSPECTION_FRAME[1]+1,INSPECTION_FRAME[2]-1,INSPECTION_FRAME[3]-1)
def outside_popup(i):
    return not (POPUP_X<=i%20<POPUP_X+POPUP_W and POPUP_Y<=i//20<POPUP_Y+POPUP_H)


@lru_cache(maxsize=None)
def inspection_content(subject):
    if subject.startswith('person:'):
        art,mask=face_portrait(subject.split(':',1)[1])
    elif subject in ('shoji','notice'):
        art=fixture_closeup(subject)
        mask=Image.new('L',art.size,255)
    else:
        art,mask=centered_subject(subject)
        if art is None:
            return None,None,None
        box=mask.getbbox()
        art,mask=art.crop(box),mask.crop(box)
    # Preserve native pixels whenever possible; the artwork is already
    # small and centered. Only very tall fixtures need a one-pixel reduction.
    x0,y0,x1,y1=INSPECTION_INNER
    max_w,max_h=x1-x0-3,y1-y0-3
    if art.width>max_w or art.height>max_h:
        scale=min(max_w/art.width,max_h/art.height)
        size=(max(1,round(art.width*scale)),max(1,round(art.height*scale)))
        art=art.resize(size,Image.Resampling.NEAREST)
        mask=mask.resize(size,Image.Resampling.NEAREST)
    at=((VIEW_WIDTH-art.width)//2,(y0+y1+1-art.height)//2)
    return art,mask,at


@lru_cache(maxsize=None)
def inspection_window(subject):
    art,mask,at=inspection_content(subject)
    if art is None:
        return None
    im=Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT),2)
    d=ImageDraw.Draw(im)
    d.rectangle(INSPECTION_FRAME,fill=3)
    d.rectangle(INSPECTION_INNER,fill=0)
    silhouette=Image.new('L',im.size,0)
    silhouette.paste(mask,at)
    edge=ImageChops.subtract(silhouette.filter(ImageFilter.MaxFilter(3)),silhouette)
    im.paste(3,(0,0),edge)
    im.paste(art,at,mask)
    return im


def subject_scene(cell, subject, facing):
    # Store only the same opaque popup artwork across all room headings.
    # The runtime replaces its 8x6 tile rectangle over the real base scene.
    subject=canonical_subject(subject)
    if subject=='closet':
        return direction_room(cell,facing)
    panel=inspection_window(subject)
    return panel if panel is not None else direction_room(cell,facing)


def inspection_preview(cell, subject, facing):
    base=direction_room(cell,facing)
    panel=inspection_window(canonical_subject(subject))
    if panel is not None:
        x0,y0,x1,y1=INSPECTION_FRAME
        base.paste(panel.crop((x0,y0,x1+1,y1+1)),(x0,y0))
    return base


# Project photographs onto the actual corridor surfaces, never a whole
# photograph: its doors, windows and vanishing point are not map data.
CORRIDOR_MATERIALS = ('floor','ceiling','plaster','wainscot')

@lru_cache(maxsize=5)
def corridor_texture_samples(region=1):
    if region==1:
        return {key:guest_corridor_material(key).load() for key in CORRIDOR_MATERIALS}
    return {key:photo('oldplaster' if key=='plaster' and region==3 else key,
                      (32,32)).load() for key in CORRIDOR_MATERIALS}


def timber_floor(material, across, along, depth):
    return 2


def floor_board_lines(im, aligned):
    # Rasterize the projected continuous plank edges as lines, instead of
    # sampling a subpixel stripe (which made the diagonal seams dotted).
    # The phase repeats at each map cell and has two orientations only.
    d=ImageDraw.Draw(im)
    if aligned:
        for k in range(-16,17):
            offset=k*.5+.25
            if abs(offset)>3: continue
            def x_at(y):
                return round((offset*PROJECTION*(y+.5-HORIZON)/WALL_HALF_HEIGHT+VIEW_WIDTH-1)/2)
            d.line((x_at(HORIZON+4),HORIZON+4,x_at(VIEW_HEIGHT-1),VIEW_HEIGHT-1),fill=3)
    else:
        last=None
        for k in range(1,18):
            depth=k*.5+CAMERA_BACK
            y=round(HORIZON+WALL_HALF_HEIGHT/depth-.5)
            if HORIZON+4<=y<VIEW_HEIGHT and (last is None or last-y>=2):
                d.line((0,y,VIEW_WIDTH-1,y),fill=3)
                last=y


def ceiling_board_lines(im, aligned):
    # Same projected plank edges as the floor, reflected in the ceiling.
    # A restrained dark-gray line, not a dense black ceiling grid.
    pen=ImageDraw.Draw(im)
    if aligned:
        for u in (-.9,0,.9):
            def x_at(y):
                return round((u*PROJECTION*(HORIZON-y-.5)/WALL_HALF_HEIGHT+VIEW_WIDTH-1)/2)
            pen.line((x_at(0),0,x_at(HORIZON-5),HORIZON-5),fill=3)
    else:
        last=None
        for k in range(1,18):
            y=round(HORIZON-WALL_HALF_HEIGHT/(k*.5+CAMERA_BACK)-.5)
            if 0<=y<=HORIZON-5 and (last is None or y-last>=3):
                pen.line((0,y,VIEW_WIDTH-1,y),fill=3);last=y


def beam_ceiling(material, across, along, depth):
    # No distance shading or beam texture; wall/ceiling contours are retained.
    return 2


# A window is a shallow inset in the upper half of a solid wall.
# The lower half remains continuous wainscot even under the sill.
WINDOW_BOX = (34,8,94,30)

def panel_wall(mats, shoji, u, v, height, waist=WAIST_Y):
    x0,y0,x1,y1 = WINDOW_BOX
    if shoji and x0<=u<x1 and y0<=v<y1:
        window = shoji_window((x1-x0,y1-y0))
        return window.getpixel((u-x0,v-y0))
    if u<6 or u>121 or v in (5,6,waist,waist+1,59,60):
        return 3
    if v in (waist+2,58):
        return 1
    if v>waist+2:
        return 2
    return 1


# Doors are architectural inserts. Leave plaster/wood on either side;
# from the fifth grid cell onward, a small common closed-door silhouette
# is more legible than distinct photo textures at sub-tile resolution.
DOOR_FAR_DEPTH = 4

def projected_door_sample(sample, u, v, forward, front=True, fusuma=False):
    far = forward >= DOOR_FAR_DEPTH
    # The near door spans the architectural opening, not only its
    # narrow central photograph. Side rays see u=112..127 on the current
    # cell, so a 20-dot inset hid doors exactly beside the player.
    inset = (28 if fusuma else 20) if forward == 0 else 28
    if not inset <= u <= 127-inset:
        return 255
    # Remap the actual photographic jamb to the physical panel. A
    # transparent margin in a source image must not hide the near edge.
    if forward == 0:
        if not 4 <= v <= 63:return 255
        if sample(0,32)==255:
            left,right=31,97
        elif sample(15,4)==3:
            left,right=15,112
        else:
            left,right=20,108
        du=left+(u-inset)*(right-left)//(127-2*inset)
        tone=sample(du,v)
        if u<=inset+2 or u>=127-inset-2 or v<7 or v>=62:
            return 3
        return 1 if tone==255 else tone
    # For the next and distant cells the narrower frame stays clear
    # of projected wall corners.
    du = 14 + (u-inset)*101//(127-2*inset)
    if forward >= 2:
        # At mid and long range the projected panel must have a readable
        # jamb and lintel. The wall foot is its sill. Preserve the photo
        # interior until the fifth cell, but not a transparent photo edge
        # that would merge with the wall after downsampling.
        if not 4 <= v <= 63:
            return 255
        if du<25 or du>104 or v<13:
            return 3
        if far:
            return 1
        tone=sample(du,v)
        return 1 if tone==255 else tone
    return sample(du,v)


def view(pos, direction):
    """Perspective view of the first solid map boundary along each column."""
    edges = tuple(wall_edges(pos,direction))
    im = Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT),1)
    dr = ImageDraw.Draw(im)
    mats = corridor_texture_samples(REGIONS[pos])
    ox,oy = CELLS[pos]
    fx,fy = DIRS[direction]
    rx,ry = DIRS[(direction+1)%4]
    # Orient the beams by the corridor, not by a texture pictured in the
    # concept. At a junction use the axis of the branch being viewed.
    links = [d for d in range(4) if sight_neighbor(CELLS[pos],d)!=NO_CELL]
    axis = links[0]%2 if links and all(d%2==links[0]%2 for d in links) else direction%2
    # A few fixed repeating shades replace world-position texture phases.
    im.putdata([ambient_surface(x,y,axis==direction%2) for y in range(VIEW_HEIGHT) for x in range(VIEW_WIDTH)])
    floor_board_lines(im,axis==direction%2)
    ceiling_board_lines(im,axis==direction%2)
    previous = None
    tops=[];bottoms=[];faces=[];doors=[];rails=[];corners=set()
    protected=Image.new('L',im.size,0)
    for column in range(VIEW_WIDTH):
        hit=trace(edges,column)
        cell,heading,distance,front,across=hit
        _,_,u,height=projection_coordinates(hit,direction)
        top,bottom = HORIZON-height,HORIZON-1+height
        dr.line((column,top,column,bottom),fill=2)
        art = ART.get((cell,heading))
        is_door = (cell,heading) in DOOR_ART
        tops.append(top);bottoms.append(bottom);faces.append((cell,heading));doors.append(is_door)
        waist_ref=WAIST_Y
        rails.append(round(HORIZON+(2*waist_ref/64-1)*WALL_HALF_HEIGHT/distance))
        has_prop = art is not None and (front or is_door)
        forward = (CELLS[cell][0]-ox)*fx+(CELLS[cell][1]-oy)*fy
        if height >= 6 or has_prop:
            wall_mats = corridor_texture_samples(REGIONS[cell])
            shoji = (cell,heading) in SHOJI_WALLS
            for py in range(max(0,top+1),min(VIEW_HEIGHT,bottom)):
                v=(py-top)*64//(2*height)
                if has_prop and is_door:
                    tone=projected_door_sample(lambda x,y:art[x,y],u,v,forward,front,(cell,heading) in FUSUMA_EDGES)
                else:
                    tone=art[u,v] if has_prop and 14<=u<=115 else 255
                if has_prop and tone!=255:
                    protected.putpixel((column,py),255)
                if tone==255:
                    waist = WAIST_Y
                    # Project the railing directly from the true wall depth.
                    # Quantizing height before calculating its Y position made
                    # the side wall seams wobble by more than a single pixel.
                    rail = round(HORIZON+(2*waist/64-1)*WALL_HALF_HEIGHT/distance)
                    x0,y0,x1,y1 = WINDOW_BOX
                    if shoji and x0<=u<x1 and y0<=v<y1:
                        tone=shoji_window((x1-x0,y1-y0)).getpixel((u-x0,v-y0))
                        protected.putpixel((column,py),255)
                    elif py==rail:
                        tone=3
                    else:
                        tone=ambient_wall(column,py,height,py>rail,u,v,not front)
                if protected.getpixel((column,py)):
                    tone=shade_door(tone,height,forward) if is_door else shade_fixture(tone,height,column,py)
                im.putpixel((column,py),tone)
        dr.point((column,top),fill=3)
        dr.point((column,bottom),fill=3)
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
                    corners.add(column)
                else:
                    dr.line((column-1,prev_top,column-1,prev_bottom),fill=3)
                    corners.add(column-1)
        previous = (plane,distance,top,bottom)
    from boundary_trim import trim_boundaries
    return trim_boundaries(im,tops,bottoms,faces,2,doors,rails,protected,corner_columns=corners,lighting='corridor')


def creaky_floor_patch():
    """One native 32×8 board patch, only inside the next forward cell.
    At this projection y=40..47 and x=64..95 hit the immediate adjacent
    floor (z 1.5..3.5), not the player's cell or the distant floor.
    Preserve the common photographed wood underneath a loose seam.
    """
    patches=[]
    for target in CREAKY_FLOORS:
        for d in range(4):
            before=sight_neighbor(CELLS[target],d^2)
            if before==NO_CELL:continue
            patches.append(view(before,d).crop((64,40,96,48)))
    assert patches and all(p.tobytes()==patches[0].tobytes() for p in patches)
    im=patches[0].copy()
    pen=ImageDraw.Draw(im)
    points=[(3,3),(7,3),(11,4),(16,3),(21,4),(26,4),(28,3)]
    # Dark split with a thin lighter edge of raised wood.
    pen.line([(x,y+1) for x,y in points],fill=1)
    pen.line(points,fill=3)
    return im

def mountain():
    return photo_mountain((VIEW_WIDTH,VIEW_HEIGHT))


def closet_dark():
    # Keep the scene nearly dark so neither walls nor the ghost are revealed.
    material = photo('closetdark',(16,16))
    return Image.frombytes('L',(VIEW_WIDTH,VIEW_HEIGHT),bytes(
        2 if 70<x<90 and material.getpixel((x%16,y%16))==0 else 3
        for y in range(VIEW_HEIGHT) for x in range(VIEW_WIDTH)
    ))


def closet_inside(cell, *, occupied=False):
    # See into the room from the face of this particular cupboard, not
    # toward its entrance. Keep the opening narrow and in shadow.
    room = direction_room(cell, CLOSETS[cell]^2)
    im = closet_dark()
    slit = (70,6,90,60)
    view = room.crop(slit).point([1,2,3,3]+[3]*252)
    if occupied:
        # Reuse the capture portrait rather than inventing a different
        # ghost. The slit clips its face and body to the actual opening.
        portrait = spirit_closeup((105,42)).crop((35,0,70,42))
        mask = Image.new('L', portrait.size, 0)
        ImageDraw.Draw(mask).polygon(
            [(8,0),(25,0),(33,9),(29,26),(34,32),(34,41),
             (0,41),(0,33),(6,26),(2,11)], fill=255)
        left = (VIEW_WIDTH-portrait.width)//2-slit[0]
        top = 13-slit[1]
        view.paste(portrait, (left,top), mask)
    im.paste(view, slit[:2])
    d = ImageDraw.Draw(im)
    d.line((68,5,68,61),fill=2)
    d.line((91,5,91,61),fill=2)
    return im


def limit_local_tiles(scene, shared, pixels, limit=128):
    """Fit busy material detail in one DMG view bank without moving outlines.

    The darkest pixels carry wall/door boundaries. Only substitute tones in
    a tile with exactly the same dark-pixel pattern. Prefer the smallest
    tone change, and count each copy of a repeated tile in that cost.
    """
    refs = Counter(scene)
    local = set(refs)-shared.keys()
    if len(local)<=limit:
        return scene
    used = set(refs)
    masks = {t:bytes(p==3 for p in pixels[t]) for t in used}
    pairs = sorted((sum((a-b)**2 for a,b in zip(pixels[src],pixels[dst]))*refs[src],src,dst)
                   for src in local for dst in used
                   if src!=dst and masks[src]==masks[dst])
    replacements = {}
    targets = set()
    for _,src,dst in pairs:
        if src in replacements or dst in replacements or src in targets:
            continue
        if dst in local or dst in shared:
            replacements[src] = dst
            targets.add(dst)
            if len(local)-len(replacements)<=limit:
                return [replacements.get(t,t) for t in scene]
    raise ValueError('Scene cannot fit DMG tile budget without changing ink outlines')


FLOOR_MAP_ROWS = 16
FLOOR_COLS, FLOOR_ROWS, FLOOR_CELL = 19, 13, 8
FLOOR_MAP_TITLES = ('おもやの ちず','きゃくしつとうの ちず','ちゅうぼうとうの ちず',
                    'きゅうかんの ちず','みおくりとうの ちず')

def floor_map_layout(region):
    members = [cell for cell,r in enumerate(REGIONS) if r==region]
    left = min(WORLD_CELLS[c][0] for c in members)
    top = min(WORLD_CELLS[c][1] for c in members)
    coords={c:(WORLD_CELLS[c][0]-left,WORLD_CELLS[c][1]-top) for c in members}
    width=max(x for x,y in coords.values())+1
    height=max(y for x,y in coords.values())+1
    cols,rows=min(FLOOR_COLS,width),min(FLOOR_ROWS,height)
    px=(VIEW_WIDTH-cols*FLOOR_CELL-1)//2
    py=16+(FLOOR_MAP_ROWS*8-16-rows*FLOOR_CELL-1)//2
    return coords,(width,height,px,py,width-cols+1)


def floor_map_windows(width,height):
    return ((x,y) for y in range(max(1,height-FLOOR_ROWS+1))
            for x in range(max(1,width-FLOOR_COLS+1)))


def floor_map_box(x,y,px,py,step):
    """Pixel bounds of a square cell. Adjacent cells share the same edge."""
    left=px+x*step+2-step//2
    top=py+y*step+2-step//2
    return left,top,left+step,top+step


def floor_map_edge(cell,heading):
    """Classify a local game edge (not just geometric adjacency)."""
    if (cell,heading) in PORTALS:
        return 'door'
    p=CELLS[cell]
    if neighbor(p,heading)==NO_CELL:
        return 'wall'
    return 'door' if frozenset((p,offset(p,heading))) in DOORS else 'open'


def floor_map_art(region,scroll_x=0,scroll_y=0):
    coords,(width,height,px,py,_)=floor_map_layout(region)
    step=FLOOR_CELL
    img=Image.new('L',(VIEW_WIDTH,FLOOR_MAP_ROWS*8),0)
    draw=ImageDraw.Draw(img)
    cols=min(width-scroll_x,FLOOR_COLS)
    rows=min(height-scroll_y,FLOOR_ROWS)
    # Paint the grid's footprint dark gray, then cut out the walkable
    # squares in white. Leave the margins and caption area untouched.
    draw.rectangle((px,py,px+cols*step-1,py+rows*step-1),fill=2)
    # Draw shared edges in two passes so a light grid line can never
    # overwrite a wall or door jamb at a corner.
    edges=[]
    for cell,(x,y) in coords.items():
        x,y=x-scroll_x,y-scroll_y
        if not (0<=x<FLOOR_COLS and 0<=y<FLOOR_ROWS):
            continue
        l,t=px+x*step,py+y*step
        r,b=l+step,t+step
        draw.rectangle((l,t,r,b),fill=0)
        for world_heading,(sx,sy,dx,dy) in enumerate(((l,t,1,0),(r,t,0,1),(l,b,1,0),(l,t,0,1))):
            kind=floor_map_edge(cell,(world_heading-REGION_TURNS[region])%4)
            edges.append((kind,sx,sy,dx,dy))
    for kind,sx,sy,dx,dy in sorted(edges,key=lambda edge:edge[0]!='open'):
        for i in range(step+1):
            if kind=='door' and 3<=i<=5:
                continue
            draw.point((sx+i*dx,sy+i*dy),fill=1 if kind=='open' else 3)

    # Fixed north symbol uses the map's background tiles, rather than
    # taking space in the shared set used by in-game text and sprites.
    # Four-shaped north indicator, with N above its upper tip.
    north=(0x22,0x32,0x2a,0x26,0x22,0,0x08,0x08,
           0x18,0x28,0x28,0x48,0x7f,0x08,0x08,0x08)
    for y,row in enumerate(north):
        for x in range(8):
            if row & (128>>x):
                draw.point((18*8+x,y),fill=3)
    return img


def floor_map_arrows():
    north=Image.new('L',(7,7),0)
    draw=ImageDraw.Draw(north)
    for y,radius in enumerate((0,1,2,3,1,1,1)):
        draw.line((3-radius,y,3+radius,y),fill=3)
    for heading in range(4):
        sprite=Image.new('L',(8,8),0)
        sprite.paste(north.rotate(-90*heading),(1,1))
        yield sprite


# The map and numbered clues use 5×7 digits in scene-private slots,
# leaving the shared glyph and sprite budget unchanged.
FLOOR_DIGITS = (
    (0x38,0x44,0x4c,0x54,0x64,0x44,0x38,0),
    (0x10,0x30,0x10,0x10,0x10,0x10,0x38,0),
    (0x38,0x44,0x04,0x08,0x10,0x20,0x7c,0),
    (0x78,0x04,0x04,0x38,0x04,0x04,0x78,0),
    (0x08,0x18,0x28,0x48,0x7c,0x08,0x08,0),
    (0x7c,0x40,0x40,0x78,0x04,0x04,0x78,0),
    (0x38,0x40,0x40,0x78,0x44,0x44,0x38,0),
    (0x7c,0x04,0x08,0x10,0x20,0x20,0x20,0),
    (0x38,0x44,0x44,0x38,0x44,0x44,0x38,0),
    (0x38,0x44,0x44,0x3c,0x04,0x04,0x38,0),
)


# The credit is the same 8x8 font and text as Pocket Sweeper's title.
# Only these private title-image glyphs are copied from its assets/font.png.
TITLE_CREDIT = '©2026 AKIHIRO SEKINE'
TITLE_CREDIT_GLYPHS = {
    '0': (0, 56, 68, 76, 100, 68, 56, 0),
    '2': (0, 56, 68, 4, 24, 32, 124, 0),
    '6': (0, 56, 64, 120, 68, 68, 56, 0),
    'A': (0, 16, 40, 40, 68, 124, 68, 0),
    'E': (0, 124, 64, 120, 64, 64, 124, 0),
    'H': (0, 68, 68, 124, 68, 68, 68, 0),
    'I': (0, 56, 16, 16, 16, 16, 56, 0),
    'K': (0, 68, 72, 80, 112, 72, 68, 0),
    'N': (0, 68, 100, 84, 76, 68, 68, 0),
    'O': (0, 56, 68, 68, 68, 68, 56, 0),
    'R': (0, 120, 68, 68, 120, 72, 68, 0),
    'S': (0, 60, 64, 56, 4, 4, 120, 0),
    '©': (56, 68, 186, 162, 186, 68, 56, 0),
}

def title_scene():
    # Use the same old mountain photograph and four DMG shades as the
    # game. A large tile-font title stays legible on a real LCD.
    image=mountain()
    draw=ImageDraw.Draw(image)
    draw.rectangle((18,14,141,50),fill=3,outline=1,width=2)
    draw.rectangle((22,18,137,46),outline=2)
    # Four-tone prerendered wordmark: 黄泉津宿り (Noto Serif CJK JP Bold).
    # The asset keeps the build independent of installed system fonts.
    with Image.open(ROOT / 'assets' / 'views' / 'title-yomotsu-yadori.png') as mark:
        ink = mark.convert('L').point([3-v//85 for v in range(256)])
        image.paste(ink,((VIEW_WIDTH-ink.width)//2,20))
    # Retain the dark lower margin under the wordmark; the last tile row
    # of the photo is simplified to leave private VRAM slots for the credit.
    draw.rectangle((0,56,VIEW_WIDTH-1,63),fill=3)
    return image

def title_credit_row():
    # Entire LCD bottom row (above nothing), white on black. Pack the
    # glyphs as extra title-local tiles, not into the shared kana font.
    image=Image.new('L',(VIEW_WIDTH,8),3)
    assert len(TITLE_CREDIT)*8 == VIEW_WIDTH
    for col,ch in enumerate(TITLE_CREDIT):
        for y,bits in enumerate(TITLE_CREDIT_GLYPHS.get(ch,(0,)*8)):
            for x in range(8):
                if bits & (128>>x):
                    image.putpixel((col*8+x,y),0)
    return image

def hospital_scene(kind="hospital"):
    # A bright, recognizable hospital from the patient's bed; the image
    # is downsampled before quantizing into the same four native DMG tones.
    with Image.open(ROOT / 'assets' / 'views' / f'ending-{kind}.png') as source:
        small=source.convert('L').resize((VIEW_WIDTH,VIEW_HEIGHT),Image.Resampling.BOX)
    return small.point([3 if n<45 else 2 if n<90 else 1 if n<165 else 0
                        for n in range(256)])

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
    digit_tiles=[glyph(rows) for rows in FLOOR_DIGITS]
    digit_slot={tile_id:i for i,tile_id in enumerate(digit_tiles)}
    # Numbered captions are shown only on the corresponding subject view.
    # Reserve the same private slots in all four viewing directions.
    numbered_subjects={'SocketDescription':(5,'keybox'), 'ReadLaundry':(3,'note-desk'),
                       'ReadKitchen':(6,'note-desk'), 'LoreOldHint6':(246,'note-desk'),
                       'BottleCabinetLocked':(9,'locked-cabinet'),
                       'ReadOld':(11,'note-scroll'), 'WickClue':(16,'note-tray')}
    numbered_caption_slots={}
    cursor=glyph((0,0x40,0x60,0x70,0x60,0x40,0,0))
    captions={}
    assert set(ROOM_TARGETS) == set(ROOM_SPECS)
    assert all(len(targets) == 4 and len({t[0] for t in targets}) == 4 for targets in ROOM_TARGETS.values())
    choices = {f'Inspect{c}': tuple(' '+t[0] for t in targets) for c,targets in ROOM_TARGETS.items()}
    for i,(room,*_) in enumerate(EXCHANGES):
        guest = next(art for label,_,art in ROOM_TARGETS[room] if label=='きゃく')
        numbered_subjects[f'ExchangeThanks{i}'] = (room,guest)
    choices['MatchShelfCovered'] = choices['Inspect4'][:-1]
    choices['LanternCabinetClosed'] = choices['Inspect15'][:3]
    tool_rows = {f'ToolRow{i}': (' '+label,) for i,label in enumerate(TOOL_LABELS)}
    floor_names=floor_map_names()
    floor_labels=list(dict.fromkeys(('',*floor_names.values())))
    floor_name_ids={label:i for i,label in enumerate(floor_labels)}
    floor_panels = {f'FloorName{i}':(label,) for i,label in enumerate(floor_labels)}
    floor_titles={f'FloorTitle{i}':(title,) for i,title in enumerate(FLOOR_MAP_TITLES)}
    floor_panels.update(floor_titles)
    game_text = {**CLUES, **choices}
    puzzle_heading_rows=[]
    for i,(_,options,sequence,success) in enumerate(PUZZLES):
        assert 1 <= len(options) <= 4 and sequence and all(n in range(len(options)) for n in sequence)
        # Inspecting the drawer includes a descriptive line above each set
        # of choices, instead of a separate top-level latch target.
        heading = {0:('どの だんを あけようか。',), 2:('つまみが みっつ ある。',),
                   3:('ふたが かたい。おとが しそうだ。',), 5:('もちあげると おとが する。',),
                   6:('とうろうの しんが あった。',), 9:('おおきい かねは おとが ひびく。',),
                   12:('とめぐが とびだしている。',), 13:('びんが おけに あたりそうだ。',), 14:('せんが かたい。おとが しそうだ。',),
                   15:('かけると おとが しそうだ。',), 16:('ねじしきの ふただ。',),
                   17:('ひきずると おとが しそうだ。',),
                   18:('また おとが しそうだ。',), 19:('とびらが きしみそうだ。',)}.get(i,())
        if i in CANCELLABLE_PUZZLES:
            options += (PUZZLE_CANCEL_LABEL,)
            # The keybox has three knobs plus cancel. Its option labels
            # already name the knobs, so use all four rows for choices.
            if i == 2:
                heading = ()
        assert len(heading) + len(options) <= TEXT_LINES
        puzzle_heading_rows.append(len(heading))
        game_text[f'PuzzleChoices{i}'] = heading + tuple(' '+o for o in options)
        game_text[f'PuzzleSolved{i}'] = success
    for name, lines in {**TEXT, **game_text, **tool_rows, **floor_panels}.items():
        if len(lines) > TEXT_LINES:
            raise ValueError(f'{name}: more than {TEXT_LINES} lines')
        mat=[
            [edge(1,1)]+[edge(1,0)]*18+[edge(1,1,right=True)],
            *([[edge(0,1)]+[blank]*18+[edge(0,1,right=True)] for _ in range(TEXT_LINES*2)]),
            [edge(1,1,bottom=True)]+[edge(1,0,bottom=True)]*18+[edge(1,1,bottom=True,right=True,arrow=(name in ('Caught','CaughtNoSave','HubMapFound','KeyBoxKnobs') or name.startswith(('Intro','Ending'))))],
        ]
        for r,line in enumerate(lines):
            i=1
            for ch in unicodedata.normalize('NFD',line):
                if ch in MARKS:
                    mat[r*2+1][i-1]=glyph(MARKS[ch])
                    continue
                if i>18:
                    raise ValueError(f'{name}: line too long: {line}')
                if (name.startswith('FloorName') or name in numbered_subjects) and '0'<=ch<='9':
                    mat[r*2+2][i]=digit_tiles[int(ch)]
                else:
                    mat[r*2+2][i]=blank if ch==' ' else glyph(GLYPHS[ch])
                i+=1
        captions[name]=sum(mat,[])
    def scene_tiles(im):
        return [tile(im.crop((x,y,x+TILE_SIZE,y+TILE_SIZE)).tobytes())
                for y in range(0,im.height,TILE_SIZE) for x in range(0,VIEW_WIDTH,TILE_SIZE)]

    # Only the immediately ahead cell can have a creaky-floor patch.
    # The remaining floor and wall strips share the existing components.
    floor_patch=creaky_floor_patch()
    def render_pose(p,d):
        im=direction_room(p,d) if p in ROOM_SPECS else view(p,d)
        if sight_neighbor(CELLS[p],d) in CREAKY_FLOORS:
            im.paste(floor_patch,(64,40))
        return im
    scenes = [scene_tiles(render_pose(p,d))
              for p in range(len(CELLS)) for d in range(4)]
    # Keep existing special view indices, including capture at base+4.
    # The legacy four slots now hold the hidden view, black, empty
    # hospital and nurse. The doctor stays a separate full view.
    scenes.extend(scene_tiles(im) for im in (closet_dark(),
        Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT),3),hospital_scene('empty'),
        hospital_scene('nurse')))
    # The distant door representation starts at DOOR_FAR_DEPTH.
    # Show individual spirits only through that same distance; unlike
    # walls and distant door silhouettes there is no sprite beyond it.
    from spirit_sprite import spirit_parts, spirit_height
    spirit_range = DOOR_FAR_DEPTH
    spirit_views = [[]]
    for distance in range(1,spirit_range+1):
        height=spirit_height(distance)
        bottom=HORIZON+round(WALL_HALF_HEIGHT/(2*distance+CAMERA_BACK))
        for relative in range(4):
            entries=[(bottom-height+y+16,VIEW_WIDTH//2+x+8,tile(raw),attr)
                     for x,y,raw,attr in spirit_parts(distance,relative)]
            assert 0<len(entries)<=6
            spirit_views.append(entries)
    figure_tiles = {entry[2] for view in spirit_views for entry in view}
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
    noise_notice = [blank]+[glyph(GLYPHS[ch]) if ch != " " else blank for ch in "ものおとを たてた！"]+[blank]
    spotted_notice = [blank]+[glyph(GLYPHS[ch]) if ch != " " else blank for ch in "あくりょうに みつかった！"]+[blank]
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

    arrows=[tile(arrow.tobytes()) for arrow in floor_map_arrows()]
    frame=Image.new('L',(8,8),0)
    pen=ImageDraw.Draw(frame)
    pen.line(((2,5),(2,2),(5,2)),fill=3)
    frame_tile=tile(frame.tobytes())
    captions_used = {cursor,*figure_tiles,*compass,*stamina,*noise_notice,*spotted_notice,*crystal_tiles,*arrows,frame_tile}.union(*map(set, captions.values()))
    captions_used.difference_update(digit_tiles)
    assert len(captions_used)<=128
    freq=Counter(t for scene in scenes if scene is not None for t in set(scene))
    common=sorted(captions_used)
    common.extend(t for t,_ in freq.most_common() if t not in captions_used and t not in digit_slot)
    common=common[:128]
    shared={t:128+i for i,t in enumerate(common)}
    # Do not change the shared palette/tile choices for the normal room views.
    capture_view = len(scenes)
    scenes.append(scene_tiles(spirit_closeup((VIEW_WIDTH, VIEW_HEIGHT))))
    popup_first=len(scenes)
    subject_views = {}
    # Closets retain the directional view; all other examination windows
    # are standalone artworks and can be reused across rooms and headings.
    subject_scene_ids = {tuple(scenes[cell*4+d]):cell*4+d
                         for cell in ROOM_SPECS for d in range(4)}
    for cell in sorted(ROOM_SPECS):
        choices = room_subjects(cell)
        if cell == 4:
            choices += ['match-packet'] # art-only slot, not a menu target
        if choices:
            subject_views[cell] = []
            for subject in choices:
                for facing in range(4):
                    frame=tuple(scene_tiles(subject_scene(cell,subject,facing)))
                    if frame not in subject_scene_ids:
                        subject_scene_ids[frame]=len(scenes)
                        scenes.append(frame)
                    subject_views[cell].append(subject_scene_ids[frame])
    intro_host_popup=subject_views[HUB_HOST][room_subjects(HUB_HOST).index('person:host')*4]
    reserved_view_tiles={}
    numbered_variants={}
    for name,(cell,subject) in numbered_subjects.items():
        local_digits=tuple(d for d in digit_tiles if d in captions[name])
        numbered_caption_slots[name]={d:i for i,d in enumerate(local_digits)}
        start=room_subjects(cell).index(subject)*4
        for slot in range(start,start+4):
            idx=subject_views[cell][slot]
            if idx in reserved_view_tiles and reserved_view_tiles[idx]!=local_digits:
                # A visually identical guest portrait may accompany a different
                # set of room numbers. Keep a separate tile bank for that text.
                key=(idx,local_digits)
                if key not in numbered_variants:
                    numbered_variants[key]=len(scenes)
                    scenes.append(scenes[idx])
                idx=numbered_variants[key]
                subject_views[cell][slot]=idx
            reserved_view_tiles[idx]=local_digits
    rite_placed_views = []
    for facing in range(4):
        rite_placed_views.append(len(scenes))
        scenes.append(scene_tiles(subject_scene(98,'ritual-placed',facing)))
    popup_end=len(scenes)
    assert popup_first>>8 == (popup_end-1)>>8
    hidden_views = {}
    hidden_pairs = {}
    for cell in sorted(CLOSETS):
        frames = tuple(tuple(scene_tiles(closet_inside(cell, occupied=occupied)))
                       for occupied in (False,True))
        if frames not in hidden_pairs:
            hidden_pairs[frames] = len(scenes)
            scenes.extend(frames)
        hidden_views[cell] = hidden_pairs[frames]
    doctor_view=len(scenes)
    scenes.append(scene_tiles(hospital_scene()))
    lantern_ending_view=len(scenes)
    scenes.append(scene_tiles(hospital_scene('lantern')))
    title_view=len(scenes)
    scenes.append(scene_tiles(title_scene()))
    title_credit_tiles=scene_tiles(title_credit_row())
    title_credit_private=tuple(dict.fromkeys(t for t in title_credit_tiles if t not in shared))
    reserved_view_tiles[title_view]=title_credit_private
    title_credit_slots={**shared,**{t:i for i,t in enumerate(title_credit_private)}}
    floor_view_bases=[]
    for region in range(len(FLOOR_MAP_TITLES)):
        floor_view_bases.append(len(scenes))
        _,(w,h,*_)=floor_map_layout(region)
        for x,y in floor_map_windows(w,h):
            scene=scene_tiles(floor_map_art(region,x,y))
            # The title replaces these tiles before the background is displayed.
            scene[:10]=digit_tiles
            scenes.append(scene)
    pixels=list(tw)

    def encode(indices):
        return [sum(((px>>b)&1) << (7-j) for j,px in enumerate(pixels[t][r:r+8]))
                for t in indices for r in range(0,64,8) for b in range(2)]
    def db(values):
        return '\n'.join('    db '+','.join(f'${x:02x}' for x in values[k:k+20]) for k in range(0,len(values),20))
    def dw(values):
        return '\n'.join('    dw '+','.join(values[k:k+10]) for k in range(0,len(values),10))
    # Photographic details can produce more than the 128 available DMG
    # view tiles. Globally alias only tiles with identical black ink
    # masks, selecting the smallest tone difference among co-visible
    # tiles. Since replacements are global, each projected component
    # still has a single runtime representation, independent of pose.
    aliases={}
    masks={t:bytes(v==3 for v in px) for t,px in enumerate(pixels)}
    def resolve(t):
        while t in aliases:t=aliases[t]
        return t
    def reduce_photo(indices,limit):
        refs=Counter(resolve(t) for t in indices)
        while len(set(refs)-shared.keys())>limit:
            candidates=[]
            bymask={}
            for t in refs:bymask.setdefault(masks[t],[]).append(t)
            for group in bymask.values():
                if len(group)<2:continue
                for src in group:
                    if src in shared:continue
                    for dst in group:
                        if src==dst:continue
                        cost=sum((a-b)**2 for a,b in zip(pixels[src],pixels[dst]))*refs[src]
                        candidates.append((cost,src,dst))
            if not candidates:
                raise ValueError(f'Photo tiles cannot fit limit {limit}: {len(refs)}')
            _,src,dst=min(candidates)
            aliases[src]=dst;refs[dst]+=refs.pop(src)
    for idx in range(len(CELLS)*4):
        reduce_photo(scenes[idx],128)
        if idx//4 in ROOM_SPECS:
            reduce_photo([t for i,t in enumerate(scenes[idx]) if outside_popup(i)],85)
    for idx in range(len(CELLS)*4):
        scenes[idx]=[resolve(t) for t in scenes[idx]]
    print('Photo same-outline tile aliases',len(aliases),flush=True)
    # Count each actual popup art allocation (including locally reserved
    # number glyphs). The old blanket reservation of 48 unique slots was
    # overly conservative: repeated background/frame tiles are shared.
    room_popup_counts={}
    room_popup_candidates={}
    popup_limits={}
    for cell,views in subject_views.items():
        for facing in range(4):
            candidates=[idx for idx in views[facing::4] if popup_first<=idx<popup_end]
            if cell==HUB_START:candidates.append(intro_host_popup)
            if cell==98:candidates.append(rite_placed_views[facing])
            room_popup_candidates[cell,facing]=candidates
            outside=len({t for i,t in enumerate(scenes[cell*4+facing]) if outside_popup(i)}-shared.keys())
            for idx in candidates:popup_limits[idx]=min(popup_limits.get(idx,128),128-outside)
    # Reduce only the independent close-up's redundant similar tone
    # tiles when the underlying room requires more private slots.
    # The existing ink-mask-preserving algorithm never moves outlines.
    for idx,limit in popup_limits.items():
        reserve=len(reserved_view_tiles.get(idx,()))
        size=len(set(scenes[idx])-shared.keys())
        if size+reserve>limit:
            original=scenes[idx]
            try:
                scenes[idx]=limit_local_tiles(original,shared,pixels,limit=limit-reserve)
            except ValueError:
                # In rare crowded rooms, the popup may have too many
                # distinct ink patterns. Keep the exact same 8x6 frame
                # and center the same original photo at a slightly lower
                # scale, rather than removing its dark detail or a wall.
                image=Image.new('L',(VIEW_WIDTH,VIEW_HEIGHT))
                for i,t in enumerate(original):
                    image.paste(Image.frombytes('L',(8,8),pixels[t]),(i%20*8,i//20*8))
                x0,y0,x1,y1=INSPECTION_INNER
                box=(x0,y0,x1+1,y1+1)
                art=image.crop(box)
                for shrink in range(2,17,2):
                    candidate=image.copy()
                    ImageDraw.Draw(candidate).rectangle(INSPECTION_INNER,fill=0)
                    w=max(1,art.width-shrink);h=max(1,round(art.height*w/art.width))
                    scaled=art.resize((w,h),Image.Resampling.NEAREST)
                    candidate.paste(scaled,(x0+(art.width-w)//2,y0+(art.height-h)//2))
                    candidate_tiles=scene_tiles(candidate)
                    pixels=list(tw)
                    try:
                        scenes[idx]=limit_local_tiles(candidate_tiles,shared,pixels,limit=limit-reserve)
                        print('popup scale adjustment',idx,art.width,'->',w,'limit',limit)
                        break
                    except ValueError:
                        continue
                else:
                    raise ValueError(f'Popup {idx}: cannot fit {limit} private slots')
            print('popup tile optimization',idx,size,'->',len(set(scenes[idx])-shared.keys()),'limit',limit)

    for pose,candidates in room_popup_candidates.items():
        room_popup_counts[pose]=max((len(set(scenes[idx])-shared.keys())+
            len(reserved_view_tiles.get(idx,())) for idx in candidates),default=0)
    from runtime_projection import projection_data,surface_style
    reference_scenes=[bytes(encode(scenes[idx])) for idx in range(len(CELLS)*4)]
    wall_kinds,cell_geometry,far_kinds,corridor_groups,runtime_tiles = projection_data(globals(),{bytes(encode([t])):shared[t] for t in common},room_popup_counts,reference_scenes)
    # Reference tiles live only in host test output, never in the ROM.
    reference=out.parent/'runtime-reference.bin'
    reference.parent.mkdir(parents=True,exist_ok=True)
    with reference.open('wb') as ref:
        for raw in reference_scenes:
            ref.write(raw)
    # Pose IDs remain stable, but no ordinary full camera view is stored.
    for idx in range(len(CELLS)*4):
        scenes[idx]=[blank]*160
    parts=['; Generated. Do not edit.',
           f'ASSERT DEMO_CELL_COUNT == {LOCAL_CELL_COUNT}',
           f'DEF DEMO_BASE_VIEW_COUNT EQU {len(CELLS)*4}',
           f'ASSERT DEMO_ROW_WIDTH == {VIEW_WIDTH//TILE_SIZE}',
           f'ASSERT DEMO_VIEW_ROWS == {VIEW_HEIGHT//TILE_SIZE}',
           f'ASSERT DEMO_TEXT_ROWS == {TEXT_LINES*2+2}',
           f'DEF DEMO_CAPTURE_VIEW EQU {capture_view}',
           f'DEF DEMO_POPUP_FIRST EQU {popup_first}',
           f'DEF DEMO_INTRO_HOST_POPUP EQU {intro_host_popup}',
           f'DEF DEMO_POPUP_END EQU {popup_end}',
           f'DEF DEMO_POPUP_X EQU {POPUP_X}',
           f'DEF DEMO_POPUP_Y EQU {POPUP_Y}',
           f'DEF DEMO_POPUP_W EQU {POPUP_W}',
           f'DEF DEMO_POPUP_H EQU {POPUP_H}',
           f'DEF DEMO_TITLE_VIEW EQU {title_view}',
           f'DEF DEMO_DOCTOR_VIEW EQU {doctor_view}',
           f'DEF DEMO_LANTERN_ENDING_VIEW EQU {lantern_ending_view}',
           f'DEF DEMO_FLOOR_COLS EQU {FLOOR_COLS}',
           f'DEF DEMO_FLOOR_ROWS EQU {FLOOR_ROWS}',
           f'DEF DEMO_SPIRIT_RANGE EQU {spirit_range}',
           'SECTION "Shared artwork", ROMX',
           'DemoCommon:',db(encode(common)),'DemoCommonEnd:',
           'SECTION "Prototype panels", ROMX, BANK[1]',
           f'DEF DEMO_MENU_CURSOR EQU ${shared[cursor]:02x}',
           f'DEF DEMO_TRANSPARENT_TILE EQU ${shared[blank]:02x}']
    cols = VIEW_WIDTH//TILE_SIZE
    # Text codes are glyph indices, including local decimal digits where
    # required. A combining dakuten precedes its base glyph. Trim trailing
    # spaces; $7f terminates a line and cannot collide with a glyph index.
    def text_line(data,slots):
        upper,lower = data[:cols],data[cols:]
        end = max((i for i in range(1,cols-1)
                   if upper[i]!=blank or lower[i]!=blank),default=0)
        result=[]
        for i in range(1,end+1):
            if upper[i]!=blank:
                result.append(slots[upper[i]])
            result.append(slots[lower[i]])
        return result+[0x7f]
    def text_panel(name,slots):
        data=captions[name]
        return [int(name in ('Caught','CaughtNoSave','HubMapFound','KeyBoxKnobs') or name.startswith(('Intro','Ending')))]+[
            b for i in range(TEXT_LINES) for b in
            text_line(data[(1+2*i)*cols:(3+2*i)*cols],slots)]
    mark1,mark2 = [shared[glyph(MARKS[ch])] for ch in ('\u3099','\u309a')]
    arrowcorner = shared[captions['Caught'][-1]]
    parts += [f'DEF DEMO_TEXT_DAKUTEN EQU {mark1}',
              f'DEF DEMO_TEXT_HANDAKUTEN EQU {mark2}',
              f'DEF DEMO_TEXT_ARROW_CORNER EQU {arrowcorner}',
              'DemoTextCodeConstants:',db([mark1,mark2,arrowcorner,shared[blank]]),
              'DemoTextFrame:',db([shared[k] for k in captions['ItemSelect']]),
              'DemoTitleCreditRow:',db([title_credit_slots[t] for t in title_credit_tiles])]
    room_target_panels = {"MatchKeyCloset","BottleCloset","LanternCheckCloset","FinalPrepCloset","GuestCloset","ItemKey"}
    for name,data in captions.items():
        if not name.startswith('Arrival') and name != 'SpottedWarning' and name not in room_target_panels and name not in game_text and name not in tool_rows and name not in floor_panels:
            parts += [f'DemoText{name}:',db(text_panel(name,{**shared,**numbered_caption_slots.get(name,{})}))]
    cols = VIEW_WIDTH//TILE_SIZE
    parts += [f'DEF DEMO_SPOTTED_NOTICE_WIDTH EQU {len(spotted_notice)}',
              'DemoSpottedNotice:',db([shared[k] for k in spotted_notice]), 'DemoSpottedNoticeEnd:',
              f'DEF DEMO_NOISE_NOTICE_WIDTH EQU {len(noise_notice)}',
              'DemoNoiseNotice:',db([shared[k] for k in noise_notice]), 'DemoNoiseNoticeEnd:',
              f'ASSERT TOOL_COUNT == {len(TOOL_LABELS)}','DemoToolRows:',
              dw([f'DemoToolCode{i}' for i in range(len(TOOL_LABELS))])]
    for i,name in enumerate(tool_rows):
        parts += [f'DemoToolCode{i}:',db(text_line(captions[name][cols:3*cols],shared))]
    parts += ['INCLUDE "text-bank.inc"']
    parts += ['SECTION "Arrival captions", ROMX, BANK[2]']
    for name in sorted(room_target_panels):
        parts += [f'DemoText{name}:',db(text_panel(name,shared))]
    # Multiple corridor cells share the same arrival caption.
    arrivals={}
    for name,data in captions.items():
        if name.startswith('Arrival'):
            arrivals.setdefault(tuple(text_panel(name,shared)),[]).append(f'DemoText{name}:')
    for data,labels in arrivals.items():
        parts.extend([*labels,db(data)])
    counts=[]
    outside_counts=[]
    scene_names = []
    # Several different rooms can share a photo, fixtures, and orientation.
    # Give identical frames aliases instead of storing their tile bytes twice.
    # Keep the numeric pose indices (and labels) stable for runtime tests.
    view_data = {}
    for idx,scene in enumerate(scenes):
        if scene is None:
            scene_names.append(scene_names[idx-idx%4])
            counts.append(counts[idx-idx%4])
            outside_counts.append(outside_counts[idx-idx%4])
            continue
        scene_names.append(f'DemoView{idx}')
        try:
            reserved=reserved_view_tiles.get(idx,())
            scene=limit_local_tiles(scene,shared,pixels,limit=128-len(reserved))
        except ValueError as error:
            raise ValueError(f"View {idx}: {error}") from error
        local=sorted(set(scene)-shared.keys())
        outside=0
        if idx<len(CELLS)*4+4:
            # Give visible base tiles low contiguous IDs. Tiles covered by
            # the window may be replaced in-place; the original view is
            # unchanged when used without an inspection.
            visible={t for i,t in enumerate(scene) if outside_popup(i)}-shared.keys()
            local=sorted(visible)+[t for t in local if t not in visible]
            outside=len(visible)
        outside_counts.append(outside)
        if idx>=floor_view_bases[0]:
            assert set(digit_tiles).issubset(local)
            local=digit_tiles+[t for t in local if t not in digit_slot]
        if reserved:
            local=list(reserved)+[t for t in local if t not in reserved]
        assert len(local)<=128,(idx,len(local))
        counts.append(len(local))
        # Include tile order in deduplication, since base and popup art have
        # different private-slot assignment requirements.
        view_data.setdefault((tuple(scene),reserved,tuple(local)), (idx, local, []))[2].append(f'DemoView{idx}:')
    for cell,views in subject_views.items():
        for slot,idx in enumerate(views):
            if popup_first<=idx<popup_end:
                assert outside_counts[cell*4+slot%4]+counts[idx]<=128,(cell,slot,idx)
    for facing,idx in enumerate(rite_placed_views):
        assert outside_counts[98*4+facing]+counts[idx]<=128
    # Subjects are composed over multiple real room headings. Hundreds
    # of their private tiles also occur in the normal room/corridor
    # views. Store popular tiles once in a cross-bank dictionary rather
    # than inflating the MBC5 cartridge or changing the artwork.
    private_freq=Counter(t for _,local,_ in view_data.values() for t in local)
    encoded={t:encode([t]) for t in private_freq}
    dictionary=sorted(t for t,n in private_freq.items() if n>=4)
    dictionary_ids={t:i for i,t in enumerate(dictionary)}
    for i,t in enumerate(dictionary):
        if i%512==0:
            parts += [f'SECTION "Private tile dictionary {i//512}", ROMX']
        parts += [f'DemoDictTile{i}:',db(encoded[t])]
    def compress_view(local):
        out=[]
        pending=[]
        def flush():
            if pending:
                out.extend(compress_tiles(pending)[:-1])
                pending.clear()
        for tile_id in local:
            if tile_id in dictionary_ids:
                flush()
                label=f'DemoDictTile{dictionary_ids[tile_id]}'
                out.extend((127,f'BANK({label})',f'LOW({label})',f'HIGH({label})'))
            else:
                pending.extend(encoded[tile_id])
        flush()
        out.append(0)
        return out
    def stream_db(values):
        return '\n'.join('    db '+','.join(f'${x:02x}' if isinstance(x,int) else x
                                        for x in values[k:k+20])
                         for k in range(0,len(values),20))
    for (scene,_,_order), (idx, local, labels) in view_data.items():
        owners={**shared, **{t:i for i,t in enumerate(local)}}
        parts += [f'SECTION "View {idx}", ROMX',*labels,
                  db([owners[k] for k in scene]),stream_db(compress_view(local))]
    parts += ['SECTION "Floor map data", ROMX', 'DemoFloorDescriptions:',
              db([v for r in range(5) for v in floor_map_layout(r)[1]]),
              'DemoFloorViewBases:',dw([str(n) for n in floor_view_bases]),
              'DemoFloorArrows:',db([shared[t] for t in arrows]),
              f'DEF DEMO_FLOOR_CURSOR EQU ${shared[frame_tile]:02x}',
              'DemoFloorTitles:',dw([f'FloorTitle{i}' for i in range(5)]),
              'DemoFloorPositions:',dw([f'FloorPos{i}' for i in range(5)]),
              'DemoFloorCells:',dw([f'FloorCells{i}' for i in range(5)]),
              'DemoFloorNames:',dw([f'FloorName{i}' for i in range(len(floor_labels))])]
    for region in range(5):
        coords,(w,h,_,_,_)=floor_map_layout(region)
        grid=[0]*(w*h)
        for c,(x,y) in coords.items():
            grid[y*w+x]=floor_name_ids[floor_names[c]]
        parts.extend([f'FloorCells{region}:',db(grid),f'FloorPos{region}:',
                      db([v for c in LOCAL_TO_GLOBAL[region] for v in coords.get(c,(0,0))])])
    for name in floor_panels:
        aliases = [f'FloorTest{tag}:' for cell,tag in ((HUB_START,'HubStart'),(0,'FirstGuest'))
                   if name==f'FloorName{floor_name_ids[floor_names[cell]]}']
        # These two text rows are used without the normal dialogue frame.
        panel=captions[name][cols:3*cols]
        for row in (0,cols):
            panel[row]=panel[row+cols-1]=blank
        parts.extend([*aliases,f'{name}:',db(text_line(panel,{**shared,**digit_slot}))])
    parts.append('INCLUDE "floor-map.inc"')
    print(f'{len(dictionary)} reused private tiles stored once')
    # The view metadata is banked: expanded maps have far more than
    # 1,000 views. The loader reads all three fields before switching to
    # the view's art bank.
    parts += ['SECTION "View metadata", ROMX',
              'DemoViewBanks:', '    db '+','.join(f'BANK({name})' for name in scene_names),
              'DemoViews:',dw(scene_names),'DemoViewCounts:',db(counts),'DemoViewOutsideCounts:',db(outside_counts[:len(CELLS)*4]),
              'SECTION "Prototype map common", ROM0',
              'DemoSpiritSprites:',db([n for view in spirit_views
                  for n in [*(n for y,x,t,attr in view for n in (y,x,shared[t],attr)),
                            *([0]*(4*(6-len(view))))]]),
              'DemoCompass:',db([shared[t] for t in compass]),
              'DemoRegionTurns:',db(REGION_TURNS),
              'DemoCrystalTiles:',db([shared[t] for t in crystal_tiles]),
              'DemoCrystalMasks:',db(crystal_masks),
              'ASSERT STAMINA_MAX == 10 && STAMINA_HUD_WIDTH == 11',
              'DemoStaminaRows:', db([shared[t] for amount in range(11)
                 for t in stamina_label + [stamina_cells[max(0,min(2,amount-i*2))] for i in range(5)]]),
              'DemoRitePlacedView:',dw([str(rite_placed_views[0])]),
              *[line for c,indices in subject_views.items() for line in
                 (f'RoomSubject{c}:', dw([str(indices[i] if popup_first<=indices[i]<popup_end else 0) for i in range(0,len(indices),4)]))],
              'DemoSpawns:',db([255 if c==255 else local_id(c) for c in SPAWNS]),
              f'ASSERT HUB_START == {HUB_START} && HUB_HOST == {HUB_HOST}',
              'DemoGateRecords:',db([value for dst,face,mask in PORTALS.values()
                                     for value in (local_id(dst),face^2,mask,REGIONS[dst])]),
              'MapBankTable:','    db '+','.join(f'BANK(MapData{r})' for r in range(5)),
              'MapAddressTable:',dw([f'MapData{r}' for r in range(5)]),
              'SearchBankTable:','    db '+','.join(f'BANK(DemoSearchLists{r})' for r in range(5)),
              'SearchAddressTable:',dw([f'DemoSearchLists{r}' for r in range(5)]),
              'DemoGlobalCellCount:',dw([str(len(CELLS))]),
              'DemoGlobalRegions:',db(REGIONS),
              'DemoGlobalToLocal:',db([local_id(c) for c in range(len(CELLS))]),
              'DemoGlobalXY:',db([v+1 for point in CELLS for v in point]),
              'DemoRoomCount:',db([len(ROOM_TARGETS)])]
    # Compact per-map overlay: one contiguous block of WRAM, loaded only
    # during a chapter transition. The legacy IDs are preserved within
    # their original chapter, while new local IDs can repeat across maps.
    gate_ids={p:i for i,p in enumerate(PORTALS)}
    arrays=[('MapNeighbors',4*LOCAL_CELL_COUNT),('MapSightNeighbors',4*LOCAL_CELL_COUNT),('MapGateIndex',4*LOCAL_CELL_COUNT),
            ('MapRoomExits',LOCAL_CELL_COUNT),('MapClosetFacing',LOCAL_CELL_COUNT),('MapLocationTargets',LOCAL_CELL_COUNT),
            ('MapResidentBanks',LOCAL_CELL_COUNT),('MapResidentPanels',2*LOCAL_CELL_COUNT),
            ('MapArrivalPanels',2*LOCAL_CELL_COUNT),('MapCrystalXY',2*LOCAL_CELL_COUNT),('MapHiddenViews',2*LOCAL_CELL_COUNT),
            ('MapRoomSubjectViews',2*LOCAL_CELL_COUNT),('MapGlobalId',2*LOCAL_CELL_COUNT),('MapPatrolCount',1),('MapPatrolList',24),('MapRoomDoorSound',LOCAL_CELL_COUNT),('MapViewStyle',LOCAL_CELL_COUNT)]
    parts+=['SECTION "Active chapter map", WRAMX[$d000], BANK[1]', 'MapOverlay:']
    for name,n in arrays: parts += [f'{name}: ds {n}']
    parts += ['MapOverlayEnd:', 'ASSERT MapOverlayEnd-MapOverlay <= $0f00',
              'DEF DEMO_WALL_KIND_BYTES EQU 208',
              'SECTION "Runtime wall material map", WRAM0[$c710]',
              'MapWallKinds: ds DEMO_WALL_KIND_BYTES']
    door_sounds={'wooddoor':2,'fusuma':3,'lock-slider':4}
    def room_sound(c): return door_sounds[ROOM_SPECS[c][1]] if c in ROOM_SPECS else 5 if c in CREAKY_FLOORS else 0
    def actual(c): return c!=NO_CELL
    def nbr(c,d): return local_id(neighbor(CELLS[c],d)) if actual(c) else 255
    def sight(c,d): return local_id(sight_neighbor(CELLS[c],d)) if actual(c) else 255
    def room_exit(c): return next((d for d in range(4) if neighbor(CELLS[c],d)!=NO_CELL),255) if c in ROOM_SPECS else 255
    def target(c): return f'MENU_INSPECT_{c}' if c in ROOM_TARGETS else 'MENU_EMPTY'
    def dbexpr(values):
        return '\n'.join('    db '+','.join(values[k:k+20]) for k in range(0,len(values),20))
    for r,cells in enumerate(LOCAL_TO_GLOBAL):
        # Patrol destinations are rooms only. Corridors remain available as
        # route tiles; refuge locks are checked dynamically by the ROM.
        candidates=[i for i,c in enumerate(cells) if c in ROOM_SPECS]
        assert len(candidates)<=24 and max(candidates)<LOCAL_CELL_COUNT
        for c in REGION_CELLS[r]:
            for d in range(4):
                n=neighbor(CELLS[c],d)
                assert n==NO_CELL or neighbor(CELLS[n],d^2)==c
        assert all(c==NO_CELL or any(neighbor(CELLS[c],d)!=NO_CELL for d in range(4)) for c in cells)
        parts += [f'SECTION "Chapter map {r}", ROMX',f'MapData{r}:',
                  db([nbr(c,d) for c in cells for d in range(4)]),
                  db([sight(c,d) for c in cells for d in range(4)]),
                  db([gate_ids.get((c,d),255) for c in cells for d in range(4)]),
                  db([room_exit(c) for c in cells]),
                  db([CLOSETS[c]^2 if c in CLOSETS else 255 for c in cells]),
                  dbexpr([target(c) for c in cells]),
                  dbexpr([f'BANK(DemoText{RESIDENTS[c][0]})' if c in RESIDENTS else '0' for c in cells]),
                  dw([f'DemoText{RESIDENTS[c][0]}' if c in RESIDENTS else '0' for c in cells]),
                  dw([f'DemoTextArrival{c}' if actual(c) else 'DemoTextIdle' for c in cells]),
                  db([v+1 for c in cells for v in (CELLS[c] if actual(c) else (0,0))]),
                  dw([str(hidden_views.get(c,len(CELLS)*4)) for c in cells]),
                  dw([f'RoomSubject{c}' if c in subject_views else '0' for c in cells]),
                  dw([str(c) for c in cells]),
                  db([len(candidates),*candidates,*([255]*(24-len(candidates)))]),
                  db([room_sound(c) for c in cells]),
                  db([surface_style(globals(),c) if actual(c) else 0 for c in cells]),
                  f'ASSERT @ - MapData{r} == MapOverlayEnd-MapOverlay',
                  db([wall_kinds.get((c,d),0)|(wall_kinds.get((c,d+1),0)<<4) for c in cells[:104] for d in (0,2)])]
        parts += [f'SECTION "Ghost search {r}", ROMX',f'DemoSearchLists{r}:',
                  dw([f'DemoSearch{c}' if actual(c) else f'DemoNoSearch{r}' for c in cells]),
                  f'DemoNoSearch{r}:',db([0])]
        for c in REGION_CELLS[r]:
            checks=search_candidates(c)
            parts += [f'ASSERT GHOST_SEARCH_CAPACITY >= {len(checks)}']
            parts += [f'DemoSearch{c}:', db([len(checks),*[local_id(i) for i in checks]])]
    # Read-only baseline metadata for regression fixtures (the original
    # 104 cells), distinct from the authoritative runtime overlay data.
    base=list(range(BASE_CELL_COUNT))
    parts+=['SECTION "Regression map metadata", ROMX',
            'DemoNeighbors:',db([n if (n:=neighbor(CELLS[c],d))<BASE_CELL_COUNT else 255 for c in base for d in range(4)]),
            'DemoSightNeighbors:',db([n if (n:=sight_neighbor(CELLS[c],d))<BASE_CELL_COUNT else 255 for c in base for d in range(4)]),
            'DemoCrystalXY:',db([v+1 for c in base for v in CELLS[c]]),
            'DemoRegions:',db(REGIONS[:BASE_CELL_COUNT]),
            'DemoRoomExits:',db([room_exit(c) for c in base]),
            'DemoClosetFacing:',db([CLOSETS[c]^2 if c in CLOSETS else 255 for c in base]),
            'DemoHiddenViews:',dw([str(hidden_views.get(c,len(CELLS)*4)) for c in base]),
            'DemoRoomSubjectViews:',dw([f'RoomSubject{c}' if c in subject_views else '0' for c in base]),
            'LocationTargets:',dbexpr([target(c) for c in base])]
    # Menus share the regular four-line caption layout. Each label records
    # its own ROM bank; all input callbacks are in fixed ROM.
    parts += ['SECTION "Room and puzzle commands", ROM0', 'ExtraMenuDefinitions:']
    index = 37
    # Multiple rooms can use the exact same target labels, handlers and
    # object art. Share their fixed-bank command record; the current
    # location still selects its own scene and resident/subject table.
    menu_ids = {}
    for c, targets in sorted(ROOM_TARGETS.items()):
        if targets in menu_ids:
            parts += [f'DEF MENU_INSPECT_{c} EQU {menu_ids[targets]}']
            continue
        menu_ids[targets] = index
        parts += [f'DEF MENU_INSPECT_{c} EQU {index}',
                  f'    menu_record DemoTextInspect{c}, 4, '+', '.join(
                      ('Hint'+action if action in CLUES else action) for _,action,_ in targets)]
        index += 1
    parts += [f'DEF MENU_REFUGE_DOOR EQU {index}',
              '    menu_record DemoTextRefugeDoor, 1, HintRefugeLocked, 0, 0',
              f'DEF MENU_DIARY EQU {index+1}',
              '    menu_record DemoTextDiary, 2, SaveDiary, CancelDiary, 0',
              f'DEF MENU_PUZZLE_START EQU {index+2}']
    for i,(_,options,_,_) in enumerate(PUZZLES):
        actions = [f'PuzzleChoice{j}' for j in range(len(options))]
        if i in CANCELLABLE_PUZZLES:
            actions.append('PuzzleCancel')
        assert len(actions) <= 4
        parts += [f'    menu_record DemoTextPuzzleChoices{i}, {len(actions)}, '+', '.join(actions+['0']*(4-len(actions)))]
    # Residents take their banked text from MapResidentPanels directly.
    # Retired puzzle hints have no callable handler. Keep their text for
    # existing data tests, but do not consume fixed ROM for dead wrappers.
    direct_resident_panels={panel for panel,_ in RESIDENTS.values()}
    dormant_hints={'CatchClue','VentClue','LidClue','DrawerClue','CordClue','FillClue',
                   'GuestAnnexRoute','KitchenAnnexRoute','OldAnnexRoute','FinalAnnexRoute',
                   'AnnexClosetClue','LoreHostDuty',
                   'StoreKeyReady','CaughtNoSave','Title','TitleNoSave','Diary',
                   'BottleRinsed','GuestBox','NeedCord','HubLedger','RefugeDoor',
                   'DrawerKeyFound','ShutterKeyFound','BottleCabinetKeyFound','RefugeLocked'}
    room_actions={action for targets in ROOM_TARGETS.values() for _,action,_ in targets}
    for key in CLUES:
        if key not in room_actions and (key in dormant_hints or
            key in direct_resident_panels and not key.startswith('ExchangeAsk')):
            continue
        parts += [f'Hint{key}:',f'    ld hl,DemoText{key}',f'    ld b,BANK(DemoText{key})','    jp ShowBankedHint']
    for i,(_,_,_,_,reward_addr,reward_bit) in enumerate(EXCHANGES):
        byte,bit=divmod(i,8)
        parts += [f'ExchangePickup{i}:',f'    ld hl,wExchangeDone+{byte}',f'    bit {bit},[hl]',f'    jp nz,HintExchangeEmpty{i}',
                  f'    ld hl,wExchangeHeld+{byte}',f'    bit {bit},[hl]',f'    jp nz,HintExchangeEmpty{i}',
                  f'    set {bit},[hl]',f'    jp HintExchangeFound{i}',
                  f'ExchangeGuest{i}:',f'    ld hl,wExchangeDone+{byte}',f'    bit {bit},[hl]',f'    jp nz,HintExchangeDone{i}',f'    jp HintExchangeAsk{i}',
                  f'ExchangeGive{i}:',f'    ld hl,wExchangeDone+{byte}',f'    bit {bit},[hl]',f'    jp nz,HintExchangeDone{i}',
                  f'    ld hl,wExchangeHeld+{byte}',f'    bit {bit},[hl]','    jp z,HintWrongTool',f'    res {bit},[hl]',
                  f'    ld hl,wExchangeDone+{byte}',f'    set {bit},[hl]',f'    ld hl,{reward_addr}',f'    set {reward_bit},[hl]',f'    jp HintExchangeThanks{i}']
    parts += ['DemoRefugeCells:',db([local_id(room) for room in (*LOCKED_REFUGES, *ADDITIONAL_LOCKED_REFUGES)])]
    for i in range(len(NEW_REWARDS)+1): # third essential key is appended to preserve tool IDs
        parts += [f'ExchangeUnlock{i}:','    ld hl,wExchangeRewards',f'    bit {i},[hl]','    jp z,HintWrongTool',f'    res {i},[hl]',
                  '    ld hl,wExchangeUnlocked',f'    set {i},[hl]',f'    jp HintExchangeUnlocked{i}']
    for i in range(len(PUZZLES)):
        parts += [f'Puzzle{i}:']
        prereq = {0:(12,'NeedCatch'),1:(0,'NeedTag'),2:(1,'NeedCover'),8:(7,'NeedAir'),11:(10,'NeedStand')}
        if i in prereq:
            other, hint = prereq[i]
            parts += [f'    ld a,[wPuzzleBits+{other//8}]', f'    bit {other%8},a',f'    jp z,Hint{hint}']
        gate={7:1}.get(i)
        if gate is not None:
            hint=('NeedDrawerKey','NeedShutterKey')[gate]
            parts += ['    ld a,[wExchangeUnlocked]',f'    bit {gate},a',f'    jp z,Hint{hint}']
        if i == 13:
            parts += ['    ld a,[wBottle]', '    and a', '    jp z,HintMissingBottle']
        parts += [f'    ld a,{i}','    jp OpenPuzzle']
    parts += ['PuzzleHeadingRows:',db(puzzle_heading_rows), 'PuzzleTrials:']
    for i,(_,options,sequence,_) in enumerate(PUZZLES):
        # Fixed size: three steps, then the terminator. Steps are choice indices.
        assert len(sequence) <= 3
        parts += [db([*sequence,*([255]*(4-len(sequence)))])]
    parts += ['PuzzleSuccess:']
    for i in range(len(PUZZLES)):
        parts += [f'    db BANK(DemoTextPuzzleSolved{i})',f'    dw DemoTextPuzzleSolved{i}']
    for i,(name,_) in enumerate(game_text.items()):
        if i%70 == 0:
            parts += [f'SECTION "Room and puzzle captions {i//70}", ROMX']
        glyph_slots={**shared,**numbered_caption_slots.get(name,{})}
        parts += [f'DemoText{name}:',db(text_panel(name,glyph_slots))]
    # Each key picks a reusable column of tile IDs. Identical columns are
    # stored once even if several different wall interval combinations produce them.
    runtime_columns={}
    for group in corridor_groups:
        for tiles in group.values():runtime_columns.setdefault(tuple(tiles),len(runtime_columns))
    parts += ['SECTION "Runtime projection pointers", ROM0']
    for title,labels in (('DemoGroupPtrs',[f'RuntimeGroup{i}' for i in range(20)]),):
        parts += [title+':']
        for label in labels:parts += [f'    db BANK({label})',f'    dw {label}']
    parts += ['DemoRuntimeTileBanks:',dbexpr([f'BANK(RuntimeTiles{i})' for i in range((len(runtime_tiles)+511)//512)]),
              'DemoRuntimeTileBases:',dw([f'RuntimeTiles{i}' for i in range((len(runtime_tiles)+511)//512)])]
    parts += ['DemoColumnBanks:',dbexpr([f'BANK(RuntimeColumns{i})' for i in range((len(runtime_columns)+511)//512)]),
              'DemoColumnBases:',dw([f'RuntimeColumns{i}' for i in range((len(runtime_columns)+511)//512)])]
    parts += ['SECTION "Cell projection geometry", ROM0','DemoCellGeometry:',db([x for row in cell_geometry for x in row]), 'DemoFarDoorKinds:',db(far_kinds)]
    def tilewords(ids):
        return [v for n in ids for v in (n&255,n>>8)]
    for i,data in enumerate(corridor_groups):
        # Four-bit bucket directory: no long linear scans of the center strips.
        items=sorted(data.items())
        bounds=[sum(k[0] < b*16 for k,_ in items) for b in range(17)]
        vals=list(bounds)
        for key,tiles in items:
            col=runtime_columns[tuple(tiles)]
            vals.extend((*key,col&255,col>>8))
        parts += [f'SECTION "Projected column {i}", ROMX',f'RuntimeGroup{i}:',db(vals)]
    columns=list(runtime_columns)
    for i in range(0,len(columns),512):
        parts += [f'SECTION "Reusable projected columns {i//512}", ROMX',f'RuntimeColumns{i//512}:',db([v for col in columns[i:i+512] for v in tilewords(col)])]
    print("Reusable corridor columns",len(columns))
    for i in range(0,len(runtime_tiles),512):
        parts += [f'SECTION "Runtime projected art {i//512}", ROMX',f'RuntimeTiles{i//512}:',
                  db([v for t in runtime_tiles[i:i+512] for v in t])]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(parts)+'\n')
    print(f'{len(common)} shared tiles and up to {max(counts)} per view; {len(scenes)} views, {len(captions)} panels')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    generate(parser.parse_args().output)
