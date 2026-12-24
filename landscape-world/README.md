# 富士と江戸

[Fuji-Edo.html](Fuji-Edo.html) はオフラインで使えます。国書総目録データベースでは、トップページから下へスクロールするか「富士と江戸をめぐる」を押すと同じ風景を開けます。WebGL 2 が必要です。

- ドラッグで見回し、ボタンまたはピンチで拡大縮小します。サイトでの縦スクロールは視点移動と検索画面への復帰に使います。
- 単体版では 1〜6 が西南西、富士、牧野家、東望、片桐家、境内です。R は初期位置、H は操作部、O は原画の表示切替です。
- 「史料と復元範囲」で位置関係図と資料のリンクが開きます。方位角は真北が 0°、東が 90°、西が 270° です。

## 幕末の愛宕山から見た江戸

[トップページの静止画](../web/src/landscape/fuji-air.webp) は同じ3Dシーンを上空から描いたものです。ライセンス表示までスクロールすると、風景の読み込みが完了した時点で「再生」が表示されます。さらにスクロールすると画面が広がり、視点が山上へ降下します。「再生」を押すと景色がゆっくり横に流れます。上空の視点は奥行きを縮めた地形を使った演出で、実際の高度には対応しません。その後、愛宕山から西南西への眺め、富士の拡大、愛宕権現の境内、東の愛宕下へ移ります。[原画](../web/public/landscape.webp) は紙や顔料の質感と単体版の比較表示に使っています。絵図と写真の年代はそろっておらず、全方位が一度に見えたという意味ではありません。

### 西南西の富士

[港区の記録](https://www.city.minato.tokyo.jp/kyouikucenter/kodomo/kids/shizen/yama.html)が愛宕山からの富士の眺望に触れています。西側の一望を記録した幕末の写真は今回確認できませんでした。そこで[江戸マップ](https://codh.rois.ac.jp/edo-maps/owariya/04/)の天徳寺（4-129）、葺手町（4-135）、神谷町（4-153）、仙石家の屋敷（4-154）などと、町家領域を現代の地形に対応させました。天徳寺の墓所は[『図説 港区の歴史』図5-10-1](https://adeac.jp/minato-city/texthtml/d110120/mp100120-110120/ht001620)に収録された1870年頃の写真を参考にしました。

山上の門・社殿・茶屋は[『江戸名所図会』山上 愛宕山権現本社図](https://dl.ndl.go.jp/pid/2563382/1/19)と、[北斎『新板浮絵芝愛宕山遠見之図』](https://hokusai-museum.jp/modules/Collection/collections/view/882)を参照しています。絵師の画面内の配置をそのまま測量値として扱わず、建物の造りや境内での位置関係の手掛かりにしました。

[国土地理院の日本の主な山岳](https://maps.gsi.go.jp/3d/mountain/mountain.html)の剣ヶ峯（北緯35°21′39″、東経138°43′39″、標高3,776 m）を目標に、[標高タイル](https://maps.gsi.go.jp/development/demtile.html)から地球の曲率を反映した見通しを求めました。西側の視点は基準点から南10 m・西32 m、視点の標高は27.8 m としています。[west_survey.py](west_survey.py) が WGS84 の地心直交座標から視点の接平面に変換します。大気の屈折、当時の樹高、積雪、視程の変動は計算していません。

| 指標 | 算出値 |
| --- | ---: |
| 剣ヶ峯への方位角 | 250.29° |
| 接平面上の距離 | 98.60 km |
| 剣ヶ峯の仰角 | 1.735° |
| 同方位で手前の山並みの仰角 | 1.234° |

山頂付近は DEM10B のズーム12、遠景はズーム10、山上と西斜面は DEM5A のズーム15を用いています。遠景は距離帯ごとに稜線を抽出し、山頂の見かけの角度を保って奥行きを縮めました。地形全体を実寸のまま収録する形式ではありません。富士の拡大は画角を狭めて行います。雪の境界と色は浮世絵の表現として加えました。

### 東の愛宕下

山上から芝浦が見えたことは[国立国会図書館の解説](https://www.ndl.go.jp/landmarks/sights/atagoyama/)にも記されています。

[国立国会図書館『芝愛宕下絵図』](https://dl.ndl.go.jp/pid/1286662)の朱印や屋敷名と[江戸マップの地名一覧](https://codh.rois.ac.jp/edo-maps/owariya/04/)を照合しました。図の刊記は嘉永3年（1850年）です。下表は測量した建物の中心ではなく、地名データの代表点から取った配置基準です。基準点は東経139.7486472°、北緯35.6648103°。緯度経度の差を近距離の平面座標に換算し、1 m 単位に丸めました。シーンは X が北、−Y が東、Z が上です。

| 場所 | 江戸マップ ID | 東 m | 北 m |
| --- | --- | ---: | ---: |
| 越後長岡藩牧野家中屋敷 | 4-330 | 162 | 14 |
| 大和小泉藩片桐家上屋敷 | 4-329 | 146 | −74 |
| 伊予松山藩松平家上屋敷 | 4-328 | 290 | −82 |
| 浜御殿 | 4-073 | 1,350 | −496 |
| 築地本願寺の大屋根 | 2-243 | 2,124 | 203 |

[『港区史』の解説](https://adeac.jp/minato-city/texthtml/d110021/mp100010-110021/ht001040)と[ベアトの写真の所蔵情報](https://museumcollection.tokyo/works/71326/)を参照。前者は文久3年（1863年）ごろと推定し、後者は1863〜64年と記載しています。[同じ眺望のパノラマ画像](https://commons.wikimedia.org/wiki/File:Panorama_of_Edo.jpg)で長屋の白壁、暗い腰板、連続する窓、屋根の重なりを確認しました。海上の帆は[広重『東都名所 芝愛宕山上見晴之図』](https://dl.ndl.go.jp/pid/1303525)も参考にしました。史料画像そのものは配布物に含めていません。

東斜面は[国土地理院 標高タイル DEM5A](https://cyberjapandata.gsi.go.jp/xyz/dem5a/15/29104/12905.txt)を加工しました。[現在の位置](https://maps.gsi.go.jp/#17/35.66481/139.74865/)でタイルの行38〜42の中央値を列59から東へ読み取りました。山上は約26 m、麓は約5 m。東望時のカメラは基準点から東に約6 m です。市街地は標高4.85 m の近似平面です。現代の断面を幕末の地形とみなせる保証はありません。

屋敷の境界・寸法・建物数、庭木、道幅、建物内部の配置は推定です。町家領域の内側には町家を、周辺には屋敷や小規模な建物を配置しました。海岸線は遠景用で、個々の堀・水路や全街路の正確な再現は対象外です。町家と屋敷の位置合わせには古地図の歪みと年代差があります。

### データ出典

ROIS-DS人文学オープンデータ共同利用センター作成、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)。各データから対象地域を抽出し座標変換して使用しました。

- [江戸マップ地名データセット](https://codh.rois.ac.jp/edo-maps/dataset/) doi:10.20676/00000445
- [「江戸切絵図」町家領域データセット](https://codh.rois.ac.jp/edo-maps/rekichizu/) doi:10.20676/00000446
- [江戸末期海岸線／水域データセット](https://codh.rois.ac.jp/historical-gis/edo-coast/) doi:10.20676/00000453

### 再生成

[atago.json](atago.json) と [west.json](west.json) に抽出済みの地点、標高、町家領域と海岸線、入力ファイルの SHA-256 があります。通常の再生成に外部通信は不要です。[survey.py](survey.py) は元資料を更新する場合の抽出用です。引数のフォルダに上記の owariya.csv を edo.csv、shape.zip を machiya.zip、coast.zip と標高タイルをそれぞれ coast.zip、dem.txt として用意します。照合用の切絵図と錦絵は map.jpg、woodcut.jpg です。

西側の再抽出は同じフォルダを [west_survey.py](west_survey.py) に渡します。追加資料は以下のとおりです。

- 国土地理院の dem5a/15 の X 29103〜29104、Y 12904〜12906。29104/12905 は dem.txt、それ以外は dem5a-15-X-Y.txt。
- dem/10 の X 906〜909、Y 402〜405 は dem-10-X-Y.txt。908/405 は提供範囲外のため標高 0 とし、富士の方位には使いません。dem/12/3626/1617.txt は summit.txt。
- 西側の切絵図抜粋 west.jpg、江戸名所図会 precinct.jpg、北斎の図 hokusai.jpg、港区史の天徳寺写真 tentokuji.jpg は照合用です。これらはハッシュだけを保存します。

[build.py](build.py)、[atago.py](atago.py)、[west.py](west.py)、[hill.py](hill.py)、[pines.py](pines.py) が形状と配置を生成します。Astrally 0.9.0 の World v2 データは build/world.json と build/mesh/、コンパイル結果は build/world/ です。[pack.py](pack.py) は配置・形状・頂点色を [Three.js 描画部](../web/src/landscape/engine.js)で読める形式に変換します。浮世絵の顔料表現、輪郭、和紙、水面は Three.js で描画します。Astrally 標準ビューアは頂点色表示です。

この Mac のリポジトリ直下での実行例です。Astrally 環境に NumPy、SciPy、OpenCV、ローカルのプレビュー環境に Three.js 0.187.0 と esbuild が必要です。別環境ではプレビューの node_modules を PREVIEW_MODULES に指定します。

```sh
../astrally/.venv/bin/python landscape-world/build.py
../astrally/.venv/bin/python landscape-world/pack.py
../astrally/.venv/bin/python landscape-world/verify.py
npm --prefix web run build
make test
```

verify.py は保存した東西八地点の配置、富士と手前の稜線の仰角、斜面の高さ、HTML とシーンのリビジョン、メッシュのハッシュを照合し、編集中のシーンだけを ZIP に出力します。技術検査は歴史的な正確さを保証するものではありません。

描画の参考にした解説は[分枝と葉群](https://www.omnikit3d.com/blog/how-to-make-a-tree-in-blender)、[山裾の減衰](https://bwiggs.com/projects/terrain/)、[岩の三方向投影](https://catlikecoding.com/unity/tutorials/advanced-rendering/triplanar-mapping/)です。
