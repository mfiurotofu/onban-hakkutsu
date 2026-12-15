# 音盤発掘室

30のYouTubeチャンネル、13,071件の投稿を起点に、録音の名義、異なる版、参加者を辿る音楽資料索引。2026年12月15日更新。音声・映像のファイルは収録していません。

## 入口

- [追加22組の案内と選曲](data/guide.csv) と [初回8組の出典](data/channels.csv) と [動画の原題](data/titles.csv)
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

## 第一次拡張（2026年12月15日）

[22組の案内と選曲](data/guide.csv) ／ [追加11,204件](data/expansion.csv)

初回8組と合わせて30組、13,071件。追加分は各公式アップロードリストの先頭最大1,000件を取得し、動画欄の先頭最大25件と照合しました。リストの表示数はチャンネル総数と異なる場合があります。7組は上限までの収録です。棚は選曲の入口としてチャンネルに付けたもので、個々の作品の制作国やジャンルは未確定です。

## v0.2 Internet Archive（2026年12月15日）

[資料索引 22件](data/archive.csv) ／ [名義の異表記](data/aliases.csv)

登録情報と曲目・クレジットの記述を読み、登録名義、演奏記載、謝辞、選曲などを区別しました。たとえば篠田昌已を引くと『MOTHER』第9曲の演奏記載と「竹に雀」を含むミックスを別々に辿れます。identifier は資料単位で、同一作品の別ファイルも別の登録なら分けています。youtube_id は同題の投稿への手がかりです。使用音源や版の一致は未確認です。

Python 3 の標準ライブラリで動きます。索引の検索はオフラインで可能です。

```sh
python3 search.py --source ia 篠田昌巳
python3 search.py 'Masami Shinoda'
python3 search.py --relation 謝辞 伊藤ヨタロウ
python3 -m unittest
```

### 候補の追加調査（要ネット接続）

```sh
python3 ia_collect.py 'Masami Shinoda' 篠田昌已 篠田昌巳
python3 ia_collect.py --catalog
```

個別検索は .ia-cache/lookup.csv、一括検索は .ia-cache/catalog.csv に候補を保存します。各実行で同種のCSVを上書きします。取得済みの応答を更新するには .ia-cache 内の JSON を退避して再実行してください。公開索引への自動追加は行いません。

一括検索は初回8チャンネルの candidates.csv から抽出した1,138通りの表記を登録名義と照合。初回実行では124表記に対して628件の異なる資料IDが残りました。同名異人を含み得る未確認候補です。最大18表記をまとめて先頭100件まで取得し、64組中44組で上限を超えました。catalog-log.csv の truncated は残り未取得を示します。気になる表記は個別検索でも調べてください。

## v0.5 人と音盤（2026年12月15日）

Python 3 で以下を実行し、生成した index.html をブラウザで開きます。このファイルだけコピーすればオフラインでも検索できます。出典の閲覧・再生は要ネット接続です。

```sh
python3 build.py
python3 -m unittest
# Node.js があれば画面の検索・移動ロジックも確認できます
node test_ui.cjs
```

- [名義対応表](data/profiles.csv) に Discogs の artist ID を130件、うち15件に MusicBrainz の artist MBID を収録。空欄は未照合。別名義の一部は [異表記](data/aliases.csv) に収録しています。
- [関係と出典](data/links.csv) は141件。メンバー欄は Discogs の Members / In Groups から採録。同時在籍は未確認です。作品への参加、作曲、原曲の関係は別々の枝で示します。
- [MusicBrainz の作品グループ](data/albums.csv) は名義ページから101件を抜粋。個別の再発盤や動画の使用盤とは区別してください。いずれも静的な索引で、APIとの自動同期はありません。

検索欄の下に出る名義や図の枝を押すと中心人物が変わります。例として横川理彦 → メトロファルス → GAIA → 白井良明 → ムーンライダーズ、篠田昌已 → 『COMPOSTELA』 → Víctor Jara。棚だけで探すには「全件に戻す」を押してからアフリカ、中南米、中東などを選択。棚は投稿者単位です。検索結果には原題や説明文の部分一致も含みます。「Discogsで探す」は原題検索、「参考盤」は既存調査のリンクです。
