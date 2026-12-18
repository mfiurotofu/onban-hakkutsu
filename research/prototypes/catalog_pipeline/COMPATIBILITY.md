# 現行目録互換性試験とKaala配布版監査準備

2026-12-18。第六報の隔離試作に対する追加実験。本番変更・外部API再開・データ公開は行わない。

## 1. 実入力を固定する

音盤発掘室 main [917326da](https://github.com/mfiurotofu/onban-hakkutsu/tree/917326da45b6eb0904503cc0f34ed99f9e060234/data/v1) の13表をローカルで読み取った。
全CSVのヘッダーを厳密照合し、文字列を維持、元表を変更しない。変換結果と生の行の相互参照を私用監査sidecarに残す。元データ・sidecarはコミットしない。入力は13表のみで、現行の動画、外部資料キャッシュ、その他の補助CSVや既存サイトのUI互換は対象外。

| 表 | 原行数 | 投影 |
|---|---:|---|
| entities | 207 | 固定名義・作品・曲ID、型 |
| names | 247 | 別表記と原行監査 |
| entity_links | 162 | 明示された述語と端点 |
| places | 12 | 地点と親地点 |
| entity_places | 5 | born / active |
| work_places | 1 | recorded_at |
| releases | 6 | 個別版 → work |
| documents | 10 | 資料参照行 |
| reading | 59 | 関連文献参照行 |
| tracks | 23 | 曲 → 名義 |
| concerts | 5 | 報告された公演 → 名義 |
| concert_tracks | 8 | 報告された公演 → 曲 |
| concert_references | 4 | 公演参考資料行 |
| 合計 | 749 | 全行に投影先または別表記の対応 |

資料参照は別行を別ノードとして表現し、同題URLで物理統合しない。名義・作品・版・曲を区別する。
版にタイトル列がないため表示名にはID付きの仮ラベルを使う。外部ID、暫定状態、役割の補足、原表記、出典URL、空欄、日付、座標、会場文字列等はsidecarで保持するが、試作検索の対象にはしない（権威IDの独立検証と項目単位の出典構造が次の課題）。
公演の会場文字列は地点レコードと自動結合しない。報告を確認済み公演・告知に変えない。
出典欄は固定Github版のCSVとデータレコード番号（物理行番号ではない）を指し、元の出典URLの正しさは未検証。
原行ハッシュはCSVライブラリが解析した文字列行のハッシュ。ファイルごとの原バイトSHA-256も保存する。出典の同定や権利確認を代替しない。

## 2. 検証結果

- ノード326、辺290（dangling FKなし、既存の型制約を拡張）。
- ノード内訳: person 114、group 83、work 5、track 24、release 6、place 12、event 5、document 73、other 4。
- 所属119、作品/曲への演奏31、親地点7、公演曲8、版→作品6等。合計290。
- 5語で線形検索とハイブリッド検索の結果・順序一致: P-MODEL 1件、篠田昌已 5件、Masami Shinoda 1件、メトロファルス2件、After Dinner 4件。検索結果は名義だけでなく資料参照等を含む。
- P-MODELの深さ2・探索予算200の関係経路61件（経路数であって異なる名義の件数ではない）。
- 全行のdisplay/export=false。公開投影0件。版の再投入は変更なし。
- 既存8テスト＋追加4テスト=12成功。追加試験は同名別型の区別、公演の意味保存、FK欠損拒否、ヘッダー変化拒否、ZIPの合成スキーマ・チェックサム/FK検査。
- 本番チェック/build/browser_checkは未実行。既存実装との結果一致や速度の本番保証ではない。

## 3. Kaala 1.2.0: 公式説明との概念照合（実列未検証）

一次資料: [版固定DOI](https://doi.org/10.5281/zenodo.24437019)、
[READMEプレビュー](https://zenodo.org/records/24437019/preview/README.md?include_deleted=0)、
[ZIPプレビュー](https://zenodo.org/records/24437019/preview/kaala-database-1.2.0.zip?include_deleted=0)、
[Kaala研究ページ](https://kaalamusic.com/research/)。
ZIPの公式MD5は e4691b4ca0de9ac01f156e59477c2e52。現環境ではZIP本体を取得できなかった。下記は配布者のREADMEとファイル一覧に基づく数値・概念であり、集計や実ヘッダーを独立検証したものではない。

| Kaala | 公称行数 | 対応候補 |
|---|---:|---|
| bands | 3151 | performer（person/groupの断定禁止） |
| band_names | 3248 | 表記別レコードと原典 |
| band_external_ids | 2982 | 外部ID主張、名前空間・証拠 |
| venues | 464 | venue、placeと無条件に統合しない |
| shows | 1617 | 告知event、開催済みの断定禁止 |
| lineups | 8126 | 印刷順の出演枠。未同定3304件 |
| sources | 3535 | 一次資料・保存時点 |
| statements | 67840 | 値単位の証拠、採用・矛盾・読取方法 |
| matches | 2674 | 同定判断。再判定可能かつ出典付き |
| id_changes | 5 | 旧ID履歴 |
| corrections | 9 | 訂正履歴 |

未同定出演枠は独立した「公演上のクレジット」型で原名を保存し、同名から恒久performerを作らない。解決時のみ根拠を添えて結ぶ。
現行の公演曲順もKaalaの印刷順も、確認された実演順とは区別。
Kaalaの場所コードはゼロ始まりの文字列。時期不明、部分日付、欠損を埋めない。
既存の試作では対象行の出典は単一。Kaalaの値ごとの出典・矛盾・採用状態を保持するには assertion/source/locator を分離する必要がある。
CC BY 4.0は配布物の編纂に対する説明であり、原典画像の利用許諾を意味しない。公開判断は別工程。

## 4. 次の実物ゲート

`kaala_audit.py` は公式ZIPのMD5照合、同梱datapackage.jsonのリソース定義とCSVヘッダーの一致、README記載件数、文字列PKの一意性、宣言されたFKの欠損/部分欠損/参照不成立を出力する。
ZIPを展開・実行せず読み取り専用。全Frictionless制約やSQLiteとの一致、値とstatementの対応、実際のライセンス遵守は未検証。実ZIPでの動作も未検証（合成fixtureでのみ試験済み）。

実ZIP入手後:
1. 実ヘッダーとキー監査。SPECIFICATION.mdとdatapackage.json、CSVの原値を比較。
2. statementの対象・値・source・locator・採用/矛盾フラグを追跡。未解決出演枠、部分日付、空欄を別々に検査。
3. 現行データとの変換契約を確定。現行名義の権威ID/名寄せとKaala performerの対応は候補まで。
4. 必要な中間表とレビューの拡張を隔離実装。UI・公開・本番変更は別の合意後。

現時点で実際に成立したのは現行13表との接続。Kaalaの実列照合の完了を主張しない。

## 追試

ユーザー提供の実物ZIPが入手できたため、上記の未検証範囲を追試した。結果と採否は [KAALA-REAL-DATA.md](KAALA-REAL-DATA.md) に記録。上記は初回の経過記録。
