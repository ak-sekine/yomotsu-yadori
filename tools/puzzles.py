"""Fixed, clue-led room interactions; no clues require speaking to every guest."""
# target: (menu label, assembly action or caption name, inspection artwork)
def t(label, action, art):
    return label,action,art

# (target, distinct choices, accepted sequence, success caption)
PUZZLES = (
    ('ひきだし', ('うえ','まんなか','した'), (1,), ('まんなかの ひきだしに','まるの ふだが あった。')),
    ('ふだうけ', ('まる','さんかく','しかく'), (0,), ('まるの ふだを さした。','かぎばこの おおいが はずれた。')),
    ('かぎばこの つまみ', ('ひだり','まんなか','みぎ'), (0,2,1), ('かぎばこの ふたが あいた。',)),
    ('あぶらの くだ', ('しろい くだ','くろい くだ','はいいろの くだ'), (1,), ('あぶらの くだを つないだ。',)),
    ('あぶらの こしき', ('ぬの','いた','かみ'), (0,), ('ぬのを こしきに しいた。',)),
    ('くらの ひも', ('しろ','くろ','はいいろ'), (0,1), ('ひもを ひいた。','くらの かけがねが ういた。')),
    ('しんを きる', ('みじかい','ふつう','ながい'), (1,), ('しんを ひとゆびの','ながさに きりそろえた。',)),
    ('しょうじを あける', ('きた','ひがし','みなみ','にし'), (1,), ('ひがしの しょうじを あけた。','かぜが にしへ ぬけていく。')),
    ('かざよけ', ('きた','ひがし','みなみ','にし'), (1,), ('ひがしに かざよけを たてた。',)),
    ('かねを ならす', ('おおきい かね','ちいさい かね'), (1,0,1), ('かねの おとが とおざかる。','うちとびらの おもりが うごいた。')),
    ('とうろうの おきば', ('きた','ひがし','みなみ','にし'), (3,), ('にしの だいに','とうろうを おいた。')),
    ('あぶらを いれる', ('したの せん','まんなかの せん','うえの せん'), (1,), ('まんなかの せんまで','あぶらを いれた。',)),
    ('ひきだしの とめぐ', ('おす','ひく','まわす'), (0,), ('とめぐを おした。','ひきだしが うごくようになった。',)),
    ('びんを すすぐ', ('みず','あぶら','はい'), (0,), ('みずで びんを すすぎ、','ふせて みずを きった。',)),
    ('くうきの せん', ('おす','ひく','まわす'), (1,), ('せんを ひいて','あぶらの かめに くうきを いれた。',)),
    ('くらの おもり', ('ちいさい','おおきい'), (1,), ('おもりを かけた。','くらの とびらが かるくなった。',)),
    ('つきの とうろうの ふた', ('おす','ひく','まわす'), (2,), ('ふたを まわして あけた。','しんを いれられそうだ。',)),
)
TOOL_LABELS = ('マッチ', 'とうゆ', 'とうろう', 'はこの かぎ', 'あきびん',
               'とうろうの しん', 'こしきの ぬの', 'おおきい おもり', 'まるの ふだ')
CLUES = {
    'WrongTool': ('ここには つかえない。',),
    'SocketDescription': ('かぎばこに まるい あなが ある。','まるの ふだが はいりそうだ。'),
    'CoverOpen': ('まるの ふだを さした。','かぎばこの おおいが はずれた。'),
    'GotCloth': ('こしきに つかえそうな','ぬのを ひろった。'),
    'FilterReady': ('こしきに ぬのが しいてある。',),
    'GotWeight': ('おおきい おもりを とった。',),
    'UseBottleHere': ('やまの しるしの かめだ。','きれいな びんで くめそうだ。'),
    'UseBottleRinse': ('おけに みずが はってある。','びんを すすげそうだ。'),
    'BottleRinsed': ('みずで びんを すすぎ、','ふせて みずを きった。'),
    'UseLanternHere': ('とうろうを おく だいだ。',),
    'UseOilHere': ('とうゆを いれる ところだ。',),
    'UseMatchHere': ('とうろうに ひを ともすなら','どうぐから マッチを つかう。'),

    'CatchClue': ('「ひきだしを あけるには','とびだした とめぐを','おくへ おしこむこと」',),
    'RinseClue': ('「びんの すすは みずで おとす。','すすいだら ふせて かわかす」',),
    'VentClue': ('「あぶらの でが わるいときは','くうきの せんを てまえに ひく」',),
    'WeightClue': ('「くらの とびらには','おおきい おもりを かける。','ちいさいのは まどよう」',),
    'LidClue': ('「つきの とうろうには','ねじの ふた。まわして あける」',),
    'NeedCatch': ('とめぐに ひっかかって','ひきだしが うごかない。',),
    'NeedRinse': ('びんに すすが ついている。','すすいでから つかおう。',),
    'NeedVent': ('かめの くうきの せんが','しまったままだ。',),
    'NeedWeight': ('とびらが おもくて うごかない。','くらの おもりを つけよう。',),
    'NeedLid': ('とうろうの ふたが','しまっている。',),
    'DrawerClue': ('「かぎの ふだは','うえでも したでもない','ひきだしに しまった」',),
    'KnobClue': ('「つまみは ひだり、みぎ、','さいごに まんなか」',),
    'GuestBox': ('「しまの はこに マッチ。','かぎが なければ あかない」',),
    'PipeClue': ('「しろは みず、','はいいろは ゆ。','のこりが あぶらの くだ」',),
    'FilterClue': ('「あぶらは ぬので こす。','いたは とおさず、','かみは すぐ やぶれる」',),
    'CordClue': ('「しろを さきに ひき、','つぎに くろを ひく」',),
    'WickClue': ('「とうろうの しんは','ひとゆびの ながさに きる。','ながいと すすで くもる」',),
    'LanternClue': ('「おくりびには','つきの しるしの とうろう。','ほしの しるしは かざり」',),
    'ShutterClue': ('「あさひの さす しょうじを','ひらき、かぜを とおす」',),
    'ScreenClue': ('「かざよけは かぜが','はいってくる ほうに たてる」',),
    'BellClue': ('「ちいさな おと、おおきな おと、','また ちいさな おと」',),
    'StandClue': ('「とうろうは あさひと','はんたいの だいに おく」',),
    'FillClue': ('「そこの せんでは たりず、','うえの せんでは あふれる」',),
    'DrawerTagHeld': ('まるの ふだは もっている。','「どうぐ」で つかえる。'),
    'DrawerTagUsed': ('まるの ふだは','もう つかった。'),
    'NeedTag': ('まるの ふだが ひつようだ。',),
    'NeedCover': ('かぎばこに おおいが ある。','あう ふだを さそう。',),
    'NeedKeyBox': ('かぎばこが しまっている。','つまみが みっつ ある。',),
    'NeedPipe': ('あぶらの くだが','つながっていない。',),
    'NeedFilter': ('こしきが からだ。','このままでは せんを ひらけない。',),
    'NeedCord': ('かけがねが かたくて','はずれない。','ひもを しらべよう。',),
    'NeedTrim': ('ながいままの しんは','とうろうに はいらない。',),
    'NeedAir': ('まず しょうじを あけて','かぜの むきを たしかめよう。',),
    'NeedFinalPuzzles': ('しょうじ、かざよけ、かね。','みっつの したくが まだだ。',),
    'NeedStand': ('さきに とうろうの','おきばを きめよう。',),
    'NeedRite': ('とうろうを だいに おき、','あぶらを いれてから','マッチを つかおう。',),
    'WrongLantern': ('ほしの とうろうは','あぶらを いれる ところが ない。',),
    'WrongPuzzle': ('ちがうようだ。','てがかりを さがそう。',),
    'NextPuzzle': ('ひとつ できた。','つぎを えらぼう。',),
    'Cloth': ('たたんだ ぬのだ。','すみに やどの しるしが ある。',),
    'Shelf': ('たなの うえに ほこりが','うすく つもっている。',),
    'Desk': ('ふるい つくえだ。','てまえだけ すりへっている。',),
    'Screen': ('しょうじの かみが','ところどころ やぶれている。',),
    'Cup': ('ゆのみは からっぽだ。','そこに ちゃの あとが ある。',),
    'Lamp': ('あかりは きえている。','しんも はいっていない。',),
    'Scroll': ('かけじくには','きりの やまが えがかれている。',),
    'Basin': ('おけは からだ。','そこだけ まだ ぬれている。',),
    'Tray': ('おぼんに まるい あとが','ふたつ ついている。',),
    'HubLedger': ('しんだ きゃくの なまえが','ならんでいる。','じぶんの なまえは ない。',),
    'HubMap': ('おもやから きゃくしつとう、','ちゅうぼうとう、きゅうかん。','みおくりとうは いちばん おく。',),
    'HubCloset': ('とだなの なかは からだ。',),
}
def p(i, art):
    return t(PUZZLES[i][0],f'Puzzle{i}',art)

CLOSET=t('おしいれ','HideInCloset','closet')
SHELF=t('たな','Shelf','shelf')
DESK=t('つくえ','Desk','desk')
SCREEN=t('しょうじ','Screen','shoji')
CUP=t('ゆのみ','Cup','jars')
LAMP=t('あかり','Lamp','lantern')
SCROLL=t('かけじく','Scroll','notice')
CLOTH=t('たたんだ ぬの','Cloth','linen')
BASIN=t('おけ','Basin','hearth')
TRAY=t('おぼん','Tray','desk')

ROOM_TARGETS = {
    0:(CLOSET,t('ひきだしの メモ','DrawerClue','notice'),CUP,SCREEN),
    1:(t('はこの ふだ','ReadRoom','notice'),t('ひきだし','InspectRoundTagDrawer','drawer'),SCROLL,CUP),
    3:(t('おかみの メモ','ReadLaundry','notice'),CUP,BASIN,CLOTH),
    4:(t('しまの はこ','GiveMatch','box:striped'),t('むじの はこ','WrongMatch','box:plain'),
       t('きゃく','InspectResident','person:laundry_guest'),SHELF),
    5:(t('はこの かぎ','TakeMatchKey','key'),CLOSET,p(2,'shelf'),t('ふだの さしこみぐち','InspectTagSocket','shelf')),
    6:(t('だいどころの メモ','ReadKitchen','notice'),t('くだの ず','PipeClue','notice'),BASIN,TRAY),
    7:(t('あぶらの せん','OpenValve','bolt'),p(3,'bolt'),t('あぶらの こしき','InspectFilter','linen'),BASIN),
    8:(t('やまの かめ','GiveOil','jar:mountain'),t('なみの かめ','WrongOil','jar:wave'),SHELF,LAMP),
    9:(t('あきびん','TakeBottle','bottle'),CLOSET,t('こしかたの メモ','FilterClue','notice'),t('せんの メモ','VentClue','notice')),
    10:(t('びんあらいの メモ','RinseClue','notice'),p(14,'bolt'),t('みずの おけ','InspectRinse','hearth'),t('こしきの ぬの','TakeCloth','linen')),
    11:(t('くらの ふだ','ReadOld','notice'),t('ひもの ふだ','CordClue','notice'),CUP,SCREEN),
    13:(t('かけがね','OpenBolt','bolt'),p(5,'linen'),SHELF,LAMP),
    14:(t('とうろうの しん','PrepareWick','notice'),CLOSET,p(6,'shelf'),CUP),
    15:(t('つきの とうろう','GiveLantern','lantern:moon'),t('ほしの とうろう','WrongLantern','lantern:star'),p(16,'lantern:moon'),t('ふたの メモ','LidClue','notice')),
    16:(CLOSET,t('しんの メモ','WickClue','notice'),SCREEN,TRAY),
    18:(CLOSET,t('かぎばこの メモ','KnobClue','notice'),DESK,SCREEN),
    19:(CLOSET,t('とめぐの メモ','CatchClue','notice'),DESK,SCROLL),
    20:(t('きゃく','InspectResident','person:staff_guest'),CLOSET,CUP,SCROLL),
    21:(CLOSET,LAMP,SHELF,CLOTH),
    22:(CLOSET,t('とうろうの え','LanternClue','notice'),SCREEN,BASIN),
    23:(t('きゃく','InspectResident','person:old_guest'),CLOSET,DESK,CUP),
    24:(CLOSET,t('おおきい おもり','TakeWeight','bolt'),t('おもりの ふだ','WeightClue','notice'),LAMP),
    80:(DESK,SCREEN,CUP,SCROLL),
    81:(t('おかみ','InspectHost','person:host'),t('やどちょう','HubLedger','notice'),
        t('やどの ちず','HubMap','notice'),t('とだな','HubCloset','shelf')),
    97:(t('うちとびらの しかけ','OpenFinalLatch','bolt'),CLOSET,p(9,'lantern'),t('かねの ふだ','BellClue','notice')),
    98:(t('とうろうの ひぐち','InspectRite','lantern'),t('とうろうの おきば','InspectStand','shelf'),t('あぶらの いれぐち','InspectFill','bottle'),t('あぶらの めもり','FillClue','notice')),
    99:(p(7,'shoji'),t('しょうじの ふだ','ShutterClue','notice'),CUP,TRAY),
    100:(p(8,'shoji'),t('かざよけの ふだ','ScreenClue','notice'),LAMP,CLOTH),
    101:(t('おきばの ふだ','StandClue','notice'),CUP,SHELF,SCREEN),
}
