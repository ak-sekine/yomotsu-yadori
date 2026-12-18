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
FINAL_PREP, FINAL_RITE = 97, 98
CELLS += [(30,5),(31,5),(30,4),(31,4),(32,4),(29,4),(31,3),
          (34,4),(35,4),(36,4),(37,4),(37,3),(37,2),(36,2),(35,2),
          (34,2),(34,3),(36,1),(38,3),
          (35,5),(38,2),(35,1),
          (29,5),(32,5)]
ROOM_SPECS.update({
    HUB_START: ((30,4),'fusuma'), HUB_HOST: ((31,4),'wooddoor'),
    FINAL_PREP: ((36,2),'wooddoor'), FINAL_RITE: ((37,3),'fusuma'),
    99: ((35,4),'fusuma'), 100: ((37,2),'wooddoor'), 101: ((35,2),'fusuma'),
    HUB_GUEST_WEST: ((29,4),'fusuma'), HUB_GUEST_EAST: ((32,4),'fusuma'),
})
# Tatami guest rooms, not the adjoining workrooms or empty storage rooms.
GUEST_ROOMS = frozenset((0, 1, 5, 14, 16, 20, 23, HUB_START, HUB_GUEST_WEST, HUB_GUEST_EAST))
AT = {p:i for i,p in enumerate(CELLS)}
def wing(x):
    return 1 if x <= 6 else 2 if x <= 13 else 3
REGIONS = [wing(ROOM_SPECS[i][0][0] if i in ROOM_SPECS else x)
           if i < HUB_START else 0 if i < 87 or i in (HUB_GUEST_WEST,HUB_GUEST_EAST) else 4
           for i,(x,_) in enumerate(CELLS)]
DOORS = {frozenset((CELLS[i], entry)):kind for i,(entry,kind) in ROOM_SPECS.items()}
# (hub cell, direction), (stage cell, return direction), prerequisite mask.
GATES = (
    ((82,0),(38,2),0),
    ((84,1),(54,3),1),
    ((85,3),(17,3),3),
    ((86,0),(87,3),7),
)
PORTALS = {}
for home,stage,need in GATES:
    PORTALS[home] = (*stage,need)
    PORTALS[stage] = (*home,0)
SPAWNS = (255,5,10,16,95)
CLOSETS = {0:2,5:0,9:2,14:0,16:2,97:2,HUB_GUEST_WEST:2,HUB_GUEST_EAST:2, **{i:0 for i in range(18,25)}}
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
PROPS = {1:('RoomNote','shelf'),3:('LaundryNote','desk'),4:('Laundry','matches'),
         5:('MatchKey','key'),6:('KitchenNote','hearth'),7:('KitchenNote','shelf'),
         8:('Oil','jars'),9:('Bottle','bottle'),11:('OldNote','notice'),13:('Bolt','shelf'),
         14:('LanternCheck','shelf'),15:('Lantern','lantern'),
         HUB_HOST:('Host','desk'),FINAL_PREP:('FinalPrep','shelf'),FINAL_RITE:('Rite','lantern')}
# The innkeeper is a separate scripted resident. Ordinary guests do not move.
# room: (dialogue key, facing from which the seated figure is visible)
RESIDENTS = {4: ('GuestLaundry',2), 20: ('GuestStaff',2), 23: ('GuestOld',1),
             HUB_GUEST_WEST: ('GuestHubHide',2), HUB_GUEST_EAST: ('GuestHubNoise',2)}
ARRIVALS = [
    'きゃくしつ。','きゃくしつ。',
    'ほんかんの ろうか。','せんたくべや。','どうぐべや。','となりの きゃくしつ。',
    'ちゅうぼうの しごとべや。','ちゅうぼう。','あぶらの そうこ。','ものおき。',
    'なかいの へや。','きゅうかんの こべや。','きゅうかんの ろうか。',
    'かわぞいの どうぐべや。','きゅうかんの きゃくしつ。','とうろうの くら。','はなれの きゃくしつ。','おくの ろうか。']
# For corridor steps describe the branch, rather than naming every square a room.
for i,(x,y) in enumerate(CELLS[len(ANCHORS):],len(ANCHORS)):
    if i in {82,84,85,86,38,54,17,87}:
        line = {82:'きゃくしつとうの とびら。',84:'ちゅうぼうとうの とびら。',
                85:'きゅうかんへの とびら。',86:'みおくりとうの とびら。'}.get(i,'おもやに もどる とびら。')
    elif i == HUB_START:
        line = 'おもやの きゃくしつ。'
    elif i in (HUB_GUEST_WEST,HUB_GUEST_EAST):
        line = 'おもやの きゃくしつ。'
    elif i == HUB_HOST:
        line = 'ちょうば。'
    elif i == FINAL_PREP:
        line = 'ひともしの したくべや。'
    elif i == FINAL_RITE:
        line = 'おくりびの ま。'
    elif i in (99,100,101):
        line = {99:'かぜとおしの へや。',100:'かざよけの へや。',101:'とうろうの したくべや。'}[i]
    elif i >= HUB_START:
        line = 'おもやの ろうか。' if REGIONS[i]==0 else 'みおくりとうの ろうか。'
    elif i in RESIDENTS:
        line = 'きゃくしつ。'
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
    'IntroWake':('めを さました。','たたみの においが する。','ふすまの むこうで','そっと あしおとが とまった。'),
    'IntroHost':('おかみが そばに すわった。','「ここは しんだひとが',' ふねを まつ やどだよ。',' あんたは まだ いきてる」'),
    'IntroThreat':('「いきた からだを うばえば',' いきかえれると しんじる',' あくりょうが おそってくる。',' おもやには はいれないよ」'),
    'IntroReturn':('「おくりびで かえれるよ。',' マッチと あぶらと とうろうを',' おもやに もちかえりな。',' まずは きゃくしつとうだ」'),
    'IntroCrystal':('おかみが たまを みせた。','「みぎしたの ひかる ほうに',' あくりょう。ちかいと はやい」','ほかの きゃくにも きこう。'),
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
    'ItemNone': ('もちもの','すいしょうだま'),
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
    'Laundry': (' しまの はこ',' むじの はこ'),
    'LaundryGuest': (' しまの はこ',' むじの はこ',' きゃく'),
    'Guest': (' きゃく',),
    'GuestLaundry': ('「しらべたり どうぐを つかうと',' かすかな おとが するんだ。',' あくりょうは たまに きづく。',' つかいかたを まちがえてもね」'),
    'GuestStaff': ('「あぶらの かめの せんは',' ぬのを はさみ、くうきを',' いれてから ひらくんだ」'),
    'GuestOld': ('「おとを きかれたら、',' すぐ そばなら みつかるよ。',' はなれていれば とびらの',' まえまでしか こないよ」'),
    'KitchenNote': (' だいどころの メモ',),
    'Bottle': (' あきびん',),
    'Oil': (' やまの しるしの かめ',' なみの しるしの かめ'),
    'OldNote': (' くらの ふだ',),
    'Bolt': (' かけがね',),
    'Lantern': (' とうろう',),
    'Host1': ('「おもやの きゃくにも ききな。',' それから きゃくしつとうの',' せんたくべやを みておいで。',' マッチを もちかえるんだよ」'),
    'Host2': ('「つぎは ちゅうぼうとうだ。',' とうゆを もちかえっておいで」'),
    'Host3': ('「きゅうかんが ひらいた。',' とうろうを もちかえっておいで」',),
    'Host4': ('「みおくりとうが ひらいた。',' おくの へやで おくりびを',' ともせば このよへ かえれる」',),
    'RiteMissing': ('おくりびの どうぐが','まだ そろっていない。',),
    'RoomNote': (' はこの ふだ',),
    'ReadRoom': ('たなに メモが おいてある。','「しまの はこに マッチ。',' むじの はこは から」',),
    'ReadLaundry': ('つくえの なかに メモが ある。','「どうぐべやの はこの かぎは',' きたがわの きゃくしつに」',),
    'MatchKey': (' はこの かぎ',),
    'GotMatchKey': ('はこの かぎを ひろった。',),
    'MatchKeyUsed': ('はこの かぎは もう つかった。',),
    'MatchUnlocked': ('かぎで しまの はこを あけた。','マッチを とった。','おもやへ もちかえろう。',),
    'MatchLocked': ('しまの はこには','かぎが かかっている。',),
    'WrongMatch': ('むじの はこは からだ。',),
    'GotMatch': ('マッチを とった。','おもやへ もちかえろう。',),
    'ReadKitchen': ('つくえの なかに メモが ある。','「あぶらは やまの しるし。',' なみの かめには みず。',' あきびんは ものおきに」',),
    'GotBottle': ('とだなの なかに','あきびんが あった。','びんを とった。',),
    'NeedBottle': ('あぶらを いれる','あきびんが ひつようだ。',),
    'OilValve': (' あぶらの せん',),
    'ValveOpen': ('あぶらの せんを ひらいた。',),
    'NeedValve': ('かめの あぶらの せんが','しまっている。',),
    'WrongOil': ('かめの なかみは みずだ。',),
    'GotOil': ('あぶらを びんに いれた。','おもやへ もちかえろう。',),
    'ReadOld': ('かけじくの うらに メモが ある。','「くらの かぎは どうぐべやの',' とだなに ある。',' しんは きゃくしつに ある」',),
    'BoltOpen': ('かけがねを はずした。','とうろうの くらが ひらいた。',),
    'LanternCheck': (' とうろうの しん',),
    'WickReady': ('つくえから きりそろえた','とうろうの しんを とった。',),
    'NeedWick': ('とうろうに しんが ない。','きゅうかんで さがそう。',),
    'GotLantern': ('しんを つけて とうろうを','とった。 おもやへ もどろう。',),
    'FinalPrep': (' ひともしの かけがね',),
    'FinalReady': ('おふだが ほのかに ひかる。','おくりびの まの','とびらの ふういんが とけた。',),
    'NeedFinalPrep': ('とびらは ふういんされている。','したくべやを さがそう。',),
    'HubReturned': ('おもやに もどった。','どうぐを もちかえった。',),
    'HubAll': ('みっつの どうぐが そろった。','みおくりとうが ひらいた。',),
    'GateLocked': ('まず マッチを とって','おもやに もちかえろう。',),
    'OilGateLocked': ('とうゆを おもやに','もちかえるまで あかない。',),
    'FinalLocked': ('おくりびの どうぐを','みっつ もちかえろう。',),
    'HaveItem': ('もう もっている。',),
    'NeedBolt': ('とびらに かけがねが ある。','ここからは はずせない。',),
    'NoChase': ('いまは かくれる ひつようが ない',),
    'Hidden': ('おしいれに かくれている。','Aで おしいれから でる',),
    'RecoveredSearching': ('おしいれから でた。','あくりょうは まだ','さがしまわっている。'),
    'Recovered': ('おしいれから でた。',),
    'Exhausted': ('つかれて うごけない。','すこし やすもう。'),
    'Caught': ('あくりょうに つかまった。','A：ちょうばから やりなおす',),
    'Paused': ('ポーズ','START：もどる',),
    'Clear': ('おくりびが ともる。','めを とじて、ひといき。','ひらくと、あさの ひかり。','おわり',),
}
for i, line in enumerate(ARRIVALS):
    TEXT[f'Arrival{i}'] = (line,)

TEXT['SpottedWarning'] = ('','','','あくりょうに みつかった！')
