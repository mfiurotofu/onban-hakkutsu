# 研究ノート 01 — 出典ごとの主張を残す音楽関係グラフ

作成: 2026-12-18 / Parallel Research: \`resp_35f78adf-b8f7-4e55-bc5c-02c951e04808\`

> **研究上の結論:** 「AとBがつながる」という辺の前に、「資料Sの箇所Lに、範囲Qについて、主張Cが記載される」を保持する。同定判断（この表記は誰か）と、記録内容の主張（この盤に誰と印刷されたか）も分ける。**これは実装方針の検討資料であり、Codexへの作業指示でも現行サイトの確定仕様でもない。**

## 研究の動機と現行構造の観察

音盤発掘室は動画検索・盤の目録・関係を辿る遊びを同時に扱う。関係を増やす過程で、同じコンピの異なる曲に載る二組を「共演者」とする誤り、盤全体のクレジットを全曲へ配る誤り、後年の回想を当日の公演記録とする誤りを防ぐ必要がある。確認できる断片が少なくても、断片自体は面白い探索の入口になる。

2026-12-18にGitHub mainを参照して確認したこと:

- \`registry.py\`: \`data/v1/\` のCSVを読み、\`entity_id\` などの参照整合性と名義ラベルを検証する。原表記の正規化 \`fold\` はあるが、これだけで人物同定する設計ではない。
- \`data/v1/entity_links.csv\`: \`subject_id,predicate,object_id,detail,valid_from,valid_to,source_url,source_detail\`。出典URL・自由記述はあるが、個別の主張ID、箇所ID、賛否、出典系統を表す独立列はない。例の \`member_of\` と空欄の日付から、同時期の在籍・同一舞台出演を推論してはならない。
- \`data/v1/discogs_credits.csv\`: \`release_id,artist_id,name,role,tracks,checked_at\`。曲位置 \`tracks\` が空の行がある。空欄は範囲不明であり、明示的な全曲クレジットと同一視しない。
- \`data/v1/source_credits.csv\`: 上記確認時はヘッダーだけだった。既存の現物・公式サイトのクレジット解析を単に「収集済み」と見なさない。
- \`reconcile_identities.py\` には Discogs / Wikidata 識別子の一致と矛盾を使う審査ロジックがある。これを廃止して汎用の類似度スコアへ置き換えない。
- \`build.py\` の \`catalog()\` からの派生データ公開条件は、別途フィールドごとに検査が必要。

**現行ファイルを全て精読した、という記録ではない。** 上記を基にした追加研究と、導入前にCodex側で確認してほしい論点のリストである。

## 1. 音楽を表す単位を混同しない

[MusicBrainz Schema](https://musicbrainz.org/doc/MusicBrainz_Database/Schema) と [Recording](https://musicbrainz.org/doc/Recording) に従い、\`Work\`（楽曲などの創作作品）、\`Recording\`（収録された演奏・録音）、\`Release Group\`（作品群）、\`Release\`（個別発行版）、\`Track\`（その版の収録枠）を区別する。同じ曲名＝同じWorkでもRecordingでもない。ある録音が複数版に載る可能性はあるが、それは別々の収録枠が同じRecordingへ根拠付きで結びつくことを意味する。

[MusicBrainz Artist Credits](https://musicbrainz.org/doc/Artist_Credits) ではアーティストIDと印刷等の表示名、接続句を別に表現する。表記揺れは検索対象になっても、新しい人物やバンドの根拠にはならない。関係の型・方向・属性は [Relationship Types](https://musicbrainz.org/relationships) を参考に明示する。

[Discogs Master Release guidelines](https://support.discogs.com/hc/en-us/articles/360005055493-Database-Guidelines-16-Master-Release) のMasterも「個別版の束」。MusicBrainz Release Groupと無検証で等値にしない。[Credits guidelines](https://support.discogs.com/hc/en-us/articles/360005006834-Database-Guidelines-10-Credits)の曲位置指定が空白なら、盤単位のクレジットの「全曲か不明か」を直ちに確定できない。原表記、役割、原スコープ、収録位置を保存し、曲単位への自動展開は明示的な根拠がある場合に限定する。

## 2. 出典の「所在」だけでなく「何を主張したか」を持つ

参考: [W3C PROV-O](https://www.w3.org/TR/prov-o/) は資料・活動・担当者の来歴を、[Web Annotation](https://www.w3.org/TR/annotation-model/) は資料の選択箇所を、[Linked Art Attribute Assignment](https://linked.art/model/assertion) は帰属判断自体を記述する。巨大なRDF基盤を今すぐ採用する必要はない。**同じ発想をPython/CSVに適用する。**

最小の論理モデルは以下。すでに近いデータがあれば拡張して重複CSVを作らない。

| 概念 | 必須の属性・役割 |
|---|---|
| Source | 安定ID、資料種別、原題、号/版、作者や提供者、原URL、利用条件、確認日 |
| Assertion | 安定ID、主体、述語、対象または原文値、役割、対象版・曲・公演回・記事などの適用範囲 |
| Evidence | 主張ID、資料ID、頁・段・面・曲位置・時間位置、支持/反証/言及、観察日、出典系統 |
| Decision | 主張または名寄せ候補、保留/採用/不採用/撤回、判断理由、判断日時、旧判断への参照 |
| Derived link | 採用済み主張からビルド時生成する往復リンク。編集の正本にはしない |

既存の \`entity_links.csv\` は互換性を保つこと。正本をいきなり移行して旧リンクやしおりを壊さない。版・現物・記事の特定箇所に対する出典確認ができないときは、原資料へのリンクと留保付きの候補だけ残す。出典から導出した逆引きは、必ず元の主張IDに戻す。

時間の精度は [EDTF](https://www.loc.gov/standards/datetime) の原則を参照。年しか分からないものを1月1日に変換しない。資料発行日、予定日、実演確認日、取得日、審査日を別にする。素材の転載可否が不明なら、頁・曲位置を示すだけにし、本文テキストをセレクタに複製しない。

## 3. 同じソースの転載は「独立した三票」ではない

[データ融合と出典依存性に関する研究](https://www.vldb.org/pvldb/vol2/vldb09-pvldb47.pdf) は、転載元を共有するソースの数え方の問題を論じる。ライナー→Discogs→個人ブログなら入口は三つでも、同一の印刷情報が由来である可能性がある。独立して再検証した記事と区別し、\`origin_key\` や由来関係を持つ。由来不明は「独立」と判定しない。

資料の証明力は述語に依存する。公演フライヤーは「予定を告知した」ことの根拠になっても「当日演奏した」ことの確証ではない。雑誌の目次は記事の所在を裏づけても記事本文の事実を裏づけない。訂正・撤回・リンク切れ・権利による非公開も別の状態で扱う。無記載は反証ではない。

## 4. 名寄せにFOSSをどう使うか

- [OpenRefine](https://openrefine.org/docs/manual/reconciling) / [Reconciliation Service API](https://reconciliation-api.github.io/specs): 表記の正規化、型付き候補生成、審査作業の補助に適する。スコアは同一人物である確率でも公開確定でもない。まずCSV往復で試し、サーバーアダプターは必要性が出てから。
- [Python Record Linkage Toolkit](https://github.com/J535D165/recordlinkage): 品番・レーベル・媒体などの比較特徴を選んで候補生成を検証する用途。blockingを誤ると候補を見逃すので複数の候補集合を合成する。
- [Splink](https://github.com/moj-analytical-services/splink): 数量と正負の審査標本が十分になってから。日本語・ローマ字・読みの派生特徴を独立な証拠として数えない。自動クラスタ統合は見送り。
- [MusicBrainz Picard / AcoustID](https://picard-docs.musicbrainz.org/en/latest/tutorials/acoustid.html): 合法的に利用できる音声ファイルの録音候補に有効。ただし指紋一致でも特定版の品番や作者・出演者は確定しない。アップロード・送信規約を別途確認。

初期は、確定済みの型付き外部ID対応だけを自動再利用し、名前の類似は候補止まり。評価には、同名別人・異なる型の同名・同じ盤の別版・同日同会場の別公演など**間違えやすい反例**を優先する。誤統合ゼロを重要な検品項目とし、候補再現率・保留率・審査時間は別々に測る。

## 5. 実装するなら「小さな検証可能な差分」

1. 現行CSV・生成処理の読み込みと、実際に不確かな辺がどの表示へ出るかを一件追跡。録音/曲枠/版/クレジットのどの範囲か確かめる。新規データ投入前に元の挙動をテスト保存。
2. 出典の安定IDと箇所ID、主張・同定審査を追加できる最小経路を作る。旧行・URLとの互換を保持。タイプの異なる対象を直接統合しない。
3. \`track_on_release\`、\`printed_credit\`、\`scheduled_for\` など述語ごとに端点型・範囲・逆引きの条件を定め、採用できるものだけ往復リンクを派生。原典で曲位置が空欄なら個別曲への辺は生成しない。
4. 反証・資料訂正・審査撤回をfixtureに入れ、旧辺の派生物すべて（検索、図、個票、配布物）から取り除けるか検品。古い公開成果物の再出現にも注意。
5. 関係棚は「この盤に同収録」「この録音のクレジット」「同じ公演の告知」「記事で言及」を違う見出しに分ける。図を見なくても同じ根拠を文字で読めること。

**研究上の別軸**: [CIDOC CRM/LRMoo](https://cidoc-crm.org/lrmoo/fm_releases) は作品・表現・実物を分ける概念上の参考になるが、クラス番号を流用せず今は保留。Wikidataの [statement qualifiers/references](https://www.wikidata.org/wiki/Help:Statements) は限定子と根拠の区別の参考になる。ActivityStreamsの導入、RDFの全面導入、大規模学習モデルは現状では不要。

## 6. 誤同定の回帰fixture

| ケース | 合格条件 |
|---|---|
| [P-MODEL公式](https://susumuhirasawa.com/discography/p-model) の同名アルバムと [別製品ページ](https://www.universal-music.co.jp/p-model/products/upjy-9155) | バンド名・作品群・個別版を同じIDにしない。録音同一を推定しない。 |
| [GOZIRA SPECIAL DINNER FJSP511](https://record-day.jp/item/fjsp511) のMIRRORSと別収録名義 | コンピ盤を中間に辿れる。共演や同一録音への直接辺を作らない。 |
| 架空の横川理彦/メトロファルス同名候補（合成テスト） | person/groupの自動統合を拒否。実際の所属関係をテストから生成しない。 |
| 合成:同一曲名の別Work/別Recording、同じRecordingの別盤収録 | 作品、録音、収録位置を区別。 |
| 合成:同日同会場、昼夜二公演、告知と中止と回想 | 予定と実績を混ぜない。 |
| 合成:転載三件・独立資料一件・撤回 | URL件数を独立証言数にしない。撤回した辺は派生表示から消える。 |
| 合成:空白クレジット、記事の改版、非公開引用 | 全曲への不当展開なし。旧アンカーの誤適用なし。非公開本文のビルド混入なし。 |

## 7. 利用条件 — 実装前の要調査

規格としての出典設計と、他社データを自サイトに保存・公開する許可は別問題。

- [Discogs API利用規約](https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use): CC0区分と制限対象データ、API取得後の表示・鮮度条件を、フィールドと取得経路ごとに確認する。Discogsダンプの条件とAPIの条件を同一視しない。
- [MusicBrainz Data License](https://musicbrainz.org/doc/About/Data_License): Core CC0とSupplementary等の別条件を分ける。
- [YouTube APIポリシー](https://developers.google.com/youtube/terms/developer-policies): APIデータの期限、更新、削除、映像・音声再利用を別に確認する。
- [Bandcamp利用規約](https://bandcamp.com/terms_of_use): 自動収集・転載について別途法的・契約的な確認が必要。公開ページの存在をスクレイピング許可と解釈しない。
- [Internet Archive権利情報](https://help.archive.org/help/rights): IA収録＝自由再配布ではない。元資料へのリンクを基本にする。

**留保:** 本ノートは規約遵守の監査完了を意味しない。既存サービスの即時停止や公開データ削除を、研究の段階で自動決定しない。対象API・保存経路・許可される表示形式を具体的に調べ、運用上の変更は別途判断する。

**次の技術調査候補:** 「現行の各自動取得ジョブがどのデータをどの期間保存し、何を静的HTMLとJSONに同梱しているか」の実測監査。ソフトウェアがFOSSでも、取得データの権利が自動的にオープンになるわけではない。
