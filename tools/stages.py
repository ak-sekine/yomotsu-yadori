"""Fixed layout and writing for the three-stage DMG playtest."""
# Keep plot and test room IDs stable; layout is generated from three walkable wings.
# North is -Y. Inner courtyards are not walkable. Intermediate cells are real
# steps, not room-to-room shortcuts.
ANCHORS = [
    (0,5),(0,4),(1,4),(0,0),(5,1),(4,0),
    (7,4),(7,2),(12,3),(9,1),(12,4),
    (14,0),(16,0),(19,3),(15,3),(17,3),(19,4),(14,4),
]
def ring(first_x):
    return [(x,y) for y in range(5) for x in range(first_x, first_x+6)
            if y in (0,4) or x in (first_x,first_x+5)]

CELLS = ANCHORS + [p for p in (ring(0)+ring(7)+ring(14)+
    [(6,0),(6,4),(13,0),(13,4)]) if p not in ANCHORS]
REGIONS = [1 if x <= 6 else 2 if x <= 13 else 3 for x,y in CELLS]
SPAWNS = (5,10,16)
AT = {p:i for i,p in enumerate(CELLS)}
CLOSETS = {0:2,5:0,9:1,14:0,16:1}
CLOSETS.update({AT[p]: d for p,d in [
    ((0,2),3),((5,3),1),((8,4),2),((12,1),1),
    ((14,2),3),((17,0),0),((18,4),2),
]})
# Visible landmarks have no associated commands.
LANDMARKS = {
    (0,1): (3,'shoji'), (2,0): (0,'shoji'), (3,4): (0,'alcove'),
    (4,4): (2,'shoji'), (7,1): (3,'shelf'), (8,0): (2,'shelf'),
    (10,4): (2,'shelf'), (11,0): (0,'shelf'), (12,2): (1,'shelf'),
    (14,1): (3,'shoji'), (16,4): (2,'alcove'), (18,0): (0,'shoji'),
    (19,1): (1,'shoji'), (19,2): (1,'alcove'),
}
# For inspect menus, props are normally placed at the first nearby solid edge.
PROPS = {0:('Rite','futa'),1:('Host','desk'),3:('LaundryNote','notice'),
         4:('Laundry','linen'),6:('KitchenNote','hearth'),8:('Oil','jars'),9:('Bottle','bottle'),
         11:('OldNote','notice'),13:('Bolt','bolt'),15:('Lantern','lantern')}
ARRIVALS = [
    'もとの きゃくしつ。','ちょうば。 おかみが いる。',
    'ほんかんの ろうか。','ものほしばの うら。','ものほしば。','となりの きゃくしつ。',
    'ちゅうぼうへ つづく ろうか。','ちゅうぼう。','あぶらの そうこ。','ものおき。',
    'はいぜんの ろうか。','きゅうかんの いりぐち。','きゅうかんの ろうか。',
    'かわぞいの わたりろうか。','きゅうかんの きゃくしつ。','みおくりの ま。','はなれの きゃくしつ。','おくの ろうか。']
# For corridor steps describe the branch, rather than naming every square a room.
for x,y in CELLS[len(ANCHORS):]:
    if x in (6,13):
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
    'IntroHost':('おかみが そっと のぞきこむ。','「ここは しんだひとが',' ふねを まつ やどだよ。',' あんたは まだ いきてる」'),
    'IntroThreat':('「いきた からだを うばえば',' いきかえれると しんじて、',' おそってくる きゃくが いる。',' そんなこと できないのに」'),
    'IntroReturn':('「おくりびを ともせば',' あんたは かえれる。',' まず ものほしばに ほした',' あんたの てぬぐいを」'),
    'Commands': (' しらべる',' かくれる',' どうぐ'),
    'NoTargets': ('たいしょうが ありません',),
    'HideCloset': (' おしいれ',),
    'ItemNone': ('まだ なにも もっていない。',),
    'ItemCloth': ('もちもの','てぬぐい',),
    'ItemOil': ('もちもの','てぬぐい','あぶら',),
    'ItemAll': ('てぬぐい','あぶら','とうろう',),
    'Host': (' おかみ',),
    'Rite': (' ふとんの そば',),
    'LaundryNote': (' おかみの メモ',),
    'Laundry': (' しまの てぬぐい',' むじの てぬぐい'),
    'KitchenNote': (' だいどころの メモ',),
    'Bottle': (' あきびん',),
    'Oil': (' やまの しるしの かめ',' なみの しるしの かめ'),
    'OldNote': (' みおくりの まの ふだ',),
    'Bolt': (' かけがね',),
    'Lantern': (' とうろう',),
    'Host1': ('「ものほしばの うらに',' わたしの メモが あるよ」',),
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
    'ReadOld': ('「みおくりの まの とびらは',' ひがしの かわろうかで',' かけがねを はずすこと」',),
    'BoltOpen': ('かけがねを はずした。','みおくりの まが ひらいた。',),
    'GotLantern': ('とうろうを とった。','もとの へやへ もどろう。',),
    'HaveItem': ('もう もっている。',),
    'NeedCloth': ('まずは てぬぐいを さがそう。',),
    'NeedOil': ('まずは あぶらを さがそう。',),
    'NeedBolt': ('とびらに かけがねが ある。','ここからは はずせない。',),
    'NoChase': ('いまは かくれる ひつようが ない',),
    'NoHide': ('きゃくに みられている！','ここでは かくれられない。',),
    'ChaseStart': ('「その からだを よこせ」','きゃくが おってくる！',),
    'ChaseNear': ('ドン… ドン…','きゃくが すぐ そこに いる！',),
    'ChaseFar': ('ろうかに あしおとが ひびく。',),
    'MenuFar': ('','','','おってくる あしおと！'),
    'MenuNear': ('','','','あしおとが ちかい！'),
    'Hidden': ('おしいれに かくれた。','… いきを ひそめる …',),
    'Recovered': ('あしおとが とおざかった。','おしいれから でた。',),
    'Caught': ('きゃくに つかまった。','A：ちょうばから やりなおす',),
    'Paused': ('ポーズ','START：もどる',),
    'Clear': ('おくりびが ともる。','ふすまの さきに やまみち。','みおは いきを すいこんだ。','おわり',),
}
for i, line in enumerate(ARRIVALS):
    TEXT[f'Arrival{i}'] = (line,)
