---
title: xargs
categories: [パイプ・リダイレクト, 検索, 罠・安全対策]
---

標準入力から受け取った値を、後ろに指定したコマンドの「引数」に変換して実行するコマンド。`find` で見つけた複数ファイルへの一括操作が定番。

## よく使うオプション
- `-0`：区切り文字として空白や改行ではなく NUL 文字（`\0`）を使う（`find -print0` とセット）。
- `-r`（`--no-run-if-empty`）：入力が空（0件）のとき、後ろのコマンドを実行せずに終了する。
- `-I {}`：受け取った値をコマンド末尾ではなく、`{}` の位置に1つずつ差し込んで実行する。

## 使用例

```bash
# find で見つけた全 .log ファイルを安全に grep へ渡す（空白入りファイル名＆0件対策）
find "$search_dir" -type f -name "*.log" -print0 | xargs -0 -r grep -Hn "$keyword"

# 引数をコマンドの途中に差し込みたいときは -I {} を使う
find "$search_dir" -type f -name "*.log" -print0 | xargs -0 -r -I {} cp {} backup/
```

```bash
# find × xargs × sed × awk で複数ログを一括加工・集計する
find "$log_dir" -type f -name "*.log" -print0 \
    | xargs -0 -r sed -e '/^#/d' -e '/^$/d' -e 's/ms$//' \
    | awk '{ total++; if ($5 >= 500) err++; sum += $6 } END { print total, err, sum }'
```

## 注意点
- **パイプ `|` だけでは引数にならない**：`find ... | grep "ERROR"` と書くと、`grep` はファイルの中身ではなく「ファイル名の一覧そのもの」を検索してしまう。ファイルの中身を検索させたいときは `xargs` で引数として渡す。
- **空白入りファイル名への対策**：`find` と `xargs` をそのままつなぐと `"my worker.log"` のような空白を含むファイル名が途中で分裂する。必ず `find ... -print0 | xargs -0` をセットで使う。
- **0 件時の空実行を防ぐ（`-r`）**：Linux（GNU 版）の `xargs` は入力が空でも後ろのコマンドを 1 回起動してしまい、`grep` 等が標準入力待ちで止まることがある。`-r` を付けておくと空入力時に実行されない（macOS の BSD 版はデフォルトで空入力時に実行しない）。
