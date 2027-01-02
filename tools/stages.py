"""Layout, portals and writing for the hub-and-chapter playtest."""
# Keep plot and test room IDs stable; layout is generated from three walkable wings.
# North is -Y. Inner courtyards are not walkable. Intermediate cells are real
# steps, not room-to-room shortcuts.
ANCHORS = [
    (0,5),(1,5),(1,4),(0,-1),(4,1),(4,-1),
    (7,5),(8,2),(13,3),(9,1),(11,5),
    (14,-1),(16,0),(20,3),(15,3),(17,3),(19,5),(14,4),
]
# Each room has one explicit doorway; other adjacent tiles are solid walls.
# Kind denotes the partition, not a command or a hiding spot.
ROOM_SPECS = {
    0: ((0,4),'fusuma'), 1: ((1,4),'wooddoor'), 3: ((0,0),'wooddoor'),
    4: ((5,1),'wooddoor'), 5: ((4,0),'fusuma'),
    6: ((7,4),'wooddoor'), 7: ((7,2),'wooddoor'), 8: ((12,3),'wooddoor'),
    9: ((9,0),'wooddoor'), 10: ((11,4),'wooddoor'),
    11: ((14,0),'wooddoor'), 13: ((19,3),'wooddoor'),
    14: ((15,4),'fusuma'), 15: ((17,4),'fusuma'), 16: ((19,4),'fusuma'),
}
EXTRA_ROOMS = [
    ((-1,2),(0,2),'fusuma'), ((6,3),(5,3),'fusuma'),
    ((8,5),(8,4),'wooddoor'), ((13,1),(12,1),'wooddoor'),
    ((13,2),(14,2),'fusuma'), ((17,-1),(17,0),'fusuma'),
    ((18,5),(18,4),'fusuma'),
]
def ring(first_x):
    return [(x,y) for y in range(5) for x in range(first_x,first_x+6)
            if y in (0,4) or x in (first_x,first_x+5)]

CELLS = ANCHORS + [pos for pos,_,_ in EXTRA_ROOMS]
ROOM_SPECS.update({len(ANCHORS)+i: (entry,kind)
                   for i,(_,entry,kind) in enumerate(EXTRA_ROOMS)})
CELLS += [p for p in ring(0)+ring(7)+ring(14)+[(6,0),(6,4),(13,0),(13,4)]
          if p not in CELLS]
# Append cells to keep the chapter/test room IDs stable. Each region
# is a separate map: this composite coordinate plane is only for rendering.
HUB_START, HUB_HOST = 80, 81
HUB_GUEST_WEST, HUB_GUEST_EAST = 102, 103
FINAL_PREP, FINAL_RITE, FINAL_ALTAR = 97, 98, 317
CELLS += [(30,5),(32,5),(31,3),(31,4),(32,4),(30,4),(31,5),
          (34,4),(35,4),(36,4),(37,4),(37,3),(37,2),(36,2),(35,2),
          (34,2),(34,3),(36,1),(38,3),
          (35,5),(38,2),(35,1),
          (30,3),(32,3)]
ROOM_SPECS.update({
    HUB_START: ((30,4),'fusuma'), HUB_HOST: ((32,4),'wooddoor'),
    FINAL_PREP: ((36,2),'wooddoor'), FINAL_RITE: ((37,3),'fusuma'),
    99: ((35,4),'fusuma'), 100: ((37,2),'wooddoor'), 101: ((35,2),'fusuma'),
    HUB_GUEST_WEST: ((30,4),'fusuma'), HUB_GUEST_EAST: ((32,4),'fusuma'),
})
# Tatami guest rooms, not the adjoining workrooms or empty storage rooms.
# Preserve the entire original 104-cell layout. Southern annexes are appended,
# never renumbered, so established puzzle positions and entrance paths survive.
GUEST_ROOMS = set((0, 1, 5, 14, 16, 20, 23, HUB_START, HUB_GUEST_WEST, HUB_GUEST_EAST))
def wing(x):
    return 1 if x <= 6 else 2 if x <= 13 else 3
REGIONS = [wing(ROOM_SPECS[i][0][0] if i in ROOM_SPECS else x)
           if i < HUB_START else 0 if i < 87 or i in (HUB_GUEST_WEST,HUB_GUEST_EAST) else 4
           for i,(x,_) in enumerate(CELLS)]
BASE_CELL_COUNT = len(CELLS)
EXPANSION_ROOMS = {}
EXPANSION_CORRIDORS = {}
EXPANSION_CLOSETS = {}
_EXPANSION_POSITIONS = set(CELLS)


def _append_cell(pos, region):
    assert pos not in _EXPANSION_POSITIONS, pos
    cell = len(CELLS)
    _EXPANSION_POSITIONS.add(pos)
    CELLS.append(pos)
    REGIONS.append(region)
    return cell


def _corridor(pos, region, section):
    cell = _append_cell(pos,region)
    EXPANSION_CORRIDORS[cell] = section
    return cell


def _annex(region, x0, y0, width, height, entries, section, kind, room_label):
    # Two independent connector legs let the player go round a patrol rather
    # than retrace a dead-end branch. Connectors start immediately after an
    # existing south-side corridor, and meet different points of the new ring.
    for x, start in entries:
        for y in range(start + 1,y0):
            _corridor((x,y),region,section)
    y1 = y0+height-1
    x1 = x0+width-1
    for y in range(y0,y1+1):
        for x in range(x0,x1+1):
            if x in (x0,x1) or y in (y0,y1):
                _corridor((x,y),region,section)
    # Doorways face the adjacent corridor. Other shared edges stay solid.
    # Every room lies on the ring, not on the connectors.
    candidates = [
        ((x0+1,y0+1),(x0+1,y0)),
        ((x0+2,y0+1),(x0+2,y0)),
        ((x1-1,y0+2),(x1,y0+2)),
        ((x0+1,y0+2),(x0,y0+2)),
        ((x0+2,y1-1),(x0+2,y1)),
        ((x1-1,y1-1),(x1-1,y1)),
    ]
    # A further room on the outer top or bottom edge, as long as the
    # connector mouths are kept open. Bottom rooms at +2/+3 do not block
    # the following annex connectors at +1/+4.
    for x in (x0+2,x0+3):
        p = (x,y1+1)
        candidates.append((p,(x,y1)))
    for pos,entry in candidates:
        cell = _append_cell(pos,region)
        ROOM_SPECS[cell] = (entry,kind)
        EXPANSION_ROOMS[cell] = (region,section,room_label)
        dx,dy = pos[0]-entry[0],pos[1]-entry[1]
        # Closet is on the wall opposite the doorway; facing is stable.
        EXPANSION_CLOSETS[cell] = ((0,-1),(1,0),(0,1),(-1,0)).index((dx,dy))
        if 'きゃくしつ。' in room_label:
            GUEST_ROOMS.add(cell)


# Guest wing: regular guest-room blocks around two courtyards.
_annex(1,0,7,6,5,((3,4),(5,4)),1,'fusuma','きゃくしつ。')
_annex(1,0,14,6,5,((1,11),(4,11)),2,'fusuma','きゃくしつ。')


def _line(a,b):
    """Inclusive orthogonal corridor segment in a wing's own grid."""
    x,y=a
    u,v=b
    assert x==u or y==v
    return {(i,j) for i in range(min(x,u),max(x,u)+1)
                  for j in range(min(y,v),max(y,v)+1)}


def _chain(*corners):
    return set().union(*(_line(a,b) for a,b in zip(corners,corners[1:])))


def _custom_annex(region,x0,paths,rooms,kind,label,counts):
    """Author each wing independently; keep stable room and map-local IDs.

    Room tuples specify (x,y,door x,door y), never an implicit adjacency.
    Keep the section counts so event IDs and previously obtained keys
    continue to address the same objects. The earlier hub and entrance
    section are deliberately retained.
    """
    corridors=sorted((p for p in paths if p[1]>4),key=lambda p:(p[1],p[0]))
    assert len(corridors)==sum(counts) and len(rooms)==8*len(counts)
    for section,count in enumerate(counts,1):
        for x,y in corridors[:count]:
            _corridor((x+x0,y),region,section)
        corridors=corridors[count:]
        for x,y,dx,dy in rooms[8*(section-1):8*section]:
            pos,entry=(x+x0,y),(dx+x0,dy)
            assert (dx,dy) in paths and abs(x-dx)+abs(y-dy)==1
            cell=_append_cell(pos,region)
            ROOM_SPECS[cell]=(entry,kind)
            EXPANSION_ROOMS[cell]=(region,section,label)
            EXPANSION_CLOSETS[cell]=((0,-1),(1,0),(0,1),(-1,0)).index((x-dx,y-dy))
            if 'きゃくしつ。' in label:
                GUEST_ROOMS.add(cell)


# Kitchen: long supply/service aisles linked with cross-passages, with
# a compact delivery loop off one aisle. Doors lead to work and storage
# rooms rather than another identical courtyard.
kitchen = (_chain((2,4),(2,12),(1,12),(1,18),(2,18)) |
           _chain((5,4),(5,12),(6,12),(6,15),(5,15),(5,18)) |
           set().union(*(_line((2,y),(5,y)) for y in (7,12,18))) |
           _chain((2,8),(0,8),(0,12),(2,12)))
_custom_annex(2,7,kitchen,[
    (0,7,0,8),(3,6,2,6),(4,9,5,9),(1,11,0,11),
    (6,11,5,11),(2,13,1,13),(6,7,5,7),(1,6,2,6),
    (2,14,1,14),(5,14,6,14),(6,16,5,16),(0,17,1,17),
    (2,16,1,16),(4,15,5,15),(2,19,2,18),(5,19,5,18),
], 'wooddoor','ものおき。',(22,22))


# Old wing: a staggered, irregular passage; sight lines change repeatedly,
# with a side loop and a transverse escape route in the deeper section.
old = (_chain((0,4),(0,10),(2,10),(2,18),(6,18),(6,14),
              (5,14),(5,8),(3,8),(3,4)) |
       _line((2,13),(5,13)) |
       _chain((2,15),(0,15),(0,17),(2,17)) | {(1,16)})
_custom_annex(3,14,old,[
    (1,6,0,6),(2,6,3,6),(4,6,3,6),(1,9,0,9),
    (4,9,5,9),(6,10,5,10),(3,12,2,12),(1,11,2,11),
    (6,12,5,12),(1,14,1,15),(4,14,4,13),(5,16,6,16),
    (3,17,2,17),(6,19,6,18),(3,19,3,18),(4,19,4,18),
], 'fusuma','きゃくしつ。',(22,22))
# Remove the centre of the old 3x3 corridor block, leaving a one-cell
# perimeter route around a solid wall. Reuse the corridor ID for a
# useful cross-link in the central wing, preserving all existing IDs.
assert CELLS[264]==(15,16) and (15,8) not in _EXPANSION_POSITIONS
_EXPANSION_POSITIONS.remove(CELLS[264])
CELLS[264]=(15,8)
_EXPANSION_POSITIONS.add(CELLS[264])


# Farewell wing: offset figure-eight of one-cell passages around preparation
# rooms. Extend the lower loop by one row instead of giving it a second
# parallel lane; all room, quest, trap and corridor IDs remain allocated.
farewell = (_chain((0,4),(0,10),(2,10),(2,4)) |
            _chain((2,8),(5,8),(5,13),(2,13),(2,10)))
_custom_annex(4,34,farewell,[
    (1,6,0,6),(3,6,2,6),(1,9,0,9),(4,9,5,9),
    (3,9,3,8),(5,14,5,13),(2,14,2,13),(4,14,4,13),
], 'fusuma','こべや。',(26,))
# Keep the altar event ID; its position is moved to the middle of the wing below.
assert FINAL_ALTAR in EXPANSION_ROOMS
EXPANSION_ROOMS[FINAL_ALTAR] = (4,1,'さいだんの へや。')
# Keep the existing right-side corridor ID at its original position.
assert CELLS[303]==(39,11) and CELLS[305]==(39,12)
CELLS[303],CELLS[305]=CELLS[305],CELLS[303]

# Put required objects in the new wings, not just optional clue and
# refuge rooms. Swap coordinates/doorway specs so quest and script IDs
# (including the directly-referenced FINAL_RITE) remain unchanged.
RELOCATED_ROOMS = {4:163, 5:160, 9:191, 8:223, 24:252, 15:281, FINAL_RITE:315}
# Move the altar into the mid-wing room and move the second keyed
# refuge to the far-end room next to the rite. Keep both key bits/IDs.
RELOCATED_ROOMS.update({FINAL_ALTAR:314,313:314})
# Exchange the complete rooms, not just their labels or furniture.
RELOCATED_ROOMS[101]=312
def _opposite_door(room):
    pos,entry = CELLS[room], ROOM_SPECS[room][0]
    outward = (pos[0]-entry[0],pos[1]-entry[1])
    return ((0,-1),(1,0),(0,1),(-1,0)).index(outward)

for quest_room,swap_room in RELOCATED_ROOMS.items():
    assert REGIONS[quest_room] == REGIONS[swap_room]
    CELLS[quest_room],CELLS[swap_room] = CELLS[swap_room],CELLS[quest_room]
    ROOM_SPECS[quest_room],ROOM_SPECS[swap_room] = ROOM_SPECS[swap_room],ROOM_SPECS[quest_room]
    EXPANSION_CLOSETS[swap_room] = _opposite_door(swap_room)

# All optional keyed refuges use the same wooden sliding door and
# keyhole on the corridor face, even in wings with ordinary wooden doors.
# Define these IDs once, before building the door and graphics maps.
GUEST_REFUGE_ROOM = 162
LOCKED_REFUGES = (GUEST_REFUGE_ROOM,189,249,315)
# Kitchen's second reward door is four steps from the oil store.
ADDITIONAL_LOCKED_REFUGES = (131,218,283,313)
for room in LOCKED_REFUGES + ADDITIONAL_LOCKED_REFUGES:
    ROOM_SPECS[room] = (ROOM_SPECS[room][0], 'lock-slider')

# All three long annexes were authored with their outer parts extending
# down the local drawing grid. Give each its own north-edge entrance,
# then orient that grid as a whole in the inn's world. The final wing
# already extends south. Keeping the local grid intact preserves the
# local room topology and doorway direction.
STAGE_GATES = tuple(_append_cell(pos,r) for r,pos in enumerate(
    ((2,-1),(10,-1),(15,-1),(34,1)),1))
# The safe central inn now has a courtyard-style outer ring, a cross
# through its middle and a real wing entrance at each cardinal extremity.
# Existing room/gate IDs remain stable; append new cells after the original
# 322 (including exploration gate IDs). The authoring coordinates are
# separate from those of the other wings, but the world stays centered.
HUB_ORIGIN = (50,30)
def hub_pos(x,y):
    return HUB_ORIGIN[0]+x,HUB_ORIGIN[1]+y

_hub_original = {
    HUB_START:(-1,1), HUB_HOST:(1,1), 83:(0,0),
    HUB_GUEST_WEST:(-1,-1), HUB_GUEST_EAST:(1,-1),
    82:(0,-4),84:(4,0),85:(-4,0),86:(0,4),
}
for cell,(x,y) in _hub_original.items():
    _EXPANSION_POSITIONS.remove(CELLS[cell])
    CELLS[cell] = hub_pos(x,y)
    assert CELLS[cell] not in _EXPANSION_POSITIONS
    _EXPANSION_POSITIONS.add(CELLS[cell])
for room,x in ((HUB_START,-1),(HUB_HOST,1),(HUB_GUEST_WEST,-1),(HUB_GUEST_EAST,1)):
    ROOM_SPECS[room]=(hub_pos(x,0),ROOM_SPECS[room][1])

_hub_ring = {(x,y) for x in range(-3,4) for y in range(-3,4)
             if abs(x)==3 or abs(y)==3}
_hub_cross = {(x,0) for x in range(-2,3)} | {(0,y) for y in range(-2,3)}
HUB_CORRIDORS=[]
for x,y in sorted(_hub_ring | _hub_cross,key=lambda p:(p[1],p[0])):
    if (x,y)!=(0,0):
        HUB_CORRIDORS.append(_append_cell(hub_pos(x,y),0))

# Ordinary rooms give the inn credible accommodation and service space;
# none contains mandatory puzzles, collectible items, or new story lore.
# Existing two tutorial guests and diary remain near the center.
HUB_ADDITIONAL_ROOMS={}
for pos,entry,name,kind in (
    ((-2,-4),(-2,-3),'きゃくしつ','fusuma'),
    ((-1,-4),(-1,-3),'きゃくしつ','fusuma'),
    ((1,-4),(1,-3),'きゃくしつ','fusuma'),
    ((2,-4),(2,-3),'きゃくしつ','fusuma'),
    ((-4,-2),(-3,-2),'なかいの へや','wooddoor'),
    ((4,-2),(3,-2),'にもつおきば','wooddoor'),
    ((-4,2),(-3,2),'ひかえの へや','fusuma'),
    ((4,2),(3,2),'ものおき','wooddoor'),
    ((-2,4),(-2,3),'きゃくしつ','fusuma'),
    ((2,4),(2,3),'きゃくしつ','fusuma'),
):
    cell=_append_cell(hub_pos(*pos),0)
    ROOM_SPECS[cell]=(hub_pos(*entry),kind)
    HUB_ADDITIONAL_ROOMS[cell]=name
    if kind=='fusuma':
        GUEST_ROOMS.add(cell)

# Complete two central cross-links to replace shortcuts lost when the
# broad junction was narrowed. Appending only corridor cells preserves
# every existing room, door, key and saved-progress ID.
OLD_WING_BYPASSES = tuple(_corridor(pos,3,1)
                         for pos in ((16,8),(17,10),(18,10)))

# Local direction + this clockwise quarter-turn = world direction.
REGION_TURNS = (0,2,3,1,0)
GUEST_ROOMS = frozenset(GUEST_ROOMS)
AT = {p:i for i,p in enumerate(CELLS)}
DOORS = {frozenset((CELLS[i], entry)):kind for i,(entry,kind) in ROOM_SPECS.items()}
# (hub cell, world direction), (stage cell, local return direction), required mask.
GATES = tuple(((home,heading),(gate,0),mask) for home,heading,gate,mask in
             zip((82,84,85,86),(0,1,3,2),STAGE_GATES,(0,1,3,7)))
# Place each local map on a common world plane for maps and consistency
# checks. A portal represents the covered passage between the buildings;
# the skipped passage is deliberately not an exploration maze.
DIRECTIONS = ((0,-1),(1,0),(0,1),(-1,0))
def world_facing(region, local_heading):
    return (local_heading + REGION_TURNS[region]) % 4
def rotate(px,py,turn):
    for _ in range(turn):
        px,py = -py,px
    return px,py
def world_cell(cell):
    region=REGIONS[cell]
    x,y=CELLS[cell]
    if region==0:
        return x-HUB_ORIGIN[0],y-HUB_ORIGIN[1]
    ((_,heading),(gate,_),_)=GATES[region-1]
    gx,gy=CELLS[gate]
    dx,dy=rotate(x-gx,y-gy,REGION_TURNS[region])
    hx,hy=DIRECTIONS[heading]
    return hx*7+dx,hy*7+dy
WORLD_CELLS = tuple(world_cell(c) for c in range(len(CELLS)))
assert len(set(WORLD_CELLS)) == len(CELLS)

PORTALS = {}
for home,stage,need in GATES:
    PORTALS[home] = (*stage,need)
    PORTALS[stage] = (*home,0)
# Start the farewell patrol beyond the entry corridor: a player at
# the gate should have time to take bearings before the ghost approaches.
SPAWNS = (255,5,10,16,293)
# Loose floorboards in the exploration corridors only. These are not
# blockers or doorways. The old wing still has quiet detours; the final
# wing has unavoidable crossings on both routes into the southern loop.
# Four added tiles: A3, D4, A7, F11 relative to the north entrance grid.
CREAKY_FLOORS = frozenset((64,225,236,241,265,274,90,96,285,288,302,305))
assert all(REGIONS[c] and c not in ROOM_SPECS and c not in STAGE_GATES
           for c in CREAKY_FLOORS)

# Derive every cupboard wall from the final room/door coordinates, including
# the original rooms. Entry remains fixed on its mapped corridor edge.
CLOSETS = {room: _opposite_door(room) for room in
           (0,5,9,14,16,97,HUB_GUEST_WEST,HUB_GUEST_EAST,*range(18,25),*EXPANSION_CLOSETS)}
# Decorations are attached to a particular map cell and wall direction.
# Each window belongs to the same solid wall from every camera angle.
SHOJI_EDGES = {
    ((0,0),3), ((0,1),3), ((0,3),3), ((0,4),3),
    ((1,0),0), ((3,0),0), ((5,0),0), ((6,0),0),
    ((1,4),0), ((2,4),0), ((4,4),0), ((4,4),2), ((6,4),0),
    ((5,2),3), ((5,3),3),
    ((14,1),3), ((18,0),0), ((19,1),1),
}
LANDMARKS = {
    (3,4): (0,'alcove'), (7,1): (3,'shelf'), (8,0): (2,'shelf'),
    (10,4): (2,'shelf'), (11,0): (0,'shelf'), (12,2): (1,'shelf'),
    (16,4): (2,'alcove'), (19,2): (1,'alcove'),
}
# For inspect menus, props are normally placed at the first nearby solid edge.
PROPS = {1:('RoomNote','shelf'),3:('LaundryNote','desk'),4:('MatchShelfCovered','shelf'),
         5:('MatchKey','key'),6:('KitchenNote','hearth'),7:('KitchenNote','shelf'),
         8:('Oil','jars'),9:('Bottle','bottle'),11:('OldNote','notice'),13:('Bolt','shelf'),
         14:('LanternCheck','shelf'),15:('Lantern','lantern'),
         HUB_HOST:('Host','desk'),FINAL_PREP:('FinalPrep','shelf'),FINAL_RITE:('Rite','lantern')}
# The innkeeper is a separate scripted resident. Ordinary guests do not move.
# room: (dialogue key, facing from which the seated figure is visible)
RESIDENTS = {4: ('GuestLaundry',2), 20: ('GuestStaff',2), 23: ('GuestOld',1),
             HUB_GUEST_WEST: ('GuestHubHide',0), HUB_GUEST_EAST: ('GuestHubNoise',0)}
ARRIVALS = [
    'きゃくしつ。','きゃくしつ。',
    'ろうか。','せんたくべや。','どうぐべや。','きゃくしつ。',
    'しごとべや。','ちゅうぼう。','あぶらの そうこ。','ものおき。',
    'なかいの へや。','こべや。','ろうか。',
    'かわぞいの どうぐべや。','きゃくしつ。','とうろうの くら。','きゃくしつ。','おくの ろうか。']
# For corridor steps describe the branch, rather than naming every square a room.
for i,(x,y) in enumerate(CELLS[len(ANCHORS):],len(ANCHORS)):
    if i in {82,84,85,86,*STAGE_GATES}:
        line = {82:'きゃくしつとうの とびら。',84:'ちゅうぼうとうの とびら。',
                85:'きゅうかんへの とびら。',86:'みおくりとうの とびら。'}.get(i,'おもやに もどる とびら。')
    elif i in HUB_ADDITIONAL_ROOMS:
        line = HUB_ADDITIONAL_ROOMS[i]+'。'
    elif i in EXPANSION_ROOMS:
        line = EXPANSION_ROOMS[i][2]
    elif i in EXPANSION_CORRIDORS:
        line = {1:"ろうか。",2:"おくの ろうか。",
                3:"おくの ろうか。",4:"おくの ろうか。"}[REGIONS[i]]
    elif i in (HUB_START,HUB_GUEST_WEST,HUB_GUEST_EAST):
        line = 'きゃくしつ。'
    elif i == HUB_HOST:
        line = 'ちょうば。'
    elif i == FINAL_PREP:
        line = 'かねの へや。'
    elif i == FINAL_RITE:
        line = 'おくりびの ま。'
    elif i in (99,100,101):
        line = {99:'かぜとおしの へや。',100:'かざよけの へや。',101:'とうろうの したくべや。'}[i]
    elif i >= HUB_START:
        line = 'ろうか。'
    elif i in RESIDENTS:
        line = 'きゃくしつ。'
    elif i in ROOM_SPECS:
        line = 'あきべや。'
    elif x in (6,13):
        line = 'わたりろうか。'
    elif x <= 5:
        line = {0:'みなみろうか。',4:'きたろうか。'}.get(y,
            'にわの ひがしがわ。' if x == 0 else 'にわの にしがわ。')
    elif x <= 12:
        line = ('うらろうか。' if y == 0 else 'はいぜんの ろうか。'
                if y == 4 else 'どうぐだなの ろうか。')
    else:
        line = ('ひがしろうか。' if y == 0 else 'にしろうか。'
                if y == 4 else 'かわぞいの ろうか。' if x == 19 else 'なかにわが みえる。')
    ARRIVALS.append(line)
TEXT = {
    'Idle': (),
    'IntroWake':('めを さました。','たたみの においが する。','ふすまの むこうで','そっと あしおとが とまった。'),
    'IntroHost':('おかみが そばに すわった。','「ここは たまゆらの やど。',' しんだひとが ふねを まつ。',' あんたは まだ いきてる」'),
    'IntroThreat':('「いきた からだを うばえば',' いきかえれると しんじる',' あくりょうが おそってくる。',' おもやには はいれないよ」'),
    'IntroReturn':('「おくりびで かえれるよ。',' マッチと とうゆと とうろうを',' おもやに もちかえりな。',' まずは きゃくしつとうだ」'),
    'IntroCrystal':('おかみが すいしょうだまを','わたしてくれた。','「あくりょうの いる ほうを',' ひかって しらせてくれるよ」'),
    'IntroMap':('おかみが やどの ちずを','わたしてくれた。','「みちに まよったら',' これを みるんだよ」'),
    'GuideCrystal':('あくりょうの いる ほうが','ひかる すいしょうだま。','ちかいほど','てんめつが はやくなる。'),
    'CreakFloor': ('ゆかいたが ゆるんでいる。','そっと あるけば','おとを たてずに すすめそうだ。'),
    'GuideMap':('やどの ちずだ。','SELECTを おすと','いまいる たてものの','ちずが ひらく。'),
    'Commands': (' しらべる',' どうぐ'),
    'RoomCommands': (' しらべる',' どうぐ'),
    'NoTargets': ('たいしょうが ありません',),
    'HideCloset': (' おしいれ',),
    'MatchKeyCloset': (' はこの かぎ',' おしいれ'),
    'BottleCloset': (' あきびん',' おしいれ'),
    'LanternCheckCloset': (' とうろうの しん',' おしいれ'),
    'FinalPrepCloset': (' ひともしの かけがね',' おしいれ'),
    'GuestCloset': (' きゃく',' おしいれ'),
    'ItemSelect': (),
    'ItemNone': ('どうぐが ない。',),
    'ItemKey': ('もちもの','すいしょうだま','はこの かぎ'),
    'ItemMatch': ('すいしょうだま','マッチ'),
    'ItemOilOnly': ('すいしょうだま','あぶら'),
    'ItemMatchOil': ('すいしょうだま','マッチ','あぶら'),
    'ItemLanternOnly': ('すいしょうだま','とうろう'),
    'ItemMatchLantern': ('すいしょうだま','マッチ','とうろう'),
    'ItemOilLantern': ('すいしょうだま','あぶら','とうろう'),
    'ItemAll': ('すいしょうだま','マッチ','あぶら','とうろう'),
    'Host': (' おかみ',),
    'Rite': (' おくりびを ともす',),
    'LaundryNote': (' おかみの メモ',),
    'Guest': (' きゃく',),
    'GuestLaundry': ('「ここへ きてから',' どれだけ たったのか',' わからなく なったよ」'),
    'GuestStaff': ('「きれいな てぬぐいは',' ちゅうぼうの かごに あるよ」'),
    'GuestOld': ('「かわの むこうに なにが',' あるのか わからない。',' それでも ふねを まつんだ」'),
    'KitchenNote': (' だいどころの メモ',),
    'Bottle': (' あきびん',),
    'Oil': (' かめ',),
    'OldNote': (' くらの ふだ',),
    'Bolt': (' かけがね',),
    'Lantern': (' とうろう',),
    'Host1': ('「マッチは きゃくしつとうに ある。',' せんたくべやで てがかりを',' さがしておいで」'),
    'Host2': ('「つぎは ちゅうぼうとうだ。',' おくの そうこに ふういんした',' とうゆを もちかえておいで」'),
    'Host3': ('「きゅうかんが ひらいた。',' おくの くらに ふういんした',' とうろうを もちかえておいで」',),
    'Host4': ('「みおくりとうが ひらいた。',' おくの へやで おくりびを',' ともせば このよへ かえれる」',),
    'RiteMissing': ('おくりびの どうぐが','まだ そろっていない。',),
    'RoomNote': (' はこの ふだ',),
    'ReadRoom': ('たなに メモが おいてある。','「マッチは おくの',' どうぐべやに ある」'),
    'MatchKey': (' はこの かぎ',),
    'GotMatchKey': ('はこの かぎを ひろった。',),
    'MatchKeyUsed': ('はこの かぎは もう つかった。',),
    'MatchEmpty': ('しまの はこの なかは', 'からっぽだ。',),
    'MatchUnlocked': ('かぎで しまの はこを あけた。','なかに なにか みえる。','もういちど しらべてみよう。',),
    'MatchLocked': ('しまの はこには','かぎが かかっている。','ふういんされているようだ。',),
    'GotMatch': ('マッチを とった。','おもやへ もちかえろう。',),
    'ReadKitchen': ('つくえの なかに メモが ある。','「とうゆを くむ びんは',' ものおきに ある」',),
    'GotBottle': ('とだなの なかに','あきびんが あった。','びんを とった。',),
    'NeedBottle': ('あぶらを いれる','あきびんが ひつようだ。',),
    'OilValve': (' あぶらの せん',),
    'ValveOpen': ('あぶらの せんを ひらいた。',),
    'NeedValve': ('かめの あぶらの せんが','しまっている。',),
    'GotOil': ('あぶらを びんに いれた。','おもやへ もちかえろう。',),
    'ReadOld': ('かけじくの うらに メモが ある。','「くらの かぎは かわぞいの',' どうぐべやの とだなへ。',' しんは 17ばんの きゃくしつ」',),
    'BoltOpen': ('かけがねを はずした。','とうろうの くらが ひらいた。',),
    'LanternCheck': (' とうろうの しん',),
    'WickReady': ('つくえから きりそろえた','とうろうの しんを とった。',),
    'NeedWick': ('とうろうに しんが ない。','きゅうかんで さがそう。',),
    'GotLantern': ('しんを つけて とうろうを','とった。 おもやへ もどろう。',),
    'FinalPrep': (' ひともしの かけがね',),
    'FinalReady': ('おふだが ほのかに ひかる。','おくりびの まの','とびらの ふういんが とけた。',),
    'NeedFinalPrep': ('とびらは ふういんされている。','さいだんの へやを さがそう。',),
    'GateLocked': ('まず マッチを とって','おもやに もちかえろう。',),
    'OilGateLocked': ('とうゆを おもやに','もちかえるまで あかない。',),
    'FinalLocked': ('おくりびの どうぐを','みっつ もちかえろう。',),
    'HaveItem': ('もう もっている。',),
    'NeedBolt': ('とびらに かけがねが ある。','ここからは はずせない。',),
    'NoChase': ('いまは かくれる ひつようが ない',),
    'Hidden': ('おしいれに かくれている。','Aで おしいれから でる',),
    'Exhausted': ('つかれて うごけない。','すこし やすもう。'),
    'CaughtWait': ('あくりょうに つかまった。',),
    'Caught': ('あくりょうに つかまった。','A：きろくから やりなおす',),
    'Paused': ('ポーズ','START：もどる',),
    'EndingDark': ('おくりびを ともした。','そのしゅんかん、','いしきが とおのいていった。'),
    'EndingWake': ('きが つくと、','びょういんの べっどに','ねていた。','へやには だれも いない。'),
    'EndingNurse': ('かんごしが はいってきた。','「あっ、きが つきましたね。',' せんせいを よんできますね」'),
    'EndingWait': ('かんごしは へやを でた。','しばらく まっていた。'),
    'EndingDoctor': ('いしゃが やってきた。','「わたしの こえが',' きこえますか」'),
    'EndingArrest': ('「いちど しんぞうが',' とまっていたんです。',' そせいの しょちで',' しんぱくが もどりました」'),
    'EndingObserve': ('「いしきが もどって',' よかったです。',' まだ けんさが ひつようです。',' しばらく ようすを みましょう」'),
    'EndingNotice': ('いしゃは へやを でた。','ふと、つくえの うえに','めが とまった。'),
    'EndingLantern': ('そこには','あの とうろうが','おかれていた。'),
    'Clear': ('','','','おわり'),
}
for i, line in enumerate(ARRIVALS):
    TEXT[f'Arrival{i}'] = (line,)

TEXT['SpottedWarning'] = ('','','','あくりょうに みつかった！')

# Three stationary residents per exploration wing. One has a trade,
# and the other two explain nearby mechanisms or local routes.
ANNEX_GUEST_ROOMS = (126,156,161,186,216,222,246,276,282,310,312,316)
EXCHANGE_GUEST_ROOMS = (126,216,282,310)
ANNEX_GUEST_ART = ('laundry_guest','staff_guest','old_guest')
for i,room in enumerate(ANNEX_GUEST_ROOMS):
    dialogue = (f'ExchangeAsk{EXCHANGE_GUEST_ROOMS.index(room)}'
                if room in EXCHANGE_GUEST_ROOMS else f'AnnexGuestTalk{i}')
    RESIDENTS[room] = (dialogue,_opposite_door(room))
    ARRIVALS[room] = 'きゃくしつ。'
    TEXT[f'Arrival{room}'] = (ARRIVALS[room],)
GUEST_ROOMS = GUEST_ROOMS | frozenset(ANNEX_GUEST_ROOMS)

# Keep shelter below half the room count in each exploration wing. Spread
# unlocked closets along the routes and keep them close enough to reach
# from the noisy objectives. Preserve both optional keyed refuges per wing.
# Kitchen: move the free closet from storage 5 to storage 1,
# away from keyed storage 4; its key remains useful near the oil store.
WING_CLOSETS = {
    1: frozenset((0,18,19,129,131,132,156,159,160,162,163)),
    2: frozenset((20,186,188,189,190,191,218,220,223)),
    3: frozenset((14,16,22,23,24,246,248,249,277,278,279,283)),
    4: frozenset((310,313,314,315)),
}
for room in tuple(CLOSETS):
    wing = REGIONS[room]
    if wing and room not in WING_CLOSETS[wing]:
        del CLOSETS[room]

assert all(room in CLOSETS and REGIONS[room] == i
           for i,room in enumerate(LOCKED_REFUGES,1))
assert all(room in CLOSETS and REGIONS[room] == i
           for i,room in enumerate(ADDITIONAL_LOCKED_REFUGES,1))


def floor_map_names():
    """Use world-order numbers except explicitly retained room identities."""
    from collections import Counter
    names={}
    for region in range(5):
        members=[c for c,r in enumerate(REGIONS) if r==region]
        raw={c:ARRIVALS[c].removesuffix('。') for c in members}
        room_names=Counter(raw[c] for c in members if c in ROOM_SPECS)
        numbers=Counter()
        for c in sorted(members,key=lambda c:WORLD_CELLS[c][::-1]):
            name=raw[c]
            if c in ROOM_SPECS and (name=='きゃくしつ' or room_names[name]>1):
                numbers[name]+=1
                number = {310:1,312:2,316:3}.get(c,numbers[name]) if region==4 and name=='きゃくしつ' else numbers[name]
                name=f'{name} {number}'
            names[c]=name
    return names

# Resolve the bottle clue from its actual room number, including after renumbering.
_bottle_room = floor_map_names()[9].split()[-1]
TEXT['ReadKitchen'] = (*TEXT['ReadKitchen'][:2], f' {_bottle_room}ばんの ものおきに」')

TEXT['ReadOld'] = (*TEXT['ReadOld'][:3], f' しんは {floor_map_names()[16].split()[-1]}ばんの きゃくしつ」')
