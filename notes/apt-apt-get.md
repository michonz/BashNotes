---
title: apt, apt-get
categories: [パッケージ管理]
---

Debian / Ubuntu 系 Linux でソフトウェア（パッケージ）のインストール・更新・削除を行う。

## よく使うサブコマンド
- `sudo apt update`: パッケージの最新情報(リスト)を取得する
- `sudo apt upgrade`: インストール済みパッケージをまとめて更新する
- `sudo apt install <pkg>`: 指定したパッケージをインストールする
- `sudo apt remove <pkg>`: パッケージを削除する（設定ファイルも含めて消す場合は `purge`）
- `sudo apt autoremove`: 依存関係で不要になった古いパッケージを削除する
- `apt search <語句>`: パッケージをキーワード検索する
- `apt show <pkg>`: パッケージの詳細情報を表示する
- `apt list --installed`: インストール済みパッケージを一覧表示する

## よく使うオプション
- `-y`: 確認プロンプト（[Y/n]）に自動で y と答える
- `-q`: 進捗や冗長な出力を抑えて静かに実行する
- `-s`: 実際にはインストールや削除・更新を行わず、何が起きるかシミュレーションだけする
- `-f`: 依存関係が壊れている状態を修復しながら進める

## 使用例

```bash
# パッケージ一覧を更新してからインストールする
sudo apt update && sudo apt install -y shellcheck

# システム全体を最新化し、不要なパッケージを整理する
sudo apt update && sudo apt upgrade -y && sudo apt autoremove -y

# パッケージを検索・詳細確認する
apt search tealdeer
apt show shellcheck
```

## 注意点
- `install` や `upgrade` の前には、まず `sudo apt update` でパッケージ一覧を最新化しておく。
- インストール・更新・削除などの変更操作には `sudo` が必要。
- シェルスクリプトで自動化する場合は、対話向け出力仕様が変わり得る `apt` ではなく `apt-get` の利用が推奨される。
