# Kaala実物検証: 音楽を発掘するために必要な構造は何か

2026-12-18、ユーザー提供の公式ZIP（1.2.0）を読み取り専用で検証。
**目的は未知の音楽への導線を増やすこと。Kaalaの完全移植、DBの肥大化、証拠テーブルの全項目実装自体は目的ではない。**

## 結果

出典: Kaala Music; Ketchum, Matthew Birdsey (2026). Kaala database of Japan's underground music (Version 1.2.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24437019 （CC BY 4.0、配布資料の編纂）。
添付ZIP MD5: e4691b4ca0de9ac01f156e59477c2e52、公式配布値と一致。
同梱datapackage.jsonの21リソース、合計103,368 CSV行でヘッダー、固定件数、PK・宣言FKを検査。
PK重複0、許容外の空キー0、宣言FKの参照不成立・部分欠損0。

当初の監査コードは band_genres の87行の複合キー中の空genre_idを拒否したが、SPECIFICATION 6.5では分類不能なタグを保持する正当な空欄と規定。コード側を修正し、その他のキーの空欄は引き続き問題扱いとした。
同梱SQLiteもメモリ上で quick_check=ok。bands/shows/lineups/statementsの4表の件数がCSVと一致。
全表のセル値のSQLite同一性、全型・制約、原典の真偽までは未検証。13回の合成unittestも成功。

## 実列と現行設計との差

| Kaala実列 | 音盤発掘室への応用 |
|---|---|
| bands.band_id, name, performer_type | 名義IDは由来別に保持。performer_typeは全3,151件unknown。person/groupを強制しない |
| band_names.band_id, name, match_key, name_type | 別表記から検索。match_keyは同一性の確定ではない |
| shows.show_id, date, date_edtf, title_as_listed, status | 告知資料。全1,617件announced。開催されたとは断定しない |
| lineups.show_id, entry, band_id, name_as_listed, role, dropped, statement_ids | 出演枠を独立させ、名義未同定でも情報を表示可能。entryは印刷順 |
| statements.entity_type/entity_id/property/value/value_as_listed/source_id/locator/used/conflict | 値・原表記・根拠の分離。矛盾や不採用を消さない |
| sources.source_id/archive_url/captured_at/file_sha256/rights_status | 出典箇所に戻れることと、原資料の再配布を区別 |
| matches.a/b/decision/evidence/evidence_detail/supersedes | a/bは原資料側のキー。現行名義IDの同一性判断に直接転用しない |

実測: 67,840 statementの対象ID欠損0。sourceは3,535件、保存URL・取得時点またはファイルハッシュによる特定手段の欠損0。
採用63,478、不採用4,362、矛盾フラグ225。これは配布データ内の記録であり、独立した原典検証ではない。

出演枠8,126件のうち名義ID付き4,822、未同定3,304。1,592公演に出演枠があり、1,373の演奏者IDが出演枠に現れる。
lineups.statement_ids の14,274参照は全件存在し、同じshow_idの証拠を指し、各枠に採用された原表記の証拠がある。
ただし lineup.band のstatement値は正規KB IDではなく原資料のキー。4,822同定済み枠のうち4,476はkaala_jp外部IDとの単純照合で同じバンドIDを確認。残り346は単純照合では再現できず、matches等に遡る検証が必要。
この差は「自動で同定済みとして取り込む」よりも「Kaalaが行った同定として表示し、その根拠に戻る」設計を支持する。

## 発掘試験（推薦なし）

現行13表の固定版（917326da）に含まれるperson/group 197件と別表記を、Kaalaのbands.name・band_names.nameに対してNFKC・casefold・前後空白除去で完全一致照合。候補0件。
翻字・部分一致・人間審査は未実施で、重複がないとは断定できない。
ただし、現行の名義ページから同名リンクを生やすだけではKaalaの文化資源に到達しないことは確認できた。別の入口を用意する理由である。

実例: 2019-03-09の仙台の公演告知 `KS001188`、grind freaks。
公演→告知に記載された6出演枠のうち、UNHOLY GRAVE、兀突骨、Little Bastards、BUTCHER ABCは演奏者IDに接続。
Peaceful CollapseとKorruptionは名義ID未同定であるが、原表記を消さずに閲覧できる。
全6枠は同じフライヤーの資料ID KD003124 の各出演記載箇所に戻れる。画像本体は配布に含まれない。
実際に公演が開催されたか、演奏者が共演したかは未確認。

この例を同梱SQLiteで再現する最小クエリ（閲覧用、ランキングなし）:

```sql
SELECT s.show_id, s.date, s.title_as_listed,
       l.entry, l.name_as_listed, l.band_id, l.statement_ids
FROM shows s
JOIN lineups l ON l.show_id = s.show_id
WHERE s.show_id = 'KS001188'
ORDER BY l.entry;
```

## 採用判断

- 先に必要なのは地域・年代・公演資料・原表記からの入口、出演枠→名義/資料→別公演という往復、未同定枠の閲覧である。
- 独立した検索棚と小さな公演詳細の試作を優先。現在の名義DBとの同一性が判明するまでは独立表示。
- Kaalaの全項目を移行しない。価格・全ジャンル階層・照合履歴再実装・巨大なグラフ可視化は探索に必要な理由が出るまで保留。
- 新規名義数は成功指標の一つにすぎない。「同名検索以外から未知の名義へ到達できるか」「その根拠を確認し、元に戻れるか」「無関係な同名を誤統合しないか」を評価する。
- この実験は資料の発見経路を確認したものであり、未確認の音源・試聴リンクを自動追加していない。利用者が実際に音楽へ到達できるかは、公開可能な作品書誌との接続とUI試験が必要。

Kaala実物はコミットしない。本番変更、全量取り込み、公開は行わない。
