# 音盤発掘室

8つのYouTubeチャンネルを起点に、録音の名義、異なる版、参加者を辿る音楽資料索引。2026年12月15日の初回集計は1,867件。音声・映像のファイルは収録していません。

## 入口

- [投稿一覧の出典](data/channels.csv) と [動画の原題](data/titles.csv)
- [投稿者をまたぐ名義](data/cross_channel.csv) と [作品の参考盤・出典](data/references.csv)
- [メトロファルス初期EPと編集盤CDの曲順対照](data/metrofarce.csv)

## 調査方法

YouTubeの動画欄と公式アップロード一覧を動画IDで照合。表示本数と取得件数にはチャンネルごとに差があり、削除済み・非公開の投稿は網羅できません。videos.csv の position は取得時の一覧順、parallel_check は初回表示との照合結果です。

videos.csv、titles.csv、candidates.csv は video_id で結合できます。名義と作品はタイトルから仮分割した候補です。同名の別人やカバーが含まれます。参考盤は投稿の音源に使われた版と一致するとは限りません。

## 検索と訂正

Python 3 の標準ライブラリで動きます。検索語を省くと整合性だけ確認します。

```sh
python3 search.py 篠田
python3 search.py メトロファルス GAIA
```

訂正時は原題を保持し、候補の表記と照合資料を分けて記録してください。録音の版を判断するときは規格番号、曲順、出典を添えてください。
