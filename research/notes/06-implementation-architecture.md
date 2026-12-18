# 研究ノート06 — 実装の根拠を獲得する：独立文化索引の実装アーキテクチャ

調査日 2026-12-18。Parallel Research ID: `resp_793cb56f-d22a-4d2f-9582-5d8c343c612a`（completed、high指定・返却medium）。第五報の応答を引き継ぎ、GitHubの現行ソースと外部OSSの固定コミットを直接読み、架空データによるSQLite実測を追加した。現行参照点 [127232a](https://github.com/mfiurotofu/onban-hakkutsu/commit/127232af6d2385a20788c0c5bb74bed27808e196)。本稿は研究・試作仕様であり、既存コード、データ、CI、配信設定への変更ではない。

## 0. 要旨

結論は「CSVからSQLiteに移行する」だけではない。まず、入力を局所的な変換器で読み、型と出典を検証し、同定候補を審査し、整合した版を確定し、その版から公開用途別の索引を生成する。編集上の正本、作業用DB、配布データ、ブラウザ上の検索索引が同一物である必要はない。

- 既存CSV・Python・静的HTMLを維持しながら、SQLiteを再生成可能な作業台として試す。巨大DBの本番導入は結論ではない。
- まず出典と公開条件を持った中間表の契約を固定し、異種資料の変換を増やす。収集・変換・検証・審査・公開を分離することにより、探索母集団を増やせる。
- 1万・10万・100万件の架空書誌で一部のSQLite性能を実測した。英数字の品番の完全一致と、3文字以上の部分一致は別の索引で扱うべきであり、2文字の日本語検索はtrigram単独では失敗した。ブラウザ性能は未測定。
- 公開グラフは局所近傍・型付き経路・根拠の一覧を主にし、全世界のグラフを一度に転送・描画しない。
- 誤同定、撤回、権利条件、部分取得、中断を正常な状態として設計に入れる。

[01](01-provenance-and-reconciliation.md)の主張モデル・名寄せ、[02](02-collection-compliance-audit.md)・[03](03-ytm-and-legal-boundaries.md)の収集・公開条件、[04](04-independent-cultural-archives.md)の継承、[05](05-independent-cultural-discovery.md)の非推薦的探索とファセットは前提。本報はそれを動かす処理契約・実装責務・試作の合格条件を扱う。以前の十報合本の[実装順](../IMPLEMENTATION.md)・[検品表](../ACCEPTANCE.md)を廃棄しない。

## 1. 現行実装から見える移行の継ぎ目

固定コミット上の個別ファイルを読んだ観察（本番環境・全収集経路の再監査ではない）。

| ファイル | 観察 | 技術的含意 |
|---|---|---|
| [registry.py 10–63](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/registry.py#L10-L63) | CSVを全件list化、主キーと参照の確認、fold、名称照合。各entityのlabelsを作る際にnames全体を走査 | 先に entity_id→名称の辞書を構築すれば繰り返し走査を避けられる。正規化済み検索キーと原表記を分離する現行方針は保持 |
| [reconcile_identities.py 33–65](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/reconcile_identities.py#L33-L65) | 型付きcross-ID一致、同じ種類の異なるID・既存占有なら拒否。候補が複数でも採用しない | 汎用の類似度スコアで上書きしない。blockingで候補の幅を増やし、確定の安全条件を継承 |
| [reconcile_works.py 46–70](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/reconcile_works.py#L46-L70) | 完全曲目列、名義、作品名の一致候補を探す。少数曲や複数groupを保留。単一groupに複数releaseが合えばID順の一件を返す | groupの同定と個別版の特定を別判定にする。同一曲目の別版でID順代表が実際の版を証明するわけではない |
| [jobledger.py 20–76](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/jobledger.py#L20-L76) | 安定候補ID、重複防止追記、candidate/none/partial/error/stopped。既存CSVのキー全件を読み込む | 単一writerを前提とする簡易冪等性。ジョブ版・収集範囲を完了条件に追加し、複数writerや途中失敗時はトランザクションで検証 |
| [review_promote.py 16–91](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/review_promote.py#L16-L91) | メモ必須、候補の変更・競合、型と既存値を確認しreportとpatchを出すプレビュー | 既存審査入口を活用。実行時の再確認と複数表の一括反映を別段にする |
| [build.py 188–218](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/build.py#L188-L218) | catalog()の辞書を単一JSON化し、複数JS/CSSモジュールとHTMLに埋込 | 公開データが全件初期状態に入る。分割生成は同じ公開投影の別出口として試せる |
| [export_catalog.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/127232af6d2385a20788c0c5bb74bed27808e196/export_catalog.py) | catalog()からlandのみ除きschema_version付きJSONを書出し | 表示可能と一括配布可能を別プロファイルに。公開物間で同じ版IDを引けるようにする |
| [EXPLORATION.md](../../EXPLORATION.md)、[exploration.js](../../exploration.js) | 棚の抽選、二段経路、明示的並び順がすでにある | 索引構造を変えても意味、抽選母集団、しおり、既存URLを維持する |

実装済みの安全な名寄せ・プレビュー・回帰テストを土台にする。CSV単体の一時ファイル置換は複数ファイルのまとめての確定と同じではない。上記を理由に正本を全面移行するのではなく、旧CSV→中間DB→旧出力の等価性から試す。

## 2. 実ソースを読んで得た根拠（9系統）

以下は2026-12-18に固定コミットで取得したソースの分析。コードの動作をその場で実行した訳ではない。別途、Parallelが調べたドキュメント上の機能も§3以降で参照する。第五報のMiniSearch/Pagefind/Blacklight/Omeka/Cytoscapeの固定コード分析は重複を避けるため再掲しない。

| OSSとソース | 実際に読んだ構造 | 音盤発掘室での判断 |
|---|---|---|
| Frictionless: [package.py 474–543](https://github.com/frictionlessdata/frictionless-py/blob/a89290dd78145a6b30c41da03994c8d4a00d1370/frictionless/package/package.py#L474-L543) | Package.validateは先にdescriptor検証、資源同士に外部キーがあると並列検証を使わず順次、独立資源のみ並列実行を選べる | 個々のCSVの妥当性と版内の参照整合を分ける。各adapterが成功しただけで公開しない |
| MusicBrainz Server: [ProcessReplicationChanges 90–106](https://github.com/metabrainz/musicbrainz-server/blob/4ce1fbd44e5c35a605a66fb9063833d5cff817b7/admin/replication/ProcessReplicationChanges#L90-L106)、[160–210](https://github.com/metabrainz/musicbrainz-server/blob/4ce1fbd44e5c35a605a66fb9063833d5cff817b7/admin/replication/ProcessReplicationChanges#L160-L210) | 保留トランザクションを順序付きで処理し、cursorで一定件数ずつ読込み。適用はXID単位のトランザクション、制約を遅延、処理対象削除とcommitを一緒に行う | 行逐次追加と版としての整合を分ける。中断再開は完了状態と適用結果を同一transactionで確定。ただし本システムのPostgres複製機構をそのまま導入しない |
| OpenRefine: [ReconCandidate.java 51–83](https://github.com/OpenRefine/OpenRefine/blob/40ebddc06712faff027b038cc23c932c3445e068/modules/core/src/main/java/com/google/refine/model/ReconCandidate.java#L51-L83)、[ReconcileCommand.java](https://github.com/OpenRefine/OpenRefine/blob/40ebddc06712faff027b038cc23c932c3445e068/main/src/com/google/refine/commands/recon/ReconcileCommand.java) | 候補はID、表示名、型群、scoreを別属性で持つ。Commandは設定と列からReconOperationを作る | 候補データと審査結果は分離。既存の審査台へCSV/JSONで往復するだけでも価値。スコアを確定IDにしない |
| Splink: [blocking.py 146–226](https://github.com/moj-analytical-services/splink/blob/9bda9d56f5e234d73a181407f2f402d757a984da/splink/internals/blocking.py#L146-L226) | 後続ruleで先行ruleが出したペアを除くSQLを生成し、nullが理由で候補を失わないようcoalesceで扱う。型付きのjoinキー | 複数の候補生成規則の和集合を作り、比較重複を削減。どの規則に一致したかは別に全件保存 |
| OpenAlex: [snapshot/export.py 127–219](https://github.com/ourresearch/openalex-guts/blob/8b0e87d0589abb75e03b66dbc7e6b6a00896688f/snapshot/export.py#L127-L219)、[225–260](https://github.com/ourresearch/openalex-guts/blob/8b0e87d0589abb75e03b66dbc7e6b6a00896688f/snapshot/export.py#L225-L260) | entity type/updated_date別でgzip分割、manifestにファイルごとの容量・行数を記録 | 分割配布・件数の検算。manifestは公開の最後に出す。独自SHA-256、版固定URL、公開ポインタ切替を追加し、これだけで原子公開が保証されるとは考えない |
| SQLite: [fts5_tokenize.c 1344–1381](https://github.com/sqlite/sqlite/blob/9e7597500174c181ded9ce612ebc59c0168ba48a/ext/fts5/fts5_tokenize.c#L1344-L1381) | UTF-8から三文字読込み、足りないとtokenを作らず戻る。byte offsetと文字を区別 | 2文字の名義・地名の取りこぼしは仕組み上起きる。完全一致索引・短い語の別経路を残す（§5で実測） |
| TanStack Virtual: [index.ts 113–130](https://github.com/tanstack/virtual/blob/de7d70c1d9ae4866174de5234e5a37a4be002f5d/packages/virtual-core/src/index.ts#L113-L130)、[2398–2470](https://github.com/tanstack/virtual/blob/de7d70c1d9ae4866174de5234e5a37a4be002f5d/packages/virtual-core/src/index.ts#L2398-L2470) | 可視範囲の前後にoverscanを加え、件数内に制限し、描画するindex群を返す。複数laneを考慮 | 検索結果の計算・転送とDOM描画を区別。仮想化は大量のDOMを減らすだけで初期JSONサイズは減らさない。ページ送りやHTML索引を残す |
| Musigree: [relation_grapher.py](https://github.com/aradburn/musigree/blob/53cf589a4e9997be942f47c295a116b235cb820e/musigree/runtime/data_access_layer/relation_grapher.py)、[limits.py](https://github.com/aradburn/musigree/blob/53cf589a4e9997be942f47c295a116b235cb820e/musigree/runtime/data_access_layer/relation_graph/limits.py)、[relations.py](https://github.com/aradburn/musigree/blob/53cf589a4e9997be942f47c295a116b235cb820e/musigree/runtime/data_access_layer/relation_graph/relations.py)、[pruning.ts](https://github.com/aradburn/musigree/blob/53cf589a4e9997be942f47c295a116b235cb820e/frontend/source/network/pruning.ts) | grapherがdegree/max_nodes/link_ratio・役割分類を渡す構造。フロントは600 nodes/1800 links/100 alias linksというpruningのトリガーを持ち、1段目しか残らない等の条件で削除を打ち切る経路もある。relationsでは役割・時期の付与や辺の整理を行う | サーバ/データ側の探索制限と描画側の制限を分ける。これら数値は当室への推奨値ではない。関係の向きを落とす集約や他役割から時期を転記する考えはそのまま採用しない。資料のスコープを守る |
| LinkedMusic (DDMAL): [source_provenance.py](https://github.com/DDMAL/linkedmusic-datalake/blob/b94197751dd2c4df7c0655e88add28e32933ea53/diamm/src/source_provenance.py)、[external_identifiers.py](https://github.com/DDMAL/linkedmusic-datalake/blob/b94197751dd2c4df7c0655e88add28e32933ea53/diamm/src/external_identifiers.py)、[build_crosswalk.py](https://github.com/DDMAL/linkedmusic-datalake/blob/b94197751dd2c4df7c0655e88add28e32933ea53/ckg-apsearch/src/build_crosswalk.py) | 音楽資料のRDF変換で出典観測ID、legacyの限定不足フラグ、場所・時期の不確かさを分ける。別のadapterでは既存のcrosswalkを読み外部典拠IDとの対応を蓄積 | 本件と近い異種音楽書誌統合の実装教材。対応表・元入力・変換・出典を分ける。RDFストアは最初の必須条件ではない |

参照範囲：MusicBrainzの補助Replication.pmも取得したが、一般的な設定定義なので上表の根拠にはしていない。Musigree/LinkedMusicは先行報告で未精読だった関数まで確認した一歩進んだ調査。外部サイトへのAPI実行やデータ取得はしていない。コードの公開ライセンスと、各プロジェクトの取得するデータ・公開サービスの利用条件を同一と扱わない。

## 3. 収集から公開までの境界

```text
許諾された版ファイル / 編集者の入力
   ↓ source adapter (source, version, method, format)
作業領域: raw参照 + provenance + typed staging
   ↓ schema/foreign keys/field policy
candidate・assertion・evidence → 既存審査台
   ↓ 決定・競合検査・トランザクション
編集上の確定版（既存CSV互換・独立ID）
   ↓ 目的別公開投影 (表示 / 配布 を別判定)
   ├─ 既存単一HTML
   ├─ searchable entity/page index
   ├─ page/graph shards
   └─ 公開可能な版データとmanifest
```

### 3.1 形式を先に統一しない

Frictionless [Table Schema](https://specs.frictionlessdata.io/table-schema/)、[Data Package](https://specs.frictionlessdata.io/data-package/)のように資料単位で型・必須・PK・FK・nullの意味を明示。入力がCSV、JSON、XML、SQLite、RDFでも、すべてを無差別にJSON化してから解釈する必要はない。変換器の内部でストリーミング読込・型確認を行い、共通の意味契約に出力する。

- CSV：UTF-8、BOM、改行、引用処理、ヘッダー、文字化け、欠損表現、数値に見える品番・自治体コードの先頭ゼロを検査。品番は文字列。
- JSON/JSONL：型、キー集合、安定ID、各行独立性を検証。完全版/差分を区別し、巨大配列の全件展開を避ける。
- XML：ローカル許諾済み入力をストリームで読む。外部実体・DTD・ネットアクセス禁止、サイズ制限。要素の名前空間を捨てない。
- SQLite：読み取り専用として開き、schemaと版を確認。作業DBへ必要列をコピー。未知のDBからextensionロードや任意SQLを実行しない。
- RDF：述語URI、型、言語タグ、修飾子、対象グラフを保持。任意のtripleを確定済み実体間関係に自動変換しない。

ZIP等は可能なら許諾済み公開ファイルのチェックサムを検証、パス脱出・解凍過大・シンボリックリンクを拒否。出典URLだけでは取得資格・保存・公開範囲の確認にならない。利用資格を満たさない既存サービスの収集は回避しない。出典資料の本文や無許諾音源の恒久保存を前提にしない。

### 3.2 型付き中間表の最小契約（設計案）

既存台帳との対応を定めてから追加する。すべてを新しいテーブルに二重管理する提案ではない。

| 概念 | キー / 必要な値 |
|---|---|
| source_release | provider, version, schema_version, source_uri, retrieved_at, manifest_hash, policy_ref |
| source_record | source_release_id + source-local ID + type、原データ指紋、出典箇所、取得方法 |
| entity / name | 既存独自IDと実体型、原表記、確認済み別名、検索用正規化 |
| assertion / evidence | 主張ID、型付き主体/述語/値、範囲・時間精度、観察日、原文の所在、根拠系統、支持/反証、利用条件 |
| identity_candidate | 安定候補ID、左右の型/ID、複数blocking rule、特徴・反証・生成版 |
| decision | decision_id、candidate/claim、採否/保留/撤回、メモ、旧判断、審査日時、審査時版 |
| external_ref | provider + entity_type + external_id + 版との対応、根拠、状態。候補と確定値を分ける |
| availability | 項目単位の保存/表示/配布条件、確認日、失効日、撤回状態。公開資産と作業領域を混在させない |
| derived edge | 主張IDから生成。型付き主体と客体、逆向き説明、出典。正本の代用にしない |

Kaala 1.2.0の[データ説明](https://doi.org/10.5281/zenodo.24437019)と[README](https://zenodo.org/records/24437019/preview/README.md?include_deleted=0)ではbands/venues/shows/lineups/sources/statements/matches/id_changes/corrections、Frictionless記述子、SQLiteが用意される。出典・証拠と判断をもつ入力が既にあるため、adapterの設計を試す好例。ただし今回はKaalaを取得・実データ照合していない。版1.2.0の各値の採用条件や名寄せ判断を当室の正本に自動コピーせず、外部出典と自館の判断の二層を残す。

### 3.3 冪等性・差分処理

キーをファイル名や名称に依存させない。provider, source_version, source-local ID, type, transform_versionを入力契約に使う。入力・変換版・ポリシーが同じなら、再実行で同じ意味上の結果と候補ID。時刻やDB内部ページ順を含む物理バイトが必ず一致するとは限らない。行順を規定したcanonical JSONLやCSVのハッシュと、実際の配布ファイルのハッシュを別にする。

1. 新版をstagingへ読み込む。既存公開版を変更しない。
2. 追加・更新・削除・対象外・保留・来歴のみ変化を別に検出する。全量版の欠落を削除扱いする前に「この入力は全量か」を検証。
3. 差分の基準版とschema_versionが不一致なら停止。部分失敗を完全版として扱わない。
4. 冪等なキーで候補と進捗を書き、検証完了後に新しい状態をcommitする。
5. 既存の公表IDを変更する場合は旧IDの解決先を同一transactionで更新。誤統合の撤回でIDを別人に付け替えない。

MusicBrainzの[ダンプの公式文書](https://metabrainz.org/datasets/postgres-dumps)と複製コード、[OpenAlex snapshot](https://developers.openalex.org/access/snapshot/)が版・増分管理の根拠。各サービスで増分・削除・ライセンスの条件は違う。公式ダンプを利用できる場合も全フィールドの公開可否を別判断する。

## 4. 名寄せを大量に行う方法

100万件の同一集合を総当たりすると n(n-1)/2 = 499,999,500,000 ペア。比較器の高速化だけで解決する問題ではない。SplinkやOpenRefineの参考になる点は、同じものの候補を狭める仕組みであり、何もかも同じと推定する方法ではない。

| blocking rule（候補のみ） | 想定の型 | 反例 |
|---|---|---|
| 同じ外部ID・名前空間 | 同じ型の名義等 | 別型、誤登録、旧ID、既存占有 |
| 正規化原名＋地域/年代 | person/group | 同名別人、同時期の別団体、所在地不詳 |
| 読み・確認済み別名＋役割 | person/group | 日本語同音異表記、別プロジェクト |
| 品番＋発行元/媒体 | release | 使い回し番号、再発、盤面と作品群 |
| 完全な収録順＋名義＋タイトル | release group/版候補 | 同一曲順の別版、再録、複数媒体 |
| 公演日＋会場候補＋出演名義 | event | 同日昼夜、複数会場、告知→中止、年不詳 |
| 部分一致、n-gram | 文字列候補 | 短い名義、偶然の一致、自動ローマ字転写 |

各規則は一意候補を保証しない。先行ruleで同じペアが出た場合、候補行は一つでも根拠ルールは複数保持（独立証拠数とは別）。比較前に型と対象範囲を検査。自動照合は現行judgeより弱い条件を採らない。時間・地域・別名の欠測は否定ではない。

審査UIの最小操作：候補並列→元の出典箇所→一致/不一致の特徴→採用/別人/保留→メモ→旧版との差分。既存 review/review_promote を利用し、承認時のversion/hashに対し現在の候補が同じことを再確認する。競合は再審査。

同一性の推移律はモデルのスコアに自動適用しない。AとB、BとCが似ていても、AとCが同一と確定できない。統合後も元データ・ID・根拠・否定判断を保持する。合併前の古いIDを再利用しない。

[OpenRefineのreconciliation](https://openrefine.org/docs/manual/reconciling)、[Splink](https://github.com/moj-analytical-services/splink)は名寄せの候補生成・審査支援の参照。自館の日本語資料向け検証集合が少ない間は学習モデル以前にルール別のcover率を測る。正解ペア集合を候補生成とは独立に用意し、候補再現率、入力件数あたり候補数、正しい候補の順位、人間審査時間、誤統合数、撤回後復元を記録。適切に同定できないケースを無理に統合する必要はない。

## 5. 検索技術の選択と実測

### 5.1 実装上の検索レーン

| レーン | キーと候補 |
|---|---|
| 完全一致 | stable ID、外部ID、品番（発行元・媒体と併用）、原名・別名。通常のB-tree・Map |
| 部分一致 | Unicode正規化済み検索列、3文字以上のtrigram、短い語は専用索引/限定的substring |
| 全文 | 編集者の説明、公開許諾済みテキスト、書誌。MiniSearchまたはPagefindを比較 |
| 関係検索 | 型付き辺、役割、年代、根拠ID。始点/終点の索引 |
| ファセット | 種別、場所役割、年代不詳、資料元。母集団と件数の定義を公開 |

完全一致と曖昧一致を別レーンとし、完全一致を一般的な関連度の数値で追い越さない。FTS5のbm25は関連度である（公式実装では小さい値がより良い）。人気や文化的価値ではない。ユーザー履歴を使ったランキングは不要。

### 5.2 技術比較（公式文書に基づく仮説）

| 技術 | 強み | 注意 | 判断 |
|---|---|---|---|
| 現行JS/CSV | 既存互換、依存最小 | 全件線形検索・埋込のコスト | 基準、少量なら最善かもしれない |
| SQLite + [FTS5](https://sqlite.org/fts5.html) | 型・制約・join・局所関係・全文索引を一DBで試せる | trigram短語・形態素・Unicode、DB全体の配布サイズ | 編集側・生成側の第一候補 |
| [MiniSearch](https://github.com/lucaong/minisearch) | 構造化field、prefix/fuzzy・filter、一致欄 | 読込時のRAM、index生成・転送量、日本語tokenizer | 構造化ブラウザ索引の比較候補 |
| [Pagefind](https://pagefind.app/docs/) | 個別HTMLから分割索引、必要部分の読込 | アプリの動的JSON全体を資料個票として検索できるわけではない。静的個票生成が必要 | 自作説明の全文と外部検索入口を兼ねる第二レーン |
| [SQLite WASM](https://sqlite.org/wasm/doc/trunk/persistence.md) | ブラウザのSQL、Worker/OPFS構成 | WASM、VFS、ブラウザ対応、COOP/COEP、容量、配布方式の確認。OPFSだけではネットからの部分取得にならない | オフライン検索用途で必要に応じ検証する候補 |
| [DuckDB/Parquet](https://duckdb.org/docs/stable/data/parquet/overview) | 列選択・条件pushdown、分析と大きな版の集計 | 小規模作業台とブラウザの初期サイズに不利な場合がある | 分析/比較/大規模adapterの候補、初版の常時依存にはしない |
| [Lindera SQLite](https://github.com/lindera/lindera-sqlite) | 形態素解析とFTS5拡張の候補 | 辞書サイズ、短い固有名詞、ビルド依存、公開環境 | 実データの検索比較後に判断 |

件数だけで技術選定しない。100万件でも検索条件が強ければ局所索引は小さい一方、数千件でも長大な本文・画像・グラフなら重い。

### 5.3 合成データで実測：1万/10万/100万件

今回の独立したローカル試験。Linux x86_64 6.18.64、Python 3.12.16、SQLite 3.55.0。実音楽データではなく、架空名、連番品番、1000件に一つの語を付けた短文を生成。ディスク上の一時DB、デフォルトのjournal DELETE、外部キーON。索引作成後commit。warm cacheで同一COUNTクエリを一度予熱し、7回の中央値。ネットワーク・ブラウザ・JSON転送・描画なし。終了後一時DBを削除した。

| 架空書誌 | 表+品番索引作成 秒 | FTS構築 秒 | DB MiB | 品番一致 ms | 4文字検索 ms | 2文字LIKE ms |
|---:|---:|---:|---:|---:|---:|---:|
| 10,000 | 0.017 | 0.015 | 1.22 | 0.005 | 0.008 | 0.621 |
| 100,000 | 0.171 | 0.123 | 12.82 | 0.004 | 0.043 | 7.185 |
| 1,000,000 | 1.756 | 1.988 | 124.81 | 0.005 | 0.134 | 72.313 |

4文字の「架空仙台」は10/100/1000件、2文字のLIKE「仙台」も同数。**2文字のFTS MATCH「仙台」は全規模で0件**。速度が速くても検索結果の欠落は不合格。別のミニfixtureで平沢・仙台・東京の2文字はMATCHで欠落し、LIKEで見つかった。平沢進・横川理の3文字はMATCHで見つかった。

再現用の簡略コード（SQL・データ生成・計測条件は実測と同じ。端末により値は変わる）：

```python
import os, sqlite3, tempfile, time, statistics
for n in (10_000, 100_000, 1_000_000):
    with tempfile.TemporaryDirectory() as d:
        p = d + '/bench.db'
        c = sqlite3.connect(p)
        c.execute('PRAGMA journal_mode=DELETE')
        c.execute('PRAGMA foreign_keys=ON')
        t = time.perf_counter()
        c.execute('CREATE TABLE entity(id INTEGER PRIMARY KEY, name TEXT NOT NULL, catalog TEXT UNIQUE)')
        c.executemany('INSERT INTO entity VALUES(?,?,?)', (
            (i, f"架空音盤{i:07d} " + ('架空仙台' if i%1000==0 else '架空会場'),
             f'ZZ-{i:07d}') for i in range(1,n+1)))
        c.commit()
        insert_time = time.perf_counter()-t
        t = time.perf_counter()
        c.execute("CREATE VIRTUAL TABLE fts USING fts5(name,content='entity',content_rowid='id',tokenize='trigram')")
        c.execute("INSERT INTO fts(fts) VALUES('rebuild')")
        c.commit()
        fts_time = time.perf_counter()-t
        def measure(q, value):
            count = c.execute(q,(value,)).fetchone()[0]
            timings = []
            for _ in range(7):
                start = time.perf_counter()
                c.execute(q,(value,)).fetchone()
                timings.append((time.perf_counter()-start)*1000)
            return count, statistics.median(timings)
        print(n, insert_time, fts_time, os.path.getsize(p)/1048576,
            measure('SELECT count(*) FROM entity WHERE catalog=?', f'ZZ-{n//2:07d}'),
            measure('SELECT count(*) FROM fts WHERE fts MATCH ?', '架空仙台'),
            measure('SELECT count(*) FROM entity WHERE name LIKE ?', '%仙台%'),
            measure('SELECT count(*) FROM fts WHERE fts MATCH ?', '仙台'))
        c.close()
```

実測は外部contentのFTSと通常索引による単純COUNTのみ。同期更新のtrigger、実体・出典・関係・画像・候補、複数ファセット、冷起動、クライアントへ1000行を転送して描画する負荷は含めない。データの単純な繰り返しによる索引の圧縮効果や語頻度の偏りもある。この数字を100万件の本番サイトの性能・DBサイズ保証に使わない。100万件で約125MiBという試験値でも初期転送には相当な量。閲覧側の分割に意味がある。

次は実際の公開可能な名称や品番で、完全一致・1/2/3字・漢字/かな・ローマ字・同名別人・異なる品番について固定正解集合を作り、現行検索、SQLite、MiniSearch、Pagefindの同一条件の比較。FTS外部contentテーブルと元表との整合を更新・削除テストで確認する。

## 6. グラフ側は局所探索とする

Musigreeのソースは描画前にも探索のdegreeと上限を持つ。その設計思想を当室にも持ち帰る。実装はまず既存edgeリストを生成時に `outgoing[subject]` / `incoming[object]` へ索引化する。SQLite作業台なら次の二つの索引を候補にする。

```sql
CREATE INDEX edge_from ON relation_edge(from_id, relation_type, to_id);
CREATE INDEX edge_to   ON relation_edge(to_id, relation_type, from_id);
```

出典で採用した主張だけを対象とし、型・述語・時期・公開条件を先に絞る。起点、辺の方向、claim/evidence ID、経由点を結果に残す。逆引きは「逆の事実」を新規生成せず、同じ主張を違う方向から読めるようにする。

- 1-hopは全件表示可能な文字一覧、図は見えている部分を明示。巨大ハブは役割別とcursorページング。
- 2-hopは同じ中間点・別出典等を区別。到達点をまとめても経路は失わない。経路の長さを関係の強さと呼ばない。
- 3-hop以上は明示操作。二段の直結除外は既存実装のモードとして残す一方、別の根拠を見るモードも試す。
- BFSの訪問済み集合はノード到達・最短距離の用途に適し、すべての証拠経路列挙には適さない。経路列挙ではpath単位のcycle検査と件数上限が必要。
- [SQLiteの再帰CTE](https://sqlite.org/lang_with.html)は小さい局所グラフの試作候補。ただしdepth/pathを行に追加するとUNIONでも同じノードの再訪問を排除できない場合がある。再帰後のLIMITだけで探索量の上限を保証しない。アプリ側のqueue・展開予算を明示して計測する。

計測：合成の星型ハブ、三角循環、重複辺、別版・共演誤推論・撤回、深さ1/2での展開件数、CPU時間、転送量、一覧と図の到達性。欠けた辺の件数と省略条件を生成物に伝える。GPUベースのライブラリは描画が問題になってから検討する。

## 7. 配信・整合性・障害復旧

作業DB（staging・審査・制限対象を含む）をそのまま配布用DBにコピーしない。SQLiteのbackupはDBコピーの技術であり、公開不可情報を取り除く機能ではない。公開用途別に許可済みのテーブルと列だけから新規DB/JSON/索引を生成し、検索スニペット・候補・キャッシュ・ログ・画像も公開ゲートを通す。

```text
snapshot/version-id/
  manifest.json             # schema版、元版、生成版、種別件数、各ファイルbyte/hash
  catalogue.jsonl.gz        # 配布許可済みデータのみ
  display/index.html        # 公開表示許可済み
  display/search/...        # 表示用索引
  display/entity/...        # ID/種別による局所データ
  display/graph/...         # 近傍と根拠、続きの情報
```

manifestを最後に書くことは必要な手順の一つであり、自動配信がファイルをどの順序で公開するか・CDNが旧版を保持するかまで解決するわけではない。

- DBでの単一transactionはDB内部だけの原子性。外部ファイル・ネット公開は別に構築→検証→確定。
- 新版の全ファイルを一時領域に生成し、件数とSHA-256を確認、versioned URLへ配置した後、公開ポインタを切り替える。静的ホストの版切替・キャッシュ仕様を実環境で検証。古いHTMLが新しいgraphを読む混在を避けるためファイルURLにも版を含める。
- SQLiteでは [foreign_keys/foreign_key_check/integrity_check](https://sqlite.org/pragma.html)を使い分ける。integrity_checkのみではFKの違反を検出できない。制約はデータの真実性・公開権利を証明しない。
- 外部ソース障害は last-known-goodのうち公開条件が有効な値だけ利用。権利撤回・失効は通信障害と別。ロールバック前に現時点の撤回・期限を必ず適用。
- Gitにはschema、変換コード、テスト、編集可能な公開正本と版台帳を保持。大きいバイナリは生成物として別保管の必要性を測る。Git LFS、オブジェクトストレージの選択は実測後。非公開素材、資格情報、作業ログを公開Gitへ混ぜない。

[SQLite Backup API](https://sqlite.org/backup.html)は作業用DBのスナップショット作成や復元に適した機構の候補。公開フィルターを適用したデータベースは別に生成する。OpenAlexのmanifest実装は版ごとのファイル数・行数管理を確認したが、ハッシュやCDN原子性をすべて実装していると断定するものではない。

## 8. ブラウザ側は検索・転送・描画の三つを分離

単一HTMLの継続と大規模配信版は両立可能な構成にする。既存の五タブ・ハッシュURL・しおりの意味を変えず、小規模オフライン成果物を残す。分割版は明示的な別配布モード。file:// でのfetch制限、WASM、Worker、OPFSのブラウザ対応を確認し、同じ挙動を当然とはみなさない。

1. 検索結果にはID・型・題名・一致理由・概略を返す。初期画面に全レコード詳細・全辺・画像情報を載せない。
2. 実体詳細には安定IDから版と資料を遅延ロード。連続検索は古い要求を中止するかrequest IDで失効させる。
3. まず既存のページ送り（続きを表示）を基準にし、長い連続リストのみ仮想化を比較。仮想化はブラウザ内検索のための巨大索引を軽くするものではない。また読み上げ/ブラウザ内検索/キーボード移動の欠落が起きないか検査。
4. 描画前には局所グラフを取得し、並べ替えはページを跨ぐ母集団に対して正確に行う。読み込んだ先頭100件からだけ抽選することを全件抽選と呼ばない。05のseedと版を使った再現モードのため、正しい抽選母集団の安定ID一覧が必要。
5. Androidの実機を含め、狭い画面、低速回線、cold/warm、オフライン、画像/外部API停止を計測。旧しおりを同じIDで再解決し、戻る操作とスクロール位置を確認。

## 9. 試作と決定ゲート（実装者が次に行うこと）

現行環境を変更せず、別ディレクトリ/ブランチの合成標本で順に検証。既存の取得経路を再開する指示ではない。

| 順序 | 最小成果物 | 検証・採用条件 |
|---|---|---|
| T0 基準保存 | 現行CSV→catalog()→HTML/JSONの各種別件数、出力値、関係、50代表クエリ、URL/しおり | 旧URLの解決と検索結果の基準を保存。現行 check/build/browser_check の結果を記録 |
| T1 取込契約 | adapter interface、Table Schema相当descriptor、read-only SQLite staging、サンプル許諾入力 | 同じ版の再実行、欠損、文字化け、先頭ゼロ、FK、全量/差分、未知列を検査。旧公開正本に副作用なし |
| T2 候補と審査 | 既存候補IDに複数blocking、候補検査レポート、審査エクスポート | 同名異人、再発、複数候補、保留、競合・古い審査、撤回のfixture。誤統合ゼロを試験条件に |
| T3 公開境界 | 旧HTMLと新しい表示/配布投影、manifest、版別ハッシュ | fixtureの非公開項目・期限切れ・撤回がどの派生物にも出ない。途中中断を模擬し旧版が壊れない |
| T4 検索比較 | 現行/SQLite/MiniSearch/Pagefind（必要なら）のsearch harness | 1・2文字、品番、別名、ファセットを正解集合と比較。cold/warm、P50/P95、初期転送、ピークメモリ。既存構造より良くならなければ置換しない |
| T5 近傍・分割版 | adjacency index、局所HTML一覧、出典込みgraph shard、オフライン互換 | ハブ、循環、別経路、辺の方向、撤回、ページング。図なしでも同じ事実へ。モバイルで実測 |
| T6 新規データの接続 | Kaala等の利用条件確認済み版を候補として小規模に照合 | 既存の実体と同定できる範囲/保留/初登場を分ける。数値の急増ではなく、資料・公演・作品への新しい根拠付き探索経路を検証 |

試験データの規模は10^4,10^5,10^6を候補とし、実際の資料数とは別。合成データの分布（長文、Unicode、別名の多さ、ハブ、地域、欠測）を複数作る。1件あたりの容量・初期負荷・検索時間・審査工数・再ビルド時間に依存して判断。特定ライブラリの公称性能は当室の性能としない。全機能の大改修より、互換入口1本を通す小さい試作を先に。

## 10. 残る研究

本報でさらに読むべき候補：Wikibaseの実際のrevision/statement dump差分、OpenRefineの照合操作全体とundo、Frictionless package validationの細部、LinkedMusicの入力アダプタ間の契約差、SQLite WASMのランダムページ取得/VFS、DuckDBの大規模JOIN・Parquet比較、Workerによる索引検索とDOM仮想化、Musigreeの関係探索の実動作。Kaala本体のSPECIFICATIONと実データの検査も未実施。これらは次の試作単位に分ける。

Parallelは完了と返却されたが実際のreasoning effortはmedium。調査の一次根拠URLと固定commitを上記に明記した。外部OSSを丸ごと実行したわけではない。実測は§5.3のローカル合成SQLiteのみで、サイト自体の全件・ブラウザテスト、利用条件の再監査、配信ホスト設定は未検証。研究ノート追加のためのコミットは本番コードを変更しない。

**最終判断**：収集量の回復は重要である。だが検索の速さだけでも、書誌を増やすだけでも独立した文化探索環境にはならない。取込契約から審査、正本、公開投影、検索と近傍を順に実装し、どれも独立して交換できることが技術的な根拠となる。
