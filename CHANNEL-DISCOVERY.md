# 投稿元チャンネルの自動発見

`python3 discover_channels.py` は候補生成のみ、`--apply` で登録。YouTube Data APIキー（環境変数 YOUTUBE_API_KEY）が必要。GitHub Actionsは毎週水曜06:43 JST、または手動。最大3チャンネル/回、24候補の検証上限。登録時の少数サンプルを updates.csv に追加し、次回以降は既存の sync.py の巡回対象になる。

検索語の正本は data/channel_queries.csv。地域・ジャンル・自主制作などの明示的な検索語を週ごとに回す。音楽カテゴリの検索結果に2語以上・3動画以上で現れる未登録チャンネルを候補にし、チャンネル公式メタデータと直近最大20投稿を確認。8投稿以上、80%以上が公開音楽カテゴリの場合のみ自動登録。API順位・人気・登録者数・個人の履歴を点数にしない。候補の検証順は週とIDのハッシュ。自動発見は未精査であり品質や作品同定を保証しない。根拠は data/discovered_sources.csv、取得レポートは reports/channel-discovery.json。

キーなし・API失敗・テスト失敗・競合時は公開変更しない。GitHub Actionsの書込み権限、保護ルールとサイトのmain自動デプロイが必要。正本の既存行は削除しない。YouTube APIの利用条件に従い、保存したAPI由来情報の更新・削除要求への対応も今後整備する。検索結果はYouTubeの索引に依存するため、中立な全世界サンプルではない。

参照: https://developers.google.com/youtube/data/reference/rest/v3/search/list 、https://developers.google.com/youtube/data/reference/rest/v3/channels/list 。
