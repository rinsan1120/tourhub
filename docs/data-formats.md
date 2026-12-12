# TouringHub Data Formats

更新日: 2026-10-03

TouringHub が読み込む設定データ、地図データ、外部データの形式をまとめます。

## 1. 共通ルール

`conf/*.txt` の多くは、`conf/common.js` の `cleanLine(line)` を通して読み込まれます。

共通仕様:

- `//` 以降はコメントとして無視されます。
- URL中の `://` はコメント判定から保護されます。
- 前後空白は除去されます。
- 空行は無視されます。
- `※` で始まる行はカテゴリ/エリア見出しとして扱われます。

## 2. `conf/weather.txt`

全国エリア別天気の地点設定です。

形式:

```text
※エリア名
拠点名, 緯度, 経度, 都道府県名 // 任意コメント
```

例:

```text
※関東・甲
東京,35.68,139.69,東京都
```

使用箇所:

- `conf/weather-engine.js`
- `loadWeatherConfig()`

仕様:

- `※` 行が天気タブ名になります。
- 地点行はカンマ区切りで、地点名、緯度、経度、都道府県名を持ちます。
- 読み込み後、Open-Meteo APIへエリア単位でまとめて問い合わせます。

調査時点:

- 9エリア
- 85地点

## 3. `conf/nearby.txt`

周辺施設検索ボタンの設定です。

形式:

```text
表示名, 検索キーワード, FontAwesomeアイコン名 // 任意コメント
```

例:

```text
ガソスタ,ガソリンスタンド,fa-gas-pump
```

使用箇所:

- `index.html`
- `loadNearbyConfig()`

仕様:

- Google Maps検索URLを生成します。
- アイコンはFont Awesome Free版のクラス名を指定します。
- 表示名はボタン文言になります。

調査時点:

- 6件

## 4. `conf/link.txt`

「旅の計画」リンク集の設定です。

形式:

```text
※カテゴリ名
リンク名,URL
```

例:

```text
※ルート作成・交通情報関連
Google マップ,https://www.google.co.jp/maps/
```

使用箇所:

- `index.html`
- `loadLinks()`

仕様:

- `※` 行がカテゴリ見出しになります。
- 最初のカンマより前がリンク名、後ろがURLです。
- リンク名には `<br>` を含める運用があります。
- URL内のカンマは現状考慮されていません。最初のカンマ以降をURLとして扱います。

調査時点:

- 4カテゴリ
- 19リンク

## 5. `conf/drawer-links.txt`

右側ドロワーメニューのリンク設定です。

形式:

```text
※カテゴリ名
リンク名,URL
```

使用箇所:

- `index.html`
- `loadDrawerLinks()`

仕様:

- `※` 行はドロワー内見出しになります。
- リンク行はドロワー内カードとして生成されます。
- URLが非常に長い場合も1行で保持されています。

調査時点:

- 2カテゴリ
- 5リンク

## 6. `conf/updates.txt`

Update Log表示用データです。

形式:

```text
YYYY.MM.DD | 内容
```

例:

```text
2026.06.09 | ダブルタップでのズームを復活。
```

使用箇所:

- `index.html`
- `loadUpdateLog()`

仕様:

- `|` で日付と内容を分割します。
- 表示時はファイル末尾側が上に来るよう `reverse()` されます。

調査時点:

- 20件

## 7. `umap_backup_map.umap`

uMap由来の地図データです。

主なトップレベルキー:

- `type`
- `geometry`
- `properties`
- `uri`
- `layers`

使用箇所:

- `conf/map-engine.js`
- `loadUmapData()`

主なレイヤー:

- 名道
- グルメ
- 温泉
- 観光
- キャンプ場
- 宿
- 景勝地
- 高速道路IC

Feature geometry:

- `Point`
- `LineString`

主なFeature properties:

- `name`
- `description`
- `_umap_options`
- OSM由来と思われる各種属性

更新・編集方針:

- マスタ更新時にファイル全体が置き換えられる原本データです。
- 機能追加、性能改善、不具合修正のための直接編集は禁止します。
- Feature、座標、プロパティ、レイヤー、並び順、書式をアプリ都合で変更してはいけません。
- アプリ側の対応は `conf/map-engine.js` などの読み込み処理で行います。
- 許可される更新は、正規マスタによるファイル全体の置換のみです。

## 8. `P35-18_Roadside_Station.geojson`

道の駅レイヤー用GeoJSONです。

使用箇所:

- `conf/michi-no-eki.js`
- `loadMichiNoEki()`

仕様:

- `FeatureCollection` 相当のGeoJSONとして読み込まれます。
- geometry は Point です。
- 座標は `[経度, 緯度]` の順です。

使用プロパティ:

- `P35_006`: 道の駅名
- `P35_007`: 公式URL

調査時点:

- 1145件

更新・編集方針:

- マスタ更新時にファイル全体が置き換えられる原本データです。
- 機能追加、性能改善、不具合修正のための直接編集は禁止します。
- Feature、座標、プロパティ、並び順、書式をアプリ都合で変更してはいけません。
- アプリ側の対応は `conf/michi-no-eki.js` などの読み込み処理で行います。
- 許可される更新は、正規マスタによるファイル全体の置換のみです。

## 9. 外部APIデータ

### OpenPOI API（2026-10-03追加）

`conf/poi-search.js` から全国検索を呼び出します。

- 入力補完: `GET https://api.openpoiapi.com/v1/suggest` に `q`、`limit=5`、`fields=minimal`のみ。応答の `suggestions` を利用
- 検索確定: `GET https://api.openpoiapi.com/v1/search` に `q`、`limit=15`のみ。応答の `results` を利用し、無効データの除外後に座標が有効な施設を最大15件表示
- どちらもリクエストへ `bbox` / `center` / `radius` を付けず、地図範囲・中心も取得しない
- 施設の `name`、`address`、`lat`、`lng`を利用。searchは数値文字列の座標も数値化する。空文字・null・無効座標は除外する
- `vocabulary`: `type`、`label`、`query`を利用。placeのみbbox `[minLng,minLat,maxLng,maxLat]` / center `[lng,lat]`で移動
- `licenses` / `attributions`: minimal応答ではトップレベルに存在。今回は保存せず、将来永続保存する場合はこれらも保存して条件を再確認する

原本・設定データの形式変更はありません。出典は https://openpoiapi.com/attribution.html、公式仕様は https://docs.openpoiapi.com/ です。

### Open-Meteo

URL:

```text
https://api.open-meteo.com/v1/forecast
```

取得項目:

- `weather_code`
- `temperature_2m_max`
- `temperature_2m_min`
- `precipitation_probability_max`

タイムゾーン:

- `Asia/Tokyo`

## 10. 変更時の注意

- `conf/*.txt` の形式変更は、対応する読み込み関数の変更が必要です。
- レイヤー名変更は `layerGroups`、凡例、ポップアップ、表示制御に影響します。
- `link.txt` と `drawer-links.txt` はリンク名にHTMLを許容しているため、表示上の影響を確認してください。
- `umap_backup_map.umap` と `P35-18_Roadside_Station.geojson` は手作業編集禁止です。正規マスタによるファイル全体の置換後に形式検証を行ってください。

## 11. `rv-park.geojson`

RVパークレイヤー（`conf/rv-park.js`）が読み込む GeoJSON です。

- 生成元: `tools/fetch_rv_parks.py`。日本RV協会公式ポータル（web.rv-park.jp）から収集します。再実行すると最新の内容に更新されます。
- 手編集禁止です。更新はスクリプトを再実行してファイル全体を置き換えます。
- 形式: `FeatureCollection`。各 Feature は `Point` ジオメトリ（`[lng, lat]`）と次の `properties` を持ちます。

| プロパティ | 型 | 内容 |
| --- | --- | --- |
| `id` | 数値 | 公式ポータル上の施設ID |
| `name` | 文字列 | 施設名 |
| `prefecture` | 文字列 | 都道府県 |
| `address` | 文字列 | 住所 |
| `fee_from` | 数値（円）/ null | 料金の下限 |
| `fee_text` | 文字列（空可） | 料金の補足テキスト（改行を含む場合あり） |
| `power` | 真偽 | 電源の有無 |
| `trash` | 真偽 | ゴミ処理の可否 |
| `reserve_web` / `reserve_phone` / `reserve_mail` | 真偽 / null | 予約方法（WEB / 電話 / メール） |
| `capacity` | 数値 / null | 台数 |
| `url` | 文字列 | 公式ポータル上の施設ページURL |
| `checked` | 文字列 `YYYY-MM-DD` | 公式ポータルから情報を取得（確認）した日 |

`checked` は、そのレコードを最後に公式ポータルから取得した日であり、施設側の情報が当日時点で正しいことを保証するものではありません。ポップアップには「情報確認日」として表示します。
