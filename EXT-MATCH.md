# 外部照合ツール（ext_match.py）

Discogs / MusicBrainz / Wikidata との外部照合を、**手作業ではなく道具で**回すためのものです。
GPT や人間が1件ずつ検索して回ると、キャッシュも再開も効かず、レート制限（MusicBrainz は1秒1回、Discogs は認証時1分60回）に当たって止まります。このツールはその3点を最初から組み込んであります。

## 使い方

```sh
python3 ext_match.py --dry-run                 # 計画と所要時間の見積もりだけ（通信しない）
python3 ext_match.py --source musicbrainz --limit 20   # 先頭20ジョブだけ試す
python3 ext_match.py --resume                  # proposals.csv にある分を飛ばして続きから
```

- 対象は「外部IDが空欄のもの」だけです。entities（person/group の mbid・wikidata_id、work の release-group 候補）と places（wikidata_id）を、names の翻字名で検索します。
- Discogs の検索APIは認証必須なので、環境変数 `DISCOGS_TOKEN` がある時だけジョブを組みます。無ければ黙って外します（個人用トークンをリポジトリに入れないでください）。

## 守っていること

- **本表には書かない。** 結果は `.ext-cache/proposals.csv` に `status=unreviewed` で貯まるだけです。採用するIDは人間が確認してから `data/v1/` に手で入れます。同名異人の資料で空欄を補うことはしません（SCHEMA の方針通り）。
- **キャッシュ。** 応答は `.ext-cache/<source>/` にURLハッシュで保存され、再実行は通信しません。
- **レート。** ソースごとに最小間隔（MusicBrainz 1.05秒 / Discogs 1.05秒 / Wikidata 0.6秒）を置き、429・503 が返ったらそのソースはその回は打ち切ります。再試行で叩き直すことはしません。
- **再開。** `--resume` で提案済みの（ソース×対象）を飛ばします。途中で止まっても続きから回せます。
- **見積もり。** `--dry-run` でジョブ数と最速所要時間が出ます。全件（entities 147件の mbid 欠け＋wikidata、places）は一気に回さず、`--limit` で刻むのが前提です。

## 候補のスコア

名前の折りたたみ一致（registry.fold）を主とし、種別が合えば加点する単純なものです。スコアは「当たりっぽさ」であって同定ではありません。50未満は提案に載せません。確定は出典を見て人間が行います。
