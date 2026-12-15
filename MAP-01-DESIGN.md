# MAP-01 設計メモ ― 識別子と場所（Muse 案）

Issue #1 の設計メモ。対象は ROADMAP の MAP-01。
この差分は**設計と試験データのみ**で、既存の `data/*.csv`、`build.py`、`search.py`、`template.html` は変更しない。
ID 移行は次の差分で、ID優先・表示名フォールバックの読みとセットで行う。

## 1. 原則

1. **表示名はラベル、キーはID。** 人物・楽団・作品の同一視は不透明で不変の `entity_id` で行い、表示名の変更・訂正では結合は切れない。
2. **名前は実体から分ける。** 表記（原綴り・別表記・旧名・翻字）は `names` に複数ぶら下げ、検索は名前から実体へ解決してから資料に当たる。
3. **関係は意味と出典を分ける。** 関係の種類は統制語彙 `predicate`、出典の欄名や根拠の詳細は `source_detail` に退避する。現行 `links.role` の「メンバー欄」は出典詳細であり、関係の意味ではない。
4. **場所は属性ではなく関係で持つ。** 活動地（人物・団体×場所）、録音地（作品×場所）、発売国（個別盤の属性）は別の表にする。混ぜない。
5. **不明と未確認を潰さない。** 空欄・精度・時期の粒度はデータで保持し、推測で埋めない。1年の記録から期間を作らない。録音地から発売国を推定しない。

## 2. 実体（entities）

| 列 | 意味 |
| --- | --- |
| `entity_id` | 不透明・不変のID。例 `ent-0001`。意味を持たせない（改名で変えたくならないため） |
| `entity_type` | `person` / `group` / `work` / `release_group` など。最低限、人物・団体・作品を区別する |
| `display_name` | 現在の表示名。ラベルであり、キーではない |
| `status` | `confirmed` / `candidate`。タイトル仮分割の候補は candidate のまま取り込み、確定と混ぜない |
| `discogs_id` / `mbid` / `wikidata_id` | 外部ID。同一視の補助根拠であり、主キーにはしない（MBID は現行130件中15件しかない） |

同名異人は「同じ `name_text` が複数の `entity_id` に付く」ことで表現する。表示名への括弧付け等の工夫は不要になる。

## 3. 名前（names）

| 列 | 意味 |
| --- | --- |
| `entity_id` | 対象の実体 |
| `name_text` | 表記そのもの |
| `name_kind` | `primary` / `alternate` / `alias` / `former` / `transliteration` |
| `script` | 表記系。例 `ja` / `latn` / `arab` |
| `source_url` | その表記の根拠（任意） |

現行の `profiles.alternate`（1件1表記）と `aliases.csv`（16行）は、ここへ一本化する。
検索側の発音記号フォールド（Víctor → Victor 等）は**保存する名前ではなく、検索キーの生成規則**として扱い、names には登録しない。

## 4. 関係（entity_links）

| 列 | 意味 |
| --- | --- |
| `subject_id` / `object_id` | 両端の entity_id |
| `predicate` | 統制語彙: `member_of` / `performed_on` / `composed` / `original_work_for` / `thanked_in` / `selected_by` / `mentioned_in` など |
| `detail` | 曲番・楽器・名義の注記など、行固有の詳細（例: `A2`、`参加（大熊亘名義）` の原表記） |
| `valid_from` / `valid_to` | 在籍・関係の期間。根拠がある場合のみ。空欄は「不明」であって「現在まで」ではない |
| `source_url` / `source_detail` | 出典と、その欄名・記述箇所 |

例: 『GAIA』A2 の作曲は `白井良明 —composed(detail:A2)→ GAIA` であり、メトロファルスへの加入ではない、とデータで書ける（RESEARCH.md の注意）。

## 5. 場所（places）と場所関係

### places

| 列 | 意味 |
| --- | --- |
| `place_id` | 不透明・不変のID。例 `plc-0001` |
| `display_name` | 現在の表示名 |
| `place_kind` | `venue` / `city` / `region` / `country` |
| `precision` | 座標の精度: `venue` / `city` / `region` / `country` / `unknown`。座標があっても精度が低ければ、その精度でしか表示しない |
| `lat` / `lon` | 座標。未照合なら空欄。推定で埋めない |
| `parent_place_id` | 上位の場所（会場→市→国） |
| `geonames_id` / `wikidata_id` | 外部ID（任意） |

旧地名・歴史的表記は、人物の names と同じ考え方で場所の別名として期間付きで持てるようにする（この差分のサンプルには含めない）。

### entity_places（活動地・出身地など）

`entity_id, place_id, place_relation, period_label, valid_from, valid_to, source_url, confidence, note`
- `place_relation`: `born` / `raised` / `based` / `active` など
- `period_label`: 出典の粒度のままの時期表記（例 `1966`、`1971年初頭`）。`valid_from` / `valid_to` への変換は、期間そのものの根拠がある時だけ行う

### work_places（録音地など）

`work_id, place_id, place_relation, period_label, source_url, note`
- `place_relation`: `recorded_at` / `mixed_at` など。録音は人物ではなく作品・セッションの出来事として持つ

### releases（発売国）

`release_id, release_group_id, label, catalog_no, release_country, release_date, source_url, note`
- 発売国は作品グループではなく**個別の盤**の属性。録音地・活動地から推定せず、未照合なら空欄にし、その旨を note に書く

棚（section）は投稿者単位の分類であり、人物・作品の地理ではない。section から place を自動生成する処理は作らない（ROADMAP MAP-02 の方針通り）。

## 6. 検索の解決規則（Compostela 問題）

- 検索は文字列ではなく **entity の候補**を返す。名前が複数の entity に一致したら、種別付きで併記する（例: `Compostela（楽団）` と `『COMPOSTELA』（作品）`）。
- 候補を選んだ後は、関係・読み物・資料をその `entity_id` の範囲だけに絞る。選ぶ前の混在表示はしない。
- サンプルの `names.csv` では、表記 `Compostela` が楽団（primary）と作品（alias）の両方に付く状態を再現している。

## 7. 受け入れ条件（テストケース）

| # | ケース | 期待 |
| --- | --- | --- |
| T1 | 篠田昌已の display_name を変更する | entity_links・names・資料の結合が切れない（IDで結合しているため） |
| T2 | `Compostela` で検索する | 楽団と作品が種別付きで両方候補に出る。選択後は各IDの関係だけが出る |
| T3 | `篠田昌巳` / `Masami Shinoda` で検索する | 同じ entity（篠田昌已）に解決される |
| T4 | `Victor Jara`（記号なし）で検索する | Víctor Jara に解決される（検索キーのフォールド規則による） |
| T5 | Koola Lobitos の活動記録（1966年） | 1966年は「活動を確認できる年」として保持され、在籍・活動の開始／終了年は生成されない |
| T6 | 『London Scene』の録音（Abbey Road、1971年初頭） | 録音地は venue 精度で保持され、時期は「1971年初頭」の粒度のまま。発売国は空欄のままで、英国と推定されない |
| T7 | 座標未照合の場所（Lagos） | 推定ピンは打たれない。一覧では場所名・精度・出典で読める |
| T8 | カシーバー / Cassiber で検索する | 同じ entity（カシーバー）に解決される |

## 8. 移行の順番（次の差分以降）

1. 既存 profiles へ `entity_id` を採番して付ける（表示名はそのまま）。links の端点のうち profiles に無い18種（作品・曲など）にも entity を立てる。
2. build / search が「ID優先・表示名フォールバック」で読む段階を挟み、旧データのままでも動くことを保つ。
3. links / albums / reading のキーを ID に置換し、表示名は生成時に引く。T1〜T4 を自動テスト化する。
4. MAP-02 の地理データは本設計の places / entity_places / work_places / releases に収録する。

## 9. サンプルデータ

`examples/map-01/` に、既存データと ChatGPT から寄せられた出典付き地理例から作った最小セットを置く。
本表ではなく、設計の検証専用。

- `entities.csv` ― 人物・楽団・作品の混在と種別
- `names.csv` ― 別表記の一本化と、Compostela の衝突ケース
- `entity_links.csv` ― predicate と出典詳細の分離
- `places.csv` / `entity_places.csv` / `work_places.csv` ― 活動地と録音地の分離、精度と時期の粒度
- `releases.csv` ― 発売国を空欄に保つ例
