# 第二次改修・第一便の検品記録

## 比較の起点

main 917326d の単体テストは101件中、test_multiple_queries と test_music_sample_gate が失敗。ビルド成功。ブラウザ直接起動は390pxで終了コード -6。main には前回の停止措置が含まれていなかったため、作業ブランチで 0e889e8 までをマージした。上記2件は前回のオフライン判定修正で解消。公開範囲と収集停止は [運用記録](PUBLICATION.md) を参照。今回の探索変更は c7409cf から。

## 接続構造と変更

旧CSVの直接集計は旧版の検査用。公開用には data/publication.json と恒久資料・参照情報を publication.py で検査し、build.py が D と各 JS を template.html に埋め込む。検索は items と searchCatalog、固定URLは recordIndex が担当する。五タブは snapshot / restore、しおりは従来のURL集合を使う。

以前は二段探索のたびに全辺から隣接表を作り、関係図の枝ごとに全辺を再走査し、文献の逆引きも選択ごとに再構築していた。今回は同一の公開行を [共通索引](../SCHEMA.md#公開画面の共通関係索引) で参照。全件検索と個別の関係参照を分けた。高速化の実測値はない。詳細表示中は一覧DOMを保持し、直前のリンク先キーと位置をブラウザ履歴に記録する。検索語、しおり、メモを共有URLに加えない。再読み込みを越えた探索履歴の保存は対象外。

試作 d60f098 の pipeline.py から順逆索引、current_adapter.py から既存キーの維持、kaala_audit.py と実測記録から出典の粒度を採用。告知・報告・開催確認は別の主張であり、出演枠の印刷順、原名、取消、値ごとの statement_ids を将来別行で扱う。空IDでは逆引きせず公演側の原行を残す。Kaalaのデータ、審査台、DBは導入していない。

## 操作例

音盤検索で Víctor Jara を入力し「関係をたどる」から原曲「耕す者への祈り」→『COMPOSTELA』→ 篠田昌已 → Compostela（楽団）→『歩く人』の書誌へ。原曲と参加は VIVID SOUND、所属歴は MusicBrainz の別の根拠。作品と同名の楽団を区別する。資料から楽団、篠田昌已へ戻り『我方他方』を経て大熊ワタル（仮登録）へ。同じ本に載った事実だけから共演を推定しない。FJSP511 のコンピ盤と印刷名義、P-MODEL の公演と曲も引き続き検査する。

## 再検品

- python3 check.py は114件、公開版と旧版のUI検査が成功。python3 build.py 成功。
- python3 browser_check.py は直接起動で -6。管理環境で file URL も ERR_BLOCKED_BY_ADMINISTRATOR。python3 browser_check.py --offline は同じプローブを Playwright のメモリ内応答で実行し390・1280pxで成功。実ファイルを直接開く検証は未完了。
- python3 publish.py の出力先に新しいディレクトリを指定し、node feature_check.cjs 出力先/pages を実行。320・1280pxのキーボード操作、資料からの逆引き、検索位置・フォーカス、MusicBrainz絞り込みとブラウザの戻る、旧URL・しおり・外部通信なしの閲覧が成功。実機・読み上げと利用者調査は未実施。

次便では告知上の出演枠を独立させ、同定と出典審査を経てから場所・地域の逆引きを追加する。発掘机の経路保存は未実装。
