# Muse への引き継ぎ　音盤発掘室・第二次改修

## レビューの起点

[第一便 PR #8](https://github.com/mfiurotofu/onban-hakkutsu/pull/8) の `feat/exploration-index`（e3ab237）から `feat/discovery-routes` を分岐。第二便の実装・検品記録は 3035f3d まで。その後の変更は本文書のみ。第二便の PR の base は第一便。**第二便をマージすると第一便のブランチが変わる**ため、レビュー時は差分の確認に留める。

- 第一便は main 917326d に未反映だった収集停止・公開審査・特集（0e889e8 まで）も含む。共通索引以降は c7409cf から。
- 第二便単独の差分は `git diff e3ab237...3035f3d`。46cc990 が入口と件数、75f5227 が資料と告知、d4f60b6 が独自解説と検索導線、3035f3d が検品記録。

## 画面で確かめる順序

1. **第一便**　音盤検索で Víctor Jara を引き、原曲を手掛かりに『COMPOSTELA』→ 篠田昌已 → 楽団 Compostela → 『歩く人』と辿る。作品と楽団は別ID。参加と所属の根拠を読み、一覧に戻って検索語・位置・フォーカスを確認する。
2. **第二便**　「メトロファルス通信」で1998年4月号を開く。メトロファルス、ライオンメリィ、伊藤ヨタロウの各ページから同じ号に戻れる。伊藤の棚から『きどりっこ』の書誌にも移れる。第一便で漏れていた直接関係のない掲載名義も対象になった。
3. **発掘から**　SUPER FUJI DISCS → FJSP511 → MIRRORS は同じ盤の収録表記。別作品の実例は Brazil Classics 4 → Tom Zé → Todos os olhos。RecRec Music → Paradise of Replica → After Dinner → 作品評では仮登録表示を確認する。
4. **公演から**　「同志社大学祭」は索引1件。「仙台 2010年代」は grind freaks の告知へ。6枠のうち Peaceful Collapse と Korruption は未同定。出演実績や他の名義との同一性は確定していない。

[第一便の検品記録](EXPLORATION-01.md)・[第二便の検品記録と原資料](EXPLORATION-02.md) も参照。

## 既存設計と第三便の変更箇所

[画面設計](../DESIGN.md) の青い看板、レコード、五タブ、単一HTMLを維持。将来の「索引」は音盤検索・名義・文献等、「発掘」は寄り道の入口と関係ページに対応する。「発掘机」に近い現行機能はURL単位のしおり。再読み込みを越えて探索経路を保存する機能は未実装。追跡・自動再生は導入していない。

|変更したいこと|主要ファイルと責務|
|---|---|
|資料を追加・訂正する|data/permanent/notes.json は見出し・掲載名義・役割・短評、records.json は作品・版・曲等、notices.json は告知と枠、features.json は特集。data/references/ はリンク。IDと列は [SCHEMA.md](../SCHEMA.md) を参照|
|公開範囲を判断する|data/publication.json は経路別条件・承認ハッシュ・撤回。publication.py が審査済みの行を抽出し表示と一括配布を分ける。出典と変更内容を審査してからハッシュを更新する。旧CSVを直接表示しない|
|収集と期限を管理する|collection_policy.py と .github/paused/ は収集停止、temporary_data.py は期限付き処理、audit_inputs.py は旧入力監査。再開判断には [公開運用記録](PUBLICATION.md) を参照|
|検索・状態を変更する|template.html は searchCatalog、五タブ、しおり、snapshot / restore、旧 openNode の絞り込みと関係図。archive.css が画面と狭幅の調整を担当|
|関係を追加する|exploration.js の relationIndex が順逆・文献・版・公演を公開行から構築。record.js の records.bySubject は資料側の明示IDを逆引き。hasRoute と openEntityPage は固定ページの入口と表示、recordAnchor は履歴・復帰を担当|
|新しい入口を作る|archive.js は発掘の入口、特集、関係図の枝。research.js は索引件数、レーベル、版、出典。concert.js は公演記録と告知を別経路で扱い、track.js は曲と収録資料、outbound.js は外部検索を扱う|
|生成・配布する|build.py が生成元を単一HTMLに統合。features.py は特集と静的ページ、export_catalog.py は配布用JSON、publish.py は新規ディレクトリへの組み立て。生成物を直接編集しない|
|回帰を検査する|test_publication.py は撤回・配布・通信禁止、test_ui.cjs は索引と画面ロジック、browser_check.py は基本操作、feature_check.cjs は実際の経路・固定URL・キーボード・しおりを検査|

## 検品の再現

リポジトリ直下で実行。ブラウザ検査には Chromium と Node.js の Playwright が必要。以下の手順はローカル生成まで。

```sh
python3 check.py
python3 build.py
python3 browser_check.py --offline
out=$(mktemp -d)
python3 publish.py "$out/site"
node feature_check.cjs "$out/site/pages"
```

第一便は Python 114件、第二便は115件。両便とも公開・旧版UI、オフラインビルド、390/1280pxの基本操作と320/1280pxの探索検査に合格。引き継ぎ時に 3035f3d で check.py を再実行し115件と両UIの合格を確認。画面検査は各便の実施記録による。管理環境で file URL が拒否されたため直接起動、実機、読み上げは未検証。

## 次に確認する根拠

- Kaala は [実物調査](https://github.com/mfiurotofu/onban-hakkutsu/blob/d60f098/research/prototypes/catalog_pipeline/KAALA-REAL-DATA.md) の KS001188 / KD003124 を抜粋。CC BY 4.0 の帰属と改変表示を維持。別公演への接続には個別の band_id・statement_ids、取消、原表記の確認が残る。枠のローカルキーを演奏者IDに流用しない。
- MIRRORS の別作品、スプリット盤、録音・編曲・制作は根拠不足。外部検索リンクと登録済みの関係を区別する。名義一致だけで統合せず、追加時は資料からの逆引きと撤回後の消失も検査する。
- 公式サイト等への接続はプロキシで HTTP 403。外部本文、試聴の可否、最新規約は未確認。確認済みの範囲は当室の解説、書誌、リンク先文字列まで。旧公開履歴や外部配信先の残存資料についても審査が残る。
