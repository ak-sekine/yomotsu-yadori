import math
import runpy
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'tools'))
MODEL = runpy.run_path(Path(__file__).resolve().parents[1] / 'tools' / 'generate_prototype.py')
CELLS, DIRS = MODEL['CELLS'], MODEL['DIRS']
WALLS, TRACE, RENDER = MODEL['wall_edges'], MODEL['trace'], MODEL['view']


def walk_ray(origin, heading, column):
    """Independent grid traversal: stop when the ray exits the walkable set."""
    fx, fy = DIRS[heading]
    rx, ry = DIRS[(heading+1)%4]
    scan = (column+0.5-80)/(MODEL['PROJECTION']/2)
    dx, dy = fx+rx*scan, fy+ry*scan
    x, y = origin
    stepx, stepy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    dist_x, dist_y = (0.5/abs(dx) if dx else math.inf), (0.5/abs(dy) if dy else math.inf)
    from stages import DOORS, ROOM_SPECS, AT, REGIONS
    while True:
        if dist_x < dist_y:
            nxt, wall, dist = (x+stepx,y), (1 if stepx>0 else 3), dist_x
            dist_x += 1/abs(dx)
        else:
            nxt, wall, dist = (x,y+stepy), (2 if stepy>0 else 0), dist_y
            dist_y += 1/abs(dy)
        pair=frozenset(((x,y),nxt))
        shares_room = AT[x,y] in ROOM_SPECS or AT.get(nxt) in ROOM_SPECS
        if nxt not in CELLS or REGIONS[AT[nxt]] != REGIONS[AT[x,y]] or pair in DOORS or shares_room:
            return CELLS.index((x,y)), wall, 2*dist
        x,y = nxt


class PrototypeViewTests(unittest.TestCase):
    def test_opening_uses_four_story_lines_without_button_labels(self):
        pages = {name: lines for name, lines in MODEL['TEXT'].items() if name.startswith('Intro')}
        self.assertEqual(len(pages), 5)
        for name, lines in pages.items():
            with self.subTest(name=name):
                self.assertEqual(len(lines), 4)
                for line in lines:
                    self.assertTrue(line.strip())
                    self.assertNotRegex(line, r'^\s*A\s*[:：]')

    def test_intro_keeps_the_playable_room_and_only_overlays_the_host(self):
        from PIL import Image, ImageChops
        from stages import HUB_START
        heading=(MODEL['doorway_heading'](HUB_START)+2)%4
        playable=MODEL['direction_room'](HUB_START,heading)
        blank=MODEL['intro_room_scene'](False)
        scene=MODEL['intro_room_scene'](True)
        self.assertEqual(blank.tobytes(),playable.tobytes())
        host,mask=MODEL['seated_character']('host',34)
        silhouette=Image.new('L',scene.size)
        silhouette.paste(mask,((scene.width-host.width)//2,56-host.height))
        difference=ImageChops.difference(blank,scene)
        self.assertIsNone(ImageChops.multiply(difference,ImageChops.invert(silhouette)).getbbox())
        left,top,right,bottom=difference.getbbox()
        self.assertLessEqual(abs(left+right-160),2)
        self.assertGreaterEqual(top,22)
        self.assertLessEqual(top,24)
        self.assertEqual(bottom,56)

    def test_teacup_photo_has_four_tones_and_transparent_edges(self):
        from photo_art import teacup_photo
        art,mask = teacup_photo()
        self.assertEqual(art.size,(22,34))
        self.assertEqual({tone for tone, shown in zip(art.getdata(),mask.getdata()) if shown}, {0,1,2,3})
        self.assertEqual(mask.getpixel((0,0)),0)
        self.assertEqual(mask.getpixel((11,17)),255)
        for facing in range(4):
            inspect=MODEL['subject_scene']
            self.assertEqual(inspect(0,'note-cup',facing).tobytes(),
                             inspect(0,'teacup',facing).tobytes())

    def test_desk_inspection_is_centered_and_keeps_room_visible(self):
        from PIL import ImageChops
        from photo_art import writing_desk_photo
        art,mask=writing_desk_photo()
        self.assertEqual(mask.getpixel((31,22)),0)
        self.assertGreater(sum(a and g<2 for a,g in zip(mask.tobytes(),art.tobytes())),200)
        for room in (0,14,81):
            for facing in range(4):
                base=MODEL['direction_room'](room,facing)
                desk=MODEL['subject_scene'](room,'desk',facing)
                left,top,right,bottom=ImageChops.difference(base,desk).getbbox()
                self.assertLessEqual(abs(left+right-160),2)
                self.assertGreaterEqual(top,31)  # one-pixel silhouette above tabletop
                self.assertEqual(desk.getpixel((80,54)),base.getpixel((80,54)))

    def test_cup_and_desk_outlines_contrast_without_changing_background(self):
        from PIL import ImageFilter
        for room,subject in ((0,'teacup'),(14,'wick-desk'),(81,'desk')):
            art,mask=MODEL['centered_subject'](subject)
            dilated=mask.filter(ImageFilter.MaxFilter(3))
            for facing in range(4):
                base=MODEL['direction_room'](room,facing)
                result=MODEL['subject_scene'](room,subject,facing)
                edge_backgrounds=set()
                for a,m,d,b,r in zip(art.tobytes(),mask.tobytes(),dilated.tobytes(),
                                     base.tobytes(),result.tobytes()):
                    if m:
                        self.assertEqual(r,a)
                    elif d:
                        self.assertGreaterEqual(abs(r-b),2)
                        edge_backgrounds.add(b<2)
                    else:
                        self.assertEqual(r,b)
                self.assertGreater(len(edge_backgrounds),0)

    def test_floor_map_arrows_use_seven_pixels_in_each_direction(self):
        for arrow,tip,edges in zip(MODEL['floor_map_arrows'](),
                                   ((4,1),(7,4),(4,7),(1,4)),
                                   ((1,0),(0,1),(1,0),(0,1))):
            self.assertEqual(arrow.getbbox(),(1,1,8,8))
            x,y=tip
            dx,dy=edges
            self.assertEqual([arrow.getpixel((x+i*dx,y+i*dy)) for i in range(-3,4)],
                             [0,0,0,3,0,0,0])

    def test_floor_guest_room_numbers_are_decimal_and_unique_per_wing(self):
        from stages import REGIONS, ROOM_SPECS
        names=MODEL['floor_map_names']()
        for region in range(5):
            rooms=[name for c,name in names.items()
                   if REGIONS[c]==region and c in ROOM_SPECS and 'きゃくしつ' in name]
            numbers=[]
            for name in rooms:
                self.assertRegex(name,r' [0-9]+$')
                self.assertNotIn('はなれの',name)
                numbers.append(int(name.split()[-1]))
            self.assertEqual(sorted(numbers),list(range(1,len(rooms)+1)))
        self.assertNotIn('きゃくの いる へや',names[216])
        self.assertTrue(names[216].startswith('きゃくしつ '))

    def test_floor_maps_cover_the_inn_and_fit_the_display(self):
        names=MODEL['floor_map_names']()
        self.assertEqual(len(names),len(CELLS))
        self.assertEqual(names[81],'ちょうば')
        for region in range(5):
            coords,(width,height,left,top,span_x)=MODEL['floor_map_layout'](region)
            self.assertEqual(set(coords),{c for c,r in enumerate(MODEL['REGIONS']) if r==region})
            self.assertEqual(len(coords),len(set(coords.values())))
            self.assertEqual(span_x,max(1,width-19+1))
            self.assertLess(left+min(width,19)*8,160)
            self.assertLess(top+min(height,13)*8,128)
            for x,y in coords.values():
                self.assertTrue(0<=x<width and 0<=y<height)

    def test_floor_map_fills_only_non_walkable_cells_dark_gray(self):
        for region in range(5):
            coords,(width,height,left,top,_)=MODEL['floor_map_layout'](region)
            present=set(coords.values())
            for sx,sy in MODEL['floor_map_windows'](width,height):
                image=MODEL['floor_map_art'](region,sx,sy)
                self.assertEqual(image.getpixel((left-1,top)),0)
                self.assertEqual(image.getpixel((left,top-1)),0)
                for y in range(min(13,height-sy)):
                    for x in range(min(19,width-sx)):
                        l,t=left+x*8,top+y*8
                        tone=0 if (x+sx,y+sy) in present else 2
                        self.assertEqual(image.crop((l+1,t+1,l+8,t+8)).getextrema(),
                                         (tone,tone),(region,sx,sy,x,y))

    def test_floor_map_wall_lines_and_door_gaps_match_walkable_edges(self):
        from stages import AT, DOORS, PORTALS, REGIONS, REGION_TURNS, ROOM_SPECS
        types=set()
        for region in range(5):
            coords,(width,height,left,top,_)=MODEL['floor_map_layout'](region)
            seen=set()
            for sx,sy in MODEL['floor_map_windows'](width,height):
                image=MODEL['floor_map_art'](region,sx,sy)
                self.assertIsNotNone(image.crop((0,16,160,128)).getbbox())
                for cell,(x,y) in coords.items():
                    x,y=x-sx,y-sy
                    if not (0<=x<19 and 0<=y<13):
                        continue
                    seen.add(cell)
                    l,t=left+x*8,top+y*8
                    r,b=l+8,t+8
                    self.assertTrue(0<=l<r<160 and 16<=t<b<128)
                    self.assertEqual(set(image.crop((l+1,t+1,r,b)).getdata()),{0},
                                     'uniform white inside every cell')
                    edges=((l,t,1,0),(r,t,0,1),(l,b,1,0),(l,t,0,1))
                    for heading,(ex,ey,mx,my) in enumerate(edges):
                        local=(heading-REGION_TURNS[region])%4
                        dx,dy=DIRS[local]
                        cx,cy=CELLS[cell]
                        dst=(cx+dx,cy+dy)
                        other=AT.get(dst)
                        if (cell,local) in PORTALS or frozenset((CELLS[cell],dst)) in DOORS:
                            kind='door'
                        elif other is not None and REGIONS[other]==region and not (
                                cell in ROOM_SPECS or other in ROOM_SPECS):
                            kind='open'
                        else:
                            kind='wall'
                        types.add(kind)
                        with self.subTest(region=region,cell=cell,heading=heading,kind=kind):
                            edge=[image.getpixel((ex+i*mx,ey+i*my)) for i in range(1,8)]
                            self.assertEqual(edge,{'door':[3,3,0,0,0,3,3],
                                                   'open':[1]*7,'wall':[3]*7}[kind])
            self.assertEqual(seen,set(coords))
        self.assertEqual(types,{'door','open','wall'})

    def test_all_room_inspection_subjects_are_centered(self):
        from PIL import ImageChops
        for room in MODEL['ROOM_SPECS']:
            for target in MODEL['room_subjects'](room):
                subject=MODEL['canonical_subject'](target)
                if subject=='closet':
                    continue  # fixed on its mapped wall; hiding is a different view
                for facing in range(4):
                    original=MODEL['direction_room'](room,facing)
                    scene=MODEL['subject_scene'](room,target,facing)
                    bounds=ImageChops.difference(scene,original).getbbox()
                    self.assertIsNotNone(bounds,(room,target,facing))
                    self.assertLessEqual(abs(bounds[0]+bounds[2]-160),3,(room,target,facing))

    def test_wall_fixture_inspection_shows_detail_even_when_facing_away(self):
        from PIL import ImageChops
        for room,plain,clue in ((0,'shoji','note-shoji'),(11,'notice','note-scroll')):
            heading=next(d for d,k in MODEL['room_fixtures'](room) if k==plain)
            for facing in (heading,(heading+2)%4):
                base=MODEL['direction_room'](room,facing)
                scene=MODEL['subject_scene'](room,plain,facing)
                self.assertIsNotNone(ImageChops.difference(base,scene).getbbox())
                self.assertEqual(scene.tobytes(),MODEL['subject_scene'](room,clue,facing).tobytes())
                detail=MODEL['fixture_closeup'](plain)
                x=(160-detail.width)//2
                self.assertEqual(scene.crop((x,8,x+detail.width,8+detail.height)).tobytes(),
                                 detail.tobytes())

    def test_bucket_is_centered_even_when_facing_large_fixtures(self):
        from PIL import ImageChops
        from photo_art import bucket_photo
        art,mask = bucket_photo()
        self.assertEqual({tone for tone,shown in zip(art.tobytes(),mask.tobytes()) if shown},{0,1,2,3})
        self.assertEqual(mask.getpixel((0,0)),0)
        for room in (3,6,7,10,22):
            for facing in range(4):
                base=MODEL['direction_room'](room,facing)
                scene=MODEL['subject_scene'](room,'bucket',facing)
                left,top,right,bottom=ImageChops.difference(base,scene).getbbox()
                self.assertLessEqual(abs(left+right-160),2)
                self.assertGreaterEqual(top,24)
                self.assertLessEqual(bottom,57)

    def test_inspection_keeps_directional_architecture(self):
        from PIL import ImageChops
        from stages import ROOM_SPECS
        draw=MODEL['direction_room']
        inspect=MODEL['subject_scene']
        for room in ROOM_SPECS:
            for facing in range(4):
                original=draw(room,facing)
                for subject in MODEL['room_subjects'](room):
                    scene=inspect(room,subject,facing)
                    # Architectural targets are never duplicated in the
                    # foreground, and side-wall fixtures cannot disappear.
                    if MODEL['canonical_subject'](subject) == 'closet':
                        self.assertEqual(scene.tobytes(),original.tobytes())
                    else:
                        for box in ((0,0,18,64),(142,0,160,64)):
                            self.assertIsNone(ImageChops.difference(scene.crop(box),original.crop(box)).getbbox(),
                                              (room,subject,facing))
        # A wide centered prop still leaves the top of the doorway visible.
        room=81
        facing=MODEL['doorway_heading'](room)
        original=draw(room,facing)
        scene=inspect(room,'shelf',facing)
        self.assertEqual(scene.crop((60,8,100,16)).tobytes(),original.crop((60,8,100,16)).tobytes())

    def test_fixed_illustrations_never_paint_the_entrance(self):
        from unittest.mock import patch
        room = MODEL['room_scene']
        painted_art = []
        def record(kind):
            painted_art.append(kind)
            return MODEL['wall_art'](kind)
        with patch.dict(room.__globals__, {'wall_art': record}):
            for cell in MODEL['ROOM_SPECS']:
                room(cell)
            room(MODEL['HUB_START'],opening_host=True)
        self.assertTrue(painted_art)
        self.assertFalse({'wooddoor','fusuma'} & set(painted_art))

    def test_photographic_materials_cover_all_wings_and_game_scenes(self):
        from photo_art import photo, SEATED_CHARACTERS, seated_character
        for key in ('plaster','wainscot','floor','tatami','ceiling','oldplaster',
                    'paperlight','spirit'):
            sample=photo(key,(16,24))
            self.assertEqual(set(sample.tobytes()),{0,1,2,3},key)
        self.assertEqual(len({seated_character(key,34)[0].tobytes() for key in SEATED_CHARACTERS}),6)
        for room in MODEL['ROOM_SPECS']:
            image=MODEL['room_scene'](room)
            self.assertEqual(image.size,(160,64))
            self.assertEqual(set(image.tobytes()),{0,1,2,3},room)
        for special in ('mountain','closet_dark'):
            image=MODEL[special]()
            self.assertEqual(image.size,(160,64))
            self.assertGreater(len(set(image.tobytes())),1)
            self.assertLessEqual(max(image.tobytes()),3)

    def test_guest_room_plate_keeps_map_fixtures_directional(self):
        from PIL import ImageChops
        from stages import ARRIVALS, CLOSETS, GUEST_ROOMS
        plate = MODEL['guest_room_background']()
        self.assertEqual(set(plate.tobytes()), {0,1,2,3})
        self.assertEqual(GUEST_ROOMS, {i for i in MODEL['ROOM_SPECS']
                                       if 'きゃくしつ。' in ARRIVALS[i] or 'きゃくの いる へや。' in ARRIVALS[i]})
        for cell in GUEST_ROOMS:
            with self.subTest(cell=cell):
                self.assertEqual(MODEL['room_scene'](cell, inspected=False,
                                     default_window=False).tobytes(), plate.tobytes())
                headings = [MODEL['doorway_heading'](cell)]
                if cell in CLOSETS:
                    headings.append(CLOSETS[cell])
                for facing in headings:
                    result = MODEL['direction_room'](cell, facing)
                    # A front-facing fixture spans the center; none
                    # of the front/side fixtures can extend into the
                    # middle of the tatami flooring.
                    self.assertIsNotNone(ImageChops.difference(result,plate)
                                         .crop((57,8,103,48)).getbbox())
                    self.assertEqual(result.crop((24,49,136,64)).tobytes(),
                                     plate.crop((24,49,136,64)).tobytes())

    def test_reception_photo_is_distinct_and_keeps_the_door_directional(self):
        from PIL import ImageChops
        from stages import HUB_HOST
        plate = MODEL['reception_background']()
        self.assertEqual(set(plate.tobytes()), {0,1,2,3})
        self.assertNotEqual(plate.tobytes(), MODEL['guest_room_background']().tobytes())
        # Check the wall foot against the room geometry, including
        # both diagonals. Wood flooring must visibly contrast below it.
        for x, y in ((0,61),(9,54),(18,48),(80,48),(141,48),(150,54),(159,61)):
            self.assertEqual(plate.getpixel((x,y)),3)
            self.assertLess(plate.getpixel((x,y+1)),3)
        door = MODEL['doorway_heading'](HUB_HOST)
        render = MODEL['direction_room']
        self.assertEqual(render(HUB_HOST, door^2).tobytes(), plate.tobytes())
        front = ImageChops.difference(render(HUB_HOST, door), plate)
        left = ImageChops.difference(render(HUB_HOST, (door+1)%4), plate)
        right = ImageChops.difference(render(HUB_HOST, (door-1)%4), plate)
        x0, y0, x1, y1 = front.getbbox()
        self.assertEqual((x0,x1,y1), (56,104,48))
        self.assertIn(y0, (7,8))  # the darkest edge can match the beam
        self.assertLessEqual(left.getbbox()[2], 18)
        self.assertGreaterEqual(right.getbbox()[0], 142)

    def test_closet_uses_the_photograph_and_keeps_the_shelf_legible(self):
        from statistics import mean
        from photo_art import closet_photo
        plate = closet_photo((73,50))
        self.assertEqual(set(plate.tobytes()), {0,1,2,3})
        dark = mean(plate.crop((45,18,69,28)).tobytes())
        shelf = mean(plate.crop((43,29,69,32)).tobytes())
        door = mean(plate.crop((5,20,37,33)).tobytes())
        self.assertGreater(dark, shelf + .4)
        self.assertGreater(dark, door + .8)
        fixture = MODEL['wall_art']('closet')
        # The rendered leaf has a continuous outline on all four sides.
        for x in (30,69):
            self.assertTrue(all(fixture[x,y] == 3 for y in range(20,54)))
        for y in (20,53):
            self.assertTrue(all(fixture[x,y] == 3 for x in range(30,70)))
        self.assertTrue(all(fixture[67,y] == 1 for y in range(22,52)))
        # The leaf interior, shelf, opening and upper cabinet stay photographic.
        for box in ((5,15,37,43),(43,0,73,50),(0,0,73,12)):
            x0,y0,x1,y1 = box
            self.assertEqual(bytes(fixture[28+x,8+y] for y in range(y0,y1)
                                   for x in range(x0,x1)),plate.crop(box).tobytes())

    def test_fusuma_pulls_are_next_to_jambs_not_the_center(self):
        for art, y, left, right, center, tone in (
            (MODEL['wall_art']('fusuma'), 35, (19,25), (104,110), (50,62), 2),
            (MODEL['photo_fusuma'](), 33, (41,47), (83,89), (56,63), 3),
        ):
            for start, end in (left, right):
                self.assertIn(tone, [art[x,y] for x in range(start,end)])
            self.assertTrue(all(art[x,y] == 0 for x in range(*center)))
            self.assertTrue(all(art[x,y] == 0 for x in range(66,72)))

    def test_photo_fusuma_follows_the_map_instead_of_replacing_the_view(self):
        pos = CELLS.index((4,0))
        key = MODEL['NORTH_CORRIDOR_FUSUMA']
        self.assertEqual(key,(pos,0))
        self.assertIs(MODEL['ART'][key],MODEL['DOOR_ART'][key])
        self.assertEqual([MODEL['neighbor'](CELLS[pos],d) for d in range(4)], [MODEL['AT'][(4,-1)],30,MODEL['NO_CELL'],28])
        edges = tuple(WALLS(pos,0))
        hits = [TRACE(edges,col)[:3] for col in range(160)]
        self.assertEqual(hits[79],(pos,0,1))
        self.assertEqual(hits[0],(28,0,1))
        self.assertEqual(hits[-1],(30,0,1))
        self.assertTrue(all(heading==0 and depth==1 for _,heading,depth in hits))
        scene = RENDER(pos,0)
        self.assertEqual(scene.getpixel((80,6)),3,'directly adjacent door wall meets the ceiling')
        self.assertEqual(scene.getpixel((80,57)),3,'directly adjacent door wall meets the floor')
        # Turning right/left looks past the neighboring corridor tile,
        # rather than into the near side walls shown in the concept art.
        for heading in (1,3):
            hit=TRACE(tuple(WALLS(pos,heading)),79)
            self.assertGreater(hit[2],1)

    def test_guest_fusuma_keep_the_surrounding_wall_and_align_the_rails(self):
        from unittest.mock import patch
        arts=MODEL['ART']
        for key,art in MODEL['DOOR_ART'].items():
            cell,facing=key
            if MODEL['REGIONS'][cell]!=1 or cell in MODEL['ROOM_SPECS']:
                continue
            if art is not MODEL['photo_fusuma'](key==MODEL['NORTH_CORRIDOR_FUSUMA']):
                continue
            self.assertEqual([art[64,y] for y in (4,5,60,61)],[255,3,3,255])
            edges=tuple(WALLS(cell,facing))
            with patch.dict(RENDER.__globals__,{'ART':{k:v for k,v in arts.items() if k!=key}}):
                plain=RENDER(cell,facing)
            fitted=RENDER(cell,facing)
            self.assertNotEqual(fitted.tobytes(),plain.tobytes())
            for x in range(160):
                hit=TRACE(edges,x)
                if hit[:2]!=key:
                    continue
                u=min(127,int(hit[-1]*128))
                for y in range(7,57):
                    v=(y-6)*64//52
                    if art[u,v]==255:
                        self.assertEqual(fitted.getpixel((x,y)),plain.getpixel((x,y)),(key,x,y))

    def test_corridor_surfaces_use_full_photo_tones(self):
        from unittest.mock import patch
        from PIL import Image
        samples=MODEL['corridor_texture_samples']
        pose=(CELLS.index((0,4)),0)
        reference=RENDER(*pose)
        for kind in ('floor','ceiling','plaster','wainscot'):
            with self.subTest(kind=kind):
                flat=Image.new('L',(48,48),3 if kind=='plaster' else 0)
                with patch.dict(RENDER.__globals__,{'corridor_texture_samples':
                                lambda region: {**samples(region),kind:flat.load()}}):
                    no_texture=RENDER(*pose)
                changes=sum(a!=b for a,b in zip(reference.tobytes(),no_texture.tobytes()))
                self.assertGreater(changes,35,'photo material must visibly affect its own surface')

    def test_guest_corridor_projects_the_high_resolution_photo_crops(self):
        from photo_art import guest_corridor_material
        materials=MODEL['corridor_texture_samples'](1)
        self.assertEqual(set(materials),{'floor','ceiling','plaster','wainscot'})
        for name,sample in materials.items():
            expected=guest_corridor_material(name)
            self.assertEqual(expected.size,(32,32))
            self.assertEqual([sample[x,y] for y in range(32) for x in range(32)],
                             list(expected.tobytes()),name)

    def test_all_room_types_have_photographic_base_layers(self):
        from stages import ARRIVALS, HUB_HOST, REGIONS
        for cell in MODEL['ROOM_SPECS']:
            with self.subTest(cell=cell):
                if cell == HUB_HOST:
                    plate = MODEL['reception_background']()
                elif 'きゃくしつ。' in ARRIVALS[cell] or 'きゃくの いる へや。' in ARRIVALS[cell] or ARRIVALS[cell] == 'あきべや。':
                    plate = MODEL['guest_room_background']()
                else:
                    plate = MODEL['service_room_background'](REGIONS[cell])
                    self.assertNotEqual(plate.tobytes(),MODEL['guest_room_background']().tobytes())
                    self.assertEqual(plate.getpixel((80,48)),3)
                self.assertEqual(set(plate.tobytes()),{0,1,2,3})
                self.assertEqual(MODEL['room_scene'](cell, inspected=False,
                                     default_window=False).tobytes(), plate.tobytes())

    def test_shoji_occupies_only_part_of_the_upper_wall(self):
        from photo_art import shoji_window
        render=MODEL['panel_wall']
        materials=MODEL['corridor_texture_samples'](1)
        x0,y0,x1,y1=MODEL['WINDOW_BOX']
        self.assertLessEqual(y1,MODEL['WAIST_Y'])
        self.assertLess(x1-x0,128*.6)
        for y in range(64):
            for x in range(128):
                sample=render(materials,True,x,y,26)
                if x0<=x<x1 and y0<=y<y1:
                    self.assertEqual(sample,shoji_window((x1-x0,y1-y0)).getpixel((x-x0,y-y0)))
                else:
                    self.assertEqual(sample,render(materials,False,x,y,26))
        pos=CELLS.index((0,1))
        self.assertIn((pos,3),MODEL['SHOJI_WALLS'])
        self.assertNotIn((pos,3),MODEL['DOOR_ART'])
        self.assertEqual(MODEL['neighbor'](CELLS[pos],3),MODEL['NO_CELL'])

    def test_same_shoji_wall_is_visible_from_both_sides_and_straight_on(self):
        from unittest.mock import patch
        from PIL import ImageChops
        pos = CELLS.index((0,3))
        key = (pos,3)
        windows = MODEL['SHOJI_WALLS']
        self.assertIn(key,windows)
        # The reported view, the view across the window, and the opposite
        # approach must all show the same fixed decoration.
        for origin,direction in (((0,4),0),((0,3),3),((0,2),2)):
            with self.subTest(origin=origin,direction=direction):
                camera = CELLS.index(origin)
                scene = RENDER(camera,direction)
                with patch.dict(RENDER.__globals__, {'SHOJI_WALLS': windows-{key}}):
                    plain = RENDER(camera,direction)
                diff = ImageChops.difference(scene,plain).getbbox()
                self.assertIsNotNone(diff)
                self.assertLessEqual(diff[3],MODEL['HORIZON'])
                edges = tuple(WALLS(camera,direction))
                self.assertTrue(all(TRACE(edges,x)[:2] == key
                                    for x in range(diff[0],diff[2])))
        # A plain north face in the main wing must not acquire a window
        # just because the player sees it from the side.
        plain_wall = (CELLS.index((3,4)),2)
        self.assertNotIn(plain_wall,windows)
        self.assertNotEqual(MODEL['sight_neighbor']((3,4),2),MODEL['NO_CELL'], 'new annex passage is open rather than a false wall')

    def test_view_bank_tile_reuse_cannot_move_the_dark_outline(self):
        # Tiles 0 and 1 share the outline; tile 2 has it in another pixel.
        pixels=[bytes([3,1,0]),bytes([3,2,0]),bytes([0,1,3])]
        original=[0,1,2]
        actual=MODEL['limit_local_tiles'](original,{},pixels,limit=2)
        self.assertEqual(len(set(actual)),2)
        self.assertEqual([p==3 for t in actual for p in pixels[t]],
                         [p==3 for t in original for p in pixels[t]])

    def test_all_columns_at_all_poses_hit_the_first_solid_edge(self):
        for pos, origin in enumerate(CELLS):
            for direction in range(4):
                edges = tuple(WALLS(pos,direction))
                for col in range(160):
                    cell, heading, depth, _, _ = TRACE(edges,col)
                    ec, eh, ed = walk_ray(origin,direction,col)
                    self.assertEqual((cell,heading), (ec,eh), (pos,direction,col))
                    self.assertAlmostEqual(depth,ed)

    def test_draws_visible_outline_at_changes_of_wall_plane(self):
        transitions = 0
        for cell in range(len(CELLS)):
            for heading in range(4):
                image = RENDER(cell,heading)
                self.assertEqual(image.size,(160,64))
                edges=tuple(WALLS(cell,heading))
                hits=[TRACE(edges,col) for col in range(160)]
                for col,(before,after) in enumerate(zip(hits,hits[1:])):
                    if before[2] == after[2] or not (before[3] and after[3]):
                        continue
                    x,hit=(col,before) if before[2] < after[2] else (col+1,after)
                    h=max(1,round(26/hit[2]))
                    self.assertEqual(image.crop((x,32-h,x+1,32+h)).tobytes(),bytes([3])*2*h)
                    transitions+=1
        self.assertGreaterEqual(transitions,4)

    def test_each_chapter_has_two_routes_and_doors_only_transfer_the_player(self):
        from collections import deque
        from stages import AT, CLOSETS
        region = MODEL['REGIONS']
        def path_between(start, end, wing, blocked=()):
            todo, visited = deque([[start]]), {start, *blocked}
            while todo:
                path = todo.popleft()
                if path[-1] == end:
                    return path
                for heading in range(4):
                    nxt = MODEL['neighbor'](CELLS[path[-1]],heading)
                    if nxt != MODEL['NO_CELL'] and region[nxt] == wing and nxt not in visited:
                        visited.add(nxt)
                        todo.append(path+[nxt])
            return None

        self.assertEqual(len(CELLS), len(set(CELLS)))
        self.assertEqual(len(CELLS), 322)
        # From opposite corners, block all internal cells of the first route.
        # The player must still be able to get there without reusing its corridor.
        for wing, left in enumerate((0,7,14), 1):
            start, end = AT[left,0], AT[left+5,4]
            first = path_between(start,end,wing)
            self.assertEqual(len(first),10)
            second = path_between(start,end,wing,first[1:-1])
            self.assertEqual(len(second),10)
            for route in (first,second):
                cover = {MODEL['neighbor'](CELLS[p],d) for p in route for d in range(4)}
                self.assertTrue(cover & CLOSETS.keys())
        from stages import PORTALS, GATES, PROPS
        self.assertEqual(len(PORTALS),8)
        self.assertEqual([mask for _,_,mask in GATES],[0,1,3,7])
        for (cell,d),(other,b,mask) in PORTALS.items():
            self.assertNotEqual(region[cell],region[other])
            self.assertEqual(PORTALS[other,b][:2],(cell,d))
            self.assertEqual(MODEL['neighbor'](CELLS[cell],d),MODEL['NO_CELL'])
            self.assertEqual(MODEL['sight_neighbor'](CELLS[cell],d),MODEL['NO_CELL'])
            self.assertEqual(MODEL['next_step'](cell,other),MODEL['NO_CELL'])
        self.assertEqual({c for c in PROPS if region[c]==0},{81})
        self.assertEqual(MODEL['SPAWNS'][0],255)
        for room,entry in ((102,85),(103,84)):
            self.assertEqual(region[room],0)
            self.assertEqual(MODEL['neighbor'](CELLS[entry],0),room)
            self.assertEqual(MODEL['neighbor'](CELLS[room],2),entry)
            self.assertIsNotNone(path_between(80,room,0))
            self.assertIn(room,CLOSETS)

    def test_hub_has_no_optional_worldbuilding_notes(self):
        from stages import REGIONS
        from puzzles import ROOM_TARGETS
        hub={(room,action) for room,targets in ROOM_TARGETS.items() if REGIONS[room]==0
             for _,action,_ in targets}
        self.assertFalse(any(action.startswith('Lore') for _,action in hub))
        self.assertTrue({(80,'InspectDiary'),(80,'Screen'),(80,'Cup'),(80,'Scroll'),
                         (81,'InspectHost'),(81,'HubMapFound'),(102,'HubCrystalClue'),
                         (103,'HubNoiseClue')} <= hub)
        for note in ('LoreInn','LoreNewGhosts','LorePurification','LoreBody','LoreRelics'):
            self.assertTrue(any(action==note for room,targets in ROOM_TARGETS.items()
                                if REGIONS[room]!=0 for _,action,_ in targets),note)

    def test_hub_and_wings_have_continuous_cardinal_orientation(self):
        from stages import GATES, WORLD_CELLS, REGIONS, world_facing, STAGE_GATES
        self.assertEqual(len(set(WORLD_CELLS)),len(CELLS))
        self.assertEqual([heading for (_,heading),_,_ in GATES],[0,1,3,2])
        self.assertEqual(WORLD_CELLS[83],(0,0))
        for region,((home,heading),(gate,back),_) in enumerate(GATES,1):
            dx,dy=DIRS[heading]
            self.assertEqual(WORLD_CELLS[home],(dx,dy))
            self.assertEqual(world_facing(region,back),(heading+2)%4)
            # Every cell in the wing must lie on or farther outward than
            # its entrance; its return door is on the hub-facing edge.
            gx,gy=WORLD_CELLS[gate]
            self.assertGreater(gx*dx+gy*dy,1)
            for c,r in enumerate(REGIONS):
                if r==region:
                    x,y=WORLD_CELLS[c]
                    self.assertGreaterEqual((x-gx)*dx+(y-gy)*dy,0)
            self.assertEqual(MODEL['neighbor'](CELLS[gate],back),MODEL['NO_CELL'])
            self.assertNotEqual(MODEL['neighbor'](CELLS[gate],(back+2)%4),MODEL['NO_CELL'])

    def test_only_rooms_have_commands_and_each_has_a_real_partition(self):
        from stages import AT, CLOSETS, DOORS, PROPS, ROOM_SPECS
        neighbor, sight = MODEL['neighbor'], MODEL['sight_neighbor']
        self.assertEqual(len(ROOM_SPECS), 87)
        self.assertTrue(set(CLOSETS) | set(PROPS) <= ROOM_SPECS.keys())
        self.assertEqual(len(DOORS), len(ROOM_SPECS))
        for cell,(entry,_) in ROOM_SPECS.items():
            pos=CELLS[cell]
            direction=DIRS.index((entry[0]-pos[0],entry[1]-pos[1]))
            opposite=(direction+2)%4
            self.assertNotIn(AT[entry], ROOM_SPECS)
            self.assertEqual([neighbor(pos,d) for d in range(4) if neighbor(pos,d)!=MODEL['NO_CELL']], [AT[entry]])
            self.assertEqual(neighbor(entry,opposite), cell)
            for c,d in ((cell,direction),(AT[entry],opposite)):
                self.assertEqual(sight(CELLS[c],d),MODEL['NO_CELL'], 'partition blocks line of sight')
                self.assertIn((c,d),MODEL['DOOR_ART'])
                self.assertEqual(TRACE(tuple(WALLS(c,d)),79)[:2], (c,d))
                self.assertIn(3, RENDER(c,d).crop((45,15,115,47)).tobytes(), 'door has visible art')

    def test_wooden_door_keeps_the_photographed_slab(self):
        from collections import Counter
        from photo_art import wooddoor
        x0,y0,x1,y1=MODEL['PROP_BOX']['wooddoor']
        w,h=x1-x0-3,y1-y0-3
        expected=wooddoor((w,h))
        # No opaque flat rail or handle may replace the original pixels.
        door=MODEL['DOOR_ART'][CELLS.index((0,0)),0]
        self.assertEqual(bytes(door[x+x0+2,y+y0+2] for y in range(h) for x in range(w)),
                         expected.tobytes())
        counts=Counter(expected.tobytes())
        self.assertEqual(set(counts),{0,1,2,3})
        self.assertLess(max(counts.values()),w*h*.82)
        self.assertEqual(MODEL['neighbor']((0,0),0),3)

    def test_talkable_guests_stay_inside_rooms(self):
        from stages import RESIDENTS, ROOM_SPECS, SPAWNS
        self.assertEqual(len(RESIDENTS),17)
        self.assertTrue(RESIDENTS.keys() <= ROOM_SPECS.keys())
        self.assertFalse(RESIDENTS.keys() & set(SPAWNS))
        for room,(panel,facing) in RESIDENTS.items():
            self.assertNotIn((room,facing),MODEL['DOOR_ART'])
            from puzzles import CLUES
            self.assertEqual(len((MODEL['TEXT'] | CLUES)[panel]),3 if panel == 'GuestStaff' or (panel.startswith('AnnexGuestTalk') and panel != 'AnnexGuestTalk7') else 4)

    def test_room_characters_use_full_body_cutouts_without_hiding_room_props(self):
        from PIL import Image, ImageChops
        from unittest.mock import patch
        render = MODEL['room_scene']
        sample = MODEL['seated_character']
        for cell,kind in MODEL['ROOM_CHARACTERS'].items():
            with self.subTest(cell=cell,kind=kind):
                figure,mask = sample(kind,34)
                self.assertEqual(mask.getbbox()[1::2],(0,34))
                self.assertGreater(mask.crop((0,27,mask.width,34)).getbbox()[2],mask.width//2)
                scene = render(cell)
                with patch.dict(render.__globals__, {'seated_character': lambda k,h:
                                (figure,Image.new('L',mask.size))}):
                    background = render(cell)
                left,top,right,bottom = ImageChops.difference(scene,background).getbbox()
                self.assertLessEqual(abs(left+right-160),3)
                self.assertLessEqual(top,24)
                self.assertEqual(bottom,56)
                self.assertLess(right,109)
                if cell in (81,4):
                    with patch.dict(render.__globals__, {'PROPS': {}}):
                        no_prop = render(cell)
                    self.assertIsNotNone(ImageChops.difference(scene,no_prop).getbbox())

    def test_inspection_targets_are_furnishings_not_discovered_notes(self):
        from puzzles import ROOM_TARGETS, CLUES
        # Every room retains four distinct object choices. Information is
        # revealed by inspecting a furnishing, not by a spoiler menu label.
        self.assertEqual(len(ROOM_TARGETS),87)
        for cell,targets in ROOM_TARGETS.items():
            with self.subTest(cell=cell):
                labels=[entry[0] for entry in targets]
                self.assertEqual(len(set(labels)),4)
                self.assertFalse(any('メモ' in label or 'の ふだ' in label or label in (
                    'あきびん','あぶらを こす ぬの','おおきい おもり','とうろうの しん',
                    'やどちょう','やどの ちず','おくりびの おふだ') for label in labels))
        cases=((0,1,'ゆのみ','Cup','teacup'),
               (18,1,'つくえ','KnobClue','note-desk'),
               (19,1,'しょうじ','Screen','shoji'),
               (5,2,'つくえ','KnobClue','note-desk'),
               (4,0,'たな','InspectMatchShelf','shelf'),
               (4,3,'しまの はこ','GiveMatch','box:striped'),
               (5,3,'ゆのみ','Cup','teacup'),
               (0,3,'しょうじ','Screen','shoji'),
               (9,0,'とだな','TakeBottle','bottle-cabinet'),
               (10,3,'かご','ExchangePickup1','linen-basket'),
               (14,0,'つくえ','PrepareWick','wick-desk'),
               (24,1,'どうぐばこ','TakeWeight','weight-box'))
        for room,index,label,handler,art in cases:
            self.assertEqual(ROOM_TARGETS[room][index],(label,handler,art))
        for clue in ('ReadLaundry','KnobClue','WickClue','StandClue'):
            self.assertIn('メモ', CLUES[clue][0])
            self.assertLessEqual(len(CLUES[clue]),4)
        used_handlers = {action for targets in ROOM_TARGETS.values() for _, action, _ in targets}
        self.assertTrue(used_handlers.isdisjoint({'DrawerClue','CatchClue','CordClue','VentClue','LidClue','FillClue'}))

    def test_expanded_maps_have_local_ids_and_connected_annexes(self):
        from collections import Counter, deque
        from stages import REGIONS, RELOCATED_ROOMS, EXPANSION_CORRIDORS, ROOM_SPECS
        counts=Counter(REGIONS)
        baseline={1:27,2:27,3:26,4:15}
        for r,old in baseline.items():
            self.assertGreaterEqual(counts[r],old*3)
            self.assertLessEqual(counts[r],old*4)
            local=MODEL['LOCAL_TO_GLOBAL'][r]
            self.assertEqual({c for c in local if c!=MODEL['NO_CELL']}, {i for i,x in enumerate(REGIONS) if x==r})
            self.assertEqual(len(local),128)
            self.assertTrue(all(MODEL['GLOBAL_TO_LOCAL'][c]==i for i,c in enumerate(local) if c!=MODEL['NO_CELL']))
        self.assertEqual(counts[0],9)
        self.assertEqual(len(RELOCATED_ROOMS),7)
        self.assertTrue({4,8,15} <= RELOCATED_ROOMS.keys())
        for cell in (4,8,15):
            self.assertGreaterEqual(CELLS[cell][1],17)
        for old,new in RELOCATED_ROOMS.items():
            self.assertIn(old,ROOM_SPECS);self.assertIn(new,ROOM_SPECS)
        # Global index 255 is a real cell, not a wall sentinel.
        self.assertEqual(MODEL['NO_CELL'],65535)
        self.assertIn(255,MODEL['GLOBAL_TO_LOCAL'])
        self.assertTrue(any(MODEL['neighbor'](CELLS[255],d)!=MODEL['NO_CELL'] for d in range(4)))
        for region in range(1,5):
            members={i for i,r in enumerate(REGIONS) if r==region}
            corridors=members-ROOM_SPECS.keys()
            def reachable(blocked):
                start=next(iter(corridors-blocked));seen={start};todo=deque([start])
                while todo:
                    c=todo.popleft()
                    for d in range(4):
                        n=MODEL['neighbor'](CELLS[c],d)
                        if n in corridors and n not in blocked and n not in seen:
                            seen.add(n);todo.append(n)
                return seen
            self.assertEqual(reachable(set()),corridors)
            for c in corridors & EXPANSION_CORRIDORS.keys():
                self.assertEqual(reachable({c}),corridors-{c})

    def test_exactly_one_exchange_per_exploration_wing(self):
        from stages import EXCHANGE_GUEST_ROOMS, ANNEX_GUEST_ROOMS, REGIONS
        from puzzles import ROOM_TARGETS, EXCHANGES, TOOL_LABELS
        from collections import Counter
        self.assertEqual(Counter(REGIONS[c] for c in EXCHANGE_GUEST_ROOMS), {1:1,2:1,3:1,4:1})
        self.assertEqual(len(EXCHANGES),4)
        self.assertEqual(len(TOOL_LABELS),21)
        self.assertEqual(TOOL_LABELS[-1],'すいしょうだま')
        self.assertEqual(len(ANNEX_GUEST_ROOMS)-len(EXCHANGE_GUEST_ROOMS),8)
        for c in ANNEX_GUEST_ROOMS:
            action=ROOM_TARGETS[c][0][1]
            self.assertEqual(action.startswith('ExchangeGuest'), c in EXCHANGE_GUEST_ROOMS)
        for guest,source,*_ in EXCHANGES:
            self.assertNotEqual(guest,source)
            self.assertEqual(REGIONS[guest],REGIONS[source])

    def test_optional_closets_are_local_distinct_refuges(self):
        from stages import LOCKED_REFUGES,ADDITIONAL_LOCKED_REFUGES,CLOSETS,REGIONS,ROOM_SPECS
        from puzzles import ROOM_TARGETS,CLOSET_KEYS,EXCHANGES
        self.assertEqual([REGIONS[room] for room in LOCKED_REFUGES],[1,2,3,4])
        names=MODEL['floor_map_names']()
        self.assertEqual(LOCKED_REFUGES[0],162)
        self.assertEqual(names[162],'きゃくしつ 1')
        self.assertEqual(names[129],'きゃくしつ 13')
        self.assertNotIn(129,LOCKED_REFUGES)
        self.assertEqual(len(set(CLOSET_KEYS)),4)
        for i,(room,trade) in enumerate(zip(LOCKED_REFUGES,EXCHANGES)):
            self.assertIn(room,CLOSETS)
            self.assertNotIn(room,trade[:2])
            self.assertEqual(trade[4:],('wClosetKeys',i))
            self.assertIn('HideInCloset',[action for _,action,_ in ROOM_TARGETS[room]])
        self.assertEqual([REGIONS[room] for room in ADDITIONAL_LOCKED_REFUGES],[1,2,3,4])
        all_locks=set(LOCKED_REFUGES+ADDITIONAL_LOCKED_REFUGES)
        self.assertEqual(len(all_locks),8)
        for i,room in enumerate(ADDITIONAL_LOCKED_REFUGES):
            self.assertIn(room,CLOSETS)
            self.assertNotIn(room,EXCHANGES[i][:2])
            self.assertNotIn('fusuma',ROOM_SPECS[room])
            self.assertIn('HideInCloset',[a for _,a,_ in ROOM_TARGETS[room]])
        guest_rooms=[room for room in ROOM_SPECS if REGIONS[room]==1]
        # The keyed room counts toward the half, even when not opened.
        for wing, expected in enumerate((11,11,12,6),1):
            rooms={room for room in ROOM_SPECS if REGIONS[room]==wing}
            self.assertEqual(len(rooms.intersection(CLOSETS)),expected)
            self.assertLessEqual(2*expected,len(rooms))
        # In the larger wings an unlocked refuge remains reachable
        # within six movement steps of any corridor, without its trade.
        from collections import deque
        for wing in (2,3,4):
            refuge = set(CLOSETS).difference(all_locks)
            distance = {room:0 for room in refuge if REGIONS[room]==wing}
            queue = deque(distance)
            while queue:
                cell = queue.popleft()
                for d in range(4):
                    neighbor=MODEL['neighbor'](CELLS[cell],d)
                    if neighbor != MODEL['NO_CELL'] and REGIONS[neighbor]==wing and neighbor not in distance:
                        distance[neighbor]=distance[cell]+1
                        queue.append(neighbor)
            self.assertLessEqual(max(distance[cell] for cell in distance if cell not in ROOM_SPECS),6)
        self.assertEqual(sum(room not in CLOSETS for room in guest_rooms),12)
        self.assertEqual(names[5],'きゃくしつ 3')
        self.assertNotIn(5,CLOSETS)
        self.assertNotIn('closet', [kind for _,kind in MODEL['room_fixtures'](5)])
        self.assertEqual(ROOM_TARGETS[5][0][1],'InspectKeyBox')
        for room in guest_rooms:
            actions=[action for _,action,_ in ROOM_TARGETS[room]]
            self.assertEqual('HideInCloset' in actions, room in CLOSETS)
            self.assertEqual(len(set(label for label,_,_ in ROOM_TARGETS[room])),4)

    def test_locked_guest_room_is_empty_and_only_has_flavor(self):
        from stages import GUEST_REFUGE_ROOM, LOCKED_REFUGES, RESIDENTS
        from puzzles import ROOM_TARGETS
        self.assertNotIn(GUEST_REFUGE_ROOM,RESIDENTS)
        self.assertNotIn(GUEST_REFUGE_ROOM,MODEL['ROOM_CHARACTERS'])
        self.assertEqual(MODEL['floor_map_names']()[161],'きゃくしつ 2')
        self.assertIn(161,RESIDENTS)
        self.assertNotIn(161,LOCKED_REFUGES)
        self.assertEqual([action for _,action,_ in ROOM_TARGETS[GUEST_REFUGE_ROOM]],
                         ['LockedGuestScroll','HideInCloset','LockedGuestDesk','LockedGuestCup'])

    def test_guest_room_one_uses_a_wooden_slider_with_a_keyhole(self):
        from stages import AT, GUEST_REFUGE_ROOM, ROOM_SPECS
        door=MODEL['doorway_heading'](GUEST_REFUGE_ROOM)
        hall=AT[ROOM_SPECS[GUEST_REFUGE_ROOM][0]]
        outer=MODEL['DOOR_ART'][hall,door^2]
        self.assertEqual(ROOM_SPECS[GUEST_REFUGE_ROOM][1],'lock-slider')
        self.assertEqual(ROOM_SPECS[5][1],'fusuma')
        self.assertEqual(outer[30,32],255,'original corridor wall continues beside the jamb')
        self.assertEqual(outer[68,37],3)
        self.assertEqual(outer[66,37],0,'keyhole contrasts with its plate')
        self.assertIn((door,'lock-slider'),MODEL['room_fixtures'](GUEST_REFUGE_ROOM))

    def test_private_view_compression_round_trips_with_overlap(self):
        cases=(bytes(2048),bytes(range(256))*8,bytes((i*17+i//7)%256 for i in range(2048)),
               bytes([1,2,3])*683)
        for raw in cases:
            compressed=MODEL['compress_tiles'](raw)
            decoded=bytearray();p=0
            while compressed[p]:
                code=compressed[p];p+=1
                if code<128:
                    decoded+=compressed[p:p+code];p+=code
                else:
                    distance=compressed[p];p+=1
                    self.assertGreater(distance,0)
                    self.assertLessEqual(distance,len(decoded))
                    for _ in range((code&127)+3): decoded.append(decoded[-distance])
            self.assertEqual(bytes(decoded),raw)
        self.assertLess(len(MODEL['compress_tiles'](cases[0])),64)

    def test_interactables_and_hiding_spaces_are_drawn_on_solid_walls(self):
        facing = MODEL['PROP_FACES'] | MODEL['HIDE_FACES']
        for cell,direction in facing.items():
            self.assertEqual(MODEL['neighbor'](CELLS[cell],direction),MODEL['NO_CELL'])
            self.assertIn((cell,direction), MODEL['ART'])
        self.assertEqual(set(MODEL['REGIONS']), {0,1,2,3,4})

if __name__ == '__main__':
    unittest.main()
