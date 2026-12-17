# 研究ノート 02 — 収集・保存・静的公開の規約と技術監査

2026-12-18。監査対象 main のコミット [83ee565](https://github.com/mfiurotofu/onban-hakkutsu/commit/83ee565d2bf538671e172014a7f70548b65dbcfc)。Parallel Research ID: resp_98bc2891-b1a8-4171-9700-0b2a40dad39a（completed）。[研究ノート01](01-provenance-and-reconciliation.md)の続編。

## 要旨

GitHubの固定コミットのコード、八つのworkflow、CSVの列と一部の実データ、主要ファイルの直近のコミット履歴、Actionsの実行・ステップ・成果物のメタデータを確認した。外部規約はParallelで公式資料を調べた。実際のサービス収集、認証、公開サーバーへのアクセス、設定変更はしていない。**構文検査の成功と規約への適合は別々に判定する。**

緊急度の高い点は (1) Bandcampの自動取得が毎時ジョブに入っていること、(2) Discogs APIのデータを期限判定なしでGitとHTML/JSONへ流していること、(3) YouTube APIの新着取得と既存データの鮮度・削除管理が分離されていないこと。利用資格の確認が必要なサービスは、新規利用を増やさず対象から外す。これは研究・監査結果であり、サイトを変更する指示や法的判断の確定ではない。

## 1. データが外へ出る場所

| 経路 | 確認したこと |
|---|---|
| Git | 毎時の三収集jobは検証後にmainへpushする構成。CSVを追記・マージしてGit管理するため、現在の行を消しても旧コミットが残る。 |
| HTML | [build.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/build.py) の catalog() がCSVと派生索引を組み立て、末尾でJSONを template.html に埋め込む。一部を画面で非表示にしても埋込JSONには残る。 |
| 配布JSON | [export_catalog.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/export_catalog.py) は catalog() をそのまま使い、地図データ land だけ除いて出力。表示可否と一括再配布可否の分離は確認できない。実際のJSONの配布有無は未確認。 |
| ローカル・Actionsキャッシュ | [.gitignore](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.gitignore) は .weekly、.ext-cache、.web-cache 等を除外。[ext_match.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/ext_match.py) 126–151行付近はキャッシュ存在時に応答を再利用するが、共通の期限管理は見当たらない。日別・週別ディレクトリはあるものの旧ファイル消去や失効判定とは別。Actionsは一部を復元・保存する。 |
| Actions成果物 | エラー時にもアップロードする経路がある。週次は21日設定、その他の実測例は約90日。下記参照。 |
| 外部配信 | index.htmlはGit対象外。リポジトリ内に明示的なCloudflare Pages配信workflowは見当たらなかった。公開版のビルド対象・キャッシュ期限・以前のデプロイの保持は管理画面未確認。 |
| ブラウザ通信 | [record.js](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/record.js) artworkOptions/renderRecordArt は描画時に外部画像URLを設定する。YouTube投稿サムネイル、IA資料画像、Cover Art Archiveなど。リンクに no-referrer 等を付ける処理はあるが、描画時の画像通信が利用者の操作前に起こり得る。実機の通信ログは未確認。 |

[check.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/check.py) はPython unittest・HTML生成・NodeのUIテストを行う。[build.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/build.py) は主キー、参照先、URL、日付形式、候補と確定の整合などを検査するが、checked_at の形式が正しいことは期限内であることの証明ではない。権利別の公開フィルターは確認できなかった。

## 2. スケジュールと実行実績

| Workflow | 設定 | 保存先 |
|---|---|---|
| [.github/workflows/enrich-relations.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/enrich-relations.yml) | 毎時28分 UTC、手動、main | Discogs・MB・外部リンク・Bandcamp由来の作業結果をCSV、状態JSON、キャッシュ、成果物へ |
| [.github/workflows/discover-channels.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/discover-channels.yml) | 毎時43分 UTC、手動、main | data/sources.csv、discovered_sources.csv、updates.csv と channel-discovery |
| [.github/workflows/expand-ia.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/expand-ia.yml) | 毎時13分 UTC、手動、main | archive_imports.csv、ia_scan_state.json と ia-expansion |
| [.github/workflows/weekly.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/weekly.yml) | 日曜20:17 UTC（月曜05:17 JST）、手動等 | .weekly、プレビューHTML、週報、追加CSV。contents: readでmainにはpushしない |
| [.github/workflows/audit-links.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/audit-links.yml) | 月曜18:23 UTC、手動 | link_checks.csv（応答の観測）。リンク切れで元資料を削除しない |
| [.github/workflows/verify-links.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/verify-links.yml) | 手動 | MBのURL関係を外部リンクCSVへ |
| [.github/workflows/artist-match.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/artist-match.yml) | 手動・特定branchの該当workflow変更 | MBの公開JSON dumpをダウンロードし候補CSVとsource.txtを成果物へ |
| [.github/workflows/catalog-check.yml](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/.github/workflows/catalog-check.yml) | mainの対象ファイルpush、手動 | オフライン検査のみ |

[実行一覧](https://github.com/mfiurotofu/onban-hakkutsu/actions)とジョブのステップを確認。2026-12-17 UTCの [関係収集成功例](https://github.com/mfiurotofu/onban-hakkutsu/actions/runs/50047003797)、[IA成功例](https://github.com/mfiurotofu/onban-hakkutsu/actions/runs/50045731057)、[チャンネル発見成功例](https://github.com/mfiurotofu/onban-hakkutsu/actions/runs/50045718293) は成功状態だった。ただし資格・トークン・取得件数はステップ成功だけから断定しない。

最新の取得可能な実行履歴では [関係収集](https://github.com/mfiurotofu/onban-hakkutsu/actions/runs/50076378061)、[チャンネル発見](https://github.com/mfiurotofu/onban-hakkutsu/actions/runs/50066998582)、[IA拡張](https://github.com/mfiurotofu/onban-hakkutsu/actions/runs/50057585455) がいずれも検証ステップで失敗し、pushがスキップされ、artifact uploadは成功した。失敗原因はログ本文を読んでいないため確定しない。収集ステップの成功はスキップを含み得るので実リクエストの発生までは保証しない。

| 実在する成果物 | 作成 UTC | 期限 UTC |
|---|---|---|
| relation-enrichment #17126587624 | 2026-12-17 | 2027-03-17 |
| channel-discovery #17124040004 | 2026-12-17 | 2027-03-17 |
| ia-expansion #17119131854 | 2026-12-17 | 2027-03-17 |
| onban-weekly #16897015994 | 2026-12-15 | 2027-01-05 |

取得時に11件、上記は標本。ZIPの実ファイルは取得していない。成果物に何が含まれるかはworkflowのpath指定からの判断で、全ファイルの実測やアクセス権調査ではない。最新の成功した収集でもコミットに変更があったとは限らない。

## 3. 提供元別の監査

### A. Bandcamp — 年齢と収集方式

[公式利用規約](https://bandcamp.com/terms_of_use) と [Acceptable Use方針](https://get.bandcamp.help/hc/en-us/articles/21169764015255-Bandcamp-s-Acceptable-Use-and-Moderation-policy) は18歳未満の利用を禁止し、自動スクレイピング等も禁止していることを確認した。公開ページや構造化メタデータが存在することは収集の許諾ではない。

**コードで確認:** 毎時のenrichに [discover_album_sources.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/discover_album_sources.py)（公開ページを取得して盤情報を登録）、[reconcile_works.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/reconcile_works.py)（曲順照合と名義・関係等への反映）、[collect_credits.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/collect_credits.py)、[match_discogs_works.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/match_discogs_works.py) が含まれる。[web_collect.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/web_collect.py) にもローカル実行用の取得処理がある。link_audit.py の対象ホストにも含まれる。取得結果は .ext-cache や .web-cache、web_items.csv、および照合後の関連CSVと成果物へ流れ得る。監査時点でweb_items.csvには1行のBandcamp由来の登録が存在したが、その行の取得方法と許諾は未確認。

**判断:** この年齢制限下での利用・自動取得を停止し、当該サービスを収集対象から外すことを最優先に提案する。ページ参照・自動リンクチェックも含めて適用範囲を評価し、除外する。資格や取得許諾を回避・代替する方法は提案しない。既存資料の利用条件・由来を確認し、対象データの非公開化・削除の必要性を別途判断する。今回は何も停止していない。

### B. Discogs — API契約とCC0

[API Terms of Use](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use) はCC0に分類する書誌と制限データ（ユーザー、画像、マーケット等）を区別している。APIの表示内容には本体より6時間を超えて古い情報を表示できない条件とキャッシュの必要期間制限、所定の出典表示・リンク、非提携表示がある。6時間は単純な「取得後6時間以内なら常に可」という意味ではない。API利用規約とデータ自体のライセンス適用関係には解釈の余地がある。[公式ダンプ](https://data.discogs.com/?prefix=data%2F) のCC0表示も別の提供経路についての情報であり、既存のAPIキャッシュの許諾を証明しない。

**利用資格:** API規約は契約可能な最低年齢を条件とし、米国では18歳以上と明記。日本での具体的適用は法的な確認が要る。資格未確認のAPI利用は停止・対象外とする。トークンの所有者や個別許諾は調べていない。

**コード・履歴で確認:** [discover_discogs.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/discover_discogs.py) 38–78行付近でAPIから盤・クレジット・曲目を取り込み、既存行と新規行をマージしdiscogs_catalog.csv等を書き戻す。変更された値は旧行が残る可能性がある。checked_atは日付で、時単位の鮮度検証は未確認。[collect_credits.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/collect_credits.py) は別のクレジットCSVへの経路。実データの三表は非空で、[17dac9f](https://github.com/mfiurotofu/onban-hakkutsu/commit/17dac9f) と [e309102](https://github.com/mfiurotofu/onban-hakkutsu/commit/e309102) がdiscogs_credits.csvに関わる履歴として確認できた。素材の一部はreconcile_identities.py、discover_channels.py等へ派生する。build.pyはdiscogs_catalog、discogs_creditsを公開辞書へ含める。[research.js](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/research.js) 460–496行付近では盤情報とクレジットに関連リンクを表示するが、確認日と規定の帰属文言を一貫して表示する処理は確認できない。

observation表のowners値は取得方法が不明。CC0書誌と同じ扱いにはできない。source_credits.csvとdiscogs_work_matches.csvは監査時点でヘッダーのみだった。discogs_tracks.csvの読込経路は照合用コードでは確認したが、build.pyの直接埋込対象とは確認していない。

**判断:** 資格・契約・データ由来の確認まではAPI利用と新規の恒久取り込みを対象外とする。既存値・派生物の公開可否と必要な措置を個別記録する。データの古さと実際のDiscogs側変更時刻を比較していないので、個々の行について規約違反確定とはしない。

### C. YouTube — 30日と実際の更新

[YouTube API利用規約 §3.2](https://developers.google.com/youtube/terms/api-services-terms-of-service)、[Google APIs契約 §1](https://developers.google.com/terms)、[Developer Policies III.E](https://developers.google.com/youtube/terms/developer-policies) を確認。法的に拘束される契約を結べる年齢がAPI利用の条件。数値による全世界一律の18歳規定とは区別し、資格未確認のAPI利用は対象外とする。通常の非承認APIデータは必要な期間だけ保持し、最長30暦日で更新または削除する。承認済み分析や統計には限定例外があるが、このコードがそれに該当する根拠は確認できない。終了・停止時の削除義務も別途ある。視聴覚コンテンツ保存・スクレイピングは禁止事項がある。RSSの取得後の保存・再配布条件とAPI Dataとの関係は未確認。RSSをAPI規約の回避に利用する提案はしない。

**コードで確認:** [sync.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/sync.py) 39–61行はAPIキー有無で取得経路が分かれ、APIではplaylistItemsのsnippetを利用。82–115行は既知IDの再照合をせず、初見かつ取得時点で非公開・削除と表示されない項目を新規保存。既存タイトル訂正・公開状態の変更・削除を反映する処理はこの経路にない。週次workflowは累積の更新CSV・候補・HTMLをActionsキャッシュ/成果物へ格納。[discover_channels.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/discover_channels.py) 89–123・154–191行は検索・チャンネルと動画メタデータで新規候補を抽出し、登録チャンネルと投稿をmainに追記する構成。現行discovered_sources.csvはヘッダーのみであり、成功実行も新規登録件数を証明しない。

search.pyのraw_posts/indexではvideos.csv、titles.csv、expansion.csv、updates.csvを統合する。updatesにはタイトルと公開日時、expansionには時間長等が存在。build.pyはタイトル等とviewsの日付付き値をHTML/JSONに埋める。views-2026-12-15.csvが[9f9b9e1](https://github.com/mfiurotofu/onban-hakkutsu/commit/9f9b9e1)で管理され始めた履歴を確認した。READMEは一覧から取得した値・概数ありと説明する。API由来と断定できない。API/RSS/画面由来が混在し得るが、行の取得種別と時刻を示す十分な列を確認できなかった。2026-12-18現在、当該観測値自体が30日超と断定はできない。

**判断:** API利用資格と各取得経路の条件が確認されるまで新規収集を対象外とし、既存データの取得由来・期限・削除対象を棚卸しする。自動取得による動画/音声本体の保存は今回確認した経路では見当たらない。公開フィード、埋込、公式動画リンクは互いに異なる適用条件を持つ（[Required Minimum Functionality](https://developers.google.com/youtube/terms/required-minimum-functionality)）。公開サイトのブラウザ通信も別途検品する。

### D. MusicBrainz・Wikidata

[MusicBrainzのライセンス](https://musicbrainz.org/doc/MusicBrainz_Database)、[APIの案内](https://musicbrainz.org/doc/MusicBrainz_API)、[ダンプ条件](https://metabrainz.org/datasets/postgres-dumps)。コアCC0、補足（注釈・タグ・評価等）はCC BY-NC-SA 3.0。APIは非商用無料、商用別条件・原則1秒1回・識別可能なUser-Agent。今回の公式資料で一般的な最低年齢条項は確認できなかった。無条件の利用資格確認とは異なる。

**コードで確認:** [enrich_relations.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/enrich_relations.py)、[reconcile_identities.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/reconcile_identities.py)、[verify_links.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/verify_links.py)、reconcile_works.pyはAPIから作品グループ・外部ID・関係とクレジットを派生。mb_graph.csv、identity_evidence.csv等へ保存。artist-match.ymlは公式dumpを候補照合に使い、matches.csvとsource.txtを成果物へ。ext_match.pyは1.05秒の最小間隔・識別用User-Agentと403/429/503時に停止する処理を持つ。ただし別プロセス・同時ジョブを通した実効レートは未測定。APIが返す全フィールドをCC0と扱わない。

[Wikidata Data access](https://www.wikidata.org/wiki/Special:MyLanguage/Wikidata:Data_access) は構造化データのCC0を明記。[Wikimedia API利用指針](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_API_Usage_Guidelines/en) の負荷や識別規定は別。ext_match.py、place_refs.pyに候補収集、review_promote.pyに審査後の差分出力がある。データライセンスと関連画像・外部リンク先の権利を混同しない。

**判断:** 再配布条件が確認できるコアの書誌や構造化データは独立した目録に向く。取得経路とフィールド別の条件の記録が必要。サービスの利用資格を別途確認し、未確認の条件に依存しない独自の目録編集を進める。

### E. Internet Archive

[利用条件](https://archive.org/about/terms)、[権利ヘルプ](https://help.archive.org/help/rights)、[自動アクセス案内](https://archive.org/developers/bots.html) を参照。アイテムの権利状態をIAが包括的に保証するものではない。個票のメタデータ、投稿者のライセンス表示、コンテンツ自体の再配布条件は別々。一般の最低年齢条項・全項目の保存期限・再配布許可は本調査で確定できなかった。

**コードで確認:** [ia_expand.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/ia_expand.py) は公開検索から識別子・題名・種類・creator・集合・日付・会場・subject・ライセンスURL等を取得し、discovered_atと未精査の注記を付けて archive_imports.csv に追記。既知IDを更新対象とする処理は見当たらない。[sync.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/sync.py) の週次候補は別経路で週報へ、[ia_collect.py](https://github.com/mfiurotofu/onban-hakkutsu/blob/83ee565d2bf538671e172014a7f70548b65dbcfc/ia_collect.py) はローカル審査候補。search.pyが公開目録へ読み込み、build.pyの ia 配列へ渡す。収録音声そのものの保存経路は未確認（対象コードでは見当たらない）。IA画像を読込む経路はある。archive_imports.csvについて [b1ba572](https://github.com/mfiurotofu/onban-hakkutsu/commit/b1ba572) という自動更新履歴が存在する。

**判断:** 投稿者のライセンス記載を許諾確認済みと読み替えない。第三者保存物の削除・非公開化、権利申立て、メタデータの来歴の扱いを定める必要がある。公開書誌と素材を区別する。

### F. SoundCloud・その他

[SoundCloud利用規約](https://soundcloud.com/terms-of-use)、[API Terms](https://developers.soundcloud.com/docs/api/terms-of-use)、[Public APIs案内](https://help.soundcloud.com/hc/en-us/articles/115003446727-SoundCloud-Public-APIs) では地域別年齢例外があり、18歳未満一律禁止とは確認できない。API登録・許諾条件、ユーザーのアクセス制限、無断スクレイピングや保存の禁止を別途確認する。

web_collect.pyにローカルのSoundCloud取得処理がある。公式に登録した資格情報以外への依存が可能なコード経路も確認した。これは利用許諾・セキュリティ上の監査論点であり、無断取得の仕組みを解説・修正して稼働させることは行わない。許諾未確認の自動取得経路の対象外化を推奨する。毎時のworkflowにはこのローカル処理のSoundCloud分岐を明示的に実行する行は見当たらず、実際の利用歴・取得量・資格は未確認。

ext_match.pyにはDeezer、Apple/iTunes、VIAF、Open Library、NDL、Spotify、Last.fm、Nominatim、GeoNames用の候補取得処理がある。place_refs.pyにも外部地理照合がある。これらの個別規約・資格・実行履歴は今回のParallelの比較対象外で、稼働・適合は未確認。その他の外部参照先と画像提供元も同様。候補生成用のコードが存在することと、実際に動いたことを混同しない。

## 4. 改善案（優先順位の提案）

| 優先 | 対象 | 確認・提案 |
|---|---|---|
| 高 | 利用資格・許諾 | 年齢や契約資格を満たさない、または許諾が未確認の収集経路を対象外にする。Bandcamp等の自動取得・リンク確認を含む。認証情報の借用や制限回避をしない。 |
| 高 | データ由来 | 現行CSVと派生先について source/provider、取得経路、取得時刻の精度、確認日、条件の根拠と版、恒久保存・公開表示・一括配布の各可否および期限、撤回状態を項目単位で整理する。由来不明を承認済みと扱わない。 |
| 高 | 公開経路 | 条件外の項目がGit入力、HTML埋込、JSON書出し、検索索引、週報、キャッシュ、Actions成果物に出ないか検査する。これまでの公開・履歴の範囲も確認する。 |
| 中 | 撤回・失効 | 一時的な通信障害と明示的撤回・削除を分け、期限・権利に問題がある情報の公開を止める。旧成果物の復元・差し戻しで復活させない。 |
| 中 | FOSSと独立性 | 編集者自身の書誌・説明、条件が明確なオープンデータ、許諾済み素材が単独で閲覧できる設計。再配布可否を出典ごとに判定し、外部サービスの状態を必須依存にしない。 |
| 中 | 閲覧者のプライバシー | 外部画像取得を含む第三者通信を調査し、公開条件と意図しない通信を点検する。 |
| 中 | 運用記録 | 標準検査のほか、期限切れ・取得失敗・撤回・公開不可・配布不可の架空標本で、適切な除外と表示が行われるかを検証する。 |
 
**履歴について:** Gitの過去コミット、公開fork、別ブランチ、Actionsキャッシュ・成果物、配信ホストの旧デプロイを調査対象として区別する。履歴書き換え、データ削除、外部公開停止は不可逆な影響もあるため、影響範囲と必要性を確認してから別途判断する。この監査では実施していない。

## 5. 残る確認事項

- API契約主体の資格、個別の許諾・承認、実際のキーの有無、クォータは未確認。資格確認のため個人情報や秘密鍵を収集する必要はない。
- Discogsの各行の取得経路と本体更新時刻、YouTube各行の由来と最後の実取得日時、Bandcamp/SoundCloudの既存行の由来、IA項目別の許可、MBのフィールド別分類は未確認。
- 厳密な全件履歴・全ブランチ・fork・キャッシュ・Actions ZIP・ログ・配信設定の調査、実ブラウザ通信の計測は未実施。直近のジョブ失敗原因にも踏み込んでいない。
- 規約変更、個別契約、適用法によって判断が変わる。ここに記した各条項は調査時の公式資料に基づく一般情報で、個別の法的適合性の確定ではない。

**監査の境界:** 本ノートだけを追加し、アプリ、取得スクリプト、既存CSV、CI設定は変更しない。年齢制限や規約の回避方法は扱わない。研究成果は独立した文化資料の目録を維持し、利用できない収集経路を切り離すために用いる。
