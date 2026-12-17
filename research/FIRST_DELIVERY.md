# 第一便　版を介して別の名義へ

基準は 141d72256d9b0400f6c608cf837e1dc9bd5245bc、作業開始時に差分なし。クラウド環境の日付 2026-12-17 に検査。未配信。

## 採録と利用範囲

[再発案内](https://record-day.jp/item/fjsp511) は今回 HTTP 403。第[七報](reports/07-cross-cultural-archives.md)と[八報](reports/08-underground-community-archives.md)が同じ個票を採録しており、LP、FJSP511、五組の英字表記が一致。レーベルは第八報の SUPER FUJI DISCS。二報は同じ原資料に由来する。照合日は報告間の照合日。発売日、初版、面・曲順、共演、動画と録音の対応は採録しない。既存の Mirrors は曲名等であり、既存の版・名義 ID に接続する根拠もない。収録名義のキーは当該案内を読むためのページ内の識別子で、演奏者の典拠 ID ではない。台帳への昇格は別途審査する。

- 手入力の最小書誌、原個票へのリンク、自作の案内のみを保存・表示。掲載本文、写真、音源、API 応答は取り込まない。帰属は資料に明記。原サイトの転載・再配布条件や期限は未確認。一括配布許諾を推定しない。
- `data/v1/features.json` の各資料を許可単位とし、`features.pages` で先に除外してから資料・版・名義・特集のリンクを生成する。共通の版書誌と編集文は残る根拠のすべてで裏付けられる内容に限る。資料ごとに異なる内容は共通欄に置かない。`display` は HTML のみ、`bulk` は HTML と JSON。未判定、撤回、期限切れは両方から除く。期限は ISO 日付の当日まで。撤回時には単一 HTML も再生成し、静的ページは新しい出力先の一式に置き換える。古い配布物の回収は自動化していない。
- `build.catalog()` → 単一 HTML の D.features → 特集索引・個票。`features.py` は同じ関数から静的な 8 ページを作る。`export_catalog.py` は bulk=True を指定して land を外す。現状の JSON の features は空。既存の views CSV 由来の metrics、artwork の URL、IA の説明、候補、外部リンクは従来の別経路のまま。特集には転用していない。従来分の配布条件の全件監査は未実施。今回フィードは生成しない。

## 検品記録

Python 3.12.14、Node 24.22.3、Chromium 156。標準検査は変更前後とも実行。Python の失敗で check.py が中断するため Node は独立実行した。

| 対象 | 結果 |
|---|---|
| python3 check.py | 変更前 99/101、変更後 103/105。いずれも test_discover_channels の test_multiple_queries と test_music_sample_gate が失敗。実装は同一検索語でも動画2本で採用し、音楽7/10も通す。テストは両方を除外。今回変更なし |
| python3 build.py、node test_ui.cjs | 成功。任意パスの生成物も一致。旧検索の空欄、篠田、Compostela、Mirrors、After Dinner、MR.KITE、FJSP511 の資料 URL・順序が変更前後で一致 |
| python3 browser_check.py | 直接起動は変更前後とも 390px で終了コード -6。クラウドの file 閲覧制限もあり、同じ検査 HTML を Playwright のオフライン応答で読み込み、両版で 390・1280px 成功 |
| P1・R1 | 静的な特集→版→資料→版→名義、資料直入を JS 無効で確認。架空の二名義には版へのリンクだけを生成。既存の共演線は不変。別発行元や別録音の網羅試験は未実施 |
| D2 | 特集の外部リンクは提供元付きの書誌のみ。sourceMatrix の reading だけに現れ、試聴・購入・自動再生はゼロ。れきおんや楽譜展示映像の実物検証は未実施 |
| F1 | test_features.py で表示限定、配布可、期限切れ、非公開を単一 HTML・静的 HTML・JSON で検査。別根拠の維持と唯一の根拠の撤回、重複 ID も検査 |
| U1・U3 | IME イベント、live・YouTube・題名順・50件展開、戻る・進む、位置とフォーカス、旧ハッシュ・旧しおり、保存拒否、別コンテキストの共有を確認。初期表示の archive.org への画像要求を明示操作に変更。特集試験中の第三者通信なし |
| U4 | 320・1280 CSS px で Tab・Enter、リンクの高さと遮蔽、横幅を確認。実機、TalkBack、VoiceOver、初見の人による試験は未実施 |

単一 HTML は 3,062,820 → 3,071,183 バイト。上記7入力を各幅1回ずつ計測し、同期 filter 処理は変更前 4.1–21.0 ms、変更後 4.0–62.0 ms。並行処理のある環境での参考値で、描画完了時間や速度の優劣を示さない。

### 追加検査の再現

単一 HTML の生成後、Node から Playwright を利用できる環境で実行。Chromium の場所は環境変数 CHROMIUM で指定可能。閲覧者には不要。

```sh
python3 -m unittest test_features
python3 build.py
node test_ui.cjs
out=$(mktemp -d)
python3 features.py "$out/pages"
ONBAN_SHOTS="$out" node feature_check.cjs "$out/pages"
```

今回の画面記録と静的ページは Git 対象外の reports/first/ に保存。差し戻しは第一便だけをコミットした後ならそのコミットを revert し、単一 HTML を再生成、静的ページの配信対象を元に戻す。未コミット時は基準との差分から第一便の箇所と追加ファイルだけを外す。しおりや調査台帳の移行は不要。
