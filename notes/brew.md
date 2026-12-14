---
title: brew
categories: [パッケージ管理]
---

macOS（および Linux）で CLI ツールやアプリをインストール・管理する Homebrew のコマンド。

## よく使うサブコマンド
- `brew update`: Homebrew 本体とパッケージ定義一覧を最新化する
- `brew upgrade`: インストール済みパッケージをまとめて更新する
- `brew install <pkg>`: CLI ツールをインストールする（GUI アプリは `--cask` を付ける）
- `brew uninstall <pkg>`: パッケージを削除する
- `brew search <語句>`: パッケージをキーワード検索する
- `brew info <pkg>`: バージョンや注意点（`PATH` 設定など）を確認する
- `brew list`: インストール済みパッケージを一覧表示する
- `brew cleanup`: 古いバージョンやキャッシュを削除して空き容量を確保する
- `brew doctor`: Homebrew 環境に問題がないか診断する

## よく使うオプション
- `--cask`: GUIアプリのみを対象にする
- `--formula`: CLIツールやライブラリなど、Cask ではなく Formula のみを対象にする
- `--dry-run`: 実際には実行せず、どんな処理が行われるかだけ表示する
- `--greedy`: 自動更新の仕組みを持つ Cask アプリも「古くなっている」とみなして更新対象に含める

## 使用例

```bash
# CLI ツールをインストールする
brew install shellcheck

# GUI アプリ（Cask）をインストールする
brew install --cask visual-studio-code

# 全体を最新化して古いキャッシュを整理する
brew update && brew upgrade && brew cleanup

# PATH 設定などの案内を確認する
brew info coreutils

# 環境の問題を診断する
brew doctor
```

## 注意点
- Homebrew は原則 `sudo` を付けずに実行する。
- install時には基本的にupdateは内部処理されるのでしなくてよい。
- `coreutils` や `gnu-sed` など macOS 標準コマンドと名前が被るツールは、デフォルトで `g` プレフィックス付きになるものがある。標準名で使いたい場合は `brew info <pkg>` に表示される `PATH` 設定を確認する。
