"""Material-independent dark architectural boundary tiles.

Keep the original pixel-accurate silhouette. A tile crossing wall/floor
or wall/ceiling is a shared black edge against a plain floor/ceiling, not
a mixture of photographed door, timber grain and other materials.
"""
from PIL import Image,ImageDraw
from functools import lru_cache
from photo_art import guest_corridor_material, photo

# Architectural proportion from the ryokan photo: only the bottom 15% timber.
WAIST_Y = 54

# Two screen-anchored 8x8 irregular threshold masks. Fixed patterns
# are shared by all cells. Unlike the former ordered spacing, adjacent
# dots can cluster, and each pixel row has a gradually varying density.
DOTS = (
    (
        (3, 48, 40, 44, 37, 2, 20, 46),
        (9, 5, 21, 36, 43, 23, 52, 1),
        (26, 11, 33, 56, 59, 63, 29, 32),
        (12, 55, 4, 0, 51, 24, 7, 47),
        (27, 13, 8, 53, 57, 41, 6, 30),
        (38, 58, 10, 61, 31, 54, 17, 42),
        (19, 34, 49, 62, 22, 28, 45, 25),
        (60, 15, 14, 16, 18, 50, 39, 35),
    ),
    (
        (24, 46, 19, 62, 56, 55, 14, 10),
        (47, 18, 7, 43, 26, 52, 11, 34),
        (63, 0, 20, 32, 51, 41, 3, 61),
        (42, 36, 57, 13, 35, 54, 50, 12),
        (9, 5, 45, 17, 16, 37, 22, 60),
        (33, 8, 48, 15, 40, 59, 6, 38),
        (1, 49, 29, 39, 53, 58, 4, 30),
        (28, 44, 23, 31, 21, 27, 25, 2),
    ),
)

def grain_rank(x,y):
    return DOTS[((x//8)^(y//8))&1][y&7][x&7]

# Small fixed library of Japanese material patterns. A non-repeating
# arrangement across the viewport varies the grain's placement and
# length without generating a different texture for each map cell.
VARIANTS = (
    ('13000131030323133313', '23313211111313230331', '13032320001012132133', '10120212123233100332', '10331011031100323233', '01221201001102222123', '31303230310222010231', '13012330320223123132'),
)
# Empty and sparse variants keep the plaster quiet, with short irregular
# traces of the reference's natural grain rather than a stamp on each tile.
BLANK = ('00000000',)*8
PLASTER = (
    BLANK,
    ('00000000', '00000000', '00000000', '00000000', '00000100', '00001000', '00000000', '00000000'),
    BLANK,
    ('00000000', '00000000', '01000000', '00000000', '00000000', '00000000', '00000010', '00000000'),
)
WOOD = (
    BLANK,
    ('00000000', '00100000', '00100000', '00100000', '00000000', '00000000', '00000000', '00000000'),
    ('00000000', '00000000', '00000010', '00000010', '00000010', '00000010', '00000000', '00000000'),
    BLANK,
)
TATAMI = (
    BLANK,
    ('00000000','00000000','22000000','00000000','00000000','00000000','00000000','00000000'),
    ('00000000','00000000','00000000','00000000','00000020','00000000','00000000','00000000'),
    ('00000000','00000000','00000000','00000000','00000000','00002200','00000000','00000000'),
)

def material_variant(x,y):
    return int(VARIANTS[0][(y//8)%8][(x//8)%20])

def wood_stroke(x,y,vertical=True):
    idx=material_variant(x,y)
    if not vertical:x,y=y,x
    return WOOD[idx][y&7][x&7]=='1'

@lru_cache(maxsize=None)
def material(kind):
    # Photo-derived surfaces from the original game, not synthetic grain.
    src=photo(kind,(32,32))
    return src.load()

def ambient_surface(x,y,aligned=True):
    # Perspective-correct material sampling from the original timber
    # photographs. Camera-relative phase is shared across all cells.
    rise=abs(y+.5-32)
    if rise<4:return 2
    depth=26/rise
    lateral=(2*x+1-160)*depth/120
    across,along=(lateral,depth) if aligned else (depth,lateral)
    if y<32:
        if depth>4:return 2
        raw=material('ceiling')[int(across*15)%32,int(along*20)%32]
        return (1,1,2,2)[raw]
    raw=material('floor')[int(across*23)%32,int(along*12)%32]
    return (1,1,2,2)[raw]

def ambient_wall(x,y,height,lower,u=None,v=None,side=False):
    # Project the actual photograph along the wall surface. Adjacent
    # doors use the same material without painting stipple on their faces.
    u=x if u is None else u
    v=y if v is None else v
    if lower:
        raw=material('wainscot')[(u//4)%32,max(0,min(31,(v-WAIST_Y)*32//(64-WAIST_Y)))]
        return (1,1,2,2)[raw] if height>=9 else 2
    if height<7:return 2
    if height<12:return 1
    raw=material('plaster')[(u//4)%32,min(31,v*32//WAIST_Y)]
    return ((0,1,1,2) if side else (0,0,1,1))[raw]

def room_ceiling(x,y):
    return ambient_surface(x,y)

def room_floor(x,y,base):
    if base==1:
        raw=material('tatami')[(x//2)%32,(y*2)%32]
        return (0,1,1,1)[raw]
    return ambient_surface(x,y)

def shade_fixture(tone,height,x=0,y=0):
    # Source photo is identical from front and oblique views; only
    # the farthest tiny details lose their brightest tone.
    return max(1,tone) if height<=6 else tone

def shade_door(tone,height,forward):
    # Distinct photographed wood/paper texture already has its own
    # grain. Do not superimpose the procedural lighting dots onto it.
    # At the visibility limit only a dark, framed common panel remains.
    if forward>=4:return max(2,tone)
    if height<=6 and tone==0:return 1
    return tone

def trim_boundaries(im,tops,bottoms,faces,floor_tone=1,doors=None,rails=None,protected=None,corner_columns=None,lighting=None,x_origin=0):
    assert im.width==len(tops)==len(bottoms)==len(faces)
    assert im.width%8==0 and im.height%8==0
    if lighting=="corridor":return im.copy()
    result=im.copy()
    for x0 in range(0,im.width,8):
        # Canonicalize the boundary tile, not an eight-pixel-wide pillar.
        # Put the one-pixel corner line on the nearer face.
        mixed=len(set(faces[x0:x0+8]))>1
        corners=set(corner_columns) if corner_columns is not None else set()
        if corner_columns is None:
            for x in range(x0+1,x0+8):
                if faces[x]!=faces[x-1]:
                    a=bottoms[x-1]-tops[x-1]
                    b=bottoms[x]-tops[x]
                    corners.add(x if b>=a else x-1)
        for y0 in range(0,im.height,8):
            classes=[0 if y<tops[x] else 2 if y>bottoms[x] else 1
                     for y in range(y0,y0+8) for x in range(x0,x0+8)]
            if 1 not in classes:continue # pure floor or ceiling retains its own art
            if len(set(classes))==1 and not mixed:continue # pure single wall
            # A canonical geometry-only tile. A black baseboard two
            # pixels thick and a one-pixel lintel remain straight, even
            # when diagonally crossing an 8x8 cell. The remainder of the
            # wall is the same plain material, regardless of its fixture.
            pixels=[]
            for y in range(y0,y0+8):
                for x in range(x0,x0+8):
                    if y<tops[x]:tone=ambient_surface(x+x_origin,y) if lighting=='corridor' else room_ceiling(x+x_origin,y) if lighting=='room' else 2
                    elif y>bottoms[x]:tone=ambient_surface(x+x_origin,y) if lighting=='corridor' else room_floor(x+x_origin,y,floor_tone) if lighting=='room' else floor_tone
                    else:
                        corner=x in corners
                        rail=rails[x] if rails is not None else (tops[x]+bottoms[x])//2
                        if y<=tops[x] or y>=bottoms[x]-1 or corner or y==rail:
                            tone=3
                        else:
                            # Common upper wall / lower skirting; no
                            # photographed panel can enter this tile.
                            tone=ambient_wall(x+x_origin,y,(bottoms[x]-tops[x]+1)//2 if lighting=='corridor' else 26,y>rail) if lighting else (2 if y>rail else 1)
                    pixels.append(tone)
            # At the visual limit a generic door may be only a few pixels
            # tall. Its central light mark is common to every door type,
            # and is the only permitted detail in a boundary strip.
            if doors is not None and lighting is None:
                for yy,y in enumerate(range(y0,y0+8)):
                    for xx,x in enumerate(range(x0,x0+8)):
                        if (doors[x] and bottoms[x]-tops[x]<=12
                            and tops[x]+1<y<bottoms[x]-1
                            and im.getpixel((x,y))==1):
                            pixels[yy*8+xx]=1
            # Only background is eligible for canonicalization. A real
            # projected fixture may cross a tile edge: its opaque pixels
            # retain the original silhouette, frame and perspective.
            # Never restore any fixture outside its actual wall.
            if protected is not None:
                for yy,y in enumerate(range(y0,y0+8)):
                    for xx,x in enumerate(range(x0,x0+8)):
                        if tops[x]<=y<=bottoms[x] and protected.getpixel((x,y)):
                            pixels[yy*8+xx]=im.getpixel((x,y))
            t=Image.new('L',(8,8));t.putdata(pixels);result.paste(t,(x0,y0))
    return result

def room_trim(im,kind,base=None,protected=None):
    # Same original front/side plane geometry, integer line shape:
    # x=18/141 are the room's corner posts.
    waist=WAIST_Y
    def raster(points):
        mask=Image.new('L',(160,64),0)
        ImageDraw.Draw(mask).line(points,fill=255)
        return [next(y for y in range(64) if mask.getpixel((x,y))) for x in range(160)]
    tops=raster(((0,2),(18,8),(141,8),(159,2)))
    bottoms=raster(((0,61),(18,48),(141,48),(159,61)))
    rails=raster(((0,waist+9),(18,waist),(141,waist),(159,waist+9)))
    faces=[0 if x<18 else 2 if x>141 else 1 for x in range(160)]
    if base is not None:
        # A photographed fixture cannot spill into a pure ceiling/floor
        # tile even when its original bounding box touched the skirting.
        im=im.copy()
        for x in range(160):
            for y in range(64):
                if y<tops[x] or y>bottoms[x]:
                    im.putpixel((x,y),base.getpixel((x,y)))
    return trim_boundaries(im,tops,bottoms,faces,1 if kind=='guest' else 2,rails=rails,protected=protected,corner_columns=(18,141),lighting='room')
