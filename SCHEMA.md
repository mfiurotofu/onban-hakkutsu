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
