---
title: 関数と local / return
categories: [制御構文, 罠・安全対策]
---

繰り返し使う処理や責務を名前付きブロックにまとめ、スクリプトを読みやすく保守しやすくする仕組み。

## 基本ルール
- **定義**：`関数名() { ... }`（呼び出す位置より**上**に定義する）
- **呼び出し**：`関数名 引数1 引数2`（`()` は付けず、普通のコマンドと同じように書く）
- **関数内の引数**：`$1`, `$2`, `$@`, `$#` はその関数に渡された引数に切り替わる（`$0` はスクリプト名のまま）
- **`local` 変数**：関数内だけで使う変数には必ず `local` を付ける（省略するとグローバル変数になり、外側の同名変数を上書きする）
- **`return` と `exit`**：`return 0` / `return 1` は終了ステータス（`0`〜`255`）を返して**関数だけ**を抜ける。`exit` はスクリプト全体を終了させる。文字列や計算結果を返したい場合は関数内で `echo` し、呼び出し側で `res=$(関数名)` と受け取る。

## 使用例

```bash
#!/usr/bin/env bash
set -euo pipefail

# 表示専用関数（return 1 を書かず、呼び出し側で exit 0 / exit 1 を決める）
usage() {
    echo "Usage: $0 <backup_dir> <file1> [file2 ...]" >&2
}

# エラー出力をまとめる関数（>&2 を関数内に寄せる）
log_error() {
    local msg="$1"
    echo "[ERROR] $msg" >&2
}

# 成否を return 0 / return 1 で返す関数
backup_file() {
    local src_path="$1"
    local backup_dir="$2"

    if [[ ! -f "$src_path" ]]; then
        log_error "File not found: $src_path"
        return 1
    fi

    local file_name="${src_path##*/}"
    local dst_path="$backup_dir/${file_name}.bak"

    # if 関数名; then 内では set -e が無効になるため、重要コマンドは明示的に判定する
    if ! cp "$src_path" "$dst_path"; then
        log_error "Failed to copy: $src_path"
        return 1
    fi

    echo "Backed up: $src_path -> $dst_path"
    return 0
}

if [[ $# -lt 2 ]]; then
    usage
    exit 1
fi

backup_dir="$1"
shift
mkdir -p "$backup_dir"

success=0
failed=0
for file in "$@"; do
    if backup_file "$file" "$backup_dir"; then
        (( success += 1 ))
    else
        (( failed += 1 ))
    fi
done

echo "--- Summary ---"
echo "Success: $success"
echo "Failed: $failed"

if [[ $failed -gt 0 ]]; then
    exit 1
fi
```

```bash
# 文字列を返す関数とコマンド置換での受け取り（local と代入は 2 行に分ける）
get_today() {
    date +%Y-%m-%d
}

run_task() {
    local today
    today=$(get_today)
    echo "Date: $today"
}
```

## 注意点・よくある罠
- **`local` を省略するとグローバル変数を汚染する**：関数内で `backup_dir="$2"` のように `local` なしで代入すると、外側の同名変数が書き換わってしまう。
- **`local var=$(cmd)` の罠（ShellCheck `SC2155`）**：1 行で書くと `local` コマンド自体の成功（`0`）が優先され、右辺のコマンドの失敗が `set -e` で検知できなくなる。コマンド置換を受けるときは `local var` と `var=$(cmd)` の 2 行に分ける。
- **`if 関数名; then` の中では `set -e` が無効化される**：`if` の条件式として呼ばれた関数内では、途中のコマンドが失敗しても `set -e` で止まらない。失敗を見逃したくない重要コマンド（`cp` 等）は `if ! cp ...; then return 1; fi` のように明示的に成否を判定する。
- **`usage()` などの表示専用関数に `return 1` を書かない**：`set -e` 下では呼び出し側の `exit 1` に進む前に即終了してしまい、`--help` 時の `usage; exit 0` にも使い回しにくくなる。表示だけの関数はそのまま戻し、呼び出し側で `exit 0` / `exit 1` を決める。
