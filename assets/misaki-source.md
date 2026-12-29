# 試作の文字タイル

美咲ゴシック第2（Copyright (C) 2002–2021 Num Kadoma）。
[作者の配布ページ](https://littlelimit.net/misaki.htm)の
[`misaki_bdf_2021-05-05.zip`](https://littlelimit.net/arc/misaki/misaki_bdf_2021-05-05.zip)
内の `misaki_gothic_2nd.bdf` から、試作で必要な字形だけを 8×8 のビット列に変換した。
配布ZIPのSHA-256は `a275f173cf5935890f84d3e65d05b1bf73028e4d4bf41cb3de0ef3b5ebe8e217`。
作者の利用条件は [MISAKI-LICENSE.txt](MISAKI-LICENSE.txt) に収録。
濁点・半濁点のタイルは Pocket Sweeper の描画を流用し、合成済みのかなは格納していない。

道具説明の SELECT 表記に必要な C・E・L は、既存の A・R・S・T と同じ7×7ドット（8×8タイルの右端・下端に1ドットの余白）の独自字形。字形は `tools/generate_prototype.py` の `ASCII_7PX` にまとめている。
