---
title: スクリプトの引数 ($1, $#, "$@")
categories: [変数・引数, 罠・安全対策]
---

スクリプト実行時に後ろから渡された値（位置パラメータ）をスクリプト内で受け取る仕組み。

## 主な特殊変数
例：`./main.sh sample.log ERROR` で実行したとき

- `$0`：スクリプト自身の名前（`./main.sh`）
- `$1`：1つ目の引数（`sample.log`）
- `$2`：2つ目の引数（`ERROR`）
- `$#`：渡された引数の個数（`2`）
- `"$@"`：渡されたすべての引数（1つずつの区切りを保ったまま展開）

## 使用例

```bash
#!/usr/bin/env bash

# 冒頭で意味のある変数名に受け取ると読みやすい
target_file="$1"
keyword="$2"

echo "Args count: $#"
echo "File: $target_file"
echo "Keyword: $keyword"

match_count=$(grep -c "$keyword" "$target_file")
echo "Matches: $match_count"
```

```bash
#!/usr/bin/env bash

# "$@" を使うとスペース入りの複数ファイル名も壊さず別コマンドへ渡せる
echo "Files: $#"
wc -l "$@"
cat "$@"
```

## 引数チェックと変数代入の定番テンプレート

スクリプトの冒頭では、以下の順番で引数を処理すると安全で見通しが良くなる。

1. **引数の個数チェック**（`$#`）
2. **名前付き変数への代入**（`src_dir="$1"` など）
3. **値の中身チェック**（`! -d` / `! -f` など）と本処理

```bash
#!/usr/bin/env bash

# 1. 引数の個数チェック
if [[ $# -ne 2 ]]; then
    echo "Usage: $0 <src_dir> <backup_dir>"
    exit 1
fi

# 2. 個数が保証された直後に、名前付き変数へ代入
src_dir="$1"
backup_dir="$2"

# 3. 以降は名前付き変数でチェック＆本処理
if [[ ! -d "$src_dir" ]]; then
    echo "Error: Source directory not found: $src_dir"
    exit 1
fi
```

個数チェックより先に `src_dir="$1"` を書くと、将来 `set -u`（未定義変数をエラーにする設定）を有効にした際、引数不足時に Usage を表示する前に `$1: unbound variable` で終了してしまう。個数チェックの直後に代入すれば安全で、以降のチェックも名前付き変数で統一できる。

## shift で先頭の引数を取り除く

「第1引数＝出力先ディレクトリ、第2引数以降＝複数の対象ファイル」のように受け取るとき、`shift` で `$1` を取り除くと、残りの引数だけを `"$@"` でそのまま処理できる。

```bash
if [[ $# -lt 2 ]]; then
    echo "Usage: $0 <backup_dir> <file1> [file2 ...]" >&2
    exit 1
fi

backup_dir="$1"
shift   # 先頭の $1 を取り除き、残りの引数だけを "$@" にする

for file in "$@"; do
    echo "Target: $file -> $backup_dir"
done
```

## 注意点
- **`$@` は必ず `"$@"` とダブルクォートする**：クォートなしで `$@` と書くと、`"my notes.txt"` のような空白入り引数が `"my"` と `"notes.txt"` に分裂してしまう。
- **`$*` ではなく `"$@"` を使う**：`"$*"` は全引数を 1つの文字列に結合してしまうため、複数ファイルをコマンドへ渡す用途には `"$@"` が適している。
- 10番目以降の引数は `$10` ではなく `${10}` と書く（`$10` は `$1` + `0` と解釈される）。
- **引数が 0 個の状態で `shift` を実行するとエラーになる**：`shift` を使う前に必ず `$#` で引数の個数をチェックしておく。
