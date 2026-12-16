# 共同作業の手順

Python 3.12、Node.js 24 で検証。標準ライブラリだけで動きます。以下は初回の例です。すでに手元にある場合は git status で差分を確認し、取得済みの作業を保ってください。

```sh
git clone https://github.com/mfiurotofu/onban-hakkutsu.git
cd onban-hakkutsu
git switch main
python3 check.py
python3 build.py
```

index.html をブラウザで直接開けます。check.py は一時ディレクトリでビルドと検査を行います。Node.js がない場合は Python の検査後に不足を通知して終了します。個別に動かす場合は以下を使います。

```sh
python3 -m unittest -v
python3 build.py
node test_ui.cjs
python3 search.py --source ia 篠田昌巳
```

## 変更の流れ

1. [引き継ぎ](HANDOFF.md) で担当と未確認事項を確認。通常の共同作業は main に統一します。大規模・破壊的な実験のみ別ブランチ。共同作業者が同じファイルを変更している場合は先に範囲を相談。
2. データ追加は [調査方針](RESEARCH.md) に従い、[辞書](SCHEMA.md) と検査も合わせて更新。画面は template.html を編集。index.html、.review-cache、収集キャッシュ、秘密情報や個人の会話ログはコミット対象外です。
3. check.py を再実行。UI変更時はスマホ幅とデスクトップ幅で長い題名、戻る操作、地域絞り込み、読み物、外部リンクを確認。未実施の項目は明記。
4. 変更したファイルを選んで git add し、`git diff --cached --check` と `git diff --cached` を確認。コミット前に最新の main を確認し、通常変更は main に push します。競合時は双方の変更を保存して調整します。書き込み権限がなければフォークからのPRやパッチでも共有できます。

公開リポジトリです。認証情報の共有は不要です。レビューでは事実関係、既存データの保持、再現性を確認します。
