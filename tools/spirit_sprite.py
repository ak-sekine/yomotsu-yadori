"""Four DMG facing poses using a shared robe and distinct 8x8 heads.

All parts are native 2bpp sprite pixels: 0 transparent, 1 pale face,
2 grey cloth/hair, 3 dark ink. The left profile reuses the right profile
through the hardware X-flip flag. At most 20 common tiles are required.
"""
# Each distance uses an independently composed silhouette so a face is
# identifiable even after shrinking, rather than downsampling a photo.
# Head poses are (back, right profile, front), matching a relative facing
# of 0,1,2. Relative facing 3 flips the right profile.
HEADS = {
    1: (
        ("..3333..",".333333.",".332333.",".332233.",".333333.",".333333.","..3333..","...33..."),
        ("..3333..",".333113.",".333113.",".332131.",".33211..","..3321..","..333...","...33..."),
        ("..3333..",".331133.",".312213.",".313313.",".311113.",".312213.","..3223..","...33..."),
    ),
    2: (
        ("..3333..",".33233..",".33333..",".33333..","..333...","..333...","...33...","...33..."),
        ("..3333..",".33313..",".33311..",".33211..","..332...","..333...","...33...","...33..."),
        ("..3333..",".31113..",".31313..",".31113..","..323...","..333...","...33...","...33..."),
    ),
    3: (
        ("..333...",".33333..",".33233..","..333..."),
        ("..333...",".3331...",".33211..","..333..."),
        ("..333...",".31113..",".31313..","..323..."),
    ),
    4: (
        ("..333...","..333...","..333...","...3...."),
        ("..333...","..331...","..3311..","...3...."),
        ("..333...","..313...","..313...","...3...."),
    ),
}
ROBES = {
    1: (
        "......3333......",
        ".....333333.....",
        "....33223333....",
        "...3333333333...",
        "..333233332333..",
        "..333333333333..",
        "..333333333333..",
        ".33323333332333.",
        ".33323333332333.",
        ".33323333332333.",
        ".33333333333333.",
        "3333323333233333",
        "3333323333233333",
        "3333323333233333",
        "3333333333333333",
        "3333.333333.3333",
    ),
    2: (
        "...33333...",
        "..3332333..",
        ".333333333.",
        ".332333233.",
        ".332333233.",
        "33333333333",
        "33332323333",
        "3333.3.3333",
    ),
    3: (
        "..3333..",
        ".333333.",
        ".333233.",
        ".333333.",
        "33323333",
        "33323333",
        "33333333",
        "33.33.33",
    ),
    4: (
        "..333..",
        ".33333.",
        ".33323.",
        ".33333.",
        "3332333",
        "33.3.33",
    ),
}
HEAD_HEIGHT={1:8,2:8,3:4,4:4}


def _tile_parts(rows,x0,y0,attributes=0x10):
    assert rows and len(set(map(len,rows)))==1
    values={'.':0,'1':1,'2':2,'3':3}
    w,h=len(rows[0]),len(rows)
    result=[]
    for y in range(0,h,8):
        for x in range(0,w,8):
            tile=bytes(values[rows[y+r][x+c]] if y+r<h and x+c<w else 0
                       for r in range(8) for c in range(8))
            if any(tile):result.append((x0+x,y0+y,tile,attributes))
    return result


def spirit_parts(distance,relative):
    head=HEADS[distance][1 if relative==3 else relative]
    robe=ROBES[distance]
    # Coordinates relative to the sprite's center and top; independent
    # head alignment lets all three head images fit in one tile.
    head_parts=_tile_parts(head,-4,0,0x30 if relative==3 else 0x10)
    return head_parts+_tile_parts(robe,-(len(robe[0])//2),HEAD_HEIGHT[distance])


def spirit_height(distance):
    return HEAD_HEIGHT[distance]+len(ROBES[distance])
