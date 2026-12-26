# 旧Web版の心音・捕縛音（制作履歴）

**2026年12月26日廃止。** Web版はROMのAPU出力のみを再生する。以下は旧音源の権利・制作履歴であり、現行のWeb配信仕様ではない。素材と再生コードはGit履歴の `fe85ec7` に残る。比較ページは配信対象から削除した。

Web版の心音には [HROgg.ogg](https://commons.wikimedia.org/wiki/File:HROgg.ogg)
（James Heilman, MD、[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)）を使用。
同じ心拍から二つの音を切り出し、帯域・音量・フェードを調整した。音源は同梱し、プレイ中に外部サイトへ接続しない。

再生成: 元の Ogg（SHA-256 `a42825393d35b8f2c4d0e3667302996bfb0f0e199817667a4b78ca5e974352f7`）を取得し、
FFmpeg・NumPy・SciPy のある環境で
`python3 tools/prepare_web_heartbeat.py HROgg.ogg web/heartbeat-samples.js` を実行する。
ビルド時の追加依存はない。

距離判定・間隔・二拍の順序はROMが決める。Webプレイヤーはサンプルを用意できた場合にだけ
WRAMの通知を受け取り、ROMの心音を差し替える。実機や単体エミュレーターでは従来どおり
ROM自身が鳴らす。ほかの効果音には影響しない。

聞き比べページでは現在の音源 A と、同じ録音の別の心拍から調整した候補 B を、
エミュレーターを使わずに聞ける。候補 B は
`python3 tools/prepare_web_heartbeat.py HROgg.ogg web/heartbeat-heavy.js --compare` で再生成する。
ゲーム画面の Audio diagnostics には、最後に検出した心音の出力方式と録音の再生回数を表示する。

心音は直線距離6マス以内で始まり、6マスを超えると止まる。水晶玉は従来どおり直線距離10マス未満で反応し、心音の開始・停止で点滅の位相は変わらない。

## Capture cue

The game posts a separate event when contact shows the capture screen. The browser
plays the original long C cue (12 kHz mono PCM, 2.95 s) once instead of the ROM's
capture effect. Pausing or retrying cuts it off, and previously missed events are
not replayed when sound resumes. The cue is an original synthesis of a short
impact and detuned strings, not part of the licensed heartbeat recording.

The standalone DMG ROM uses a corresponding two-pulse dissonance and a short
noise-channel impact with hardware envelopes. No heartbeat is mixed into either
capture variant.

Web版の心音は、録音のピークを抑えながら本体を増幅する。BGM、捕縛音、心音の距離条件と再生間隔は音量調整の対象外。

### 短い鼓動（2026-12-24）
既存の CC0 PCM から第一拍は34 ms目から55 ms、第二拍は42 ms目から50 msだけ抽出する。
5倍のゲインとピーク0.94のリミッター、3 msの立ち上がりと余韻を抑える減衰を適用。
減衰をリミッターの後に適用して、弱い尾部が再増幅されないようにした。
発音開始間隔（7フレーム）・距離条件・水晶玉は変更しない。
実機ROMも約63 ms・51 msの短い波形音の音量エンベロープに変更した。
新しい外部音源は使用していない。
