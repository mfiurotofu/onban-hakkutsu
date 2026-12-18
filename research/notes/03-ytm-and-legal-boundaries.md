# 研究ノート03 — YouTube Musicと音楽データ利用の境界
調査日: 2026-12-18。Parallel調査: resp_9daaf693-2309-401f-94db-734c3a121897（high / completed）。本稿は研究ノート02の精密化であり、サイト・収集コードは変更しない。

## 要旨
規約上の明示禁止、条件付き許容、規約の適用・契約成立の未確定、日本法上の違法性は別の論点。非公式ライブラリ使用というだけで犯罪にはならないが、未認証・一回・非営利だから自動アクセスが許されるわけでもない。独自書誌とCC0データを主軸に、音楽配信先へは通常リンクや条件を満たす埋込で接続する。

## YouTube Music / ytmusicapi
[日本向けYouTube利用規約](https://www.youtube.com/static?gl=JP&hl=ja&noapp=1&template=terms) はYouTubeプラットフォーム内のサービスも対象にし、ロボット・スクレーパ等による自動アクセスを制限。robots.txt遵守の公開検索エンジン、YouTubeの事前書面許可等の例外はあるが、音盤発掘室の非公式検索クライアントが該当する証拠は確認できない。無料のYouTube Musicに自動検索取得を特別に認める独立規約は確認できなかった。[日本向け有料規約](https://www.youtube.com/t/terms_paidservice?gl=JP&hl=ja)もPremiumを公開収集許諾とするものではない。
[ytmusicapi](https://github.com/sigma67/ytmusicapi) と[検索API仕様](https://ytmusicapi.readthedocs.io/en/stable/reference/search.html)はウェブクライアントのリクエストを模倣。音楽メタデータ検索に便利だが、未認証・少量・一回・無保存も自動アクセス禁止の例外ではない。ソフトウェアの保有・コードの調査そのものを刑事違法とする根拠もない。
[YouTube Data API規約](https://developers.google.com/youtube/terms/api-services-terms-of-service) と[開発者ポリシー](https://developers.google.com/youtube/terms/developer-policies)の非承認APIデータ30暦日以内更新・削除条件は、そのAPIで扱うデータに関する条件で、独自事実書誌や通常リンクへ機械適用しない。ただしAPI応答をCSVに変えただけで条件は消えない。音声・映像の無許諾コピーはメタデータと別の禁止。動画IDも取得元の来歴を分ける。[公式埋込](https://support.google.com/youtube/answer/171780?hl=ja)は条件付きの別機能。
[Googleの年齢基準](https://support.google.com/accounts/answer/1350409?hl=ja)の日本の原則13歳と、YouTube一般利用、保護者同意、Premium、年齢制限動画、開発者APIの契約資格は別。

## 行為別の区別
| 行為 | 判定と設計 |
|---|---|
| 自作の名義・作品名からYTM検索URLへ通常リンク | 自動収集に当たらない。通常リンク設置自体の禁止は確認できない。クリックは利用者が行う。 |
| 現物や許諾資料、CC0などから独自に編纂した事実書誌 | 一般に可能な方向。元DBの創作的な選択構成・解説文の転載とは分ける。 |
| ytmusicapiで検索結果を一回取得して表示 | 自動アクセス禁止条項が問題。一回・非認証・無保存は例外に書かれていない。 |
| ytmusicapi大量巡回してGit永久保存 | 自動アクセス、複製、負荷、再配布等の問題が重なるため採用しない。 |
| 外部API結果をHTML埋込・CSV再配布 | 再配布許諾が必要。自作または明確に許されたデータだけを共通の公開ゲートから出す。 |
| 音声、映像、画像、歌詞、ジャケットの保存 | 複数の独立した権利。無許諾の再ホストを採用しない。 |
| YouTube公式埋込プレーヤー | 適用条件を満たす場合に限る。クリック後読み込み、非自動再生、再生できない時はリンク。 |
| YouTube公式APIの一時キャッシュ | APIの資格、更新、削除、出典表示条件を守り、永続Git・書誌エクスポートから分離。 |
| CC0等の許諾明確な公式ダンプ変換 | 対象フィールドと配布ライセンスを確認し、出自・ダンプ版を記録して再利用。 |

## 他サービスの判定
**Discogs**: [一般規約](https://support.discogs.com/hc/en-us/articles/360009334333-Terms-of-Service)は18歳以上のサイト利用・アクセス条件。[API規約](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use)の契約可能年齢の記述と合わせ日本の未成年利用資格は要確認。APIのCC0データとRestricted Data、オンライン情報より6時間超古い表示を制限する運用条項、[公式CC0月次ダンプ](https://www.discogs.com/data)を区別。6時間は単純な取得後TTLではなく、ダンプのCC0再配布にAPI条件を機械適用しない。公式サイトへのアクセス資格と正当に二次配布されたCC0データの利用条件も別々。
**MusicBrainz**: [コアはCC0、補足はCC BY-NC-SA 3.0](https://musicbrainz.org/doc/About/Data_License)。[公式ダンプ](https://metabrainz.org/datasets/postgres-dumps)のフィールドごとに区別し、画像、タグ、評価を一律CC0にしない。
**Bandcamp**: [利用規約](https://bandcamp.com/terms_of_use)と[許容利用ポリシー](https://get.bandcamp.help/en/articles/15263124-bandcamp-s-acceptable-use-and-moderation-policy)は18歳未満の利用と自動スクレイピング/データマイニングを明示的に制限。リンク設置と自動取得を区別。
**SoundCloud**: [一般規約](https://pages.soundcloud.com/terms-of-use)は日本の最低利用年齢が原則13歳だが未成年契約同意は別。自動スクレイピングによるContentの集約・再利用を制限。[API規約](https://developers.soundcloud.com/docs/api/terms-of-use)はUser Contentの永続保存を禁じ、セッションキャッシュ等を条件付きで認める。公式Widgetにも音楽特化サイト用の追加条件があり得る。
**Internet Archive**: [利用条件](https://archive.org/about/terms)、[Metadata API](https://archive.org/developers/metadata.html)、[自動アクセス指針](https://archive.org/developers/bots.html)。研究目的の適切な取得を認める仕組みがあり、全bot禁止ではない。User-Agent、429、負荷や個別素材の権利を確認。
**国立国会図書館サーチ**: [API案内](https://ndlsearch.ndl.go.jp/help/api)は非営利用途原則申請不要だが[プロバイダ別条件](https://ndlsearch.ndl.go.jp/help/api/provider)が必要。日本の歴史的資料に有力。

## 日本法上の区別
[著作権法](https://laws.e-gov.go.jp/law/345AC0000000048)12条の2は創作性のあるDB選択・体系を保護。事実を独自編集することと表現・編成の複製は異なる。30条の4の非享受目的解析も、元の解説文・画像を読者に全面提供することの包括許諾ではない。47条の5は条件を満たす検索等に付随する軽微利用であり、恒久全文再配布と区別。
[不正アクセス禁止法](https://laws.e-gov.go.jp/law/411AC0000000128)はアクセス制御機能等の具体的要件を問題とする。公開・未認証のレスポンスを受けた事実だけで犯罪とは断定できない。[民法](https://laws.e-gov.go.jp/law/129AC0000000089)の契約成立、規約の適用、未成年者の行為、損害賠償の成立は個別論点。[個人情報保護法](https://laws.e-gov.go.jp/law/415AC0000000057)は公開情報でも対象になり得るので、私的本名、連絡先、利用者の行動履歴を収集しない。

## 音盤発掘室の設計へ
データ来歴を provider / method / original_id / acquired_at / checked_at / license_class / license_url / terms_version / retention_until / allowed_storage / allowed_public_display / allowed_export / withdrawn で区別。著作権と規約の条件を単一の真偽値にしない。公開Git、検索インデックス、HTML、公開JSON、データ配布は同じ公開可データに限定。サービス固有のキャッシュを永久Gitへ混在させない。既存データの由来が分からなければ未確認として記録し、条件を満たす資料と混ぜない。

## 研究ノート02への補足・訂正
『未確認＝全面違法』『非公式API＝犯罪』『YouTube由来はすべて30日』『Discogsは全部6時間で削除』『未成年だから文化資料サイトそのものを運営できない』は支持されない。逆に『少量だからOK』『非営利なら個人的利用』『CC0だから提供サイトの取得条件も無視できる』も支持されない。対象行為、取得経路、利用資格、ライセンス、公開範囲ごとに証拠を示して判断する。

**未確認**: 個々のサービス契約・特別許可、実際のCSV行の取得経路、デプロイ環境と外部通信、素材ごとの著作権、最新の規約適用解釈。本研究はコード、ワークフロー、CSV、サイト本体を変更していない。