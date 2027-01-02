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
    back=MODEL['CAMERA_BACK']/2
    dist_x, dist_y = ((.5+back*fx*stepx)/abs(dx) if dx else math.inf), ((.5+back*fy*stepy)/abs(dy) if dy else math.inf)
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
        self.assertEqual(len(pages), 6)
        for name, lines in pages.items():
            with self.subTest(name=name):
                self.assertEqual(len(lines), 4)
                for line in lines:
                    self.assertTrue(line.strip())
                    self.assertNotRegex(line, r'^\s*A\s*[:：]')

    def test_intro_keeps_the_playable_room_and_only_overlays_the_host(self):
        from PIL import ImageChops
        from stages import HUB_START
        heading=(MODEL['doorway_heading'](HUB_START)+2)%4
        playable=MODEL['direction_room'](HUB_START,heading)
        blank=MODEL['intro_room_scene'](False)
        scene=MODEL['intro_room_scene'](True)
        self.assertEqual(blank.tobytes(),playable.tobytes())
        x0,y0,x1,y1=MODEL['INSPECTION_FRAME']
        frame=(x0,y0,x1+1,y1+1)
        portrait=MODEL['inspection_window']('person:host')
        self.assertEqual(scene.crop(frame).tobytes(),portrait.crop(frame).tobytes())
        for y in range(scene.height):
            for x in range(scene.width):
                if not (x0<=x<=x1 and y0<=y<=y1):
                    self.assertEqual(scene.getpixel((x,y)),blank.getpixel((x,y)))
        self.assertEqual(scene.tobytes(),MODEL['inspection_preview'](HUB_START,'person:host',heading).tobytes())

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

    def test_desk_inspection_is_centered_and_opaque(self):
        from photo_art import writing_desk_photo
        art,mask = writing_desk_photo()
        self.assertEqual(mask.getpixel((31,22)),0)
        self.assertGreater(sum(a and g<2 for a,g in zip(mask.tobytes(),art.tobytes())),200)
        content,shape,at=MODEL['inspection_content']('desk')
        self.assertEqual(content.size,shape.size)
        self.assertLessEqual(abs(at[0]*2+content.width-160),1)
        expected=MODEL['inspection_window']('desk')
        for room in (0,14,81):
            for facing in range(4):
                desk=MODEL['subject_scene'](room,'desk',facing)
                self.assertEqual(desk.tobytes(),expected.tobytes())

    def test_cup_and_desk_outlines_contrast_on_solid_background(self):
        from PIL import Image,ImageFilter,ImageDraw
        for subject in ('teacup','wick-desk','desk'):
            art,mask,at=MODEL['inspection_content'](subject)
            result=MODEL['inspection_window'](subject)
            shape=Image.new('L',result.size,0);shape.paste(mask,at)
            pixels=Image.new('L',result.size,0);pixels.paste(art,at)
            dilated=shape.filter(ImageFilter.MaxFilter(3))
            expected=Image.new('L',result.size,2)
            draw=ImageDraw.Draw(expected);draw.rectangle(MODEL['INSPECTION_FRAME'],fill=3)
            draw.rectangle(MODEL['INSPECTION_INNER'],fill=0)
            for a,m,d,b,r in zip(pixels.tobytes(),shape.tobytes(),dilated.tobytes(),expected.tobytes(),result.tobytes()):
                if m:self.assertEqual(r,a)
                elif d:self.assertEqual(r,3)
                else:self.assertEqual(r,b)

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
                self.assertRegex(name,r'^きゃくしつ [0-9]+$')
                numbers.append(int(name.split()[-1]))
            self.assertEqual(sorted(numbers),list(range(1,len(rooms)+1)))
        self.assertNotIn('きゃくの いる へや',names[216])
        self.assertTrue(names[216].startswith('きゃくしつ '))

    def test_place_names_omit_redundant_building_prefixes(self):
        from stages import ARRIVALS, REGIONS, ROOM_SPECS, TEXT, floor_map_names
        from puzzles import CLUES
        names=floor_map_names()
        prefixes=('おもやの ', 'ほんかんの ', 'きゃくしつとうの ',
                  'ちゅうぼうとうの ', 'ちゅうぼうの ', 'きゅうかんの ',
                  'みおくりとうの ', 'はなれの ')
        for cell,name in names.items():
            with self.subTest(cell=cell):
                # Gate labels identify the destination and must stay intact.
                if not name.endswith('とびら'):
                    self.assertFalse(name.startswith(prefixes),name)
                self.assertEqual(TEXT[f'Arrival{cell}'],(ARRIVALS[cell],))
        for region,expected in enumerate((9,19,4,19,3)):
            self.assertEqual(sum(REGIONS[c]==region and ARRIVALS[c]=='きゃくしつ。'
                                 for c in ROOM_SPECS),expected)
        self.assertEqual(names[11],'こべや')
        self.assertEqual(names[6],'しごとべや')
        self.assertEqual(names[315],'こべや 1')
        self.assertEqual(names[313],'こべや 4')
        self.assertEqual(CLUES['WickClue'], ('おぼんの うらに メモが ある。',
            f'「しんは {names[14].split()[-1]}ばんの きゃくしつの',' つくえで きる」'))
        self.assertIn(f'{names[16].split()[-1]}ばんの きゃくしつ',TEXT['ReadOld'][-1])
        self.assertIn(f'{names[187].split()[-1]}ばんの ものおき',CLUES['BottleCabinetLocked'][2])
        self.assertEqual(names[82],'きゃくしつとうの とびら')
        self.assertEqual(names[85],'きゅうかんへの とびら')
        self.assertEqual(names[318],'おもやに もどる とびら')

    def test_creaky_floor_hint_states_the_safe_next_step(self):
        self.assertEqual(MODEL['TEXT']['CreakFloor'],
                         ('ゆかいたが ゆるんでいる。','そっと あるけば','おとを たてずに すすめそうだ。'))

    def test_baskets_distinguish_towel_soap_and_nonessential_objects(self):
        from puzzles import ROOM_TARGETS, TOOL_LABELS, EXCHANGES, CLUES
        self.assertEqual(TOOL_LABELS[6],'てぬぐい')
        self.assertEqual(EXCHANGES[1][2],'せっけん')
        self.assertEqual(ROOM_TARGETS[7][3],('かご','TakeCloth','linen-basket'))
        self.assertEqual(ROOM_TARGETS[10][3],('かご','ExchangePickup1','soap-basket'))
        self.assertEqual(ROOM_TARGETS[3][3],('かご','TakeDrawerKey','key-basket'))
        self.assertTrue(all(art=='comb-basket' for targets in ROOM_TARGETS.values()
                            for _,action,art in targets if action=='Cloth'))
        self.assertIn('てぬぐい', ''.join(CLUES['FilterClue']))
        self.assertIn('せっけん', ''.join(CLUES['ExchangeAsk1']))
        self.assertNotIn('ぬの', ''.join(CLUES['Cloth']))

    def test_kitchen_storage_room_names_and_clues(self):
        from stages import REGIONS, ROOM_SPECS, ARRIVALS, TEXT, floor_map_names
        from puzzles import CLUES
        names=floor_map_names()
        rooms=[c for c in ROOM_SPECS if REGIONS[c]==2 and 'ものおき' in ARRIVALS[c]]
        self.assertEqual(len(rooms),14)
        self.assertTrue(all(ARRIVALS[c]=='ものおき。' for c in rooms))
        self.assertEqual(sorted(int(names[c].split()[-1]) for c in rooms),list(range(1,15)))
        number=names[9].split()[-1]
        self.assertIn(f'{number}ばんの ものおき',TEXT['ReadKitchen'][-1])
        self.assertIn('なかいの へやの みずの おけ',CLUES['LoreOldHint3'][2])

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
        for room in MODEL['ROOM_SPECS']:
            for target in MODEL['room_subjects'](room):
                subject=MODEL['canonical_subject'](target)
                if subject=='closet':
                    continue
                art,mask,at=MODEL['inspection_content'](subject)
                self.assertIsNotNone(art,(room,target))
                self.assertLessEqual(abs(at[0]*2+art.width-160),1,(room,target))
                box=MODEL['INSPECTION_INNER']
                self.assertTrue(box[0]<at[0] and at[0]+art.width<=box[2],(room,target))
                self.assertTrue(box[1]<at[1] and at[1]+art.height<=box[3],(room,target))
                for facing in range(4):
                    scene=MODEL['subject_scene'](room,target,facing)
                    self.assertEqual(scene.tobytes(),MODEL['inspection_window'](subject).tobytes())

    def test_wall_fixture_inspection_shows_detail_even_when_facing_away(self):
        for room,plain,clue in ((0,'shoji','note-shoji'),(11,'notice','note-scroll')):
            heading=next(d for d,k in MODEL['room_fixtures'](room) if k==plain)
            for facing in (heading,(heading+2)%4):
                scene=MODEL['subject_scene'](room,plain,facing)
                self.assertEqual(scene.tobytes(),MODEL['subject_scene'](room,clue,facing).tobytes())
                art,mask,(x,y)=MODEL['inspection_content'](plain)
                self.assertEqual(scene.crop((x,y,x+art.width,y+art.height)).tobytes(),art.tobytes())

    def test_bucket_is_centered_even_when_facing_large_fixtures(self):
        from photo_art import bucket_photo
        art,mask=bucket_photo()
        self.assertEqual({tone for tone,shown in zip(art.tobytes(),mask.tobytes()) if shown},{0,1,2,3})
        self.assertEqual(mask.getpixel((0,0)),0)
        for room in (3,6,7,10,22):
            for facing in range(4):
                scene=MODEL['subject_scene'](room,'bucket',facing)
                self.assertEqual(scene.tobytes(),MODEL['inspection_window']('bucket').tobytes())

    def test_inspection_windows_are_independent_from_directional_rooms(self):
        from stages import ROOM_SPECS
        draw=MODEL['direction_room'];inspect=MODEL['subject_scene']
        for room in ROOM_SPECS:
            for facing in range(4):
                original=draw(room,facing)
                for subject in MODEL['room_subjects'](room):
                    scene=inspect(room,subject,facing)
                    if MODEL['canonical_subject'](subject)=='closet':
                        self.assertEqual(scene.tobytes(),original.tobytes())
                    else:
                        self.assertEqual(scene.tobytes(),inspect(room,subject,(facing+1)%4).tobytes())
                        self.assertEqual(set(scene.crop((0,0,18,64)).tobytes()),{2})
                        self.assertEqual(set(scene.crop((142,0,160,64)).tobytes()),{2})
                        x0,y0,x1,y1=MODEL['INSPECTION_FRAME']
                        self.assertEqual(scene.getpixel((x0,y0)),3)
                        self.assertEqual(scene.getpixel((x1,y1)),3)
                        self.assertEqual(scene.getpixel((x0+1,y0+1)),0)
                        preview=MODEL['inspection_preview'](room,subject,facing)
                        for box in ((0,0,x0,64),(x1+1,0,160,64),(x0,0,x1+1,y0),(x0,y1+1,x1+1,64)):
                            self.assertEqual(preview.crop(box).tobytes(),original.crop(box).tobytes())
                        self.assertEqual(preview.crop((x0,y0,x1+1,y1+1)).tobytes(),
                                         scene.crop((x0,y0,x1+1,y1+1)).tobytes())
        # Closing the examination restores the real door and fixtures.
        room=81;facing=MODEL['doorway_heading'](room)
        self.assertNotEqual(draw(room,facing).tobytes(),inspect(room,'shelf',facing).tobytes())
        self.assertEqual(draw(room,facing).tobytes(),draw(room,facing).tobytes())

    def test_face_portraits_use_head_and_shoulders(self):
        from photo_art import face_portrait,seated_character
        for kind in ('host','laundry_guest','staff_guest','old_guest','hub_hide_guest','hub_noise_guest'):
            face,mask=face_portrait(kind)
            self.assertEqual(face.height,42)
            self.assertGreater(face.width,seated_character(kind,38)[0].width)
            self.assertEqual(set(v for v,m in zip(face.tobytes(),mask.tobytes()) if m),{0,1,2,3})
            art,alpha,at=MODEL['inspection_content']('person:'+kind)
            self.assertGreaterEqual(art.height,40)
            self.assertLessEqual(abs(2*at[0]+art.width-160),1)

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
        plate = MODEL['flat_room_background']('guest')
        self.assertTrue({1,2,3} <= set(plate.tobytes()) <= {0,1,2,3})
        self.assertEqual(GUEST_ROOMS, {i for i in MODEL['ROOM_SPECS']
                                       if 'きゃくしつ。' in ARRIVALS[i] or 'きゃくの いる へや。' in ARRIVALS[i] or ARRIVALS[i]=='ひかえの へや。'})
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
                    for x,(_,_,_,height) in enumerate(MODEL['room_projection']()):
                        bottom=31+height
                        if bottom<63:
                            self.assertEqual(result.crop((x,bottom+1,x+1,64)).tobytes(),
                                             plate.crop((x,bottom+1,x+1,64)).tobytes())

    def test_reception_plate_is_distinct_and_keeps_the_door_directional(self):
        from PIL import ImageChops
        from stages import HUB_HOST
        plate = MODEL['flat_room_background']('reception')
        self.assertTrue({1,2,3} <= set(plate.tobytes()) <= {0,1,2,3})
        self.assertNotEqual(plate.tobytes(), MODEL['flat_room_background']('guest').tobytes())
        for x,(_,_,_,h) in enumerate(MODEL['room_projection']()):
            if 0<=31+h<64:self.assertEqual(plate.getpixel((x,31+h)),3)
        door=MODEL['doorway_heading'](HUB_HOST)
        render=MODEL['direction_room']
        self.assertEqual(render(HUB_HOST,door^2).tobytes(),plate.tobytes())
        for d in (door,(door+1)%4,(door-1)%4):
            diff=ImageChops.difference(render(HUB_HOST,d),plate)
            self.assertIsNotNone(diff.getbbox())
            rel=(door-d)%4
            x0,_,x1,_=diff.getbbox()
            if rel==0:self.assertTrue(40<=x0<x1<=120)
            if rel==3:self.assertLessEqual(x1,40)
            if rel==1:self.assertGreaterEqual(x0,120)

    def test_room_fixtures_are_projected_from_their_physical_wall_bounds(self):
        # Every visible pixel must be in the same wall and UV rectangle
        # as it is when facing the fixture. Side view never re-centres it.
        from PIL import ImageChops
        g=MODEL; checked=0
        for c in g['ROOM_SPECS']:
            style='reception' if c==g['HUB_HOST'] else 'guest' if c in g['TATAMI_ROOMS'] else 'service'
            base=g['flat_room_background'](style)
            for d in range(4):
                im=g['direction_room'](c,d)
                byrel={r:[] for r in (0,1,3)}
                for heading,kind in g['room_fixtures'](c):
                    rel=(heading-d)%4
                    if rel in byrel:byrel[rel].append(kind)
                bounds={r:g['physical_room_fixtures'](ks) for r,ks in byrel.items()}
                for x,(rel,depth,u,h) in enumerate(g['room_projection']()):
                    # Corridor and room use same front depth, FOV, and
                    # vertical projection; all 20 tile groups stay aligned.
                    self.assertEqual(rel,3 if x<40 else 1 if x>=120 else 0)
                    for y in range(64):
                        if im.getpixel((x,y))==base.getpixel((x,y)):continue
                        v=(y-(32-h))*64//(2*h)
                        self.assertTrue(any(x0<=u<x1 and y0<=v<y1
                            for _,x0,y0,x1,y1 in bounds[rel]),(c,d,x,y,rel,u,v))
                        checked+=1
        self.assertGreater(checked,10000)


    def test_closet_uses_the_photograph_and_keeps_the_shelf_legible(self):
        from statistics import mean
        from photo_art import closet_photo
        plate = closet_photo((73,50))
        self.assertTrue({1,2,3} <= set(plate.tobytes()) <= {0,1,2,3})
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
        from photo_art import photo
        x0,y0,x1,y1=MODEL['PROP_BOX']['fusuma']
        plate=MODEL['wall_art']('fusuma')
        for x in (x0+14,x1-14):
            self.assertEqual(plate[x,32],3)
        self.assertEqual(plate[63,32],3)
        source=photo('fusuma',(x1-x0-3,y1-y0-3)).point([0,0,1,2]+[2]*252)
        self.assertEqual(bytes(plate[x,y] for y in range(42,54) for x in range(35,56)),
                         bytes(source.getpixel((x-x0-2,y-y0-2)) for y in range(42,54) for x in range(35,56)))
        # All mapped fusuma edges share exactly the same source, including
        # both sides of every room and the former mountain-painted door.
        self.assertGreater(len(MODEL['FUSUMA_EDGES']),40)
        for key in MODEL['FUSUMA_EDGES']:
            self.assertIs(MODEL['DOOR_ART'][key],MODEL['FUSUMA_ART'])
        expected=bytes(plate[x,y] for y in range(64) for x in range(128))
        art=MODEL['FUSUMA_ART']
        self.assertEqual(bytes(art[x,y] for y in range(64) for x in range(128)),expected)

    def test_photo_fusuma_follows_the_map_instead_of_replacing_the_view(self):
        pos = CELLS.index((4,0))
        key = (pos,0)
        self.assertIn(key,MODEL['FUSUMA_EDGES'])
        self.assertIs(MODEL['ART'][key],MODEL['DOOR_ART'][key])
        self.assertEqual([MODEL['neighbor'](CELLS[pos],d) for d in range(4)], [MODEL['AT'][(4,-1)],30,MODEL['NO_CELL'],28])
        edges = tuple(WALLS(pos,0))
        hits = [TRACE(edges,col)[:3] for col in range(160)]
        self.assertEqual(hits[79],(pos,0,1.5))
        self.assertEqual(hits[0],(28,0,1.5))
        self.assertEqual(hits[-1],(30,0,1.5))
        self.assertTrue(all(heading==0 and depth==1.5 for _,heading,depth in hits))
        scene = RENDER(pos,0)
        self.assertEqual(scene.getpixel((80,15)),3,'directly adjacent door wall meets the ceiling')
        self.assertEqual(scene.getpixel((80,48)),3,'directly adjacent door wall meets the floor')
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
            if key not in MODEL['FUSUMA_EDGES']:
                continue
            self.assertIs(art, MODEL['FUSUMA_ART'])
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
                h=max(1,round(26/hit[2]));top=32-h;bottom=31+h
                for y in range(max(0,top+1),min(64,bottom)):
                    v=(y-top)*64//(2*h)
                    if MODEL['projected_door_sample'](lambda x,y:art[x,y],u,v,0,True,key in MODEL['FUSUMA_EDGES'])==255:
                        self.assertEqual(fitted.getpixel((x,y)),plain.getpixel((x,y)),(key,x,y))

    def test_door_inset_and_far_silhouette(self):
        sample=MODEL['projected_door_sample']
        tex1=lambda u,v:0
        tex2=lambda u,v:2
        # Adjacent photograph remains recognizable, with a wider clear
        # wall margin at the next cell. Far types must resolve identically.
        self.assertEqual(sample(tex1,19,32,0),255)
        self.assertEqual(sample(tex1,20,32,0),3)
        self.assertEqual(sample(tex1,23,32,0),0)
        self.assertEqual(sample(tex1,104,32,0),0)
        self.assertEqual(sample(tex1,107,32,0),3)
        self.assertEqual(sample(tex1,108,32,0),255)
        self.assertEqual(sample(tex1,27,32,1),255)
        self.assertEqual(sample(tex1,28,32,1),0)
        self.assertNotEqual(sample(tex1,64,32,1),sample(tex2,64,32,1))
        for d in (2,3):
            self.assertNotEqual(sample(tex1,64,32,d),sample(tex2,64,32,d))
        for d in (4,5,12):
            a=bytes(sample(tex1,u,v,d) for v in range(64) for u in range(128))
            b=bytes(sample(tex2,u,v,d) for v in range(64) for u in range(128))
            self.assertEqual(a,b)
            self.assertEqual(set(a),{1,3,255})
            self.assertEqual(sample(tex1,64,63,d),1)
            self.assertEqual(sample(tex1,28,40,d),3)

    def test_every_adjacent_corridor_door_is_visible_at_both_screen_edges(self):
        # Turn parallel to each mapped door, on either side. The visible
        # edge of the physical opening must contain a panel and jamb,
        # not just a transparent source-photo margin.
        shade=MODEL['shade_door']; sample=MODEL['projected_door_sample']
        checked=0
        for (c,heading),art in MODEL['DOOR_ART'].items():
            if c in MODEL['ROOM_SPECS']:continue
            for d in ((heading+1)%4,(heading+3)%4):
                edges=tuple(WALLS(c,d))
                left=heading==(d+3)%4
                cols=range(0,40) if left else range(120,160)
                im=RENDER(c,d); visible=[]
                for x in cols:
                    at,h,depth,_,across=TRACE(edges,x)
                    if (at,h)!=(c,heading):continue
                    height=max(1,round(26/depth));u=min(127,int(across*128))
                    u=u if left else 127-u
                    tone=sample(lambda u,v:art[u,v],u,32,0,False,(c,heading) in MODEL['FUSUMA_EDGES'])
                    if tone!=255:
                        self.assertEqual(im.getpixel((x,32)),shade(tone,height,0))
                        visible.append(tone)
                self.assertGreaterEqual(len(visible),5,(c,d))
                self.assertIn(3,visible,(c,d))
                checked+=1
        self.assertGreater(checked,100)
        # At normal near/diagonal distance the original photo tone is
        # unchanged; the far simplified door is uniformly darkened.
        for h in (9,15,26):
            for tone in range(4):
                self.assertEqual(shade(tone,h,1),tone)
        self.assertEqual(shade(1,3,4),2)

    def test_corridor_surfaces_use_actual_photo_textures(self):
        from unittest.mock import patch
        from PIL import Image
        import boundary_trim
        source=boundary_trim.material
        for kind,pose in (('floor',(37,1)),('ceiling',(37,1)),
                          ('plaster',(37,2)),('wainscot',(37,2))):
            reference=RENDER(*pose)
            flat=Image.new('L',(32,32),3)
            with patch.object(boundary_trim,'material',
                              lambda name:flat.load() if name==kind else source(name)):
                no_texture=RENDER(*pose)
            self.assertNotEqual(reference.tobytes(),no_texture.tobytes(),kind)
        from photo_art import photo
        for name in ('floor','ceiling','plaster','wainscot'):
            sample=source(name)
            self.assertEqual(bytes(sample[x,y] for y in range(32) for x in range(32)),
                             photo(name,(32,32)).tobytes())

    def test_distant_door_panels_are_visible_and_attached_to_the_wall_foot(self):
        # Compare actual rendered mid/far door pixels with the projection
        # formula in representative long corridors and a crossing.
        seen=set()
        for c,d in ((33,2),(50,2),(67,0),(286,0),(17,0),(25,2),(284,0),(224,0)):
            im=RENDER(c,d)
            edges=tuple(WALLS(c,d))
            ox,oy=CELLS[c];fx,fy=DIRS[d]
            hits=[TRACE(edges,x) for x in range(160)]
            for x,(at,heading,depth,front,across) in enumerate(hits):
                art=MODEL['DOOR_ART'].get((at,heading))
                forward=(CELLS[at][0]-ox)*fx+(CELLS[at][1]-oy)*fy
                if art is None or forward<2:continue
                # True projection corners draw an outline on the nearer
                # wall, independently of the door panel itself.
                if x==0 or x==159 or hits[x-1][:2]!=(at,heading) or hits[x+1][:2]!=(at,heading):continue
                h=max(1,round(26/depth));top=32-h;bottom=31+h
                u=min(127,int(across*128))
                if not front and heading==(d+1)%4:u=127-u
                for y in range(max(0,top+1),min(64,bottom)):
                    v=(y-top)*64//(2*h)
                    tone=MODEL['projected_door_sample'](lambda u,v:art[u,v],u,v,forward,front,(at,heading) in MODEL['FUSUMA_EDGES'])
                    if tone!=255:
                        self.assertEqual(im.getpixel((x,y)),MODEL['shade_door'](tone,h,forward),(c,d,x,y))
                        seen.add(forward>=MODEL['DOOR_FAR_DEPTH'])
                self.assertEqual(im.getpixel((x,bottom)),3)
        self.assertEqual(seen,{False,True})

    def test_photo_room_has_continuous_edges_and_low_skirt(self):
        waist=MODEL['WAIST_Y']
        self.assertGreaterEqual(waist,53)
        self.assertLessEqual(waist,55)
        for kind in ('guest','reception','service'):
            plate=MODEL['flat_room_background'](kind)
            for x,(_,depth,_,h) in enumerate(MODEL['room_projection']()):
                rail=round(32+(2*waist/64-1)*26/depth)
                for y in (32-h,31+h,rail):
                    if 0<=y<64:self.assertEqual(plate.getpixel((x,y)),3)
            self.assertGreater(len(set(plate.crop((41,58,119,64)).tobytes())),1)
            self.assertGreater(len(set(plate.crop((41,0,119,12)).tobytes())),1)

    def test_room_background_depends_on_original_photographs(self):
        from unittest.mock import patch
        from PIL import Image
        load=Image.open
        room=MODEL['flat_room_background']
        for kind,file in (('guest','guest-room-photo.png'),('reception','reception-photo.png'),
                          ('service','service-room-photo.png')):
            reference=room(kind).tobytes()
            room.cache_clear()
            def blank(path,*a,**kw):
                if str(path).endswith(file):return Image.new('L',(400,160),95)
                return load(path,*a,**kw)
            with patch.object(Image,'open',blank):
                self.assertNotEqual(room(kind).tobytes(),reference)
            room.cache_clear()
            self.assertEqual(room(kind).tobytes(),reference)

    def test_photo_depth_shading_preserves_fixture_tones(self):
        from statistics import mean
        wall=MODEL['ambient_wall']
        av=[mean(wall(x,y,h,False,u=x,v=y) for y in range(54) for x in range(128))
            for h in (26,9,4)]
        self.assertEqual(av,sorted(av))
        self.assertLess(av[0],1.25)
        fixture=MODEL['shade_fixture']
        self.assertEqual(fixture(0,26),0)
        self.assertEqual(fixture(0,4),1)
        self.assertIn(0,RENDER(83,1).tobytes())

    def test_front_and_side_use_identical_fixture_source(self):
        # At the same wall coordinates, door art must be the same
        # regardless of whether it faces the viewer or lies beside them.
        g=MODEL
        for art in g['DOOR_ART'].values():
            sample=lambda u,v:art[u,v]
            for u in range(0,128,5):
                for v in range(0,64,5):
                    self.assertEqual(g['projected_door_sample'](sample,u,v,0,True),
                                     g['projected_door_sample'](sample,u,v,0,False))
        # Independently compare actual room pixels against the same source
        # fixture on every mapped wall, including both oblique orientations.
        for c in g['ROOM_SPECS']:
            for d in range(4):
                im=g['direction_room'](c,d)
                byrel={r:[] for r in (0,1,3)}
                for heading,kind in g['room_fixtures'](c):
                    rel=(heading-d)%4
                    if rel in byrel:byrel[rel].append(kind)
                bounds={r:g['physical_room_fixtures'](ks) for r,ks in byrel.items()}
                for x,(rel,depth,u,h) in enumerate(g['room_projection']()):
                    for kind,x0,y0,x1,y1 in bounds[rel]:
                        if not x0<=u<x1:continue
                        art=g['room_fixture'](kind)
                        au=min(art.width-1,(u-x0)*art.width//(x1-x0))
                        for y in range(max(0,33-h),min(64,31+h)):
                            v=(y-(32-h))*64//(2*h)
                            if not y0<=v<y1:continue
                            av=min(art.height-1,(v-y0)*art.height//(y1-y0))
                            if kind=='fusuma':
                                uu=28+(u-x0)*72//(x1-x0)
                                src=g['FUSUMA_ART']
                                expected=g['projected_door_sample'](lambda a,b:src[a,b],uu,v,0,rel==0,True)
                                if expected==255:continue
                            else:
                                expected=3 if min(u-x0,x1-1-u,v-y0,y1-1-v)<=2 else art.getpixel((au,av))
                            self.assertEqual(im.getpixel((x,y)),expected,(c,d,x,y,kind))

    def test_fusuma_inside_and_outside_use_same_projected_panel(self):
        g=MODEL
        count=0
        for room,(entry,kind) in g['ROOM_SPECS'].items():
            if kind!='fusuma':continue
            heading=g['doorway_heading'](room)
            if sum(face==heading for face,_ in g['room_fixtures'](room))>1:continue
            outside=g['AT'][entry]
            interior=g['direction_room'](room,heading)
            exterior=RENDER(outside,(heading+2)%4)
            for x,(rel,depth,u,h) in enumerate(g['room_projection']()):
                if rel!=0 or not 28<=u<100:continue
                for y in range(33-h,31+h):
                    v=(y-(32-h))*64//(2*h)
                    if v<4 or v>63:continue
                    src=g['FUSUMA_ART']
                    tone=g['projected_door_sample'](lambda a,b:src[a,b],u,v,0,True,True)
                    if tone==255:continue
                    self.assertEqual(interior.getpixel((x,y)),exterior.getpixel((x,y)),(room,x,y))
            count+=1
        self.assertGreater(count,40)

    def test_dark_boundary_tiles_are_independent_of_material(self):
        from PIL import Image
        from boundary_trim import trim_boundaries
        a=Image.new('L',(16,16),0);b=Image.new('L',(16,16),2)
        # A sloping wall foot crosses the lower tile. Both a pale
        # plaster texture and a dark door get identical boundary art.
        tops=[0]*16;bottoms=list(range(7,15))+list(range(14,6,-1))
        faces=[0]*4+[1]*12
        aa=trim_boundaries(a,tops,bottoms,faces)
        bb=trim_boundaries(b,tops,bottoms,faces)
        self.assertEqual(aa.crop((0,0,8,8)).tobytes(),bb.crop((0,0,8,8)).tobytes())
        self.assertIn(3,set(aa.crop((0,0,8,8)).tobytes()))
        self.assertEqual(aa.crop((8,8,16,16)).tobytes(),bb.crop((8,8,16,16)).tobytes())
        self.assertTrue({1,3}<=set(aa.crop((8,8,16,16)).tobytes()))
        self.assertNotEqual(aa.crop((8,0,16,8)).tobytes(),bb.crop((8,0,16,8)).tobytes())

    def test_corner_is_a_single_pixel_not_a_full_tile(self):
        from PIL import Image
        from boundary_trim import trim_boundaries
        im=Image.new('L',(8,32),0)
        result=trim_boundaries(im,[1]*8,[30]*8,[0]*3+[1]*5,rails=[21]*8)
        # Between horizontal architectural lines only the actual corner
        # pixel may be black, not its entire enclosing tile.
        for y in range(2,21):
            self.assertEqual([x for x in range(8) if result.getpixel((x,y))==3],[3])

    def test_oblique_door_fixture_survives_boundary_trim(self):
        from PIL import Image
        from unittest.mock import patch
        import boundary_trim
        raw_trim=boundary_trim.trim_boundaries
        observed=[]
        def observe(im,tops,bottoms,faces,floor_tone=1,doors=None,rails=None,protected=None,corner_columns=None,lighting=None,x_origin=0):
            result=raw_trim(im,tops,bottoms,faces,floor_tone,doors,rails,protected,corner_columns,lighting,x_origin)
            if protected is not None:
                for y in range(im.height):
                    for x in range(im.width):
                        if protected.getpixel((x,y)) and tops[x]<=y<=bottoms[x]:
                            self.assertEqual(im.getpixel((x,y)),result.getpixel((x,y)),(x,y))
                observed.append((protected,result))
            return result
        with patch.object(boundary_trim,'trim_boundaries',observe):
            # Reported mother-house crossing, east and west. The two
            # oblique doors need their original trapezoids, not clipping.
            for d in (1,3):
                RENDER(83,d)
        self.assertEqual(len(observed),2)
        for mask,_ in observed:
            self.assertIsNotNone(mask.crop((24,8,64,56)).getbbox())
            self.assertIsNotNone(mask.crop((96,8,136,56)).getbbox())
        # Protection does not restore pixels outside the physical wall.
        im=Image.new('L',(8,8),0);mask=Image.new('L',(8,8),255)
        trimmed=raw_trim(im,[1]*8,[5]*8,[0]*8,protected=mask)
        self.assertEqual(trimmed.getpixel((4,3)),0)
        self.assertEqual(trimmed.getpixel((4,0)),2)
        self.assertEqual(trimmed.getpixel((4,7)),1)

    def test_corridor_board_lines_are_connected_and_repeat(self):
        from PIL import Image
        for aligned in (True,False):
            im=Image.new('L',(160,64),2)
            MODEL['floor_board_lines'](im,aligned)
            self.assertGreater(im.tobytes().count(3),100)
            self.assertEqual(set(im.crop((0,0,160,36)).tobytes()),{2})
            if aligned:
                for y in range(36,64):
                    self.assertIn(3,im.crop((0,y,160,y+1)).tobytes())
            else:
                for y in range(36,64):
                    self.assertEqual(len(set(im.crop((0,y,160,y+1)).tobytes())),1)


    def test_all_room_types_have_flat_base_layers(self):
        from stages import ARRIVALS, HUB_HOST, REGIONS
        for cell in MODEL['ROOM_SPECS']:
            with self.subTest(cell=cell):
                if cell == HUB_HOST:
                    plate = MODEL['flat_room_background']('reception')
                elif cell in MODEL['TATAMI_ROOMS']:
                    plate = MODEL['flat_room_background']('guest')
                else:
                    plate = MODEL['flat_room_background']('service')
                    self.assertNotEqual(plate.tobytes(),MODEL['flat_room_background']('guest').tobytes())
                    self.assertEqual(plate.getpixel((80,48)),3)
                self.assertTrue({1,2,3} <= set(plate.tobytes()) <= {0,1,2,3})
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
        self.assertEqual(len(CELLS), 367)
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
        # All initial ghosts have separation from the actual arrival
        # tile; the final wing's former spawn was exactly one step away.
        from stages import SPAWNS, WORLD_CELLS
        for wing, (_, (gate, _), _) in enumerate(GATES,1):
            spawn=SPAWNS[wing]
            gx,gy=WORLD_CELLS[gate]
            sx,sy=WORLD_CELLS[spawn]
            self.assertEqual(region[spawn],wing)
            self.assertGreater((sx-gx)**2+(sy-gy)**2,36)
            self.assertIsNotNone(path_between(gate,spawn,wing))
        self.assertEqual(SPAWNS[4],293)
        self.assertGreaterEqual(len(path_between(GATES[3][1][0],SPAWNS[4],4))-1,10)

        for room in (102,103):
            entry=AT[MODEL['ROOM_SPECS'][room][0]]
            self.assertEqual(region[room],0)
            self.assertEqual(MODEL['neighbor'](CELLS[entry],0),room)
            self.assertEqual(MODEL['neighbor'](CELLS[room],2),entry)
            self.assertIsNotNone(path_between(80,room,0))
            self.assertIn(room,CLOSETS)

    def test_hub_expansion_preserves_safe_routes_and_rooms(self):
        from collections import deque
        from stages import HUB_START, HUB_HOST, HUB_ADDITIONAL_ROOMS, REGIONS, ROOM_SPECS, PORTALS
        from puzzles import ROOM_TARGETS, HUB_RULE_NOTES
        members={i for i,r in enumerate(REGIONS) if r==0}
        rooms=members & ROOM_SPECS.keys()
        self.assertEqual((len(members),len(rooms)),(51,14))
        self.assertEqual(len(HUB_ADDITIONAL_ROOMS),10)
        self.assertEqual(set(PORTALS)&{(c,d) for c in members for d in range(4)}, {(82,0),(84,1),(85,3),(86,2)})
        distance={HUB_START:0}; queue=deque([HUB_START])
        while queue:
            c=queue.popleft()
            for d in range(4):
                n=MODEL['neighbor'](CELLS[c],d)
                if n in members and n not in distance:
                    distance[n]=distance[c]+1
                    queue.append(n)
        self.assertEqual(set(distance),members)
        self.assertEqual(distance[HUB_HOST],4)
        for gate in (82,84,85,86):
            self.assertLessEqual(distance[gate],6)
        for room in HUB_ADDITIONAL_ROOMS:
            self.assertEqual(len(ROOM_TARGETS[room]),4)
            self.assertTrue(all(action in ('Desk','Cup','Screen','Scroll','Shelf','Lamp','Cloth','Tray','HubCreakClue',*HUB_RULE_NOTES.values())
                                for _,action,_ in ROOM_TARGETS[room]))

    def test_old_wing_corridors_have_single_cell_width_and_spread_traps(self):
        from itertools import combinations
        from stages import AT, CREAKY_FLOORS, REGIONS, ROOM_SPECS, OLD_WING_BYPASSES, WORLD_CELLS
        corridors={CELLS[c] for c,r in enumerate(REGIONS) if r==3 and c not in ROOM_SPECS}
        self.assertNotIn((15,16),AT,'former 3x3 center is an impassable wall')
        for x,y in corridors:
            self.assertFalse({(x+1,y),(x,y+1),(x+1,y+1)}<=corridors,
                             'no 2x2 walkable corridor block remains')
        self.assertEqual(tuple(CELLS[c] for c in OLD_WING_BYPASSES),
                         ((16,8),(17,10),(18,10)))
        self.assertIn((15,8),corridors)
        self.assertEqual(sum(r==3 for r in REGIONS),90)
        traps=[CELLS[c] for c in CREAKY_FLOORS if REGIONS[c]==3]
        self.assertEqual(len(traps),6)
        self.assertGreaterEqual(min((x-u)**2+(y-v)**2 for (x,y),(u,v) in combinations(traps,2)),9)
        self.assertGreaterEqual(max(y for x,y in traps)-min(y for x,y in traps),16)
        # User moved the northwestern board two cells south and one east,
        # from the long leg of the loop to the short leg.
        self.assertNotIn(267,CREAKY_FLOORS)
        self.assertIn(265,CREAKY_FLOORS)
        self.assertEqual(tuple(b-a for a,b in zip(WORLD_CELLS[267],WORLD_CELLS[265])),(1,2))
        from collections import deque
        def shortest(blocked):
            seen={261};queue=deque([(261,0)])
            while queue:
                cell,distance=queue.popleft()
                if cell==269:return distance
                for d in range(4):
                    n=MODEL['neighbor'](CELLS[cell],d)
                    if n!=MODEL['NO_CELL'] and n not in seen and n not in blocked:
                        seen.add(n);queue.append((n,distance+1))
            return None
        self.assertEqual(shortest(set()),2,'the noisy leg is a shortcut')
        self.assertEqual(shortest(CREAKY_FLOORS),6,'the quiet bypass costs four extra steps')

    def test_farewell_corridors_have_single_cell_width(self):
        from stages import AT, REGIONS, ROOM_SPECS, CREAKY_FLOORS, SPAWNS
        corridors={CELLS[c] for c,r in enumerate(REGIONS) if r==4 and c not in ROOM_SPECS}
        for x,y in corridors:
            self.assertFalse({(x+1,y),(x,y+1),(x+1,y+1)}<=corridors,
                             'no 2x2 walkable corridor block remains')
        self.assertNotIn((37,11),AT)
        self.assertNotIn((38,11),AT)
        self.assertEqual({(x,13) for x in range(36,40)} & corridors,
                         {(x,13) for x in range(36,40)})
        self.assertEqual(sum(r==4 for r in REGIONS),50)
        self.assertEqual(sum(r==4 and c in ROOM_SPECS for c,r in enumerate(REGIONS)),13)
        self.assertEqual(SPAWNS[4],293)
        self.assertEqual(CELLS[302],(36,11))
        self.assertIn(302,CREAKY_FLOORS)

    def test_farewell_altar_and_bells_are_separate(self):
        from stages import FINAL_ALTAR, FINAL_PREP, FINAL_RITE, floor_map_names, CLOSETS
        from puzzles import ROOM_TARGETS
        names=floor_map_names()
        self.assertEqual(names[FINAL_PREP],'かねの へや')
        self.assertEqual(names[FINAL_ALTAR],'さいだんの へや')
        self.assertEqual(names[313],'こべや 4','exchange destinations remain unchanged')
        self.assertEqual([c for c,t in ROOM_TARGETS.items() if any(a=='InspectBells' for _,a,_ in t)],[FINAL_PREP])
        self.assertEqual([c for c,t in ROOM_TARGETS.items() if any(a=='OpenFinalLatch' for _,a,_ in t)],[FINAL_ALTAR])
        # All mandatory ritual rooms and the pickup remain unsafe;
        # the user specifically moved a closet into the exchange guest's room.
        event_rooms={FINAL_PREP,FINAL_RITE,FINAL_ALTAR,99,100,101,311}
        self.assertEqual(CELLS[101],(35,9))
        self.assertEqual(CELLS[312],(35,1))
        self.assertEqual([names[c] for c in (310,312,316)],['きゃくしつ 1','きゃくしつ 2','きゃくしつ 3'])
        self.assertIn(310,CLOSETS)
        self.assertNotIn(312,CLOSETS)
        self.assertNotIn(316,CLOSETS)
        self.assertEqual(ROOM_TARGETS[310][1][1],'ExchangeGuest3')
        self.assertFalse(event_rooms & CLOSETS.keys())
        for room in event_rooms:
            self.assertNotIn('HideInCloset',[action for _,action,_ in ROOM_TARGETS[room]])
        from collections import deque
        from stages import REGIONS, LOCKED_REFUGES, ADDITIONAL_LOCKED_REFUGES
        def distance(start,end):
            seen={start};q=deque([(start,0)])
            while q:
                c,d=q.popleft()
                if c==end:return d
                for direction in range(4):
                    n=MODEL['neighbor'](CELLS[c],direction)
                    if n!=MODEL['NO_CELL'] and REGIONS[n]==4 and n not in seen:
                        seen.add(n);q.append((n,d+1))
            return None
        self.assertGreaterEqual(distance(FINAL_ALTAR,FINAL_RITE),8)
        self.assertLessEqual(distance(FINAL_PREP,LOCKED_REFUGES[3]),4)
        self.assertLessEqual(distance(FINAL_RITE,ADDITIONAL_LOCKED_REFUGES[3]),3)
        self.assertNotEqual(FINAL_RITE,FINAL_ALTAR)

    def test_creaky_floors_allow_safe_crossing_and_old_wing_quiet_detours(self):
        from collections import deque,Counter
        from stages import CREAKY_FLOORS, REGIONS, ROOM_SPECS, STAGE_GATES
        self.assertEqual(Counter(REGIONS[c] for c in CREAKY_FLOORS),{3:6,4:6})
        for r,gate in enumerate(STAGE_GATES,1):
            cells={c for c,region in enumerate(REGIONS) if region==r}
            traps=cells & CREAKY_FLOORS
            for c in traps:
                self.assertNotIn(c,ROOM_SPECS)
                self.assertNotEqual(c,gate)
                adjacent=[MODEL['neighbor'](CELLS[c],d) for d in range(4)]
                self.assertFalse(set(adjacent)&ROOM_SPECS.keys(),
                                 'a door must not share its traversal sound with a trap')
                self.assertGreaterEqual(sum(n!=MODEL['NO_CELL'] for n in adjacent),2)
            def reachable(blocked):
                seen={gate};q=deque([gate])
                while q:
                    c=q.popleft()
                    for d in range(4):
                        n=MODEL['neighbor'](CELLS[c],d)
                        if n in cells and n not in blocked and n not in seen:
                            seen.add(n);q.append(n)
                return seen
            self.assertEqual(reachable(set()),cells,'all rooms remain reachable with careful crossing')
            if r!=4:
                self.assertEqual(reachable(traps),cells-traps,'old wing retains quiet detours')
            else:
                self.assertEqual(traps,{90,96,285,288,302,305})
                self.assertNotIn(98,reachable(traps),'both routes to the rite require a loose board')
                self.assertNotIn(317,reachable(traps),'altar requires a loose board crossing')
                for c in traps:
                    adjacent={MODEL['neighbor'](CELLS[c],d) for d in range(4)}
                    self.assertFalse(adjacent & traps,'boards are separated to permit fresh inspection')
        self.assertFalse(any(REGIONS[c]==0 for c in CREAKY_FLOORS))

    def test_creak_floor_patch_is_only_the_next_cell(self):
        from stages import CREAKY_FLOORS
        patch=MODEL['creaky_floor_patch']()
        self.assertEqual(patch.size,(32,8))
        for c in CREAKY_FLOORS:
            for d in range(4):
                before=MODEL['sight_neighbor'](CELLS[c],d^2)
                if before==MODEL['NO_CELL']:continue
                base=MODEL['view'](before,d)
                self.assertNotEqual(base.crop((64,40,96,48)).tobytes(),patch.tobytes())
                # Projection bounds: all pixels in the patch are on
                # the next tile, and never on the current or distant tile.
                for y in range(40,48):
                    z=MODEL['WALL_HALF_HEIGHT']/(y+.5-MODEL['HORIZON'])
                    self.assertGreater(z,1+MODEL['CAMERA_BACK'])
                    self.assertLess(z,3+MODEL['CAMERA_BACK'])
                    self.assertLess(abs((2*64+1-160)*z/MODEL['PROJECTION']),1)
        
    def test_hub_noise_clue_describes_the_actual_sound_source(self):
        from puzzles import CLUES
        self.assertEqual(CLUES['HubNoiseClue'],
                         ('つくえの なかに メモが ある。','「おとを きかれると',
                          ' あくりょうは おとの した',' ばしょまで やってくる」'))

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
            self.assertEqual(WORLD_CELLS[home],(4*dx,4*dy))
            self.assertEqual(max(x*dx+y*dy for c,(x,y) in enumerate(WORLD_CELLS) if REGIONS[c]==0),4)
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
        self.assertEqual(len(ROOM_SPECS), 97)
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

    def test_all_closets_are_opposite_the_actual_doorway(self):
        from stages import CLOSETS, ROOM_SPECS, AT
        g=MODEL
        self.assertEqual(len(CLOSETS),38)
        from puzzles import ROOM_TARGETS
        for room in CLOSETS:
            self.assertEqual(ROOM_TARGETS[room][0][1],'HideInCloset')
        for cell,(entry,kind) in ROOM_SPECS.items():
            door=g['doorway_heading'](cell)
            fixtures=g['room_fixtures'](cell)
            with self.subTest(cell=cell):
                self.assertEqual([k for d,k in fixtures if d==door],[kind])
                self.assertIn((AT[entry],door^2),g['DOOR_ART'])
                self.assertEqual(len({d for d,_ in fixtures}),len(fixtures))
                if cell in CLOSETS:
                    self.assertEqual(CLOSETS[cell],door^2)
                    self.assertEqual(g['HIDE_FACES'][cell],door^2)
                    self.assertIn((door^2,'closet'),fixtures)
                else:
                    self.assertNotIn('closet',[k for _,k in fixtures])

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

    def test_spirit_four_relative_headings_share_twenty_tiles(self):
        from spirit_sprite import spirit_parts,spirit_height
        tiles=set()
        for distance in range(1,MODEL['DOOR_FAR_DEPTH']+1):
            p=[spirit_parts(distance,facing) for facing in range(4)]
            self.assertEqual(len({tuple(v) for v in p}),4)
            self.assertEqual(p[1][0][2],p[3][0][2],'profiles share their actual head pixels')
            self.assertEqual(p[3][0][3],p[1][0][3]|0x20,'left profile uses hardware xflip')
            for pose in p:
                self.assertLessEqual(len(pose),6)
                tiles.update(raw for _,_,raw,_ in pose)
        self.assertLessEqual(len(tiles),20,'do not enlarge the fixed shared tile pool')
        self.assertEqual([spirit_height(d) for d in range(1,5)],[24,16,12,10])

    def test_talkable_guests_stay_inside_rooms(self):
        from stages import RESIDENTS, ROOM_SPECS, SPAWNS
        self.assertEqual(len(RESIDENTS),17)
        self.assertTrue(RESIDENTS.keys() <= ROOM_SPECS.keys())
        self.assertFalse(RESIDENTS.keys() & set(SPAWNS))
        for room,(panel,facing) in RESIDENTS.items():
            self.assertNotIn((room,facing),MODEL['DOOR_ART'])
            from puzzles import CLUES
            self.assertIn(len((MODEL['TEXT'] | CLUES)[panel]),range(1,5))
        self.assertEqual(len(CLUES['GuestHubHide']),2)

    def test_unique_resident_and_memo_information(self):
        from collections import defaultdict
        from stages import REGIONS, RESIDENTS, TEXT, EXCHANGE_GUEST_ROOMS
        from puzzles import CLUES, ROOM_TARGETS, HUB_RULE_NOTES, UNIQUE_NOTE_LOCATIONS
        texts = TEXT | CLUES
        seen = defaultdict(list)
        for room, targets in ROOM_TARGETS.items():
            for label, action, art in targets:
                if action == 'InspectResident':
                    action = RESIDENTS[room][0]
                elif action.startswith('ExchangeGuest'):
                    action = 'ExchangeAsk' + action[-1]
                if label != 'きゃく' and not art.startswith('note-'):
                    continue
                if action not in texts:
                    continue
                # Opening descriptions identify the furniture, not the
                # information written on the memo. Empty flavor is exempt.
                lines = texts[action]
                if art.startswith('note-') and lines and 'メモ' in lines[0]:
                    lines = lines[1:]
                if lines and (label == 'きゃく' or any('「' in line for line in lines)):
                    seen[tuple(line.strip() for line in lines)].append((room, action))
        self.assertFalse({body: rooms for body,rooms in seen.items() if len(rooms)>1})
        for action,room in UNIQUE_NOTE_LOCATIONS.items():
            self.assertEqual([r for r,targets in ROOM_TARGETS.items()
                              if any(a==action for _,a,_ in targets)], [room])
        for room,action in HUB_RULE_NOTES.items():
            self.assertEqual(REGIONS[room],0)
            self.assertIn(action,[a for _,a,_ in ROOM_TARGETS[room]])
        self.assertEqual(len({CLUES[f'ExchangeDone{i}'] for i in range(4)}),4)
        self.assertFalse(any(action.startswith('Hub') for room,targets in ROOM_TARGETS.items()
                             if REGIONS[room] for _,action,_ in targets))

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

    def test_lantern_cupboard_targets_keep_hidden_objects_last(self):
        from puzzles import ROOM_TARGETS, CLUES
        self.assertEqual(ROOM_TARGETS[15],(
            ('とだな','InspectLanternCabinet','locked-cabinet'),
            ('つくえ','Desk','desk'),
            ('かけじく','Scroll','notice'),
            ('とうろう','GiveLantern','ritual-lantern')))
        self.assertEqual(CLUES['CabinetLocked'],('とだなには','かぎが かかっている。'))
        self.assertIn('なかに とうろうが ある。',CLUES['CabinetOpened'])
        self.assertEqual(ROOM_TARGETS[8],(
            ('かめ','GiveOil','oil-jar'),('たな','Shelf','shelf'),
            ('あかり','Lamp','lantern'),('おぼん','Tray','tray')))
        self.assertNotIn('WrongLantern',CLUES)
        self.assertNotIn('WrongOil',MODEL['TEXT'])
        self.assertNotIn('LanternClue',CLUES)
        self.assertNotIn('PipeClue',CLUES)
        self.assertNotIn('RinseClue',CLUES)
        self.assertEqual(ROOM_TARGETS[6][1],('しょうじ','Screen','shoji'))
        self.assertEqual(ROOM_TARGETS[10][0],('たな','Shelf','shelf'))
        for subject in ('oil-jar','ritual-lantern'):
            art=MODEL['inspection_window'](subject)
            self.assertEqual(art.size,(160,64))
            self.assertEqual(set(art.getdata()),{0,1,2,3})

    def test_inspection_targets_are_furnishings_not_discovered_notes(self):
        from puzzles import ROOM_TARGETS, CLUES
        # Every room retains four distinct object choices. Information is
        # revealed by inspecting a furnishing, not by a spoiler menu label.
        self.assertEqual(len(ROOM_TARGETS),97)
        for cell,targets in ROOM_TARGETS.items():
            with self.subTest(cell=cell):
                labels=[entry[0] for entry in targets]
                self.assertEqual(len(set(labels)),4)
                self.assertFalse(any('メモ' in label or 'の ふだ' in label or label in (
                    'あきびん','てぬぐい','せっけん','おおきい おもり','とうろうの しん',
                    'やどちょう','やどの ちず','おくりびの おふだ') for label in labels))
        cases=((0,1,'ゆのみ','Cup','teacup'),
               (18,1,'つくえ','KnobClue','note-desk'),
               (19,1,'しょうじ','Screen','shoji'),
               (5,2,'つくえ','Desk','desk'),
               (4,0,'たな','InspectMatchShelf','shelf'),
               (4,3,'しまの はこ','GiveMatch','box:striped'),
               (5,3,'ゆのみ','Cup','teacup'),
               (0,3,'しょうじ','Screen','shoji'),
               (9,0,'とだな','TakeBottle','locked-cabinet'),
               (187,2,'かご','TakeBottleCabinetKey','key-basket'),
               (16,3,'たな','TakeRawWick','shelf'),
               (10,3,'かご','ExchangePickup1','soap-basket'),
               (14,1,'つくえ','PrepareWick','desk'),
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
            self.assertEqual(len(local),MODEL['LOCAL_CELL_COUNT'])
            self.assertTrue(all(MODEL['GLOBAL_TO_LOCAL'][c]==i for i,c in enumerate(local) if c!=MODEL['NO_CELL']))
        self.assertEqual(counts[0],51)
        self.assertEqual(len(RELOCATED_ROOMS),10)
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

    def test_wing_corridor_layouts_are_not_rotated_copies(self):
        from stages import REGIONS, ROOM_SPECS, EXPANSION_CORRIDORS
        def signature(cells):
            variants=[]
            for swap in (False,True):
                for sx in (-1,1):
                    for sy in (-1,1):
                        pts=[(sx*(y if swap else x),sy*(x if swap else y)) for x,y in cells]
                        l,t=min(x for x,y in pts),min(y for x,y in pts)
                        variants.append(tuple(sorted((x-l,y-t) for x,y in pts)))
            return min(variants)
        for subset in (set(range(len(CELLS)))-ROOM_SPECS.keys(),set(EXPANSION_CORRIDORS)):
            shapes=[signature([CELLS[c] for c in subset if REGIONS[c]==r]) for r in range(1,5)]
            self.assertEqual(len(set(shapes)),4,'each exploration route has its own geometry')

    def test_exchange_clues_match_current_map_names(self):
        from stages import LOCKED_REFUGES, ADDITIONAL_LOCKED_REFUGES, floor_map_names
        from puzzles import CLUES
        names=floor_map_names()
        for i,(a,b) in enumerate(zip(LOCKED_REFUGES,ADDITIONAL_LOCKED_REFUGES)):
            prefix,first=names[a].rsplit(' ',1)
            other,second=names[b].rsplit(' ',1)
            self.assertEqual(prefix,other)
            self.assertEqual(tuple(line.strip() for line in CLUES[f'ExchangeThanks{i}'][1:3]),
                             (prefix,f'{first}と {second}の かぎだよ。'))

    def test_spoken_dialogue_and_trade_requests(self):
        from stages import RESIDENTS, TEXT
        from puzzles import CLUES, EXCHANGES
        panels = {panel for panel,_ in RESIDENTS.values()}
        panels.update(f'Host{i}' for i in range(1,5))
        panels.update(f'Exchange{kind}{i}' for i in range(4)
                      for kind in ('Ask','Thanks','Done'))
        texts = TEXT | CLUES
        for name in panels:
            body=''.join(texts[name])
            self.assertTrue(body.startswith('「') and body.endswith('」'),name)
            self.assertEqual((body.count('「'),body.count('」')),(1,1),name)
        for name in ('IntroHost','IntroThreat','IntroReturn','IntroCrystal','IntroMap'):
            body=''.join(TEXT[name])
            self.assertEqual((body.count('「'),body.count('」')),(1,1),name)
            self.assertTrue(body.endswith('」'),name)
        for i,(_,_,item,_,_,_) in enumerate(EXCHANGES):
            body=''.join(CLUES[f'ExchangeAsk{i}'])
            self.assertIn(item,body)
            self.assertNotIn('かぎ',body)
            self.assertNotIn('こうかん',body)
            self.assertLessEqual(len(CLUES[f'ExchangeAsk{i}']),2)
            self.assertIn('かぎ', ''.join(CLUES[f'ExchangeThanks{i}']))

    def test_exactly_one_exchange_per_exploration_wing(self):
        from stages import EXCHANGE_GUEST_ROOMS, ANNEX_GUEST_ROOMS, REGIONS
        from puzzles import ROOM_TARGETS, EXCHANGES, TOOL_LABELS
        from collections import Counter
        self.assertEqual(Counter(REGIONS[c] for c in EXCHANGE_GUEST_ROOMS), {1:1,2:1,3:1,4:1})
        self.assertEqual(len(EXCHANGES),4)
        self.assertEqual([e[2] for e in EXCHANGES],['おにぎり','せっけん','まくら','おちゃ'])
        self.assertEqual(len(set(TOOL_LABELS)),len(TOOL_LABELS),'inventory labels must be distinct')
        self.assertEqual(ROOM_TARGETS[311][1],('ゆのみ','ExchangePickup3','teacup'))
        self.assertEqual(len(TOOL_LABELS),23)
        self.assertEqual(TOOL_LABELS[20:22],('すいしょうだま','ちず'))
        self.assertEqual(len(ANNEX_GUEST_ROOMS)-len(EXCHANGE_GUEST_ROOMS),8)
        for c in ANNEX_GUEST_ROOMS:
            action=next(action for label,action,_ in ROOM_TARGETS[c] if label=='きゃく')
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
            self.assertEqual(ROOM_SPECS[room][1],'lock-slider')
            self.assertIn('HideInCloset',[a for _,a,_ in ROOM_TARGETS[room]])
        guest_rooms=[room for room in ROOM_SPECS if REGIONS[room]==1]
        # The keyed room counts toward the half, even when not opened.
        for wing, expected in enumerate((11,9,12,4),1):
            rooms={room for room in ROOM_SPECS if REGIONS[room]==wing}
            self.assertEqual(len(rooms.intersection(CLOSETS)),expected)
            self.assertLessEqual(2*expected,len(rooms))
        # Free shelter is within six moves except the short oil-side
        # corridor in the kitchen, where the optional refuge is valuable.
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
            from stages import WORLD_CELLS
            longer = {(26,-2):7,(23,-2):7,(25,-2):8,(24,-2):8} if wing==2 else {}
            for cell in distance:
                if cell not in ROOM_SPECS:
                    self.assertLessEqual(distance[cell],11 if wing==4 else longer.get(WORLD_CELLS[cell],6))
            if wing in (2,4):
                # Every corridor still has a refuge within six steps
                # after the optional exchange; the final wing has a
                # deliberately longer unsheltered stretch before that.
                locked_distance = {room:0 for room in CLOSETS if REGIONS[room]==wing}
                todo = deque(locked_distance)
                while todo:
                    cell = todo.popleft()
                    for d in range(4):
                        other=MODEL['neighbor'](CELLS[cell],d)
                        if other!=MODEL['NO_CELL'] and REGIONS[other]==wing and other not in locked_distance:
                            locked_distance[other]=locked_distance[cell]+1
                            todo.append(other)
                self.assertLessEqual(max(locked_distance[cell] for cell in locked_distance if cell not in ROOM_SPECS),6)
        # The soap reward is useful during the loud oil-store operations:
        # the new optional locked refuge is four actual moves away, while
        # an unlocked refuge is still reachable without completing a trade.
        dist={8:0}
        todo=deque([8])
        while todo:
            cell=todo.popleft()
            for d in range(4):
                other=MODEL['neighbor'](CELLS[cell],d)
                if other!=MODEL['NO_CELL'] and REGIONS[other]==2 and other not in dist:
                    dist[other]=dist[cell]+1
                    todo.append(other)
        # Avoid a cluster of three shelters by the bottle and bathing guest.
        # Keep the soap-trade lock there, but remove the two redundant
        # free closets; the ordinary corridor coverage above must still pass.
        self.assertEqual(names[9],'ものおき 10')
        self.assertEqual(names[216],'きゃくしつ 1')
        self.assertEqual(names[189],'ものおき 13')
        self.assertNotIn(9,CLOSETS)
        self.assertNotIn(216,CLOSETS)
        self.assertEqual(LOCKED_REFUGES[1],189)
        for c in (9,216):
            self.assertNotIn('HideInCloset',[a for _,a,_ in ROOM_TARGETS[c]])
            self.assertNotIn('closet',[k for _,k in MODEL['room_fixtures'](c)])
        self.assertEqual(ADDITIONAL_LOCKED_REFUGES[1],218)
        self.assertEqual(names[218],'ものおき 4')
        self.assertEqual(dist[218],4)
        self.assertEqual(min(dist[c] for c in CLOSETS if REGIONS[c]==2 and c not in all_locks),8)
        self.assertEqual(names[217],'ものおき 5')
        self.assertEqual(names[223],'ものおき 1')
        self.assertNotIn(217,CLOSETS)
        self.assertIn(223,CLOSETS)
        for c,expected in ((217,False),(223,True)):
            self.assertEqual('HideInCloset' in [a for _,a,_ in ROOM_TARGETS[c]],expected)
            self.assertEqual('closet' in [k for _,k in MODEL['room_fixtures'](c)],expected)
            self.assertEqual(len(ROOM_TARGETS[c]),4)
        self.assertEqual(sum(room not in CLOSETS for room in guest_rooms),12)
        self.assertEqual(names[5],'きゃくしつ 3')
        self.assertNotIn(5,CLOSETS)
        self.assertNotIn('closet', [kind for _,kind in MODEL['room_fixtures'](5)])
        self.assertEqual(ROOM_TARGETS[5][0][1],'InspectKeyBox')
        for room in guest_rooms:
            actions=[action for _,action,_ in ROOM_TARGETS[room]]
            self.assertEqual('HideInCloset' in actions, room in CLOSETS)
            self.assertEqual(len(set(label for label,_,_ in ROOM_TARGETS[room])),4)

    def test_match_pickup_uses_photo_matchbox_not_wooden_chest(self):
        from PIL import Image
        from photo_art import inspection_prop_photo
        art,mask=inspection_prop_photo('matchbox',(58,28))
        self.assertEqual(set(art.getdata()),{0,1,2,3})
        actual=MODEL['subject_art']('match-packet')
        expected=Image.new('L',(160,64),255)
        expected.paste(art,((160-58)//2,50-28),mask)
        self.assertEqual(actual.tobytes(),expected.tobytes())
        self.assertNotEqual(MODEL['inspection_window']('match-packet').tobytes(),
                            MODEL['inspection_window']('box:striped').tobytes())

    def test_locked_guest_room_is_empty_and_only_has_flavor(self):
        from stages import GUEST_REFUGE_ROOM, LOCKED_REFUGES, RESIDENTS
        from puzzles import ROOM_TARGETS
        self.assertNotIn(GUEST_REFUGE_ROOM,RESIDENTS)
        self.assertNotIn(GUEST_REFUGE_ROOM,MODEL['ROOM_CHARACTERS'])
        self.assertEqual(MODEL['floor_map_names']()[161],'きゃくしつ 2')
        self.assertIn(161,RESIDENTS)
        self.assertNotIn(161,LOCKED_REFUGES)
        self.assertEqual([action for _,action,_ in ROOM_TARGETS[GUEST_REFUGE_ROOM]],
                         ['HideInCloset','LockedGuestScroll','LockedGuestDesk','LockedGuestCup'])

    def test_every_keyed_refuge_uses_a_wooden_slider_with_a_keyhole(self):
        from stages import AT, LOCKED_REFUGES, ADDITIONAL_LOCKED_REFUGES, ROOM_SPECS
        locked=set(LOCKED_REFUGES+ADDITIONAL_LOCKED_REFUGES)
        self.assertEqual({room for room,(_,kind) in ROOM_SPECS.items()
                          if kind=='lock-slider'},locked)
        self.assertEqual(ROOM_SPECS[5][1],'fusuma')
        for room in locked:
            with self.subTest(room=room):
                door=MODEL['doorway_heading'](room)
                hall=AT[ROOM_SPECS[room][0]]
                outer=MODEL['DOOR_ART'][hall,door^2]
                inner=MODEL['DOOR_ART'][room,door]
                self.assertIs(outer,MODEL['locked_slider'](True))
                self.assertIs(inner,MODEL['locked_slider'](False))
                self.assertEqual(outer[30,32],255,'original corridor wall continues beside the jamb')
                self.assertEqual(outer[68,37],3)
                self.assertEqual(outer[66,37],0,'keyhole contrasts with its plate')
                self.assertIn((door,'lock-slider'),MODEL['room_fixtures'](room))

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
