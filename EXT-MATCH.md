# 外部照合ツール（ext_match.py）

外部の名鑑・データベースとの照合を、**手作業ではなく道具で**回すためのものです。
GPT や人間が1件ずつ検索して回ると、キャッシュも再開も効かず、レート制限に当たって止まります。このツールはその3点を最初から組み込んであります。

## 照合ソース

鍵なしで使えるもの（entities）:

| ソース | 取れるもの | 最小間隔 |
| --- | --- | --- |
| MusicBrainz | artist MBID、作品の release-group | 1.05秒（1秒1回の規約） |
| Wikidata | wikidata_id | 0.6秒 |
| Deezer | artist ID | 0.5秒 |
| iTunes Search | artist ID | 3.0秒（約20回/分の目安に合わせる） |
| VIAF | 典拠ID（人物名） | 0.6秒 |
| Open Library | 著者ID（OL…A） | 1.05秒 |
| NDL Search（国立国会図書館） | 書誌・典拠へのリンク | 1.05秒 |

鍵・登録がある時だけジョブを組むもの（環境変数が無ければ黙って外す）:

| ソース | 環境変数 | 取れるもの |
| --- | --- | --- |
| Discogs | `DISCOGS_TOKEN` | artist ID（検索APIは認証必須） |
| Spotify | `SPOTIFY_CLIENT_ID` / `SPOTIFY_CLIENT_SECRET` | artist ID |
| Last.fm | `LASTFM_API_KEY` | artist ページと MBID の手がかり |

場所（places）:

| ソース | 取れるもの |
| --- | --- |
| Wikidata | wikidata_id |
| Nominatim (OpenStreetMap) | 座標候補と OSM ID（利用方針に従い1.05秒間隔） |
| GeoNames（`GEONAMES_USERNAME` がある時） | geonames_id と座標候補 |

MusicBrainz のダンプ照合（`match_artists.py`、GitHub Actions の手動ジョブ）は API を叩かない別方式で、こちらと併用できます。ダンプは名前一致の棚卸し、こちらは候補の提案と出典集め、と役割が違います。

## 使い方

```sh
python3 ext_match.py --dry-run                 # 計画と所要時間の見積もりだけ（通信しない）
python3 ext_match.py --source deezer --limit 20   # ソースを絞って先頭20ジョブだけ
python3 ext_match.py --resume                  # proposals.csv にある分を飛ばして続きから
```

- 対象は「外部IDが空欄のもの」だけです。名前は表記候補（翻字→原表記→別表記）を順に試し、どれかで候補が出た所で止めます。1表記だけでは漏れます（実測: `Masami Shinoda` は MusicBrainz のアーティスト検索で0件）。
- 鍵は環境変数でのみ渡します。リポジトリに書かないでください。

## 守っていること

- **本表には書かない。** 結果は `.ext-cache/proposals.csv` に `status=unreviewed` で貯まるだけです。採用するIDは人間が確認してから `data/v1/` に手で入れます。同名異人の資料で空欄を補うことはしません（SCHEMA の方針通り）。
- **キャッシュ。** 応答は `.ext-cache/<source>/` にURLハッシュで保存され、再実行は通信しません。
- **レート。** ソースごとに上表の最小間隔を置き、403・429・503 が返ったらそのソースはその回は打ち切ります。再試行で叩き直すことはしません。
- **再開。** `--resume` で提案済みの（ソース×対象）を飛ばします。
- **見積もり。** `--dry-run` でジョブ数と最速所要時間が出ます。全件は一気に回さず、`--source` と `--limit` で刻むのが前提です。

## 候補のスコア

名前の折りたたみ一致（registry.fold）を主とし、種別が合えば加点する単純なものです。スコアは「当たりっぽさ」であって同定ではありません。50未満は提案に載せません。確定は出典を見て人間が行います。Wikidata のように同名の地名・自治体が並ぶソースでは、evidence（説明文）を見て選ぶ前提です。

## レビュー対応 (2026-12-17, PR #6 レビュー 6376252661)

- **score は同一性の確率ではない。** 名前照合の粗い目安（並べ替え用）で
  しかなく、100 点は「名前が完全一致した」以上の意味を持たない。
  同定は必ず人間が根拠（match_features）を見て決める。
- **ジョブ台帳**: 各道具は `.ext-cache/ledger.csv` 等に
  tool / subject / source / query / outcome（candidates・none・
  partial・error・stopped）/ at を追記する。再開は台帳の完了
  記録で判定し、候補の有無だけでは完了扱いにしない。提案は
  ジョブごとに即時追記され、中断で失うのは実行中の1件だけ。
- **proposals.csv の列契約**: proposal_id（安定キー）, subject_kind,
  subject_id, source, external_id, id_kind, candidate_name,
  query_used, score, match_features, source_record_url,
  review_state, review_note, retrieved_at。id_kind は ID の種類を
  明示する（例: NDL は ndl-bibliographic-record = 書誌レコードの
  ID であり、人物典拠 ID ではない）。
- **listen_links の目的軸**: kind（direct/search/buy）と access
  （open/free/subscription）とは別に purpose（database / buy /
  listen）を各行に持つ。サイトの組分けは purpose が正。
- **resolve_url の区別**: classify() が unsupported /
  parsed_only（形は分かるが未収録）/ resolved（確認済みデータで
  解決）を分ける。公開側は resolved のみ。
