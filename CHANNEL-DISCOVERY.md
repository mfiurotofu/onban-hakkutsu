# 投稿元チャンネルの自動発見

`python3 discover_channels.py` は候補生成のみ、`--apply` で登録。YouTube Data APIキー（環境変数 YOUTUBE_API_KEY）が必要。GitHub Actionsは毎時43分（1時間ごと）、または手動。最大3チャンネル/回、12候補の検証上限。登録時の少数サンプルを updates.csv に追加し、次回以降は既存の sync.py の巡回対象になる。

検索語の正本は data/channel_queries.csv。地域・ジャンル・自主制作などの明示的な検索語を毎時3件ずつ回す。音楽カテゴリの検索結果に2語以上・3動画以上で現れる未登録チャンネルを候補にし、チャンネル公式メタデータと直近最大20投稿を確認。8投稿以上、80%以上が公開音楽カテゴリの場合のみ自動登録。API順位・人気・登録者数・個人の履歴を点数にしない。候補の検証順はUTC時間枠とIDのハッシュ。自動発見は未精査であり品質や作品同定を保証しない。根拠は data/discovered_sources.csv、取得レポートは reports/channel-discovery.json。

キーなし・API失敗・テスト失敗・競合時は公開変更しない。GitHub Actionsの書込み権限、保護ルールとサイトのmain自動デプロイが必要。正本の既存行は削除しない。YouTube APIの利用条件に従い、保存したAPI由来情報の更新・削除要求への対応も今後整備する。検索結果はYouTubeの索引に依存するため、中立な全世界サンプルではない。

参照: https://developers.google.com/youtube/data/reference/rest/v3/search/list 、https://developers.google.com/youtube/data/reference/rest/v3/channels/list 。

## 毎時実行の割当管理

標準の search.list は1日100回（[公式割当表](https://developers.google.com/youtube/data/determine_quota_cost?hl=ja)）。定時実行24回×3検索=通常72検索/日。候補照合は最大12件×3リクエスト×24回=864件/日（他の処理と共用の割当）。手動実行・遅延・同一プロジェクトの他の利用分は別途加算される。自動再試行は行わず、APIエラー時はその回を中断する。GitHubのスケジュールは遅延・欠落しうる。追加なしの場合は全件テスト・コミットを省略、追加時は全件テストを通す。上限は品質保証ではなく一度の増加を抑えるための運用値。

ライブ・公演記録、放送セッション、現地録音の探索語を追加。音源の種別・録音方式・公開許諾はタイトルから確定しない。検索画面は原題等に基づく録音・公演フィルターを備える。公演資料も作品と同様に個別資料ページを持つ。
