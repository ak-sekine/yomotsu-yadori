# BGMの出典・作成方法

## 母屋「荒城の月」

| 項目 | 内容 |
| --- | --- |
| 原曲 | 瀧廉太郎（1879–1903）作曲「荒城の月」（1901年、原調ロ短調）。土井晩翠の歌詞はゲームに収録していない。 |
| 参照した資料 | 横山真一郎採譜の[単旋律譜（ニ短調版、IMSLP #72348）](https://vmirror.imslp.org/files/imglnks/usimg/8/83/IMSLP72348-PMLP138660-Taki_Rentaro_Kojo_no_Tsuki_in_D.pdf)。[IMSLP作品ページ](https://imslp.org/wiki/K%C5%8Dj%C5%8D_no_Tsuki_%28Taki%2C_Rentar%C5%8D%29)の「Scores」欄に掲載。確認日：2026年12月21日（JST）。 |
| 参照譜の表示ライセンス | 採譜・版面は横山真一郎、[CC BY 3.0 Unported](https://creativecommons.org/licenses/by/3.0/)。参照譜の音符から原曲の旋律を転記し、ニ短調から原調のロ短調に戻した。譜面画像・PDF・版面・ローマ字歌詞は同梱していない。 |
| 使用・不使用 | 使用したのは原曲の単旋律と音価。伴奏、音配分、発音エンベロープは本作の試聴用に新規作成。山田耕筰版の伴奏、他者の編曲、MIDI、録音、YouTube音源は取り込んでいない。 |
| 原曲の権利確認 | 日本では作曲者の没年から原曲の保護期間は満了している。根拠：[国立国会図書館の人物資料](https://www.ndl.go.jp/portrait/datas/6056/index.html)・[文化庁の保護期間Q&A](https://www.bunka.go.jp/seisaku/chosakuken/hokaisei/kantaiheiyo_chosakuken/1411890.html)。録音・実演には別個の権利がある：[文化庁「著作隣接権」](https://www.bunka.go.jp/seisaku/chosakuken/seidokaisetsu/gaiyo/chosaku_rinsetsuken.html)。国外で配布する際は、配布先の保護期間と付随素材のライセンスを別途確認する。 |

### 作成・再現手順

1. [生成スクリプト](../tools/generate_hub_music.py)の `BARS` に原曲の8小節の音高と音価を手入力。ロ短調で鳴るように音高を戻し、90 BPMで1周約21.33秒にした。`BASS` は母屋向けに作成した別声部。旋律を控えめにし、伴奏は低音に倍音を足して小型スピーカーでも聞こえるようにした。
2. **Web版**では、同じスクリプトが2声を波形合成し、モノラル・44.1 kHz・16 bit PCMのWAVを生成する。ループの前後は無音サンプルでつながる。初回公開時は試聴版「伴奏を前に.wav」と配信用WAVのPCMが一致することを確認した。試聴版にのみWAVのループ情報（`smpl`チャンク）があり、Web版では [再生コード](../web/heartbeat.js)が全体をループする。
3. **ゲームボーイROM**では、同じ旋律・伴奏から音高レジスタ値と発音時間のテーブルを生成。[実機用プレイヤー](../include/hub-music.inc)がAPUのパルス1・2で演奏する。WAVをROMに格納しているわけではない。Web音源を読み込めない場合も、この演奏に切り替わる。
4. `make web` でWeb音源 `build/web/hub-bgm.wav` とROMを生成。`make test` で、タイトルでは無音、最初の目覚めから再生、探索棟で停止、母屋に戻ると再開、Web音源とROM音の二重再生を避ける切り替えを確認できる。

### 旋律の音色調整

旋律の音高・拍位置と伴奏はそのまま。Webでは旋律の倍音を減らし、発音を短くして、鳴り始めた音が早めに減衰するようにした。ROMではパルス1の発音時間と音量・減衰を調整し、パルス2は変更していない。外部音源・参考資料の追加はない。

単体で生成する場合：

```sh
python3 tools/generate_hub_music.py wave /tmp/yomotsu-hub-bgm.wav
python3 tools/generate_hub_music.py asm /tmp/yomotsu-hub-bgm.inc
```

今後BGMを追加・差し替える場合も、原曲・参照資料・採譜や編曲のライセンス・録音の有無・生成手順をこのファイルに追記する。


## 移動・建具の効果音

足音、木の扉、襖、木の引き戸は、外部録音を使わず、[ROM内の音色テーブル](../include/movement-sound.inc)でノイズの周期と音量を数段階変えて作成した。Web版もエミュレーターが同じ音を再生する。移動に成功したときだけ鳴り、戸を通るときは戸の音を優先する。悪霊が反応する「物音」の判定は従来どおりで、これらの効果音とは独立している。
