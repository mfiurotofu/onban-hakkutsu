# place_refs.py — 地図の場所候補を Wikipedia / Wikidata から引く

主宰者の判断（2026-12-17）: 地図の中身を増やすのに、動画の題名から
地名を拾うより、参照できる外部資料を引くほうがいい。

## 仕組み

- 対象は data/v1 の person / group 全件
- 名義の Wikidata 項目を名前から引き（既に wikidata_id があればそれ）、
  出生地 (P19)・結成地 (P740)・居住地 (P551) を読む
- 場所の項目からは座標 (P625) がそのまま取れる
- 出力は `.place-cache/proposals.csv`（status=unreviewed）だけ。
  本体データには書かない。人間が通した分だけ地図に載る

## 使い方

```
python3 place_refs.py             # 全件
python3 place_refs.py --limit 5   # 先頭だけ
python3 place_refs.py --dry-run   # 見積もり
python3 place_refs.py --resume    # 候補済みを飛ばす
```

通信の作法は ext_match.py と同じ（キャッシュ、間隔、
403/429/503 でその回は停止、リトライなし）。

## 実測（2026-12-17、先頭6件）

- カシーバー → 結成地 ヴァレーゼ（座標つき）
- Víctor Jara → 出生地 2件（Wikidata に2値あるため両方候補に出る。
  採るのはレビュー側）
- Fela Kuti → 出生地 アベオクタ（座標つき）

出生地が Wikidata に無い名義（篠田昌已など）は候補ゼロで返る。
無い物は無い、と分かるのもこの引き方の性質。

## 残り

- Discogs のアーティスト・プロフィール文からの場所拾いは未実装。
  自由文なので、やるなら別道具にする。
- 作品の録音地は Wikidata にほぼ無い。そちらは従来どおり
  個別資料（felakuti.com 等）で当たる。
