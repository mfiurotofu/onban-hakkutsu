# 第二次改修・第二便　資料から寄り道する

[PR #8](https://github.com/mfiurotofu/onban-hakkutsu/pull/8) の e3ab237 から分岐。差分の確認は `git diff e3ab237...feat/discovery-routes`。第一便の公開投影と共通関係索引を引き続き使う。収集停止と表示・一括配布の分離を維持。

## 入口と検品結果

第一便では直接の関係行がない名義が、資料や版を持っていても個別ページの入口から漏れていた。資料ごとの明示IDも使い、名義ページから手動索引の音源資料・曲順表にも戻れるようにした。公演記録と公演告知も検索の件数に含める。発掘タブには検索語を知らずに開ける入口を設けた。

|入口|320px・1280pxでキーボード操作した経路|到達点と限界|
|---|---|---|
|レーベル|SUPER FUJI DISCS → GOZIRA SPECIAL DINNER（FJSP511）→ MIRRORS|再発版の掲載名義。別作品の検索導線まで。特定の別作品との対応は未確認|
|レーベル|RecRec Music → Paradise of Replica → After Dinner → Trouser Press|版と作品評を介した移動。名義の同定は暫定|
|ベスト盤|Brazil Classics 4: The Best of Tom Zé → Tom Zé → Todos os olhos|MusicBrainz の異なる作品グループ。単独名義の例。多名義コンピの曲別クレジットではない|
|人物|篠田昌已 → 『COMPOSTELA』 → 中尾勘二|盤への参加。後者は仮登録で、同じ曲での共演を示さない|
|年代・地域|「仙台 2010年代」→ grind freaks → Peaceful Collapse → 兀突骨 → 告知|同じ告知の枠を往復。別公演・作品の同定には未到達|
|公演記録|同志社大学祭 → P-MODEL → ディスコグラフィー|告知とは別の公演資料。検索は索引1件|
|文献|メトロファルス通信 1998年4月号 ↔ ライオンメリィ・伊藤ヨタロウ・メトロファルス → 伊藤ヨタロウの棚から『きどりっこ』|通信の当室解説と Internet Archive の書誌。録音への参加や再生可否は断定しない|

## 出典と範囲

- [通信](https://metrofarce.jimdofree.com/%E6%A3%9F%E5%89%B2%E9%95%B7%E5%B1%8B/metrofarce%E9%80%9A%E4%BF%A11998-4)、[作品評](https://pitchfork.com/reviews/albums/after-dinner-paradise-of-replica/)、[Trouser Press](https://trouserpress.com/reviews/after-dinner/)、[再発案内](https://record-day.jp/item/fjsp511) は既存の編集書誌を利用。data/v1/documents.csv の作品評題名と既存ID ent-0049 を照合。本文・画像は転載しない。既存の MusicBrainz コア書誌と手動の資料索引は [公開審査記録](PUBLICATION.md) に従う。
- Kaala Music; Ketchum, Matthew Birdsey (2026). [Kaala database of Japan’s underground music, Version 1.2.0](https://doi.org/10.5281/zenodo.24437019). Zenodo. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[研究ブランチの実物検証](https://github.com/mfiurotofu/onban-hakkutsu/blob/d60f098/research/prototypes/catalog_pipeline/KAALA-REAL-DATA.md) から KS001188・KD003124 の6枠を抜粋し、和訳と表示順編集を行った。再配布可能な編纂部分に限定し、今回の抜粋は表示用のみ。原画像、個別の statement_ids、band_id、印刷順、出演変更は再確認できず、推測で補わない。未同定の Peaceful Collapse と Korruption は照合・統合しない。
- 外部接続はプロキシの HTTP 403。配布先・通信・再発案内・作品評の現況は未確認。画面内で当室の解説を読み、出典リンクの宛先を照合した。外部本文の表示や音源再生は未検証。スプリット、録音・編曲・制作の役割は独立した公開根拠が揃うまで保留。

## 再現方法

`python3 check.py`（115件、公開・旧画面）、`python3 build.py`、`python3 browser_check.py --offline`（390・1280px）、`python3 publish.py 新規ディレクトリ`、`node feature_check.cjs 新規ディレクトリ/pages`（320・1280px）で成功。管理環境の file URL 制限のため直接起動は未検証。実機・スクリーンリーダー・第三者による探索評価は未実施。
