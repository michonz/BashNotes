---
title: mktemp と trap（一時ファイルと自動後片付け）
categories: [ファイル操作, 罠・安全対策]
---

衝突しないランダム名の一時ファイル・一時ディレクトリを安全に作成する `mktemp` と、スクリプト終了時に必ず後片付け関数を実行する `trap` の組み合わせ。

## 基本構文
- `tmp_file=$(mktemp)`: ランダム名の一時ファイルを作成し、そのパスを返す
- `tmp_dir=$(mktemp -d)`: ランダム名の一時ディレクトリを作成し、そのパスを返す（複数の一時ファイルをまとめて消せて管理しやすい）
- `trap cleanup EXIT`: スクリプト終了直前（正常終了・`exit 1`・`set -e` による途中終了・`Ctrl+C` のすべて）に `cleanup` 関数を自動実行する

## 使用例

```bash
#!/usr/bin/env bash
set -euo pipefail

usage() {
    echo "Usage: $0 <target_file>" >&2
}

# set -u 対策と空文字 rm 防止のため、先に空文字で初期化する
tmp_dir=""

cleanup() {
    if [[ -n "$tmp_dir" && -d "$tmp_dir" ]]; then
        rm -rf "$tmp_dir"
    fi
}

if [[ $# -ne 1 ]]; then
    usage
    exit 1
fi

target_file="$1"
if [[ ! -f "$target_file" ]]; then
    echo "Error: File not found: $target_file" >&2
    exit 1
fi

# mktemp の直前（または cleanup 定義の直後）に trap を登録する
trap cleanup EXIT
tmp_dir=$(mktemp -d)

sed -e '/^#/d' -e '/^$/d' "$target_file" | sort -u > "$tmp_dir/sorted.txt"

# 加工結果が空なら元ファイルを上書きせず終了する（このときも trap で自動削除される）
if [[ ! -s "$tmp_dir/sorted.txt" ]]; then
    echo "Error: No valid entries found in: $target_file" >&2
    exit 1
fi

mv "$tmp_dir/sorted.txt" "$target_file"
lines=$(wc -l < "$target_file")
echo "Updated: $target_file ($lines entries)"
```

## 注意点・よくある罠
- **`trap` はその行を通過した時点で登録される**：スクリプト末尾に書くと、途中で `exit 1` やエラー終了した際にまだ登録されておらず `cleanup` が実行されない。必ず `mktemp` の直前（または `cleanup()` 定義の直後）に配置する。
- **`tmp_dir=""` の初期化と空文字ガード**：`set -u` 下での未定義エラーや、空文字に対する `rm -rf` 事故を防ぐため、`tmp_dir=""` で初期化し、`[[ -n "$tmp_dir" && -d "$tmp_dir" ]]` を確認してから削除する。
- **bash では `trap cleanup EXIT` 単独が基本**：`Ctrl+C`（`INT`）や `TERM` で中断したときも最終的に `EXIT` が発火するため、`EXIT INT TERM` と並べると `cleanup` が 2 回実行されることがある。
- **Linux / macOS の互換性**：引数なしの `mktemp` / `mktemp -d` は Linux（GNU）・macOS（BSD）共通で動作する。固定名（`file.tmp` 等）を避けることで既存ファイルの上書きや同時実行時の衝突を防げる。
- **ShellCheck の `SC2329`（`this function is never invoked`）誤検知**：スクリプト末尾に `exit 0` があると、`trap cleanup EXIT` から間接的に呼ばれる `cleanup()` が「未使用関数」と誤検知されることがある。関数定義の直前に `# shellcheck disable=SC2329` を付けるか、末尾の `exit 0` を省略して対処する（実際の bash 実行ではどちらでも `trap` は正常に動く）。
