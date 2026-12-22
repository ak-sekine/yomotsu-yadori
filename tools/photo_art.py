"""Photo reference → aligned, four-tone material samples for the DMG renderer."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps, ImageDraw, ImageFilter

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'views'
INN = (
    'plaster', 'wainscot', 'floor', 'tatami',
    'fusuma', 'wooddoor', 'closet', 'paperlight',
    'desk', 'futa', 'linen', 'jars',
    'bottle', 'lantern', 'shelf', 'alternate_guest',
)
DETAILS = (
    'notice', 'bolt', 'alcove',
    'shoji', 'hearth', 'spirit',
    'closetdark', 'ceiling', 'oldplaster',
)

SEATED_CHARACTERS = {
    'host': 'intro-host-photo.png',
    'laundry_guest': 'laundry-guest-photo.png',
    'staff_guest': 'staff-guest-photo.png',
    'old_guest': 'old-guest-photo.png',
    'hub_hide_guest': 'old-guest-photo.png',
    'hub_noise_guest': 'staff-guest-photo.png',
}

@lru_cache(maxsize=None)
def _atlas(name):
    with Image.open(ASSETS / name) as source:
        return source.convert('L')

def four_tones(image, size, trim=.04):
    """Downsample first, then quantize relative to the plate's luminance."""
    small = image.resize(size, Image.Resampling.BOX)
    if trim:
        small = ImageOps.autocontrast(small, cutoff=100*trim)
    return small.point([3-min(3,n//64) for n in range(256)])

@lru_cache(maxsize=None)
def photo(kind, size):
    grid, index, file = (
        (4,INN.index(kind),'inn-photo-atlas.png') if kind in INN else
        (3,DETAILS.index(kind),'inn-detail-atlas.png')
    )
    source = _atlas(file)
    x,y = index%grid,index//grid
    w,h = source.size
    # Trim the atlas-cell edge to avoid any of the adjoining photo.
    src = source.crop((round((x+.06)*w/grid),round((y+.06)*h/grid),
                       round((x+.94)*w/grid),round((y+.94)*h/grid)))
    return four_tones(src,size)

def timber_plate(source, size):
    # Remove broad photographic illumination, which becomes a distracting
    # blotch at four tones. Keep vertical grain and timber joints.
    small=source.resize(size,Image.Resampling.BOX)
    local=small.filter(ImageFilter.GaussianBlur(max(2,size[0]/12)))
    w,h=size
    levels=[]
    for y in range(h):
        for x in range(w):
            contrast=sum(small.getpixel((x,j))-local.getpixel((x,j))
                         for j in range(max(0,y-2),min(h,y+3)))/min(5,h)
            levels.append(3 if contrast < -5 else 1 if contrast > 5 else 2)
    plate=Image.new('L',size);plate.putdata(levels)
    return plate


@lru_cache(maxsize=None)
def photo(kind, size):
    grid, index, file = (
        (4,INN.index(kind),'inn-photo-atlas.png') if kind in INN else
        (3,DETAILS.index(kind),'inn-detail-atlas.png')
    )
    source = _atlas(file)
    x,y = index%grid,index//grid
    w,h = source.size
    # Trim the atlas-cell edge to avoid any of the adjoining photo.
    src = source.crop((round((x+.06)*w/grid),round((y+.06)*h/grid),
                       round((x+.94)*w/grid),round((y+.94)*h/grid)))
    return four_tones(src,size)

def wooddoor(size):
    # The slab has its own exposure. Quantizing the old contact-sheet cell
    # with its light jambs crushed the cedar and forged iron into one tone.
    slab = _atlas('wooddoor-photo.png').resize(size,Image.Resampling.BOX)
    light = ImageOps.autocontrast(slab,cutoff=3.5)
    # Reserve the paper-bright tone for very few spots of reflected light.
    # Keep grain and the metal's relief mostly in the two middle tones.
    return light.point([3 if n<59 else 2 if n<150 else 1 if n<237 else 0
                        for n in range(256)])


@lru_cache(maxsize=None)
def ryokan_fusuma(size):
    """Two paper leaves, both with their own timber rim and recessed pull.

    The photo has very low contrast paper and tiny fittings. At the actual
    30px projected height the raw photograph loses those identifying details,
    so resolve the two separate leaves, rounded pulls and lower track in the
    native four-tone texture before projection in either orientation.
    """
    w,h=size
    source=_atlas('ryokan-fusuma-reference.png')
    plate=Image.new('L',size,3)
    mid=w//2
    for left,right,box in ((0,mid-1,(16,3,73,124)),(mid,w-1,(87,3,144,124))):
        inner=(left+3,3,right-2,h-4)
        iw,ih=inner[2]-inner[0]+1,inner[3]-inner[1]+1
        paper=ImageOps.autocontrast(source.crop(box).resize((iw,ih),Image.Resampling.BOX),cutoff=2)
        # Keep paper substantially lighter than the surrounding plaster.
        paper=paper.point([1 if n<35 else 0 for n in range(256)])
        d=ImageDraw.Draw(plate)
        d.rectangle((left+1,1,right-1,h-2),fill=2)
        plate.paste(paper,(inner[0],inner[1]))
        # Dark individual inner rims and one pale bevel, not an undivided board.
        d.rectangle((left+2,2,right-1,h-3),outline=3)
        d.line((left+3,3,left+3,h-4),fill=1)
        d.line((left+3,h-4,right-2,h-4),fill=1)
    d=ImageDraw.Draw(plate)
    cy=round(h*.54);rx=max(3,round(w*.055));ry=max(3,round(h*.072))
    for cx in (round(w*.13),round(w*.87)):
        # Each disc must remain round and visibly dark after foreshortening.
        d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=3)
        d.ellipse((cx-rx+2,cy-ry+2,cx+rx-2,cy+ry-2),fill=2)
        d.point((cx,cy-1),fill=1)
    return plate


@lru_cache(maxsize=None)
def ryokan_locked(size):
    return timber_plate(_atlas('ryokan-locked-reference.png'),size)


@lru_cache(maxsize=None)
def closet_photo(size):
    # Preserve the darker open compartment and the edge of its shelf.
    # Keep most cedar a middle shade so it cannot read as paper fusuma.
    plate = _atlas('closet-photo.png').resize(size, Image.Resampling.BOX)
    light = ImageOps.autocontrast(plate, cutoff=1)
    return light.point([3 if n<52 else 2 if n<116 else 1 if n<237 else 0
                        for n in range(256)])


@lru_cache(maxsize=1)
def shoji_window(size):
    return four_tones(_atlas('shoji-window-photo.png'),size,trim=.025)


@lru_cache(maxsize=None)
def seated_character(kind, height):
    """Use the whole seated figure, including the hem, as a cutout."""
    with Image.open(ASSETS / SEATED_CHARACTERS[kind]) as source:
        width = round(height * source.width / source.height)
        figure = source.convert('RGBA').resize((width,height),Image.Resampling.LANCZOS).convert('LA')
    light, alpha = figure.split()
    mask = alpha.point(lambda a: 255 if a >= 128 else 0)
    light = ImageOps.autocontrast(light,cutoff=2,mask=mask)
    tones = light.point([3 if n<52 else 2 if n<100 else 1 if n<172 else 0
                        for n in range(256)])
    if kind.startswith('hub_'):
        # Use a mirrored photo-based guest silhouette as a separate visitor.
        tones,mask=ImageOps.mirror(tones),ImageOps.mirror(mask)
    return tones,mask


@lru_cache(maxsize=None)
def face_portrait(kind, height=42):
    """Crop the original high-resolution portrait to the face/shoulders."""
    with Image.open(ASSETS / SEATED_CHARACTERS[kind]) as source:
        figure=source.convert('RGBA')
        w,h=figure.size
        # The four existing cutouts have their head at the top, approximately
        # 30% of seated height. Crop before downsampling to retain face detail.
        bottom=round(h*.37)
        span=min(w,round(bottom*1.11))
        left=(w-span)//2
        figure=figure.crop((left,0,left+span,bottom))
        figure=figure.resize((round(height*span/bottom),height),Image.Resampling.LANCZOS).convert('LA')
    light,alpha=figure.split()
    mask=alpha.point(lambda a:255 if a>=128 else 0)
    light=ImageOps.autocontrast(light,cutoff=2,mask=mask)
    tones=light.point([3 if n<52 else 2 if n<100 else 1 if n<172 else 0 for n in range(256)])
    if kind.startswith('hub_'):
        tones,mask=ImageOps.mirror(tones),ImageOps.mirror(mask)
    return tones,mask


@lru_cache(maxsize=1)
def teacup_photo():
    # Quantize the ceramic separately from its transparent background.
    # Keep the dark tea, bright lip and shaded foot distinct at DMG scale.
    with Image.open(ASSETS / 'teacup-photo.png') as source:
        cup = source.convert('LA').resize((22,34),Image.Resampling.LANCZOS)
    light, alpha = cup.split()
    mask = alpha.point(lambda a: 255 if a >= 128 else 0)
    light = ImageOps.autocontrast(light, cutoff=1, mask=mask)
    tones = light.point([3 if n<62 else 2 if n<128 else 1 if n<192 else 0
                         for n in range(256)])
    return tones,mask


@lru_cache(maxsize=1)
def writing_desk_photo():
    # Separate the bright worn top, apron, and legs. Let the room show
    # between the legs instead of drawing a solid dark rectangle.
    with Image.open(ASSETS / 'writing-desk-photo.png') as source:
        desk = source.convert('LA').resize((62,25),Image.Resampling.LANCZOS)
    light,alpha = desk.split()
    mask = alpha.point(lambda a: 255 if a >= 128 else 0)
    light = ImageOps.autocontrast(light,cutoff=1,mask=mask)
    tones=light.point([3 if n<31 else 2 if n<105 else 1 if n<185 else 0
                       for n in range(256)])
    return tones,mask


@lru_cache(maxsize=1)
def bucket_photo():
    with Image.open(ASSETS / 'bucket-photo.png') as source:
        bucket = source.convert('LA').resize((46,31),Image.Resampling.LANCZOS)
    light,alpha = bucket.split()
    mask = alpha.point(lambda a: 255 if a >= 128 else 0)
    light = ImageOps.autocontrast(light,cutoff=1,mask=mask)
    tones = light.point([3 if n<62 else 2 if n<126 else 1 if n<190 else 0
                         for n in range(256)])
    return tones,mask


@lru_cache(maxsize=None)
def inspection_prop_photo(kind, size):
    with Image.open(ASSETS / f'inspect-{kind}.png') as source:
        art = source.convert('LA').resize(size,Image.Resampling.LANCZOS)
    light, alpha = art.split()
    mask = alpha.point(lambda a: 255 if a >= 128 else 0)
    light = ImageOps.autocontrast(light,cutoff=1,mask=mask)
    return light.point([3 if n<58 else 2 if n<122 else 1 if n<190 else 0
                        for n in range(256)]),mask


def mountain(size):
    return four_tones(ImageOps.fit(_atlas('mountain-photo.png'),(400,160)),size)


def spirit_closeup(size):
    # The source is framed at the same ratio as the illustration window.
    # Dark hair and background should collapse to the same ink tone, leaving
    # more of the private Game Boy tiles available for the eyes and face.
    plate = ImageOps.fit(_atlas('spirit-closeup-photo.png'), size, Image.Resampling.LANCZOS)
    light = ImageOps.autocontrast(plate, cutoff=2)
    return light.point([3 if n < 76 else 2 if n < 134 else 1 if n < 197 else 0
                        for n in range(256)])


@lru_cache(maxsize=1)
def guest_room_background():
    # This plate has no doors or furnishings. The renderer adds each
    # real fixture only on the wall defined by the room layout.
    plate = _atlas('guest-room-photo.png').resize((160,64), Image.Resampling.BOX)
    # Lift the shadows enough to read the overhead beams and cedar
    # boards, without flattening the brighter plaster and tatami.
    return plate.point([3 if n < 22 else 2 if n < 53 else 1 if n < 111 else 0
                        for n in range(256)])


_RECEPTION_WALL_TONES = [3 if n < 25 else 2 if n < 66 else 1 if n < 126 else 0
                         for n in range(256)]
_RECEPTION_FLOOR_TONES = [2 if n < 54 else 1 if n < 79 else 0 for n in range(256)]


@lru_cache(maxsize=1)
def reception_background():
    # The walls and floor are photographic; the door is intentionally
    # absent from the plate, as are the innkeeper and the inspectable props.
    plate = _atlas('reception-photo.png').resize((160,64), Image.Resampling.BOX)
    return _room_with_skirt(plate,_RECEPTION_WALL_TONES)


def _room_with_skirt(plate, wall_tones):
    # The side walls in the photo are shallower than in the room
    # projection. Align their foot to the same slope as the side doors.
    scene = Image.new('L', plate.size)
    for x in range(160):
        side = max(0, 18-min(x,159-x))/18
        photo_foot = 48+round(2*side)
        wall_foot = 48+round(13*side)
        wall = plate.crop((x,0,x+1,photo_foot)).resize((1,wall_foot), Image.Resampling.BILINEAR)
        floor = plate.crop((x,photo_foot,x+1,64)).resize((1,64-wall_foot), Image.Resampling.BILINEAR)
        scene.paste(wall.point(wall_tones), (x,0))
        scene.paste(floor.point(_RECEPTION_FLOOR_TONES), (x,wall_foot))
        # Preserve the slim shadow under the skirting board when the
        # photo's wood tones would otherwise merge at Game Boy resolution.
        scene.putpixel((x,wall_foot),3)
    return scene


@lru_cache(maxsize=4)
def guest_corridor_material(kind):
    # Full-resolution crops of the agreed inn corridor reference,
    # independently exposed before being projected into the game map.
    i = ('floor','ceiling','plaster','wainscot').index(kind)
    plate = _atlas('guest-corridor-materials.png').crop((64*i,0,64*(i+1),64))
    return four_tones(plate, (32,32), trim=.04)


@lru_cache(maxsize=3)
def service_room_background(region):
    plate = _atlas('service-room-photo.png').resize((160,64), Image.Resampling.BOX)
    # Old annex is shadowier, but retain the same door and floor geometry.
    exposure = 10 if region == 3 else -5 if region == 4 else 0
    wall = [3 if n < 26+exposure else 2 if n < 64+exposure else
            1 if n < 129+exposure else 0 for n in range(256)]
    return _room_with_skirt(plate,wall)
