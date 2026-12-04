# ドイツ軍 師団所在図 1935–1945

ドイツの再軍備宣言（1935年3月）から降伏（1945年5月）までのドイツ軍の師団（陸軍・武装SS・空軍の地上師団、650個）と軍集団・軍・軍団の司令部、独立の旅団（装甲・突撃砲・ロケット砲・要塞・武装SSなど165個）について、月ごとの所在と上級部隊を地図・時空キューブ・編制の樹形図・一覧でたどれるページです。日本陸軍版（[rikugun-shidan-map](https://github.com/s2202-3099/rikugun-shidan-map)）と同じ仕組みで作っています。

公開ページは `docs/` を GitHub Pages で配信します。

## 典拠

- Georg Tessin, *Verbände und Truppen der deutschen Wehrmacht und Waffen-SS im Zweiten Weltkrieg 1939–1945*（ドイツ連邦公文書館公開のOCR版、第2〜14巻・第16巻）の各部隊の隷属（Unterstellung）表
- Lexikon der Wehrmacht（lexikon-der-wehrmacht.de）の師団・軍団・軍・軍集団ページ（Tessinの隷属表を部隊ごとに整理したもの）
- 地名の座標は GeoNames（geonamescache）と `data/regions.txt` の手入力の代表点
- 国の形は world-atlas（Natural Earth 1:50m・1:10m）
- 開戦前（1937年）の国境の破線は historical-basemaps（Aourednik, GPL-3.0）の world_1930 から `front/borders.py` で作る

Tessin OCR の隷属表（自動で部隊に割り当てられた約370師団・1,700行）と照らし合わせると、軍団の番号は60%が一致し、OCRの一字違い（XII と XIII など）を含めると約79%が一致しました。残りは主にOCR側の表の割り当て違いと、月の途中の異動の扱いの差です。

## 作り方

Python 3 で、先にライブラリを入れます（版を固定しているので、誰がビルドしても同じ `data/data.json` になります）。

```
pip install -r requirements.txt
```

ふだんデータを直したときは、`build_data.py` と `assemble.py` の2つだけで足ります。

```
python3 scripts/build_data.py all                         # data/*.txt・units.json → data/data.json
python3 scripts/assemble.py                               # テンプレート＋データ → docs/
```

元データや地図そのものを作り直すときの全手順：

```
python3 scripts/extract.py <ページ読み取りの生データ.json>   # → data/units.json（事実データのみ）
python3 scripts/extract_brig.py <旅団ページの読み取り.json>  # → data/units_brig.json（本文から年月・地名を拾った概略）
python3 front/borders.py <world_1930.geojson>              # 1937年の国境 → template/borders.txt
python3 front/make_front.py                               # 勢力圏・前線 → front/front.json（build_data より先に）
python3 scripts/build_data.py all                         # → data/data.json
python3 front/land.py 50m && python3 front/land.py 10m    # 海岸線
python3 scripts/assemble.py                               # → docs/
```

ページのテンプレートは `template/template.html` を直接直します（`scripts/make_template.py` は初版のときに日本版のテンプレートからドイツ版を作ったスクリプトで、その後どちらのテンプレートも手で直しているので、今の日本版に対しては動きません。どう作ったかの記録として残しています）。

`template/` では `npm install` で three・world-atlas・topojson-client を入れます。ページ読み取りの生データ（解説文を含む）はリポジトリに入れていません。`data/units.json` には隷属表・編成年月・師団長の名前と着任年月・改称や壊滅の有無と年月だけを残しています。

## ファイル

- `data/units.json` 部隊ごとの隷属表（年・月・日・軍団・軍・軍集団・地域）
- `data/regions.txt` 地域名・河川名などの代表点（手入力）
- `data/prewar.txt` 開戦前に編成された師団の編成年月と衛戍地
- `data/events.txt` 作戦・戦闘（参加部隊は隷下の師団から自動で拾う）
- `data/places_resolved.json` 地名→座標の解決結果
- `data/units_brig.json` 旅団の経過（多くは本文から機械的に拾った概略）
- `scripts/kana.py`・`scripts/kana_dict*.py` 地名の日本語表記（旧ドイツ領はドイツ語読み、それ以外は現地名の慣用読み）
- `front/make_front.py` 前線の折れ線（主な時点ごとに手で引き、間の月は按分）、要塞・包囲地、勢力圏の組み立て
- `scripts/check_outside.py` 勢力圏の外にいる部隊の数を月ごとに数える点検用（`python3 scripts/check_outside.py`、月を `1944-08` のように渡すと部隊の一覧も出す）

所在・前線とも概略で、誤りを含む可能性があります。研究に使う場合は原典で確認してください。
