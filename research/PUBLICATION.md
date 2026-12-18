# 外部データの利用範囲と運用記録

2026-12-18 UTC。旧版 141d722 と第一便 d7376f8 を起点に、main の [01](notes/01-provenance-and-reconciliation.md)・[02](notes/02-collection-compliance-audit.md)（56dc946）、[03](notes/03-ytm-and-legal-boundaries.md)（75a6d4b）を照合した。追加コミットはいずれも研究ノートのみ。旧版の検査結果は [第一便](FIRST_DELIVERY.md) 参照。

**判定の限界**　当環境では規約サイトへの接続がプロキシで HTTP 403 になった。以下は研究ノートが記録した公式条項、リポジトリの出典・履歴、現物の列とコードを照合した運用判断。公式文書の現行版、個別契約、同意・資格を改めて確認できたわけではない。審査日と提供元の規約改定日・取得日は区別する。未確認は違反の認定を意味しない。

## 経路別の判断

|提供元と行為|根拠と判断|公開版での扱い|
|---|---|---|
|YouTube Music の自動検索|[一般規約](https://www.youtube.com/static?gl=JP&hl=ja&noapp=1&template=terms) の自動アクセス制限。例外適用の証拠なし|ytmusicapi 不採用。目録語から通常の検索リンクを作る。端末内の検索履歴やメモを送らない|
|YouTube 公式 API、RSS、旧動画欄|[開発者ポリシー III.E](https://developers.google.com/youtube/terms/developer-policies) の非承認 API データは原則必要最小限、最長30暦日で更新または削除。終了時・撤回時等は別条件。RSS・画面由来・独自調査への適用範囲は別。API 契約資格、取得元混在、鮮度不明|新着・検索・RSS を保留。原題、再生数、候補、チャンネル情報、サムネイルを旧表から公開しない。一般の検索、手編集の曲順表と記事に由来する通常リンクは残す。ID だけでも API 応答からの転記なら審査が必要|
|[公式埋込](https://support.google.com/youtube/answer/171780?hl=ja)|条件付き。第三者通信、提供者の埋込設定、年齢、再生可否は個別|旧版にプレーヤーなし。新たな埋込、自動再生、映像保存なし。再生できない場合も書誌と出典を保持|
|Discogs 一般利用・API|[一般規約](https://support.discogs.com/hc/en-us/articles/360009334333-Terms-of-Service) の18歳条件と [API 契約](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use) の資格を区別。制限データ、必要期間のみのキャッシュ、帰属・非提携表示、本体との6時間超の情報差を避ける条件|当環境でのアクセス・API 収集を停止。取得後6時間の一律 TTL としていない。既存 API 由来の表・照合結果を再配布しない|
|Discogs 由来の CC0 書誌|公式月次ダンプや正当な二次配布に基づく CC0 は別経路。サイトの利用資格も別審査|版・配布者・条件・対象列が裏付けられる正当な提供資料なら検討可能。現データをダンプ扱いしない。今回の新規投入なし。市場・利用者・画像は別|
|Bandcamp|[規約](https://bandcamp.com/terms_of_use) の18歳未満の利用制限、自動採取の制限。リンク設置と利用資格は別|自動取得、リンク巡回、対象サービスへの利用導線を停止。既存の書誌を一律削除せず、販売店の独立した出典で年とレーベルを区別できる After Dinner の3版を表示|
|SoundCloud|[一般規約](https://pages.soundcloud.com/terms-of-use) と [API 規約](https://developers.soundcloud.com/docs/api/terms-of-use) を区別。地域別年齢、同意、自動集約、User Content の恒久保存、セッション、Widget は別条件|自動取得とクライアント情報の探索を除去。通常の検索リンクを維持。登録 API・Widget の利用条件は未確認|
|MusicBrainz|[データライセンス](https://musicbrainz.org/doc/About/Data_License) のコア CC0 と補足 CC BY-NC-SA 3.0 を分離。[ダンプ](https://metabrainz.org/datasets/postgres-dumps) も列単位で評価|作品グループの MBID・題名・名義対応と、両方向の名義 ID が一致した所属歴のコア事実のみ。ローカル ID・編集判断に CC0 を波及させない。評価、タグ、注釈、画像、歌詞を含めない。新規 API・ダンプ取得は保留|
|Wikidata|[構造化データ](https://www.wikidata.org/wiki/Wikidata:Data_access) の CC0 と API 負荷・画像・外部リンクの条件を分離|検索リンクを提供。既存の人物・地理表に確認可能な QID なし。次の候補は許諾済みオフラインデータの QID・名称・別名。型と典拠の矛盾は審査へ。表記だけで統合しない|
|Internet Archive|[自動アクセス指針](https://archive.org/developers/bots.html) は全自動処理の一律禁止ではない。識別、間隔、429、個別の権利が必要|手動確認22件の識別子・題名・関連名義・役割と原個票を表示。音源、説明文、画像、同題動画 ID は取り込まない。自動追加493件の再利用と新規巡回は保留|
|国立国会図書館サーチ・公共資料|[利用案内](https://ndlsearch.ndl.go.jp/help/api) と[提供者別条件](https://ndlsearch.ndl.go.jp/help/api/provider)。非営利原則申請不要でも帰属やデータセット条件を確認|国会図書館の書誌と検索リンク、公演・舞台資料の参照を活用。API 収集やデジタル化資料の複製は行わない|
|個人・地域資料、音楽家・版元|原個票の所在、編集文、許諾対象の原稿・写真は別|公演・刊行の事実、独自の見出し、参照 URL を採録。今後の提供資料は権利者、許可範囲、帰属、撤回連絡方法を別途記録。私信や連絡先を公開台帳へ入れない|

著作権法上の表現やデータベースの選択・体系、契約、アクセス制御、個人情報は独立して検討する。非享受目的の解析や検索に付随する軽微利用を全文転載の包括許諾と扱わない。今回の編集判断は新たなライセンス付与や法的適合性の保証ではない。

## 三層と公開判定

1. **恒久**　data/permanent/ の編集書誌、版・資料・収録名義、関係、地理、権利根拠のある地図。旧台帳と別の最小投影。人・団体・作品・版・公演・収録枠・演奏記載を分ける。曲位置の空欄は不明。同じ作品グループや同じ記事から共演・同一録音を推定しない。
2. **期限付き**　temporary_data.Session はプロセスのメモリだけで保持。利用資格・保存許可・出典・許容秒数、取得・期限を検査し、更新置換・タイマー失効・読出時再確認・削除・撤回を行う。実サービスの登録はゼロ。終了時に消失し、OS のスワップやメモリの完全消去までは保証しない。公開コンパイラと接続しない。旧キャッシュを移し替えない。
3. **外部参照**　data/references/ に原個票や曲位置の通常リンク。本文、認証情報、画像なし。リンク先の利用条件はリンク元の書誌のライセンスと別。提供元に通信するのは利用者が外部リンクを選んだ時だけ。

[台帳](../data/publication.json) の decisions は原識別子・根拠・判断・入力指紋、terms は適用単位ごとの提供元、取得方法、利用資格、保存・表示・一括配布・リンク・埋込、確認日、更新・削除、未確認点を表す。local / existing は手元の既存資料の利用判断に限り、リモート契約資格を認定しない。acquired_at の null は不明。旧表の checked_at は照合日、published は公開日。取得時刻の代用にしない。terms_version に研究ノートしかないものは規約原版の改定日不明。編集見出しの根拠はローカルの識別子と出典 URL で辿れる。

[publication.py](../publication.py) は承認された入力と参照の組を SHA-256 で照合し、経路別の列を選択。固定ファイル配布では事後失効を強制できないので有限期限は対象外。公開画面用と一括 JSON 用を独立に判定し、各出典に provenance を添える。今回の公開単位は出典参照を必要とする。特集は資料個票の rights に明記。新規列は選択しない。指紋は変更検出用で、署名や許諾の証明ではない。再審査せずに指紋を更新しない。公開 Git に置く前にも審査する。表示限定は一括出力の対象外という運用区分で、公開 Git や HTML の閲覧者による複製を制御するものではない。

### 操作と検査

```sh
python3 audit_inputs.py
python3 check.py
python3 build.py
python3 browser_check.py
python3 publish.py reports/site-001
node feature_check.cjs reports/site-001/pages
```

最後の検品は追加の Playwright と Chromium を使用。公開物の生成には不要。出力先は毎回新しいディレクトリを指定する。実行は配信を伴わない。配信可能なのは生成先の index.html、catalogue.json、pages/ のみ。再現には build.py、publication.py、features.py、export_catalog.py、publish.py、template.html、archive.css、ルートの各 JS、data/publication.json、data/permanent/、data/references/ を使う。未許諾の原資料をバックアップしない。

撤回時は台帳の withdrawn に対象キーを追記し、必要な全出典・関連単位を明示する。旧入力を戻す場合も最新の台帳を維持し、空の出力先で全件再生成。対象 URL・ID と派生リンクを検索してから配信単位を入れ替え、旧配信・CDN・成果物も個別に処理する。台帳ごと過去へ戻す復元には耐えない。通信障害は撤回と区別する。訂正時は同一 ID の正しい範囲を再確認し、変更理由と旧判断を履歴に残す。異議の対象値が保存不可なら先に隔離・非公開化の範囲を決め、訂正依頼の個人情報をコミットしない。

## 旧台帳と残存経路の監査

[一覧](legacy-inventory.tsv) は旧 CSV・JSON 74件（examples を含む）の行数またはキー数、最初・最後の関連コミット、変更回数、日付列・項目名。JSON の可変 ID は列名に展開しない。チェックアウトの祖先に限る。Git 日付は取得日ではない。[指紋](legacy-digests.json) と test_publication.py で旧入力の新規流入・変更を検知。旧ファイルの保存自体を承認したことにはならない。

|系統|旧経路・由来|今回の切り分け|
|---|---|---|
|動画|videos、titles 1,867件、expansion 11,204件、updates 3件から search.index と候補・投稿者・名義 ID へ。views 13,071件は 9f9b9e1。API/RSS/画面の取得方法と最終取得時刻は行別不明|投稿番号からの派生も保留。別に 59fd8da の手編集曲順対照に一致する20区間・3リンクと 4f795fd の記事経由2リンクを表示。公式 API データの再分類はしない|
|Discogs|e309102、17dac9f 等。catalog 101行、credits 114行、tracks 73行から照合、identity、候補生成へ。所有数やプロフィール ID の由来は別途調査が必要|本体、個別クレジット、マーケット値、関連 ID、派生照合を公開入力に含めない。source_credits と discogs_work_matches はヘッダーのみ|
|ウェブ|web_sources、web_items 1件、track_sources、release_sources、各種 state とリンク検査。経路・利用資格・許諾に不明点|web_collect の取得・資格情報探索を除去。URL 調査、定期照合、審査前の候補から配布物への自動昇格なし|
|MB・IA|既存の作品群101件、名義記載2件、mb_graph の作品群6件。IA の archive と archive_imports は別由来。b1ba572 で自動追加履歴|MB コアのみ109件と、双方向 MBID が一致した所属歴1件。IA は手動書誌22件だけ。補足列、IA 投稿者説明・権利表示を自動採用しない|
|その他|entity_links、names、documents、reading、places、公演、地理・名寄せ候補、状態 JSON、examples は混在。個別許諾や期限不明の列あり|確認範囲の書誌・参照だけ別入力に編集。都市代表点は SCHEMA.md の GeoNames CC BY 4.0、陸域図は Natural Earth。候補・未確定 ID は自動統合しない|

旧 build.catalog は全件を単一 HTML と JSON に出していた。旧台帳の照合は private_checks.py でローカルに限定。旧 UI 検査には標準入力で渡し、旧版 HTML・JSON をファイル出力しない。旧レビュー用の .review-cache は非配信用途。ローカル検査時点では既存の .weekly、.*-cache は見当たらず。過去の手元の出力、別端末のコピー、ローカルの一時ファイルを一括削除していない。

**GitHub 管理面**　2026-12-17 に収集系7本を API で停止。翌18日にも artist-match、audit-links、discover-channels、enrich-relations、expand-ia、verify-links、weekly の disabled_manually と catalog-check の active を再確認。コードも .github/paused/ に移動。停止時点の直近30実行に実行中なし。旧定時処理には失敗時の成果物アップロード、main への CSV 書き戻し、キャッシュ復元、週報のジョブ要約があった。停止は削除・回収を伴わない。

- Actions 成果物11件。relation-enrichment 5、channel-discovery 2、ia-expansion 2、artist-candidates 1、onban-weekly 1。メタデータ上の期限は週次が 2027-01-05、他は 2027-03-16〜17。週次は HTML・更新 CSV、他は報告 JSON・照合候補等が対象になり得る。ZIP 本文・ログは取得していない。
- キャッシュ4件。MB 系 12295673554、12283414500、12283142111 と週次 12174134398。旧応答・既知 ID・累積分の混在を確認する必要がある。未開封・未削除。
- 公開リポジトリ、リモート8ブランチ。照会時に GitHub Pages 無効、GitHub Deployments と公開 fork は0件。Cloudflare 等の外部配信・古いデプロイ・CDN・第三者複製の有無は確定できない。新しい公開ゲートは既存の公開 Git・他ブランチ・過去成果物・配信ホストには遡及しない。
- 先に配信ホストで旧出力の公開状況と権限を確認する。削除判断は取得契約ごとに旧入力、派生物、Actions 成果物・ログ、キャッシュ、配信履歴を特定して行う。履歴書き換えは他ブランチや開発者の複製に影響し、成果物も個別の復旧不能な削除が必要になり得る。今回は実施せず。リポジトリ全体の可視性も変更していない。

検査では新規プロセスの通信を禁止して許可入力だけから再構築、撤回後の逆引き・失効・未知の列・帰属・一括出力、CLI の停止、旧 URL・しおり・共有、検索からの復帰を確認した。ブラウザは Chromium、320・1280px の追加試験と 390・1280px の標準試験。クラウドの file URL 制限のため標準試験は同じ検査 HTML を Playwright のオフライン応答で供給。実機、読み上げ、再生、実在の外部リンクの到達性、契約資格、配信先への反映は未検証。
