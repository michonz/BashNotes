# BashNotes 運用・編集ルール

## プロジェクト概要
- Markdown で管理する bash コマンド辞典・チートシートサイト（GitHub Pages 静的サイト）。
- 外部パッケージには依存せず、Python 3 標準ライブラリと素の HTML / CSS / JavaScript のみで構成する。

## ディレクトリ構成
- `notes/` : コマンド・メモの Markdown ファイル（1ファイル＝1記事）
- `src/` : サイトのフロントエンド（`index.html`, `style.css`, `app.js`）
- `scripts/build.py` : `notes/*.md` を解析して `dist/`（HTML / 静的アセット / `notes.json`）を生成するビルドスクリプト
- `.github/workflows/deploy.yml` : `main` ブランチへの push 時に GitHub Pages へ自動デプロイするワークフロー
- `dist/` : ビルド出力先（GitHub Actions で生成するため `.gitignore` により Git 管理外）

## 記事の追加・編集ルール
- 1コマンド（または1テーマ）につき1つの `.md` ファイルを `notes/` に作成する（ファイル名は英数字・ハイフン推奨）。
- 雛形として `notes/_template.md` を利用する（`_` または `.` 始まりのファイルはビルド時に除外される）。
- 先頭に frontmatter として `title` と `categories` を記載する。
  - 基本カテゴリ：`ファイル操作`, `テキスト処理`, `検索`, `パイプ・リダイレクト`, `ワンライナー`, `罠・安全対策`
  - 基本カテゴリ以外の名前も `categories` に指定でき、サイドバーのカテゴリ一覧に自動追加される。
- 使用例は ` ```bash ` 〜 ` ``` ` のフェンスドコードブロックで記載する（画面上ではダーク表示＋コピーボタン付きになり、コード内のコマンドやオプションも検索対象に含まれる）。
- 文体は敬語（「〜コマンドです。」など）を使わず、常体（「〜する。」など）で簡潔に統一する。

## ビルド・確認ルール
- `src/`、`scripts/build.py`、`notes/` を変更した後は、ローカルで以下を実行してエラーなくビルドできることを確認する。
  - ビルド：`python3 scripts/build.py`
  - ローカルプレビュー：`python3 -m http.server -d dist 8000`
