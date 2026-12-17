# 関連名義・作品の自動拡充

毎時28分（GitHub Actions、手動実行も可）。python3 enrich_relations.py はプレビュー、--apply でデータと巡回位置を更新する。毎回最大12ジョブ、12ジョブのうち基本8件は既存名義、2件は原題名義候補、2件は既存名義から直接関係が記録された外部名義。既知MBIDは作品グループ（100件/ページ）と人物・楽団間の関係を取得し、未同定の名義は名称一致の候補だけを得る。既存 ext_match.Fetcher の速度制御・障害停止・週単位キャッシュを使用。

data/v1/mb_graph.csv に出典・取得日・関係種別を保存。既存の手動確認台帳は変更しない。正確なMBIDが作品のartist-creditにあるものだけ作品グループの索引に加え、共同名義・外部関係は別節に表示。名称一致だけで既存IDに結合しない。未知の外部名義はMusicBrainz ID別の独自資料ページを持ち、そこにも作品・関係を取得する。再帰的な無制限拡張や名称候補からの拡張は行わず、既存台帳から1ホップに限定。原題候補はサンプル動画IDからたどる。審査台用CSVも出力する。関係情報はMusicBrainz上の記載であり、一次資料照合や所属時期の保証ではない。

API: https://musicbrainz.org/doc/MusicBrainz_API / https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting 。応答エラー時は停止し、失敗位置を進めない。追加データはcheck.pyに合格してからmainへ反映。競合したpushは失敗し次回再取得。Discogs等の他ソースは既存ext_matchの審査工程を利用し、将来同様の出典モデルへ接続する。
