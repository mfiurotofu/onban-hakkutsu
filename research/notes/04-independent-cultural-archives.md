# 研究ノート04：プラットフォームに依存しない文化アーカイブ

調査日：2026-12-18。Parallel Research ID：resp_c7f0408e-a682-46af-836b-f49d69e48626（high, completed）。前編はresearch/notes/03-ytm-and-legal-boundaries.md。今回の主眼は規約一覧ではなく、独立した文化資料の継続、データ主権、出典、運営継承の先行研究。コード・データ・GitHub Actions・本番環境は変更しない。

## 基本命題
独立性とは、元の運営者もプラットフォームAPIもなくなった後、別管理者が目録・典拠・訂正履歴を再構築できること。検索索引、書誌、デジタル媒体を分離する。別の組織が可搬性・権利・出典を確認できることと、単純な大量複製は違う。文化の記述は、音源ファイルが入手できない場合にも、人物、版、作品、演奏、会場、公演、ジン、雑誌、レーベルの関係として保存できる。

## 比較した先行事例
| 事例 | 独立性を作る仕組み | 留意点 |
|---|---|---|
| [MusicBrainz](https://metabrainz.org/datasets/postgres-dumps) | 定期ダンプ、MBID、Work/Recording/Release/Release Group分離、編集履歴、増分更新 | Core CC0とSupplementary CC BY-NC-SAを混ぜない |
| [ListenBrainz](https://listenbrainz.org/data) | 聴取データ全量/差分ダンプ | 行動履歴のプライバシー、非必須化 |
| [AcousticBrainz](https://acousticbrainz.org/) | 収集終了後も既存データの公開・利用経路を維持する例 | API継続は永久保証ではない |
| [Internet Archive](https://archive.org/developers/md-read.html) | URLと捕捉日時、項目メタデータ、WARC | アイテム存在と再公開権は別 |
| [Open Library](https://openlibrary.org/data) | 作品と版の区別、月次目録ダンプ、AGPL公開コード | 書誌とスキャンの権利は別 |
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Dumps) | CC0、主張・修飾子・典拠、全量エクスポート | truthy形式では根拠を落とすため完全出力を確認 |
| [OpenStreetMap](https://planet.openstreetmap.org/) | Planetと差分、独立した地理基盤 | ODbLの帰属・共有条件、別DB分割だけで権利分離にならない |
| [Common Crawl](https://commoncrawl.org/url-index) | ウェブ捕捉WARCとURL索引CDXJ/Parquetを分離 | 捕捉漏れ、元コンテンツの権利と再利用条件 |
| [OpenAlex](https://developers.openalex.org/access/snapshot/) | 学術グラフの全量スナップショット | 無料更新頻度・取得コストの制約 |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/bulk-downloads) | DOIメタデータのデータファイル | 登録漏れや抄録等の権利の差 |
| [OpenCitations](https://download.opencitations.net/) | 文献実体と引用関係（辺）の独立したダンプ | 音楽資料の言及関係も第一級データに |
| [Software Heritage](https://www.softwareheritage.org/software-hash-identifier-swhid) | SWHIDという内容由来ID・deposit | 同じバイトであることは権利や文脈の保証ではない |
| [IIIF](https://iiif.io/api/) / [Europeana](https://www.europeana.eu/en/rights/terms-of-use) / [DPLA](https://dp.la/about/terms-conditions) | マニフェスト、資料メタデータと画像権利分離、横断プロファイル | 画像配信元消失、所蔵元IDや権利の維持 |
| [NDL](https://ndlsearch.ndl.go.jp/help/api) / [れきおん](https://ndlsearch.ndl.go.jp/rnavi/avmaterials/rekion) | OAI-PMH、国書誌、盤と音源公開条件の分離 | 現代地下音楽の網羅性やプロバイダ条件 |
| [LOCKSS](https://www.lockss.org/use-lockss/how-lockss-works) / [CLOCKSS](https://clockss.org/faq/) | 独立ノードの相互照合・修復、保存と公開を分離 | 人員/組織/費用/引継ぎ合意が必要 |
| [IPFS](https://docs.ipfs.tech/concepts/how-ipfs-works) | CIDによる内容照合と複数の保持者 | CIDは保存保証でも撤回保証でもない |
| [Discogs](https://www.discogs.com/data) | CC0月次XMLダンプ | 配布サイトアクセス資格、画像と市場情報等は別 |
| [QZAP](https://archive.qzap.org/) | 当事者がZINEを選び、目録・閲覧を管理 | 公開閲覧≠包括再配布、収録範囲の共同体による決定 |

## Anna's Archive：出来事を区別
Spotify由来の大量データ取得の公表は2025-12-20。2026-01-02に大手レコード会社とSpotifyによる訴訟および緊急命令が始まり、01-20に仮差止、同年04-14に約3億2220万米ドルの欠席判決が報じられた。2026-12-16に運営側がサーバーへのアクセス喪失を公表し、17日に検索停止と継続困難が報じられた。Spotifyの件が訴訟や.org停止に結び付いた事実と、12月のサーバー喪失の直接原因の特定は別。訴状の8600万音楽ファイル・2億5600万トラック分のメタデータは当事者側が述べた数字であり、独立実測値と見なさない。欠席判決は双方が本案で争った裁判ではない。永続閉鎖、全ドメイン停止、主体によるサーバー差押えの直接原因は独立に確認できない。
一次・報道：[CourtListener訴訟](https://www.courtlistener.com/docket/72161605/atlantic-recording-corporation-v-annas-archive/)、[2026-01-20仮差止](https://www.courtlistener.com/docket/72161605/17/atlantic-recording-corporation-v-annas-archive)、[2026-12-17業界報道](https://www.musicbusinessworldwide.com/annas-archive-sued-by-spotify-and-the-majors-over-86m-track-scrape-says-it-is-locked-out-of-its-servers-this-will-likely-be-the-end/)、[2026年欠席判決報道](https://www.musicbusinessworldwide.com/spotify-and-record-labels-win-322m-default-judgment-against-pirate-site-annas-archive/)。
[Shadow Libraries](https://direct.mit.edu/books/oa-edited-volume/3600/Shadow-LibrariesAccess-to-Knowledge-in-Global) (2018)はアクセス格差の研究。著作権で保護された媒体の無許諾配布を行うための手段とは切り分け、一般公開可能な目録・保存・移管の原則のみ比較する。

## 音盤発掘室に移植するデータモデル
archive_record（資料個体と所在）、work/recording/release/event（作品、演奏録音、頒布版、公演）、claim（誰が何をいつ行ったとの主張）、evidence（ソースURL・具体的箇所・観測日時・派生元）、decision（採否・係争・撤回・理由）、external_ref（外部ID/URL）、asset（保存許諾とハッシュ）を区別。予告フライヤーと出演事実、同一録音と同曲、V/Aに載る2組と共演を混同しない。外部IDの一致だけでも対象型を確認する。元表記とかな/ローマ字を保持し、正規化は検索用にのみ適用。統合判定は後から撤回可能にする。典拠が複数あっても同じ元記事の転載なら独立した証拠の多数とみなさない。非公開の電話・住所、実名推測を公表しない。

## 実装の順序（提案。コード監査は別途必要）
1. **可搬な公開正本**：既存のCSV/JSONやbuild.pyを尊重。全レコードに出典・型・ライセンス/公開根拠を付け、独立した永続IDを維持。可搬性検証が通ればSQLite/JSONL等を選択。公開コードとCC0などのデータライセンスを別表示。
2. **完全版と差分**：schema_version、版番号、連番差分、削除通知、SHA-256 manifest、全量からの再構築コード。差分欠番時は全量へ。HTML/検索インデックスは派生物。非公開素材は配布対象に入れない。許諾済み資料の引渡し形式としてBagIt RFC8493、許諾済みウェブ捕捉にWARCが候補。
3. **独立保存と復旧**：別管理主体の公開ミラー、必要に応じて保存受託者、オフラインコピー。保存と公開の権利、契約条件、変更/削除申立て、運営者交代、廃止後の移管を記す。オフラインビルドとホスト移転の演習を実施。
4. **発見可能性**：個別永続URL、sitemap、Atom/RSS、公開JSON、二次利用ライセンス、クロール可能な静的ページ。必要になったらOAI-PMH、IIIF、ActivityPub、Webmentionを導入。Webmentionは審査前の典拠ではない。引用・言及の関係も第一級データ。
5. **共同編集**：ソース・編集者の提案・レビュー・採否理由を分離。異議、誤統合、権利変更、リンク切れ、公開撤回を別イベントに。履歴中の非公開情報の再混入を防ぐ。

## 166件と旧13074行の扱い
それぞれ項目種別が違うので、166/13074を回復率として扱わない。旧動画行は由来監査対象。収集時の契約・権利、手編集値とAPI値、表示用の元テキスト、単純参照リンクを列ごとに分類してから公開可能な情報だけ再利用。他ソースの許諾資料やMusicBrainz/NDL/IA等で確認して、書誌・名義・版・収録曲・イベント・ジンの導線を段階的に増やす。同名・同曲別演奏・同日別会場・再発・取消公演を検証する。探索を復活させる基準は、動画数ではなく、外部サイトが消えても誰から何へ辿れるか。
検証課題案：別名義、同名異人、V/A、年代不詳、地方会場、リンク切れなど60問。Top10到達率、誤統合、典拠到達率、リンク独立性、CSV/JSON全量からのオフライン復元、差分欠番と削除・撤回を測る。現行数値・達成率は未測定であり、調査で実装を変更していない。

## 概念・ライセンスの注意
FOSSコードでも媒体・画像・第三者DBに同じライセンスは及ばない。SHA-256は内容同一性であり資料の真実性ではない。公開済みコピーは完全回収できない。裁判所の命令、権利者申立て、プラットフォーム規約、倫理、編集判断は異なる。目録に登場しない小規模・非英語圏の名義は不在とは見なさず、自前のIDと目録を許す。

主要参照論文：[コミュニティ・アーカイブと不可視化](https://american-archivist.kglmeridian.com/view/journals/aarc/79/1/article-p56.xml)、[CARE原則](https://datascience.codata.org/articles/10.5334/dsj-2020-043)。

本ノートは先行研究であり、現在のGitHub主ブランチ・Codex未pushローカルコミット・本番デプロイの状態を独立検証したものではない。