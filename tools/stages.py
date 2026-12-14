"""Fixed layout and writing for the three-stage DMG playtest."""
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
AT = {p:i for i,p in enumerate(CELLS)}
def wing(x):
    return 1 if x <= 6 else 2 if x <= 13 else 3
REGIONS = [wing(ROOM_SPECS[i][0][0] if i in ROOM_SPECS else x)
           for i,(x,_) in enumerate(CELLS)]
DOORS = {frozenset((CELLS[i], entry)):kind for i,(entry,kind) in ROOM_SPECS.items()}
SPAWNS = (5,10,16)
CLOSETS = {0:2,5:0,9:2,14:0,16:2, **{i:0 for i in range(18,25)}}
# Decorations are attached to a particular map cell and wall direction.
# Each window belongs to the same solid wall from every camera angle.
SHOJI_EDGES = {
    ((0,0),3), ((0,1),3), ((0,3),3), ((0,4),3),
    ((1,0),0), ((2,0),0), ((3,0),0), ((5,0),0), ((6,0),0),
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
PROPS = {0:('Rite','futa'),1:('Host','desk'),3:('LaundryNote','notice'),
         4:('Laundry','linen'),6:('KitchenNote','hearth'),8:('Oil','jars'),9:('Bottle','bottle'),
         11:('OldNote','notice'),13:('Bolt','bolt'),15:('Lantern','lantern')}
# The innkeeper is a separate scripted resident. Ordinary guests do not move.
# room: (dialogue key, facing from which the seated figure is visible)
RESIDENTS = {4: ('GuestLaundry',2), 20: ('GuestStaff',2), 23: ('GuestOld',1)}
ARRIVALS = [
    'もとの きゃくしつ。','ちょうば。 おかみが いる。',
    'ほんかんの ろうか。','せんたくべや。','ものほしば。 きゃくが いる。','となりの きゃくしつ。',
    'ちゅうぼうの しごとべや。','ちゅうぼう。','あぶらの そうこ。','ものおき。',
    'なかいの へや。','きゅうかんの こべや。','きゅうかんの ろうか。',
    'かわぞいの どうぐべや。','きゅうかんの きゃくしつ。','みおくりの ま。','はなれの きゃくしつ。','おくの ろうか。']
# For corridor steps describe the branch, rather than naming every square a room.
for i,(x,y) in enumerate(CELLS[len(ANCHORS):],len(ANCHORS)):
    if i in RESIDENTS:
        line = 'きゃくしつ。 きゃくが いる。'
    elif i in ROOM_SPECS:
        line = 'あきべや。'
    elif x in (6,13):
        line = 'わたりろうか。'
    elif x <= 5:
        line = {0:'ほんかんの きたろうか。',4:'ほんかんの みなみろうか。'}.get(y,
            'にわの にしがわ。' if x == 0 else 'にわの ひがしがわ。')
    elif x <= 12:
        line = ('ちゅうぼうの うらろうか。' if y == 0 else 'はいぜんの ろうか。'
                if y == 4 else 'どうぐだなの ろうか。')
    else:
        line = ('きゅうかんの きたろうか。' if y == 0 else 'きゅうかんの みなみろうか。'
                if y == 4 else 'かわぞいの ろうか。' if x == 19 else 'なかにわが みえる。')
    ARRIVALS.append(line)
TEXT = {
    'Idle': (),
    'IntroFall':('やまみちで あしを すべらせ、','みおは きが とおくなった。','めを さますと、','しらない やどの へやだった。'),
    'IntroHost':('おかみが そばに すわった。','「ここは しんだひとが',' ふねを まつ やどだよ。',' あんたは まだ いきてる」'),
    'IntroThreat':('「いきた からだを うばえば',' いきかえれると しんじる',' あくりょうが おそってくる。',' いきかえれないのに」'),
    'IntroReturn':('「おくりびを ともせば',' あんたは かえれる。',' まず ものほしばに ほした',' あんたの てぬぐいを」'),
    'IntroCrystal':('おかみが たまを くれた。','「みぎしたの ひかる ほうに',' あくりょう。ちかいと はやい」','すいしょうだまを もらった。'),
    'Commands': (' しらべる',' かくれる',' どうぐ'),
    'RoomCommands': (' しらべる',' かくれる',' どうぐ',' へやを でる'),
    'NoTargets': ('たいしょうが ありません',),
    'HideCloset': (' おしいれ',),
    'ItemNone': ('もちもの','すいしょうだま',),
    'ItemCloth': ('もちもの','すいしょうだま','てぬぐい',),
    'ItemOil': ('すいしょうだま','てぬぐい','あぶら',),
    'ItemAll': ('すいしょうだま','てぬぐい','あぶら','とうろう',),
    'Host': (' おかみ',),
    'Rite': (' ふとんの そば',),
    'LaundryNote': (' おかみの メモ',),
    'Laundry': (' しまの てぬぐい',' むじの てぬぐい'),
    'LaundryGuest': (' しまの てぬぐい',' むじの てぬぐい',' きゃく'),
    'Guest': (' きゃく',),
    'GuestLaundry': ('「おどろかせて ごめんね。',' わたしは ふねを まつだけ。',' あんたを おそったりしないよ」'),
    'GuestStaff': ('「きたと みなみに',' わたりろうかが あるよ。',' どちらからでも いける」'),
    'GuestOld': ('「あくりょうも もとは',' わたしと おなじ きゃくさ。',' まだ このよが こいしいのね」'),
    'KitchenNote': (' だいどころの メモ',),
    'Bottle': (' あきびん',),
    'Oil': (' やまの しるしの かめ',' なみの しるしの かめ'),
    'OldNote': (' みおくりの まの ふだ',),
    'Bolt': (' かけがね',),
    'Lantern': (' とうろう',),
    'Host1': ('「せんたくべやに',' わたしの メモが あるよ」',),
    'Host2': ('「つぎは あぶらだね。',' ちゅうぼうで さがしな」',),
    'Host3': ('「とうろうは きゅうかんの',' みおくりの まに あるよ」',),
    'Host4': ('「そろったね。 めを さました',' へやで ひを ともすんだよ」',),
    'RiteMissing': ('ここで おくりびを ともせば',' かえれる。','まだ どうぐが たりない。',),
    'ReadLaundry': ('「みおさんの てぬぐいは',' しまもよう。',' ものほしばの ひだり」',),
    'WrongCloth': ('みおの てぬぐいでは ない。',),
    'GotCloth': ('てぬぐいを とった。','つぎは ちゅうぼうの あぶら。',),
    'ReadKitchen': ('「あぶらは やまの しるし。',' なみの かめには みず。',' あきびんは はいぜんだい」',),
    'GotBottle': ('あきびんを とった。','これで あぶらを はこべる。',),
    'NeedBottle': ('あぶらを いれる','あきびんが ひつようだ。',),
    'WrongOil': ('かめの なかみは みずだ。',),
    'GotOil': ('あぶらを びんに いれた。','つぎは きゅうかんの とうろう。',),
    'ReadOld': ('「みおくりの まの とびらは',' かわぞいの どうぐべやで',' かけがねを はずすこと」',),
    'BoltOpen': ('かけがねを はずした。','みおくりの まが ひらいた。',),
    'GotLantern': ('とうろうを とった。','もとの へやへ もどろう。',),
    'HaveItem': ('もう もっている。',),
    'NeedCloth': ('まずは てぬぐいを さがそう。',),
    'NeedOil': ('まずは あぶらを さがそう。',),
    'NeedBolt': ('とびらに かけがねが ある。','ここからは はずせない。',),
    'NoChase': ('いまは かくれる ひつようが ない',),
    'ChaseStart': ('「その からだを よこせ」','あくりょうが おってくる！',),
    'ChaseNear': ('ドン… ドン…','あくりょうが すぐ そこに いる！',),
    'ChaseFar': ('あくりょうの あしおとが する。',),
    'Hidden': ('おしいれに かくれている。','Aで おしいれから でる',),
    'RecoveredSearching': ('おしいれから でた。','あくりょうは まだ','さがしまわっている。'),
    'Recovered': ('おしいれから でた。',),
    'Exhausted': ('つかれて うごけない。','すこし やすもう。'),
    'Caught': ('あくりょうに つかまった。','A：ちょうばから やりなおす',),
    'Paused': ('ポーズ','START：もどる',),
    'Clear': ('おくりびが ともる。','ふすまの さきに やまみち。','みおは いきを すいこんだ。','おわり',),
}
for i, line in enumerate(ARRIVALS):
    TEXT[f'Arrival{i}'] = (line,)

# Distance band first (the shortest pursuit route), facing-relative bearing second.
THREAT_ROWS = tuple(f'あくりょう：{bearing}  {distance}'
                    for distance in ('すぐそこ','ちかい','とおい')
                    for bearing in ('まえ','みぎ','うしろ','ひだり'))
THREAT_ROWS += tuple(f'あくりょう：いりぐち  {distance}'
                     for distance in ('すぐそこ','ちかい','とおい'))
for i,line in enumerate(THREAT_ROWS):
    TEXT[f'ThreatRow{i}'] = ('','','',line)
TEXT['ThreatSpotted'] = ('','','','あくりょうに みつかった！')
