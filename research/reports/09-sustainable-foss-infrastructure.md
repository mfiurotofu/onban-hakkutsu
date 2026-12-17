# 音盤発掘室 onban-hakkutsu 第九報 — 外部サービスが止まっても、音盤を発掘できるアーカイブへ

**最優先はホストの引っ越しではなく、保存・再配布できる資料と、外部サービスがある間だけ使える情報を分けること。** Python・CSV・静的HTMLは残す。まず、独自の解説、出典付きの書誌、許諾済み素材だけで閲覧・検索・再構築できる一式を作る。YouTubeの試聴、Bandcampの購入、Internet Archiveの資料への導線は、その上に載せる。GitHub ActionsとCloudflare Pagesは、同じ成果物を別の場所で公開できることを確認するまで維持してよい。

以下では、提示された構成を現状の前提とし、公式資料で確認した条件、運用の提案、実環境での未確認事項を分ける。

## 1. 収集先ごとの条件と採否

| 収集先 | 公式条件:保存・再配布・更新・削除・レート | 音盤発掘室での扱い |
|---|---|---|
| **YouTube Data API** | [開発者ポリシー III.E](https://developers.google.com/youtube/terms/developer-policies#e-handling-youtube-data-and-content)では、ユーザー認可を伴わないAPIデータの一時保存は必要最小限で、原則30暦日以内に更新または削除。認可なしで取得した統計は30日超保存不可。認可済みデータも原則30日で更新または削除だが、所定のAnalytics・Reporting・統計には再確認付きの例外がある。ユーザーデータを扱うクライアントでは、本人の削除請求やクライアント経由の認可撤回などに対し、該当データを速やかに、所定の場合は7暦日以内に削除する。[承認された追加指標の特例](https://developers.google.com/youtube/terms/derived-metrics-policy)は一般の書誌保存には使わない。[公式クォータ表](https://developers.google.com/youtube/data/determine_quota_cost)の既定値は `search.list` と `videos.insert` がそれぞれ100回/日、その他は合計10,000単位/日。実際の割当はプロジェクトで確認する。 | API由来のタイトル・説明・サムネイル・統計・応答を恒久CSV、公開エクスポート、保存用WARCに入れない。音声・映像は収集・再ホストせず、編集者が独立に確認した参照リンクを基本にする。残すAPI表示があれば出典表示と期限を持つ別領域に置き、更新不能なら表示ごと外す。 |
| **Discogs** | [API利用規約](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use)は、リリース名・曲目・識別子などのCC0データと、ユーザー・マーケットプレイス等の制限データを区別。制限データは第三者への移転・商用利用不可。APIコンテンツは本体より6時間を超えて古い場合に表示不可で、キャッシュもサービス提供に必要な期間を超えない。公開利用には規約所定の表示が必要。[開発者文書](https://www.discogs.com/developers)は毎分60リクエストを基本に例外を示すため、認証方式ごとの有効上限は応答ヘッダーで確認し、429時は停止する。一律の削除猶予は確認できていない。 | 恒久書誌にはAPIキャッシュでなく、[公式CC0月次ダンプ](https://www.discogs.com/data)の Release/Artist/Label/Master Release から必要列だけを採用。画像、価格、出品、ユーザー情報は公開データに入れない。APIを残すなら6時間ルールを守れる表示だけに絞り、表示条件を満たせなければ外す。 |
| **MusicBrainz** | [データライセンス](https://musicbrainz.org/doc/About/Data_License)はコアがCC0、補足がCC BY-NC-SA 3.0。補足は非営利・帰属表示・改変物の同一条件が前提。[API](https://musicbrainz.org/doc/MusicBrainz_API)は非商用利用が無料で、商用利用は別途条件を確認。[レート制限](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting)は原則1リクエスト/秒、連絡先を含む識別可能な `User-Agent` を使い、503なら減速する。[公式ダンプ](https://metabrainz.org/datasets/postgres-dumps)は週2回。CC0ダンプにAPIキャッシュのような一律の更新・削除期限は確認していない。 | 最初の基盤にはCC0のエンティティ別JSONLダンプを使い、MBIDで参照する。全DBが必要になったらPostgreSQL版を検討し、コアと補足を分ける。APIは少量の照合用。ジャケットや外部画像にMusicBrainzのデータライセンスを引き継がせない。 |
| **Internet Archive(IA)** | [公開API](https://archive.org/developers/index-apis.html)と[自動アクセス指針](https://archive.org/developers/bots.html)に従う。識別可能な `User-Agent`、少量・間隔を空けた取得、まとめ取得の優先、429と `Retry-After` の尊重が基本。[利用規約](https://archive.org/about/terms)・[権利案内](https://help.archive.org/help/rights)では、IAは個々の資料の権利状態を保証しない。全API共通の固定レートや保存・更新・削除期限、全項目の一括再配布許諾は確認できない。 | 識別子と資料へのリンクを基本とする。音源、スキャン、投稿者の説明文は別々に評価し、権利根拠を記録できたものだけ保存・公開する。削除・非公開化された資料を自動再公開しない。 |
| **Bandcamp** | [公式API](https://bandcamp.com/developer)は登録制で、レーベル・物販履行事業者向けのアカウント、売上、物販注文などが対象。公開カタログ用APIではない。[利用規約](https://bandcamp.com/terms_of_use)と[許容利用方針](https://get.bandcamp.help/en/articles/15263124-bandcamp-s-acceptable-use-and-moderation-policy)はスクレイピングやテキスト・データマイニングを禁止。公開カタログ収集について、保存・再配布・更新・削除・レートの許諾条件は確認できない。 | 自動取得は新設しない。アーティスト・レーベルの公式ページへの手動リンクと、自分で書いた紹介文を残す。販売・顧客情報、音源、画像、紹介文は取り込まない。個別許諾があれば対象と用途を台帳に記録する。 |

**国内資料と別名の補完。** [Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access)の構造化データはCC0。QID・異表記・他DB識別子の照合に使い、狭い問い合わせはWDQS、大量処理は[ダンプ](https://www.wikidata.org/wiki/Wikidata:Database_download)かそこから切り出したローカルデータを使う。[WDQSの制限](https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service/API)は可変なので、公開ページから直接問い合わせない。Wikidataが指す画像や外部資料は別条件。国内盤は[NDLサーチのAPI](https://ndlsearch.ndl.go.jp/help/api/specifications)で照合し、継続収集ならOAI-PMHを検討する。[利用条件](https://ndlsearch.ndl.go.jp/help/api)と[提供元一覧](https://ndlsearch.ndl.go.jp/help/api/provider)をデータセットごとに確認する。営利利用は提供元があらかじめ許諾している場合を除き原則申請が必要。広告収入も該当し得る。継続利用時の連絡協力、NDLサーチAPI利用の明記、提供元のクレジット条件に従い、並列アクセスは避ける。書誌が取れることと、デジタル化資料を再配布できることは別。

## 2. 権利はページ単位ではなく、出典と項目単位で持つ

**「メタデータ」は権利区分ではない。** 発売日や規格番号のような事実と、創作性のある紹介文・写真・ジャケット・歌詞・音源は分ける。事実でも、データベースの情報の選択や体系的構成に創作性があれば、データベースとして保護され得る。取得契約や個人情報の扱いも別に確認する。[日本の著作権法](https://laws.e-gov.go.jp/law/345AC0000000048)では、複製・公衆送信(21・23条)、データベース(12条の2)、実演家・レコード製作者の著作隣接権などを区別する。30条の4は非享受目的等の条件がある規定で、鑑賞用の公開を一律に許すものではない。32条の引用は公正な慣行と目的上正当な範囲が必要で、48条の出所明示も確認する。クレジットだけで転載は適法にならない。非営利の個人サイトだからといって、図書館等に関する31条の適用も前提にしない。

- **台帳を先に作る。** `sources.csv` に提供元、取得経路(手入力/ダンプ/API/許諾)、規約URL・確認日・版を置く。`assertions.csv` に内部ID、項目、値、出典ID、外部ID、確認日を置き、素材はファイル単位で管理する。それぞれに `保存可否 / 公開表示可否 / 一括再配布可否 / 期限 / 帰属表示 / 要削除状態` を持たせる。同じ発売年に複数説があれば出典を残し、採用理由を記す。版違い・再発盤は自動で統合しない。
- **公開判定は許可リスト方式。** 未判定はリンクのみ、または非公開。一時データは公開用Git・配布ZIP・通常バックアップの外。期限と削除はDBだけでなく、生成HTML、検索索引、フィード、公開成果物、CDNキャッシュ、復元経路にも反映する。既出のGit履歴・公開ミラーは、元を消しても第三者のコピーまで回収できない。削除台帳には再混入防止に必要な最小限の情報だけを残す。
- **ライセンスは別々に。** 自作コードは保守のしやすさを優先してMIT、再配布された改変も同じ条件で公開してほしければGPL-3.0-or-laterを候補に。自身が権利を持つ解説はCC BY 4.0、公開可能で自身が提供条件を決められる構造化データはCC0を候補にする。第三者素材と外部データは元条件のまま。トップの `LICENSE` だけで一括処理せず、データセット別の条件、クレジット、除外範囲を配布物にも同梱する。
- **アカウント不要を既定に。** 外部埋め込みと第三者計測は初回表示で読み込まない。試聴は外部リンク、または明示操作後の読み込みにする。投稿者ID、購入履歴、個人連絡先は集めない。訂正・削除窓口を設け、受信メールとアクセスログは利用目的・閲覧者・保持期間を決める。公開クレジットでも他情報との照合で個人を識別し得るため、[個人情報保護委員会のガイドライン](https://www.ppc.go.jp/personalinfo/legal/guidelines_tsusoku)に沿って必要性を判断する。

## 3. 閲覧・検索・配信は、外部APIを通さない

**`収集 → 出典別の作業領域 → 検品・権利判定 → 公開用スナップショット → 静的生成 → 配信`** とする。収集はソースごとに別ジョブ・別秘密情報・別スケジュール。タイムアウト、再試行上限、待機時間、取得件数上限、重複排除、途中再開位置をソース別に設定する。429・503・スキーマ変更はそのソースだけ停止し、前回の検品済みデータを使う。ただし**保持期限切れ・明示的な削除・非公開化が確認された情報は前回成功版からも除外**する。一時的な通信失敗と削除を区別し、どちらも全件削除や全館停止に波及させない。公開ビルドには収集用資格情報を渡さず、検品済み成果物だけを一括で切り替える。

| 検索候補 | 日本語と運用の判断 |
|---|---|
| **Pagefindの拡張版を第一候補** | [多言語仕様](https://pagefind.app/docs/multilingual/)では `lang="ja"` を検出し、日本語の空白なしテキストを分割する。言語ごとの索引なので、日英併記やページ言語をまたぐ検索は実データで検品する。索引を静的成果物に同梱でき、検索サーバーは不要。 |
| **SQLite FTS5は編集・ローカル検品向け** | [FTS5の `trigram`](https://sqlite.org/fts5.html#the_trigram_tokenizer)で部分一致を試す。日本語の形態素解析ではなく、1〜2文字の盤名や人名は `MATCH` 任せにせず、正規化済みの別名・完全一致・前方一致を併用する。公開側にDBサーバーを増やす必要はない。 |
| **Meilisearchは静的検索で不足したとき** | [言語仕様](https://www.meilisearch.com/docs/resources/help/language)に日本語のLinderaによる分割がある。大量データ、絞り込み、検索順位に明確な改善があり、常時稼働・更新・障害対応を引き受けられる場合だけ導入する。索引は公開用データから作り直せるものとし、正本にしない。 |

**楽しさは自前の導線で作る。** 「今週の発掘」「このレーベルを掘る」「同じ演奏者の別盤」「再発とオリジナルの違い」を静的ページにする。読み仮名、旧字体、英字表記、全半角・ハイフン違いを別名として補うが、表示には原表記を残す。JavaScriptなしでも年代・レーベル・地域から辿れる一覧を用意し、画像が使えない盤にも、音の聴きどころと購入・試聴先を添える。権利表示は各ページの出典欄にまとめ、本文を邪魔しない。

**購読と発見は静的で足りる。** まず [Atom](https://www.rfc-editor.org/rfc/rfc4287) または [RSS 2.0](https://www.rssboard.org/rss-specification) のどちらか一つを生成し、恒久IDを保って新着・主要な訂正を配信する。[Sitemaps](https://www.sitemaps.org/protocol.html)には公開正規URLだけを載せ、`lastmod` はビルド時刻でなく実際の更新日とする。[ActivityPub](https://www.w3.org/TR/activitypub/)はフォローや連合配信が必要になってから。受信・配送、鍵管理、スパム、削除通知への対応を増やすため、第九報の必須要件にはしない。まずは既存の連合アカウントから新着を紹介すればよい。

## 4. 配信先の交換と、保存・復元を別に設計する

- **配信先。** `dist/` はPythonのビルドコマンド一つで生成し、CI固有の処理はその呼び出しとアップロードだけにする。独自ドメインと内部IDベースのURLを維持し、旧URL対応表とDNS手順をリポジトリに置く。[Codeberg Pages](https://docs.codeberg.org/codeberg-pages/)は独自ドメイン対応の候補。[Forgejo Actions](https://forgejo.org/docs/latest/user/actions/overview/)には利用可能なランナーが必要なので、Codebergの利用条件・容量とあわせて先に確認する。コードだけ先にミラーしてもよい。もう一つの検証先は[Caddyの静的ファイル配信](https://caddyserver.com/docs/caddyfile/directives/file_server)など。非公開の素材庫や大きなダンプをGitに置かない。
- **費用。** [GitHubの公開リポジトリの標準ランナー](https://docs.github.com/en/billing/concepts/product-billing/github-actions)は無料だが、大型ランナーは別。[Cloudflare Pagesの無料枠](https://developers.cloudflare.com/pages/platform/limits)は同時1ビルド・月500ビルド、ビルドは20分でタイムアウトする。実費はドメイン、保存・転送、予備ホスト、必要ならランナー。自営ではさらにOS更新、TLS・監視、障害と復元の作業時間がかかる。初期は管理型の静的ホスト+独立したバックアップを推奨。月次で「支出/保存容量/転送量/ビルド時間/手作業時間」を記録し、枠に収まるかだけでなく担当者が継続できるかで決める。
- **保存。** [WARC(ISO 28500)](https://www.iso.org/standard/68004.html)は自サイトや保存許諾済みのWeb応答を記録する用途。[BagIt(RFC 8493)](https://www.rfc-editor.org/rfc/rfc8493)はコード、公開可能な入力、生成済みHTML・索引、スキーマ、ライセンス、復元手順をチェックサム付きで搬送・検証する用途。どちらも保存許諾の代わりにはならない。WARCに認証ヘッダー・Cookie・期限付き応答を残さない。
- **復元。** 作業用、別媒体、別拠点の3コピーを出発点にし、少なくとも1コピーを日常の書き込み権限から分離する。暗号化バックアップと復旧鍵は別管理。[resticの復元手順](https://restic.readthedocs.io/en/latest/050_restore.html)に沿って空のディレクトリに戻し、BagItの検証後に削除台帳を適用してから配信する。ビルド依存の版固定だけでは将来の再構築は保証できないので、再配布可能な依存物または検証済みの実行環境も保存する。生成済みサイトを直接復元する経路と、入力から再生成する経路の両方を試す。

## 5. 移行順と合格条件

| 優先 | やること | 合格条件(提案) |
|---|---|---|
| **P0:棚卸しと新規混入の停止** | CSV列、素材、Git履歴、CIログ・成果物、現行HTML、キャッシュ、バックアップを出典別に調べる。Bandcampの自動取得や、期限管理なしの制限付き取得があれば停止。 | 公開対象の全項目に出典と公開根拠がある。不明は公開対象から除外。期限切れ・削除のテスト用レコードがHTML・索引・フィード・配布物に出ず、旧スナップショットからも再公開されない。 |
| **P1:APIなしで発掘できる版を作る** | 自作データ+MusicBrainzコアを先に固定。Discogsダンプ、Wikidata、NDLは必要なものから足す。Pagefind、静的一覧、フィード、Sitemapを生成。 | 外部通信とAPIキーを遮断して、持ち出した一式から再ビルドできる。ローカルHTTPで詳細・一覧・検索が動き、初回表示に第三者通信がない。原表記、かな、英字、短い盤名、規格番号、再発・同名異盤を含む正解付き検索例で、期待する盤に辿れる。 |
| **P2:別ホストでの配信・復元を実証** | コードをミラーし、同じ `dist/` を第二の配信先に載せる。バックアップから別環境に復元してから本番切替を判断。 | URL、リダイレクト、404、主要リンク、検索索引、フィードが一致。ハッシュ検証とロールバックに成功。各ソースの429、503、壊れた応答を模擬しても他ソースと閲覧に波及しない。四半期ごとに復元を演習し、暫定目標として「失ってよい編集は24時間分以内、公開再開は1営業日以内」を測定する。 |
| **P3:実測で不足した機能だけ追加** | 常設検索サーバー、Forgejoの自営、ActivityPubなどを再評価。 | 利用者にとって何が改善するか、月額・保守時間、担当不在時の代替手順、停止しても残る機能が明確。満たさなければ導入しない。 |

**現状未確認。** 実際のCSV列とその由来、APIの認証方式・クォータ・取得量・保持期間、YouTubeのOAuthや特例承認の有無、Discogsの認証別上限、IA・Bandcampへのアクセスが手動か自動か、素材の許諾、Git履歴・キャッシュ・バックアップへの残存、NDLの利用目的と提供元条件、ドメイン・DNSの管理権限、実コスト、現行の検索品質と復元実績は確認していない。**最初の成果物は移行先の契約ではなく、「公開データの出典台帳」と「外部通信なしで立ち上がる検品済みサイト一式」**とする。

## 参照資料
- [YouTube API Services - Developer Policies  |  Google for Developers](https://developers.google.com/youtube/terms/developer-policies)
- [Additional policies for derived metrics and data storage  |  YouTube  |  Google for Developers](https://developers.google.com/youtube/terms/derived-metrics-policy)
- [Quota Calculator  |  YouTube Data API  |  Google for Developers](https://developers.google.com/youtube/data/determine_quota_cost)
- [API Terms of Use - Discogs Support](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use)
- [Home - Discogs API Documentation](https://www.discogs.com/developers)
- [Discogs API Documentation](https://www.discogs.com/developers/accessing.html)
- [Discogs Data](https://www.discogs.com/data)
- [About / Data License - MusicBrainz](https://musicbrainz.org/doc/About/Data_License)
- [MusicBrainz API - MusicBrainz](https://musicbrainz.org/doc/MusicBrainz_API)
- [MusicBrainz API / Rate Limiting - MusicBrainz](https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting)
- [MusicBrainz PostgreSQL Data Dumps](https://metabrainz.org/datasets/postgres-dumps)
- [Bots, LLMs, and Automated Access — Internet Archive Developer Portal](https://archive.org/developers/bots.html)
- [Rights – Internet Archive Help Center](https://help.archive.org/help/rights)
- [Bandcamp API | Bandcamp](https://bandcamp.com/developer)
- [Bandcamp's Acceptable Use and Moderation Policy | Bandcamp Help Center](https://get.bandcamp.help/en/articles/15263124-bandcamp-s-acceptable-use-and-moderation-policy)
- [Wikidata:Data access - Wikidata](https://www.wikidata.org/wiki/Wikidata:Data_access)
- [Wikidata:SPARQL query service/API - Wikidata](https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service/API)
- [API仕様の概要 | NDLサーチ | 国立国会図書館](https://ndlsearch.ndl.go.jp/help/api/specifications)
- [17. APIのご利用について | NDLサーチ | 国立国会図書館](https://ndlsearch.ndl.go.jp/help/api)
- [著作権法 | e-Gov 法令検索](https://laws.e-gov.go.jp/law/345AC0000000048?occasion_date=20261024)
- [「個人情報の保護に関する法律についてのガイドライン」 に関するＱ＆Ａ ｜個人情報保護委員会](https://www.ppc.go.jp/personalinfo/faq/APPI_QA)
- [Multilingual search | Pagefind](https://pagefind.app/docs/multilingual)
- [SQLite FTS5 Extension](https://sqlite.org/fts5.html)
- [Language - Meilisearch Documentation](https://www.meilisearch.com/docs/resources/help/language)
- [sitemaps.org - Protocol](https://www.sitemaps.org/protocol.html)
- [ActivityPub - World Wide Web Consortium (W3C)](https://www.w3.org/TR/activitypub)
- [Codeberg Pages | Codeberg Documentation](https://docs.codeberg.org/codeberg-pages)
- [Forgejo Actions | User guide | Forgejo – Beyond coding. We forge.](https://forgejo.org/docs/latest/user/actions/overview)
- [file_server (Caddyfile directive) — Caddy Documentation](https://caddyserver.com/docs/caddyfile/directives/file_server)
- [GitHub Actions billing - GitHub Docs](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [Limits · Cloudflare Pages docs Cloudflare Developer Docs https://developers.cloudflare.com › pages › platform › li...](https://developers.cloudflare.com/pages/platform/limits)
- [https://www.ietf.org/rfc/rfc8493](https://www.ietf.org/rfc/rfc8493)
- [Restoring from backup ](https://restic.readthedocs.io/en/latest/050_restore.html?highlight=mount)

Parallel research ID: resp_147c94a6-d9bd-4475-9e07-e31cc824ea49
