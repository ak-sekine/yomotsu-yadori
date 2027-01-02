"""Fixed, clue-led room interactions; no clues require speaking to every guest."""
# target: (menu label, assembly action or caption name, inspection artwork)
def t(label, action, art):
    return label,action,art

# (target, distinct choices, accepted sequence, success caption)
PUZZLES = (
    ('ひきだし', ('うえ','まんなか','した'), (1,), ('まんなかの ひきだしに','まるの ふだが あった。')),
    ('ふだうけ', ('まる','さんかく','しかく'), (0,), ('まるの ふだを さした。','かぎばこの おおいが はずれた。')),
    ('かぎばこの つまみ', ('ひだりの つまみ','まんなかの つまみ','みぎの つまみ'), (0,2,1), ('かぎばこの ふたが あいた。',)),
    ('そそぎぐちの ふた', ('ふたを はずす',), (0,), ('ぎいっと おとが した。','ねじの ふたを はずした。','てぬぐいを はさめそうだ。')),
    ('あぶらの こしき', ('てぬぐい','いた','かみ'), (0,), ('てぬぐいを こしきに しいた。',)),
    ('おもい とだな', ('もちあげる',), (0,), ('とだなを もちあげた。','なかに かぎが みえる。')),
    ('しんを きる', ('ながさを そろえる',), (0,), ('しんを きりそろえた。',)),
    ('しょうじを あける', ('ひらく',), (0,), ('ひがしの しょうじを あけた。','かぜが にしへ ぬけていく。')),
    ('かざよけ', ('ひがしに たてる','にしに たてる'), (0,), ('ひがしに かざよけを たてた。',)),
    ('かねを ならす', ('おおきい かね','ちいさい かね'), (1,0,1), ('かねの おとが とおざかる。','おふだが かすかに ゆれた。')),
    ('とうろうの おきば', ('きた','ひがし','みなみ','にし'), (3,), ('にしの だいに','とうろうを おいた。')),
    ('あぶらを いれる', ('したの せん','まんなかの せん','うえの せん'), (1,), ('まんなかの せんまで','あぶらを いれた。',)),
    ('ひきだしの とめぐ', ('おす','ひく','まわす'), (0,), ('とめぐを おした。','ひきだしが うごくようになった。',)),
    ('びんを すすぐ', ('びんを すすぐ',), (0,), ('びんが おけに あたった。','みずで びんを すすぎ、','ふせて みずを きった。',)),
    ('あぶらの せん', ('せんを ひらく',), (0,), ('がたんと おとが した。','びんに あぶらを くめそうだ。')),
    ('くらの おもり', ('おもりを かける',), (0,), ('とだなが すこし あがった。','ごとんと おとが した。')),
    ('つきの とうろうの ふた', ('ふたを あける',), (0,), ('ねじの ふたを はずした。','しんを いれられそうだ。')),
    ('おもい たな', ('たなを ずらす',), (0,), ('たなを すこし ずらした。','しまの はこが みえる。','もう ひとおしで とれそうだ。')),
    ('おもい たな', ('もういちど ずらす',), (0,), ('たなを もうすこし ずらした。','しまの はこに てが とどく。')),
    ('とだな', ('とびらを あける',), (0,), ('ぎいっと おとが した。','とだなを あけた。','なかに あきびんが みえる。')),
)
# Every reachable apparatus menu can be abandoned without an action.
# The remaining IDs are legacy puzzle records with no gameplay callers.
CANCELLABLE_PUZZLES = frozenset((2, 3, 5, 7, 8, 9, 13, 14, 15, 16, 17, 18, 19))
PUZZLE_CANCEL_LABEL = 'なにもしない'

TOOL_LABELS = ('マッチ', 'とうゆ', 'とうろう', 'はこの かぎ', 'あきびん',
               'とうろうの しん', 'てぬぐい', 'おおきい おもり', 'まるの ふだ', 'くらの かぎ')
CLUES = {
    'StoreKeyReady': ('おもりを かけた。','とだなの とびらが あいた。'),
    'GotStoreKey': ('くらの かぎを とった。',),
    'StoreKeyUsed': ('くらの かぎは もう つかった。',),
    'CabinetLocked': ('とだなには','かぎが かかっている。',),
    'CabinetOpened': ('とだなの かぎを あけた。','なかに とうろうが ふたつ ある。'),
    'CabinetAlreadyOpen': ('とだなは あいている。',),
    'LanternBehindDoor': ('とうろうは とだなの なか。','まず とだなを あけよう。',),
    'OilReady': ('かめの せんを ひらいた。','びんに あぶらを くめそうだ。',),
    'GuestHubHide': ('「おしいれに かくれれば',' あくりょうに みつからないよ」'),
    'GuestHubNoise': ('「しらべたり どうぐを つかって',' おとを たてると',' あくりょうに きづかれる',' ことが あるんだよ」'),
    'HubStaminaClue': ('ゆのみの したに メモが ある。','「うごくと たいりょくが へる。',' つきると うごけない。',' とまれば かいふくする」'),
    'HubCrystalClue': ('しょうじの さんに メモが ある。','「たまの ひかる ほうに',' あくりょう。ちかいほど はやい。',' ぜんたいなら おなじ へや」'),
    'HubCreakClue': ('つくえに メモが ある。','「ゆるんだ ゆかは おとが でる。',' ふむまえに しらべると',' いっぽだけ しずかに わたれる」'),
    'HubHeartClue': ('つくえの なかに メモが ある。','「しんおんが なりはじめたら',' あくりょうは ちかくにいる。',' ちかいほど はやくなる」'),
    'HubSightClue': ('つくえの なかに メモが ある。','「あくりょうは まえを みている。',' かべや とびらの むこうは',' みえない」'),
    'HubPatrolClue': ('つくえの なかに メモが ある。','「あくりょうは へやにも',' はいってくることが ある。',' とびらだけでは ふせげない」'),
    'HubMapTimeClue': ('つくえの なかに メモが ある。','「ちずを みている あいだも',' あくりょうは うごいている」'),
    'HubDiaryClue': ('つくえの なかに メモが ある。','「にっきに きろくしておけば',' つかまっても きろくした',' ときから やりなおせる」'),
    'HubEscapeClue': ('つくえの なかに メモが ある。','「おわれたら かどを まがり',' あくりょうの しせんから',' にげること」'),
    'HubNoiseClue': ('つくえの なかに メモが ある。','「おとを きかれると',' あくりょうは おとの した',' ばしょまで やってくる」'),
    'HubWarningClue': ('おぼんの うらに メモが ある。','「みつかった しゅんかん',' あくりょうは すこし とまる。',' その あいだに かくれろ」'),
    'CaughtNoSave': ('あくりょうに つかまった。','A：はじめから やりなおす',),
    'Title': (' はじめから',' つづきから'),
    'TitleNoSave': (' はじめから',' つづきから','','まだ きろくが ない。'),
    'Diary': ('にっきちょうが ある。',' きろくする',' やめる'),
    'DiarySaved': ('にっきちょうに きろくした。',),
    'WrongTool': ('ここには つかえない。',),
    'SocketDescription': ('かぎばこに まるい あなが ある。','そばに ふだが ある。',
                          '「まるの ふだは',' 16ばんの きゃくしつに」'),
    'CoverOpen': ('まるの ふだを さした。','かぎばこの おおいが はずれた。'),
    'KeyBoxKnobs': ('かぎばこには','つまみが みっつ ある。'),
    'GotCloth': ('かごの なかに','きれいな てぬぐいが あった。','てぬぐいを とった。'),
    'FilterReady': ('そそぎぐちに てぬぐいを はさんだ。',),
    'GotWeight': ('どうぐばこの なかに','おおきい おもりが あった。','おもりを とった。'),
    'UseBottleHere': ('やまの しるしの かめだ。','きれいな びんで くめそうだ。'),
    'UseBottleRinse': ('おけに みずが はってある。','びんを すすげそうだ。'),
    'BottleRinsed': ('みずで びんを すすぎ、','ふせて みずを きった。'),
    'UseLanternHere': ('とうろうを おく だいだ。',),
    'UseOilHere': ('とうゆを いれる ところだ。',),
    'UseMatchHere': ('とうろうに ひを ともすなら','どうぐから マッチを つかう。'),

    'CatchClue': ('しょうじの さんに メモが ある。','「ひきだしを あけるには','とびだした とめぐを','おくへ おしこむこと」',),
    'RinseClue': ('たなに メモが おいてある。','「びんの すすは みずで おとす。','すすいだら ふせて かわかす」',),
    'VentClue': ('つくえの なかに メモが ある。','「あぶらの でが わるいときは','くうきの せんを てまえに ひく」',),
    'WeightClue': ('つくえの なかに メモが ある。','「どうぐべやの とだなには','おおきい おもりを かける。','ちいさいのは まどよう」',),
    'LidClue': ('つくえの なかに メモが ある。','「つきの とうろうには','ねじの ふた。まわして あける」',),
    'NeedCatch': ('とめぐに ひっかかって','ひきだしが うごかない。',),
    'NeedRinse': ('びんに すすが ついている。','すすいでから つかおう。',),
    'NeedVent': ('かめの あぶらの せんが','しまったままだ。',),
    'NeedWeight': ('とだなの とびらが おもい。','わに おもりを かけよう。','かけると おとが しそうだ。',),
    'NeedLid': ('とうろうの ふたが','しまっている。',),
    'DrawerClue': ('ゆのみの したに メモが ある。','「かぎの ふだは','うえでも したでもない','ひきだしに しまった」',),
    'KnobClue': ('つくえの なかに メモが ある。','「つまみは ひだり、みぎ、','さいごに まんなか」',),
    'GuestBox': ('「しまの はこに マッチ。','かぎが なければ あかない」',),
    'PipeClue': ('しょうじの さんに メモが ある。','「かめの そそぎぐちの ふたは','ねじしき。まわして はずす」',),
    'FilterClue': ('たなに メモが おいてある。','「あぶらは きれいな てぬぐいで',' こしてから びんに いれる」',),
    'CordClue': ('ゆのみの したに メモが ある。','「しろを さきに ひき、','つぎに くろを ひく」',),
    'WickClue': ('おぼんの うらに メモが ある。','「とうろうの しんは','ひとゆびの ながさに きる。','ながいと すすで くもる」',),
    'LanternClue': ('かけじくの うらに メモが ある。','「おくりびには','つきの しるしの とうろう。','ほしの しるしは かざり」',),
    'ShutterClue': ('つくえの なかに メモが ある。','「あさひの さす しょうじを','ひらき、かぜを とおす」',),
    'ScreenClue': ('しょうじの さんに メモが ある。','「かざよけは かぜが','はいってくる ほうに たてる」',),
    'BellClue': ('つくえの なかに メモが ある。','「ちいさな おと、おおきな おと、','また ちいさな おと」',),
    'StandClue': ('ゆのみの したに メモが ある。','「とうろうは あさひと','はんたいの だいに おく」',),
    'FillClue': ('おぼんの うらに メモが ある。','「そこの せんでは たりず、','うえの せんでは あふれる」',),
    'DrawerTagHeld': ('まるの ふだは もっている。','「どうぐ」で つかえる。'),
    'DrawerTagUsed': ('まるの ふだは','もう つかった。'),
    'NeedTag': ('まるの ふだが ひつようだ。',),
    'NeedCover': ('かぎばこに おおいが ある。','あう ふだを さそう。',),
    'NeedKeyBox': ('かぎばこが しまっている。','つまみが みっつ ある。',),
    'NeedPipe': ('かめの そそぎぐちの ふたが','しまっている。',),
    'NeedFilter': ('かめの そそぎぐちに','てぬぐいを はさめそうだ。',),
    'NeedCord': ('とだなの ひもが からまり、','おもりを かけられない。',),
    'NeedTrim': ('ながいままの しんは','とうろうに はいらない。',),
    'NeedAir': ('まず しょうじを あけて','かぜの むきを たしかめよう。',),
    'NeedFinalPuzzles': ('さいだんの おふだが ひかる。','しょうじ、かざよけ、かね。','みっつの したくが まだだ。',),
    'NeedStand': ('さきに だいに','とうろうを おこう。',),
    'ReadLaundry': ('つくえの なかに メモが ある。','「ひきだしの かぎは かごへ。',' はこの かぎは 3ばんの',' きゃくしつの かぎばこへ」'),
    'ShelfBlocksBox': ('はこは たなの うらだ。','このままでは てが とどかない。'),
    'ShelfMoved': ('たなは もう ずらしてある。',),
    'WindProtected': ('かぜの こない にしの だいに','とうろうを おいた。',),
    'RiteOilFilled': ('しるしまで とうゆを いれた。',),
    'NeedRite': ('とうろうを だいに おき、','あぶらを いれてから','マッチを つかおう。',),
    'WrongLantern': ('ほしの とうろうは','あぶらを いれる ところが ない。',),
    'WrongPuzzle': ('ちがうようだ。','てがかりを さがそう。',),
    'NextPuzzle': ('ひとつ できた。','つぎを えらぼう。',),
    'Cloth': ('かごに きの くしが ある。','めの あらい くしだ。',),
    'Shelf': ('たなの うえに ほこりが','うすく つもっている。',),
    'Desk': ('ふるい つくえだ。','てまえだけ すりへっている。',),
    'Screen': ('しょうじの かみが','ところどころ やぶれている。',),
    'Cup': ('ゆのみは からっぽだ。','そこに ちゃの あとが ある。',),
    'Lamp': ('あかりは きえている。','しんも はいっていない。',),
    'Scroll': ('かけじくには','きりの やまが えがかれている。',),
    'Basin': ('おけは からだ。','そこだけ まだ ぬれている。',),
    'Tray': ('おぼんに まるい あとが','ふたつ ついている。',),
    'HubLedger': ('つくえに やどちょうが ある。','しんだ きゃくの なまえが','ならんでいる。','じぶんの なまえは ない。',),
    'HubMapFound': ('たなの なかに','やどの ちずが はいっていた。'),
    'HubMap': ('きた きゃくしつとう','ひがし ちゅうぼうとう','にし きゅうかん','みなみ みおくりとう'),
    'HubCloset': ('とだなの なかは からだ。',),
}
def p(i, art):
    return t(PUZZLES[i][0],f'Puzzle{i}',art)

CLOSET=t('おしいれ','HideInCloset','closet')
SHELF=t('たな','Shelf','shelf')
DESK=t('つくえ','Desk','desk')
SCREEN=t('しょうじ','Screen','shoji')
CUP=t('ゆのみ','Cup','teacup')
LAMP=t('あかり','Lamp','lantern')
SCROLL=t('かけじく','Scroll','notice')
CLOTH=t('かご','Cloth','comb-basket')
BASIN=t('おけ','Basin','bucket')
TRAY=t('おぼん','Tray','tray')

ROOM_TARGETS = {
    0:(CLOSET,t('ゆのみ','DrawerClue','note-cup'),DESK,SCREEN),
    1:(t('たな','ReadRoom','note-shelf'),t('ひきだし','InspectRoundTagDrawer','drawer'),SCROLL,CUP),
    3:(t('つくえ','ReadLaundry','note-desk'),CUP,BASIN,CLOTH),
    4:(t('たな','InspectMatchShelf','shelf'),DESK,
       t('きゃく','InspectResident','person:laundry_guest'),t('しまの はこ','GiveMatch','box:striped')),
    5:(t('かぎばこ','InspectKeyBox','keybox'),CLOSET,t('つくえ','KnobClue','note-desk'),CUP),
    6:(t('つくえ','ReadKitchen','note-desk'),t('しょうじ','PipeClue','note-shoji'),BASIN,TRAY),
    7:(t('たな','FilterClue','note-shelf'),t('つくえ','VentClue','note-desk'),CUP,BASIN),
    8:(t('やまの かめ','GiveOil','jar:mountain'),t('なみの かめ','WrongOil','jar:wave'),SHELF,LAMP),
    9:(t('とだな','TakeBottle','bottle-cabinet'),CLOSET,SHELF,LAMP),
    10:(t('たな','RinseClue','note-shelf'),DESK,t('みずの おけ','InspectRinse','bucket'),t('かご','TakeCloth','linen-basket')),
    11:(t('かけじく','ReadOld','note-scroll'),t('つくえ','WeightClue','note-desk'),CUP,SCREEN),
    13:(t('とだな','OpenBolt','weighted-cabinet'),t('ゆのみ','CordClue','note-cup'),SHELF,LAMP),
    14:(t('つくえ','PrepareWick','desk'),CLOSET,SHELF,CUP),
    15:(t('とだな','InspectLanternCabinet','locked-cabinet'),DESK,t('つきの とうろう','GiveLantern','lantern:moon'),t('ほしの とうろう','InspectStarLantern','lantern:star')),
    16:(CLOSET,t('おぼん','WickClue','note-tray'),SCREEN,CUP),
    18:(CLOSET,t('つくえ','KnobClue','note-desk'),CUP,SCREEN),
    19:(CLOSET,t('しょうじ','CatchClue','note-shoji'),DESK,SCROLL),
    20:(t('きゃく','InspectResident','person:staff_guest'),CLOSET,CUP,SCROLL),
    21:(CLOSET,LAMP,SHELF,CLOTH),
    22:(CLOSET,t('かけじく','LanternClue','note-scroll'),SCREEN,BASIN),
    23:(t('きゃく','InspectResident','person:old_guest'),CLOSET,DESK,CUP),
    24:(CLOSET,t('どうぐばこ','TakeWeight','weight-box'),t('つくえ','WeightClue','note-desk'),LAMP),
    80:(t('つくえ','InspectDiary','desk'),SCREEN,CUP,SCROLL),
    81:(t('おかみ','InspectHost','person:host'),DESK,
        t('たな','HubMapFound','note-shelf'),t('とだな','HubCloset','shelf')),
    97:(t('さいだん','OpenFinalLatch','altar'),CLOSET,t('かね','InspectBells','bells'),t('つくえ','BellClue','note-desk')),
    98:(t('とうろうの だい','InspectRite','ritual-stand'),CUP,SHELF,TRAY),
    99:(t('しょうじ','Puzzle7','shoji'),t('つくえ','ShutterClue','note-desk'),CUP,TRAY),
    100:(t('かざよけ','Puzzle8','windbreak'),t('しょうじ','ScreenClue','note-shoji'),LAMP,CLOTH),
    101:(t('ゆのみ','StandClue','note-cup'),DESK,SHELF,SCREEN),
    102:(t('きゃく','InspectResident','person:hub_hide_guest'),CLOSET,t('ゆのみ','HubStaminaClue','note-cup'),t('しょうじ','HubCrystalClue','note-shoji')),
    103:(t('きゃく','InspectResident','person:hub_noise_guest'),CLOSET,t('つくえ','HubNoiseClue','note-desk'),t('おぼん','HubWarningClue','note-tray')),
}


# Hub additions only contain ordinary furnishings; established tutorials
# and required gameplay are still in the original rooms.
from stages import HUB_ADDITIONAL_ROOMS
for _room,_name in HUB_ADDITIONAL_ROOMS.items():
    if 'きゃくしつ' in _name or 'ひかえ' in _name:
        ROOM_TARGETS[_room]=(DESK,CUP,SCREEN,SCROLL)
    elif 'なかい' in _name:
        ROOM_TARGETS[_room]=(t('つくえ','HubCreakClue','note-desk'),SHELF,CUP,TRAY)
    else:
        ROOM_TARGETS[_room]=(SHELF,LAMP,CLOTH,TRAY)

# Annex rooms preserve the established four-object interaction model.
# Furniture and notes are familiar to players. Rooms can serve as a
# refuge. Records are grouped by wing, so notes never refer to another
# chapter's unseen mechanism. Main object locations stay unchanged.
from stages import EXPANSION_ROOMS

CLUES.update({
    'GuestAnnexRoute': ('つくえの なかに メモが ある。','「かぎばこの ある へやは','きたの いちばん おくだ」'),
    'KitchenAnnexRoute': ('たなに メモが おいてある。','「ひがしの いちばん おくに','あぶらの そうこが ある」'),
    'OldAnnexRoute': ('しょうじの さんに メモが ある。','「にしの いちばん おくに','とうろうの くらが ある」'),
    'FinalAnnexRoute': ('ゆのみの したに メモが ある。','「みなみの いちばん おくに','おくりびの まが ある」'),
    'AnnexClosetClue': ('ゆのみの したに メモが ある。','「ろうかを まわって','あくりょうを まこう。','おしいれなら あんぜんだ」'),
})
_annex_guides = {
    1: (
        t('つくえ','GuestAnnexRoute','note-desk'),
        t('ゆのみ','DrawerClue','note-cup'),
        t('しょうじ','CatchClue','note-shoji'),
        t('つくえ','KnobClue','note-desk'),
    ),
    2: (
        t('たな','KitchenAnnexRoute','note-shelf'),
        t('たな','RinseClue','note-shelf'),
        t('しょうじ','PipeClue','note-shoji'),
        t('つくえ','VentClue','note-desk'),
    ),
    3: (
        t('しょうじ','OldAnnexRoute','note-shoji'),
        t('ゆのみ','CordClue','note-cup'),
        t('つくえ','WeightClue','note-desk'),
        t('おぼん','WickClue','note-tray'),
    ),
    4: (
        t('ゆのみ','FinalAnnexRoute','note-cup'),
        t('つくえ','ShutterClue','note-desk'),
        t('しょうじ','ScreenClue','note-shoji'),
        t('つくえ','BellClue','note-desk'),
    ),
}
_furnishings = (
    (DESK,CUP,SCREEN), (SHELF,TRAY,LAMP), (CUP,SCROLL,CLOTH),
    (DESK,SCREEN,TRAY), (SHELF,CUP,BASIN), (SCROLL,CUP,LAMP),
    (DESK,SHELF,CLOTH), (DESK,TRAY,SCREEN),
)
_region_section_index = {}
for _room,(_region,_section,_label) in EXPANSION_ROOMS.items():
    _key = (_region,_section)
    _n = _region_section_index.get(_key,0)
    _region_section_index[_key] = _n+1
    if _n % 2 == 0:
        _clue = _annex_guides[_region][_n//2]
        # The first and second annexes each include direction guidance,
        # plus notes on the mechanisms encountered earlier in that wing.
        if _section == 2 and _n == 0:
            _clue = t('ゆのみ','AnnexClosetClue','note-cup')
        _fill = [it for it in (*_furnishings[_n],DESK,SHELF,CUP,SCREEN)
                 if it[0] != _clue[0]]
        unique = {it[0]:it for it in reversed(_fill)}
        _targets = tuple(list(reversed(tuple(unique.values())))[:2])
        ROOM_TARGETS[_room] = (CLOSET,_clue,*_targets)
    else:
        ROOM_TARGETS[_room] = (CLOSET,*_furnishings[_n])

# Each wing has exactly one trade. Other resident conversations
# offer route or apparatus hints without granting tools or changing state.
from stages import ANNEX_GUEST_ROOMS, ANNEX_GUEST_ART, EXCHANGE_GUEST_ROOMS, floor_map_names
EXCHANGES = (
    (126,127,'おにぎり','へやの かぎ','wClosetKeys',0),
    (216,10,'せっけん','へやの かぎ','wClosetKeys',1),
    (282,251,'まくら','へやの かぎ','wClosetKeys',2),
    (310,311,'おにぎり','へやの かぎ','wClosetKeys',3),
)
NEW_REWARDS = ('ひきだしの かぎ','しょうじの かぎ')
TOOL_LABELS += tuple(e[2] for e in EXCHANGES) + NEW_REWARDS

ordinary_guest_hints = {
    1: ('「まるの ふだは',' ひきだしの なかだ。',' とめぐを おくへ おしな」'),
    2: ('「かぎばこは このさきだ。',' まるの ふだで おおいを',' はずせるらしい」'),
    3: ('「びんを さがすなら', f' {floor_map_names()[9].split()[-1]}ばんの ものおきだ。',' つかう まえに すすぎな」'),
    5: ('「かめの ふたを はずすと',' おとが よく ひびくんだ」'),
    6: ('「とだなの ひもは',' しろ、くろの じゅんだ。',' おおきい おもりも いる」'),
    7: ('「しんを きる つくえは',' ひがしの きゃくしつだ。',' ひとゆびの ながさに しな」'),
    10: ('「かざよけは かぜが',' はいってくる ほうだ。',' あさひを おもいだしな」'),
    11: ('「かぜよけを たててから',' かねを ならすんだ」'),
}
for n,room in enumerate(ANNEX_GUEST_ROOMS):
    art=f'person:{ANNEX_GUEST_ART[n%3]}'
    if room in EXCHANGE_GUEST_ROOMS:
        action=f'ExchangeGuest{EXCHANGE_GUEST_ROOMS.index(room)}'
    else:
        action='InspectResident'
        CLUES[f'AnnexGuestTalk{n}']=ordinary_guest_hints[n]
    ROOM_TARGETS[room]=(t('きゃく',action,art),CLOSET,DESK,CUP)

# A guest expresses a need, not a transaction. The key is a surprise
# thanked for only after the player offers the relevant item.
requests = (
    ('「はらが へった。',' おにぎりが たべたい」'),
    ('「ひとふろ あびたい。',' せっけんが ほしい」'),
    ('「ねむくて たまらない。',' まくらが ほしい」'),
    ('「おにぎりが あれば',' すこしは げんきが でるのに」'),
)
trade_done = (
    ('「おにぎり ごちそうさま」',),
    ('「これで ゆあみが できる」',),
    ('「これで ゆっくり ねむれる」',),
    ('「ふねを まてそうだ」',),
)
# Resolve the actual room numbers rather than leaving stale clues when
# the architecture changes. Both rooms share the same map label prefix.
from stages import LOCKED_REFUGES, ADDITIONAL_LOCKED_REFUGES
_map_names=floor_map_names()
exchange_destinations=[]
for first,second in zip(LOCKED_REFUGES,ADDITIONAL_LOCKED_REFUGES):
    prefix,a=_map_names[first].rsplit(' ',1)
    other,b=_map_names[second].rsplit(' ',1)
    assert prefix==other and a.isdecimal() and b.isdecimal()
    exchange_destinations.append((prefix,f'{a}と {b}'))
for i,(room,source,item,reward,_,_) in enumerate(EXCHANGES):
    assert room == EXCHANGE_GUEST_ROOMS[i]
    wing_room, room_numbers = exchange_destinations[i]
    CLUES[f'ExchangeAsk{i}'] = requests[i]
    CLUES[f'ExchangeThanks{i}'] = ('「ありがとう。', f' {wing_room}',
                                   f' {room_numbers}の かぎだよ。', ' おしいれが あるよ」')
    CLUES[f'ExchangeDone{i}'] = trade_done[i]
    CLUES[f'ExchangeFound{i}'] = (f'{item}が あった。',f'{item}を とった。')
    CLUES[f'ExchangeEmpty{i}'] = ('もう なにも ない。',)
    if i == 2: # pillow is on a shelf, independent of the weighted cupboard
        targets=list(ROOM_TARGETS[source])
        targets[3]=t('たな','ExchangePickup2','shelf')
        ROOM_TARGETS[source]=tuple(targets)
        continue
    if i == 1: # kitchen basket contains soap for the bathing guest
        ROOM_TARGETS[source] = tuple(t(label,'ExchangePickup1','soap-basket') if label=='かご' else (label,action,art)
                                     for label,action,art in ROOM_TARGETS[source])
    else:
        ROOM_TARGETS[source] = (CLOSET,t('おぼん',f'ExchangePickup{i}','tray'),DESK,CUP)

CLUES.update({
    'NeedDrawerKey': ('ひきだしに かぎが','かかっている。'),
    'NeedShutterKey': ('しょうじに かぎが','かかっている。'),
    'ExchangeUnlocked0': ('ひきだしの かぎを あけた。',),
    'ExchangeUnlocked1': ('しょうじの かぎを あけた。',),
})

# The separate, optional keys match the wing-specific refuge doors.
from stages import CLOSETS, LOCKED_REFUGES
CLOSET_KEYS = ('きゃくしつとうの へやのかぎ','ちゅうぼうとうの へやのかぎ',
               'きゅうかんの へやのかぎ','みおくりとうの へやのかぎ')
TOOL_LABELS += CLOSET_KEYS + ('すいしょうだま', 'ちず')
CLUES.update({
    'RefugeDoor': (' へやの とびら',), # first tile is reserved for the menu cursor
    'RefugeOpened': ('へやの かぎを あけた。',),
    'RefugeLocked': ('とびらに かぎが','かかっている。'),
    'DrawerKeyFound': ('つくえの なかに かぎが ある。','ひきだしの かぎを とった。'),
    'ShutterKeyFound': ('たなに かぎが ある。','しょうじの かぎを とった。'),
    'EssentialKeyGone': ('かぎは もう とった。',),
})

# The inn's customs are learned through ordinary guests and furniture.
# Preserve every earlier puzzle hint by moving the replaced dialogue to
# the desk in the same room. Lore never changes inventory or progress.
LORE_GUESTS = {
    1: ('「このやどの しょくじは',' からだの なかから',' このよの けがれを はらう」'),
    3: ('「ゆに つかると からだの',' そとから このよの',' けがれが はらわれるんだ」'),
    6: ('「ねむることで たましいの',' うちに しみついた このよの',' けがれを はらうんだよ」'),
    10: ('「みっつの けがれを はらい',' ししゃの くにへ ゆく。',' それが このやどの やくめ」'),
}
LORE_MEMOS = {
    161: ('LoreMeal', ('つくえの なかに メモが ある。','「しょくじを おえた きゃくは',' むねの おもさが きえると',' くちぐちに いう」')),
    222: ('LoreBath', ('つくえの なかに メモが ある。','「ゆあみの あとは',' このよの きずの あとさえ',' みえなくなるという」')),
    276: ('LoreSleep', ('つくえの なかに メモが ある。','「ねむりから さめた きゃくは',' なつかしい ひとの かおさえ',' すこしずつ とおくなる」')),
    316: ('LoreFarewell', ('つくえの なかに メモが ある。','「ふねは したくを おえた',' ししゃだけを のせる。',' のりおくれたら つぎの ふねへ」')),
    159: ('LoreInn', ('つくえの なかに メモが ある。','「たまゆらの やど。',' ししゃが このよの けがれを',' はらう ための やど」')),
}
CLUES.update({
    'LoreNewGhosts': ('かけじくの うらに メモが ある。','「あくりょうは きたばかりで',' このよへの しがらみが つよい。',' やどで すごせば うすれる」'),
    'LorePurification': ('しょうじの さんに メモが ある。','「けがれが はらわれれば',' あくりょうも ふつうの きゃくに。',' やがて あのよへ たびだつ」'),
    'LoreBody': ('ゆのみの したに メモが ある。','「いきた ひとの からだを',' うばっても いきかえれない。',' そのことを おかみは つたえた」'),
})
for n,lines in LORE_GUESTS.items():
    room=ANNEX_GUEST_ROOMS[n]
    talk=f'AnnexGuestTalk{n}'
    clue=f'LoreOldHint{n}'
    CLUES[clue]=('つくえの なかに メモが ある。',*CLUES[talk])
    CLUES[talk]=lines
    targets=list(ROOM_TARGETS[room])
    assert targets[2]==DESK
    targets[2]=t('つくえ',clue,'note-desk')
    ROOM_TARGETS[room]=tuple(targets)

for room,(clue,lines) in LORE_MEMOS.items():
    CLUES[clue]=lines
    targets=list(ROOM_TARGETS[room])
    slot=1 if room==159 else 2
    assert targets[slot]==DESK
    targets[slot]=t('つくえ',clue,'note-desk')
    ROOM_TARGETS[room]=tuple(targets)

# The mother house is only a safe tutorial/navigation hub. Flavor
# notes are found while exploring other wings, never required to progress.
for room,slot,base,clue,art in (
        (188,2,SCROLL,'LoreNewGhosts','note-scroll'),
        (279,2,SCREEN,'LorePurification','note-shoji'),
        (251,2,CUP,'LoreBody','note-cup')):
    targets=list(ROOM_TARGETS[room])
    assert targets[slot]==base
    targets[slot]=t(base[0],clue,art)
    ROOM_TARGETS[room]=tuple(targets)

# The three protected relics connect to the living world; ordinary
# matches, oil and lanterns cannot serve in the return rite.
CLUES.update({
    'LoreRelics': ('つくえの なかに メモが ある。','「このよに つながる マッチ、',' とうゆ、とうろう。',' やどの おくに ふういんした」'),
    'LoreMatchRelic': ('ゆのみの したに メモが ある。','「しまの はこの マッチは',' このよへ みちびく ひを ともす。',' ふつうの ひとは ちがう」'),
    'LoreOilRelic': ('ゆのみの したに メモが ある。','「やまの かめの とうゆは',' このよの ひを たもちつづける。',' ふつうの あぶらとは ちがう」'),
    'LoreLanternRelic': ('ゆのみの したに メモが ある。','「つきの とうろうは',' このよへ みちびく ひを やどす。',' ふつうの とうろうとは ちがう」'),
    'LoreRelicsReason': ('ゆのみの したに メモが ある。','「ししゃを このよへ',' もどしては ならぬ。',' それが このやどの おきて」'),
})
for room,clue,slot in ((161,'LoreMatchRelic',3),
                        (222,'LoreOilRelic',3),(276,'LoreLanternRelic',3),
                        (316,'LoreRelicsReason',3)):
    targets=list(ROOM_TARGETS[room])
    assert targets[slot]==CUP
    targets[slot]=t('ゆのみ',clue,'note-cup')
    ROOM_TARGETS[room]=tuple(targets)
# Discover the relics' origin in the guest wing, not the safe hub.
targets=list(ROOM_TARGETS[133])
assert targets[1]==DESK
targets[1]=t('つくえ','LoreRelics','note-desk')
ROOM_TARGETS[133]=tuple(targets)

# The innkeeper is also a deceased guest: service in the inn is penance
# in lieu of hell. A fellow guest recounts what they heard; the specific
# offense is intentionally left undescribed.
CLUES['LoreHostDuty']=('「おかみは いきていた ころに',
                      ' つみを おかしたんだとさ。',
                      ' じごくへ いく かわりに',
                      ' このやどで はたらいてる」')
# The wick preparation location is now explained in the room that
# contains the uncut wick, rather than a separate duplicate note.
CLUES['AnnexGuestTalk7']=CLUES['LoreHostDuty']


# The locked room is an unoccupied refuge, not a puzzle or quest stop.
CLUES.update({
    'LockedGuestScroll': ('かけじくには つきが ある。','すみで かいた やまが','うすい きりに かすんでいる。'),
    'LockedGuestDesk': ('つくえは きれいに ふかれている。','だれも いないのに','まだ ひとを むかえる ようだ。'),
    'LockedGuestCup': ('からの ゆのみが ひとつ。','ふちに うすい ほこりが ある。'),
})
ROOM_TARGETS[218]=(CLOSET,SHELF,SCROLL,CLOTH)
ROOM_TARGETS[162]=(t('かけじく','LockedGuestScroll','notice'),CLOSET,
                   t('つくえ','LockedGuestDesk','desk'),t('ゆのみ','LockedGuestCup','teacup'))


# Store compulsory tools in usable furniture outside the locked refuges.
ROOM_TARGETS[3] = (*ROOM_TARGETS[3][:3], t('かご','TakeDrawerKey','key-basket'))
CLUES['DrawerKeyFound'] = ('かごの なかに かぎが ある。','ひきだしの かぎを とった。')
ROOM_TARGETS[7] = (*ROOM_TARGETS[7][:3], t('かご','TakeCloth','linen-basket'))
ROOM_TARGETS[101] = (*ROOM_TARGETS[101][:2], t('たな','TakeShutterKey','shelf'),ROOM_TARGETS[101][3])
_retired = {'CatchClue':SCREEN, 'DrawerClue':CUP, 'CordClue':CUP,
            'VentClue':DESK, 'LidClue':DESK, 'FillClue':TRAY}
if 'LoreOldHint1' in CLUES:
    CLUES['LoreOldHint1'] = ('つくえの すみに','かわいた すみが ついている。',)
for room, targets in ROOM_TARGETS.items():
    ROOM_TARGETS[room] = targets = tuple(_retired.get(t[1], t) for t in targets)
    if room not in CLOSETS and CLOSET in targets:
        used={item[0] for item in targets}
        extra=next(item for item in (SHELF,LAMP,SCROLL,BASIN,TRAY,CUP,SCREEN) if item[0] not in used)
        ROOM_TARGETS[room] = tuple(extra if item == CLOSET else item for item in targets)


# Taking cover is time-critical. Inspect and tool-target lists use the
# same room records; put the closet first without reordering other objects.
for room in CLOSETS:
    targets=ROOM_TARGETS[room]
    assert sum(action=='HideInCloset' for _,action,_ in targets)==1,room
    ROOM_TARGETS[room]=tuple(sorted(targets,key=lambda target:target[1]!='HideInCloset'))

# One authored clue per fact. Leave other copies as their ordinary furnishings.
# Important game rules belong in the mother house, not in exploration dialogue.
UNIQUE_NOTE_LOCATIONS = {
    'KnobClue':18, 'PipeClue':6, 'RinseClue':10,
    'WeightClue':11, 'WickClue':16, 'ScreenClue':100,
}
normal_note_objects = {'つくえ':DESK,'たな':SHELF,'しょうじ':SCREEN,'おぼん':TRAY,'ゆのみ':CUP}
for room,targets in ROOM_TARGETS.items():
    ROOM_TARGETS[room]=tuple(normal_note_objects[label]
        if action in UNIQUE_NOTE_LOCATIONS and room!=UNIQUE_NOTE_LOCATIONS[action]
        else (label,action,art) for label,action,art in targets)

# Keep additional notes useful without repeating solutions or obsolete mechanics.
CLUES['LoreOldHint3']=('つくえの なかに メモが ある。','「びんを すすぐなら',' なかいの へやの みずの おけ」')
CLUES['LoreOldHint6']=('つくえの なかに メモが ある。','「おおきい おもりは',' 2ばんの あきべやの',' どうぐばこの なか」')
CLUES['LoreOldHint10']=('つくえの なかに メモが ある。','「しょうじの かぎは',' とうろうの したくべやの たな」')
CLUES['AnnexGuestTalk2']=('「ふるい はこの ふういんを',' おかみが たびたび',' たしかめに きていたよ」')

HUB_RULE_NOTES = {
    354:'HubHeartClue',355:'HubSightClue',356:'HubPatrolClue',
    357:'HubMapTimeClue',360:'HubDiaryClue',362:'HubEscapeClue',
}
for room,clue in HUB_RULE_NOTES.items():
    targets=list(ROOM_TARGETS[room])
    assert targets[0]==DESK
    targets[0]=t('つくえ',clue,'note-desk')
    ROOM_TARGETS[room]=tuple(targets)


# One more required room in each of the kitchen and old wings. New flags
# occupy formerly unused bits of the existing diary progress bytes.
TOOL_LABELS += ('とだなの かぎ',)
BOTTLE_KEY_ROOM = 187
RAW_WICK_ROOM = 16
CLUES.update({
    'BottleCabinetLocked': ('とだなに かぎが かかっている。','はりがみが ある。',f'「かぎは {_map_names[BOTTLE_KEY_ROOM].split()[-1]}ばんの ものおきの',' かごに いれてある」'),
    'BottleCabinetKeyFound': ('かごの なかに かぎが ある。','とだなの かぎを とった。'),
    'ExchangeUnlocked2': ('とだなの かぎを あけた。',),
    'WickFound': ('たなに ながい しんが ある。','とうろうの しんを とった。'),
    'NeedRawWick': ('つくえの なかに はさみが ある。','しんを きる ための ものだ。'),
    'WickClue': ('おぼんの うらに メモが ある。',f'「しんは {_map_names[14].split()[-1]}ばんの きゃくしつの',' つくえで きる。',' ひとゆびの ながさに」'),
})
ROOM_TARGETS[9] = (t('とだな','TakeBottle','locked-cabinet'), *ROOM_TARGETS[9][1:])
ROOM_TARGETS[BOTTLE_KEY_ROOM] = (*ROOM_TARGETS[BOTTLE_KEY_ROOM][:2],
    t('かご','TakeBottleCabinetKey','key-basket'), ROOM_TARGETS[BOTTLE_KEY_ROOM][3])
ROOM_TARGETS[RAW_WICK_ROOM] = (*ROOM_TARGETS[RAW_WICK_ROOM][:3],
    t('たな','TakeRawWick','shelf'))
