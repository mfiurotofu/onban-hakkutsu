> **公開用データの現行仕様**　[公開台帳と判定方法](research/PUBLICATION.md) を参照。以下の旧 CSV はローカルの照合・回帰試験用で、公開ビルドへ自動採用しません。陸域図の保存先は data/permanent/land.b64 です。

# v1.0 の正本

- 初回と追加22組は従来の動画表を保持し、data/updates.csv で巡回分を追記。video_id が全表で一意。旧名義表は v0.6 の凍結資料です。旧表を改変せず移行済みの data/v1/ 以下を編集してください。
- entities は entity_id と entity_type、表示名、外部ID。識別子は固定、再採番禁止。provisional は型や同定が暫定。names は表記を集約し、表示名も検索時に読込み。entity_links は subject_id、predicate、object_id と出典。旧「メンバー欄」は出典詳細へ移し、所属歴は member_of。
- reading、albums、documents、video_ids、archive_ids は entity_id で結合。空の照合結果を同名の別人の資料で補わない。従来の aliases 等は移行元に限定。v0.6 だけのコピーを開く場合は同版の build.py と組み合わせてください。
- places、entity_places、work_places、releases は MAP-01-DESIGN.md に準拠。座標は GeoNames の各IDの代表点を使用（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。land.b64 は QGIS world_map.gpkg countries（Natural Earth 1:10m v4.1.0、パブリックドメイン）を経緯度1440×720の単色陸域PNGに変換。
- views-YYYY-MM-DD.csv は動画ID別の取得値。対象の最新の観測を使用。observations.csv は scope と subject で個別盤IDまたは作品グループIDを指定。metrics の不在は欠損。取得時点のサービスの丸めや検索インデックスの遅延があります。

## v0.6 までの仕様（旧表を含む）

# データ辞書

data/ のCSVはUTF-8、先頭行が列名。引用符や改行を壊さないようCSVライブラリで読みます。IDは文字列。空欄は未取得・未確認・該当なしを含みます。数値ゼロとは区別してください。

## 投稿の結合

| ファイル | 単位・キー | 用途と注意 |
| --- | --- | --- |
| channels.csv | 初回のチャンネル | 表示名、件数、確認元。表記差があるため表示名だけで機械結合しない |
| videos.csv | video_id | 初回の投稿。channel、position、duration_seconds、確認情報 |
| titles.csv | video_id | videos と同じID集合。original_title は原題 |
| candidates.csv | video_id | 初回原題からの仮分割。artist_candidate と work_candidate は未同定 |
| expansion.csv | video_id | 追加分の原題とメタデータ。videos とIDは重複不可 |
| guide.csv | channel | 追加分の棚 section、件数、案内、選曲例 |
| references.csv | 投稿URL | 参考盤と根拠。現行 build.py は v= 以降の初回IDで結合。末尾列が注記。同一投稿の複数行は上書きされるので拡張前に見直す |
| cross_channel.csv | 調査メモ | 複数チャンネルの名義候補と作品 |
| metrofarce.csv | 曲順対照 | EPと編集盤CDの曲順・開始位置・出典 |

## 名義と資料

| ファイル | 単位・キー | 用途と注意 |
| --- | --- | --- |
| profiles.csv | name | alternate は別表記。discogs は artist の数字ID、mbid は MusicBrainz artist UUID |
| aliases.csv | name | aliases を縦棒で区切る。検索用の異表記 |
| links.csv | a, b, role, url | 人物・団体・作品の関係と出典。画面では両方向に移動可能。役割は原行の意味を維持 |
| albums.csv | release_group | MusicBrainz の作品グループUUID。name は名義。個別のプレスとは別単位 |
| archive.csv | identifier | Internet Archive の資料。subjects は縦棒区切り。relation は資料との関係。youtube_id は同題投稿の手がかり |
| reading.csv | name, category, title, url | 1行1関連。name は profiles.name または links の端点。同じURLを複数名義に関連付けられる |

## 生成と検索

build.py は投稿を [動画ID, 投稿者, 棚, 原題] の順でまとめ、関連表を template.html に埋め込みます。初回投稿の棚は「初回8組」です。search.py は動画と Internet Archive の検索用で、画面と検索範囲が異なります。

新しい列を増やす場合は既存の列順依存と空欄の意味を確認。恒久的な内部名義IDは未導入です。MAP-01 の提案は実装されるまで現行仕様に含めません。

## 公開用の外部音源とリンク（2026-12-17）

- `web_items.csv`: 確認済み Bandcamp / SoundCloud の音源・盤。item_id は不変、source は Bandcamp または SoundCloud、entity_id は同定できたときだけ。title は表示題、artist は原表記、release_title は任意。url は正規の公開個別URL（同一URLは1行）、checked_at は ISO 日付。曲別URLがない盤は盤単位で登録し、同じURLの曲を重複行にしない。
- `external_links.csv`: entity_id, service, purpose（buy/listen/database/search）, kind（direct/search）, url, checked_at, note。direct は目視確認済みの対象ページ。service は画面の表記に合わせる。
- `link_pages.csv`: entity_id（work/track）, service, url, mode（supplement/replace）, checked_at, note。1作品につき1件。replace は配信先の一致と充足を確認済みの場合のみ。購入先・YouTubeは常に残す。
- いずれも空のヘッダから開始。未審査キャッシュはビルドに含めない。生成する検索URLは検索と明示し、確認済み直リンクと混同しない。

## 音盤詳細ページ

公開索引のURLフラグメント `#record=...` は確定作品ID、MusicBrainz作品グループID、または資料の正規URLをキーにする。未同定投稿を同名だけで合体させない。確定作品に明示的に関連付けられた資料は同一ページに並ぶが、同一版とは断定しない。作品グループの代表ジャケットはCover Art Archiveから取得、YouTubeの画像は投稿サムネイルとして区別。画像がなければ抽象図形。外部画像取得はブラウザ側の遅延読み込みで、画像のコピーをリポジトリに保存しない。

`artwork.csv` は目視確認した追加アートワークのURLと出典、確認日。既存の作品・資料キーに対応し、確認済み画像をCAAより優先する。転載・配信条件を確認したURLだけを登録。画像本体をコミットしない。YouTube/IAは資料画像として表示、アルバムのジャケットとは区別する。

## IA自動収録

`data/archive.csv` は手動確認の既存資料、`data/archive_imports.csv` は公開メタデータの自動収録。識別子で重複排除し、同じ公開検索・個別ページで利用。collectionsは公開コレクションID（個人のお気に入りは除外）、recorded_dateはIA記載の日付で録音日と断定しない、venueはIA記載会場、license_urlはIA記載ライセンス、topicsは主題、discovered_atとdiscovery_scopeは収集来歴。作品・名義の同定は別工程。自動収録を確認済み作品関係に昇格させない。

## 楽曲・録音への導線

`tracks.csv`: 固定track_id、曲名、演奏名義artist_id、確認状態。`track_sources.csv`: track_id、資料の正規URL、開始秒、曲順、関係kind（segment / standalone / live / broadcast / alternate / cover）、出典URL、注記。盤全体と単曲を混同しない。初回は既存のメトロファルス曲順対照から暫定12曲を移す。タイトル＋名義＋公演表記の照合は候補表示だけで、収録音源の確定や権利の判断はしない。ページのURLは #record=track%3A... 。

## 公演索引

`concerts.csv`: 公演ID、名義、日付、題名、会場、出典、記載状態。`concert_tracks.csv`: 公演と楽曲、曲順（不明は空欄）、出典。`concert_sources.csv`: 全編・単曲・抜粋・放送を区別した資料URLと照合元、候補／確認済み。`concert_references.csv`: 名義の公演史資料。全編の完全性・録音の同一性・公開許諾はタイトルだけで確定しない。部分索引を完全セットリストと表示しない。P-MODELの初回5公演は資料記載として登録。

## 作品横断表示

既存 external_links / releases / documents / web_items / references を作品ページで統合。確認済み直接リンクと検索リンクを別節で表示。レーベルは現段階では releases.label の名称別索引で、法人同一性は未確認。調査メモは端末内保存、JSON出力。After Dinner / Paradise of Replica を初例として追加。

`link_checks.csv` はHTTP接続確認のみ。404/410はその時点の応答であって恒久消失の断定ではない。403/429/転送/HEAD未対応は未確認。削除しない。IA主題・コレクションの索引は原資料記載に基づき、ジャンルや法人の同定と区別。共有は固定内部キーのURLを使用。

`track_sources.kind=album_track` は版の曲順と別の単曲ページを結ぶ。連続音源の開始秒は不要。After Dinnerの公式Bandcampの曲順は確認済み登録分のみ（全9曲のうち5曲）。同題のコンピ収録・公式動画への導線は同一マスターを意味しない。

## 投稿元索引

YouTubeチャンネルIDから固定の投稿元ページを作り、元チャンネル・収録資料・既に同定された作品を介した他資料元に遷移できる。チャンネル名は表示名でありキーにしない。自動発見の出典は discovered_sources.csv。削除応答を観測した資料については Wayback Machine の保存記録検索への導線を出す（保存の存在は保証しない）。

## 版の固定ページ

既存 releases.release_id をそのまま使用し、作品全体・版元索引・別版との往復を実装。`release_sources.csv` は版と特定資料URLを明示的に関連付ける台帳。資料を共有する作品であっても、すべての版の音源・曲順を同じと推定しない。初回はAfter Dinnerの公式デジタル版のみ直接資料を関連付ける。その他の版は出典情報だけを表示する。

`mb_graph.csv`: 外部IDに基づく自動収集の関係記録。release_group / co_credit / artist_relation / identity_candidate を区別。名称一致からIDを自動確定しない。手動確認台帳と独立して保持。詳細は RELATION-ENRICHMENT.md。

After Dinner公式Bandcampに基づき16名の参加クレジットと作詞・作曲・制作を登録。新規名義の他DBでの同一性は別工程。作品に直接記録された役割・出典は関連名義欄に常時表示する。P-MODEL等の直接リンクは照合出典を注記する。

外部リンク照合: `verify_links.py` は既存のMusicBrainz artist IDから明示URL関係を取得し、暫定名義ではDiscogs IDの一致も必要とする。同名検索だけでは自動採用しない。既存の外部リンク・注釈を保持し、日次12名を上限に照合。接続状況は別の link_audit.py の責務。

identity_evidence.csv: 自動補完したMBID、根拠となった既存Discogs/Wikidata ID、MusicBrainz関係ページ、確認日を記録する。名義全体のstatusを自動でconfirmedに変更しない。識別子の照合と作品・参加関係の確認は独立。

## 公開画面の共通関係索引

`exploration.js` の `relationIndex(D)` は単一HTMLの読込時に一度作る。各関数は原行の配列（未登録・空キーなら空配列）を返す。呼出側で変更せず、並べ替えはコピーして行う。

|関数|キーと意味|
|---|---|
|outgoing / incoming / adjacent|entity_links の subject_id / object_id / 両方向。predicate・detail・期間・source_url・evidence を行ごと保持。逆引きで主客を入れ替えない|
|documents / mentions|documents・reading の entity_id / url。同じ文献への言及は共演を意味しない|
|editions / groups / matches|版を release_group_id / release_group_mbid から、作品照合を release_group_mbid から参照|
|albums / archive|作品グループの entity_id / IA 関連行の identifier|
|concerts / songs / performances|公演の artist_id / 曲順行の concert_id / 同じ行の track_id。公演記録と曲順の根拠は別|
|entityPlaces / workPlaces|entity_id / work_id で場所の記録を引く。会場表記から地点を作らない|

`#record=entity%3Aent-0003` は既存IDの関係ページ。作品の版、曲、資料の固定URLは従来通り。候補キーを公開IDにせず、仮登録は表示で明示する。索引に公開可否を決める権限はなく、公開用投影を通った行だけを入力する。

## 第二便の資料と掲載名義

- `records.bySubject` は公開済みの各資料行の明示IDから詳細ページ集合を引く。収録・言及・演奏を一律に参加関係へ変換しない。旧画面の `openNode` は絞り込みと関係図を担当し、`#record=entity%3A…` は出典や版を読み進める独立ページを担当する。
- `permanent/notes.json` の任意の `guide` は当室の短評。元の索引と同じ内容検査・撤回を経て `web_items` に渡す。外部の本文は格納しない。
- `permanent/notices.json` は告知専用。show_id・日付・地域・表題・source_id・status（announced）と出演枠 slots を保持。slot_id は告知内の編集用キー、name_as_listed は採録表記、identified は Kaala 側の同定状況。出演実績、恒久名義ID、掲載順を表さない。各枠の根拠は同じ告知の source_id と evidence から引く。異なる根拠の混在は今回扱わない。
- `#record=notice%3AKS001188` とそのキーに `/korruption` 等を足した枠ページを使用。show_id、source_id、show_id/slot_id、出典URLのいずれかが撤回対象なら告知単位で掲載を止める。
