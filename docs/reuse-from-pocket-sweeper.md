# Pocket Sweeperから流用した部分

移植元は [Pocket Sweeper の main（3f0f084）](https://github.com/ak-sekine/pocket-sweeper/tree/3f0f08499a845633a09d29f3fd9116cd42a71676)。

| 対象 | 流用方法 |
| --- | --- |
| `include/hardware.inc`、`include/input.inc`、`src/input.asm` | 無改変。DMGのレジスタ定義、十字キーとボタンの押下・長押し判定。 |
| `tools/convert_bg_image.py` | 無改変。4色インデックスPNGを8×8のタイルに分け、重複を除いてマップを出力。ゲーム本編の背景は未作成。 |
| `src/main.asm` | 元のVBlank待ち処理を流用し、入力を確認する最小のROMを新規作成。 |
| `web/` | binjgbのJS・WASM・CSSとMITの通知2点は無改変。プレイヤーのROMパス・表示・保存キーを変更。画面をタップして開始する仕組みと音声復帰処理を維持。 |
| `Makefile`、`.gitignore` | ビルドと除外設定の構成を参考にして、試作用に縮小。 |

binjgbおよびGB Studio由来の通知は `web/vendor/` に同梱。
Pocket Sweeperの盤面・ルール・問題データ・タイトル画像・フォント・BGM・効果音はコピーしていない。
会話用の文字セットと音源は、この作品の内容が固まってから選ぶ。

テストROMはDMG向けの32 KiB（ROM-only）。これは共通部品の確認用で、製品のMBCやセーブ方式を決めるものではない。
GitHub Pagesへの公開は設定していない。

## タイトルのクレジット（2027-01-02）

Pocket Sweeper のタイトルと同じ「©2026 AKIHIRO SEKINE」を表示する。同作の `assets/font.png` から必要な8×8ドットの字形のみを抽出し、黄泉津宿りの画面最下段（LCDの136～143ドット）へ白文字で描く。タイトルの専用タイルとして確保し、メッセージ枠の最下段だけを差し替える。タイトル選択肢とセーブなしの案内は従来のまま。
