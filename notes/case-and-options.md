---
title: case 文とオプション解析 (-h, --dry-run, -o)
categories: [制御構文, 変数・引数]
---

値やパターンに応じて複数分岐する `case` 文と、`while`・`case`・`shift` を組み合わせてコマンドラインオプション（`-h`, `--dry-run`, `-o <dir>` など）を解析する実用パターン。

## `case` 文の基本ルール
- `|` で複数パターンをまとめられる（例：`-h|--help`）
- 各分岐の終わりには `;;`（セミコロン 2 つ）が必須
- `*` は「それ以外すべて」（`else` 相当）
- 最後は `case` を逆さに書いた `esac` で閉じる

## 使用例

```bash
# シンプルな case 文
case "$env_name" in
    dev|staging)
        echo "検証環境"
        ;;
    prod)
        echo "本番環境"
        ;;
    *)
        echo "不明な環境: $env_name" >&2
        exit 1
        ;;
esac
```

```bash
#!/usr/bin/env bash
set -euo pipefail

usage() {
    echo "Usage: $0 [-h|--help] [-n|--dry-run] [-o|--output <dir>] <file1> [file2 ...]"
}

dry_run=false
output_dir="backup"

# while × case × shift でオプションを先頭から解析する
while [[ $# -gt 0 ]]; do
    case "$1" in
        -h|--help)
            usage
            exit 0
            ;;
        -n|--dry-run)
            dry_run=true
            shift
            ;;
        -o|--output)
            if [[ $# -lt 2 ]]; then
                echo "Error: Option $1 requires an argument." >&2
                exit 1
            fi
            output_dir="$2"
            shift 2
            ;;
        -*)
            echo "Error: Unknown option: $1" >&2
            usage >&2
            exit 1
            ;;
        *)
            break
            ;;
    esac
done

# ループ後は "$@" に対象ファイルだけが残る
if [[ $# -eq 0 ]]; then
    echo "Error: No files specified." >&2
    usage >&2
    exit 1
fi

if [[ "$dry_run" == false ]]; then
    mkdir -p "$output_dir"
fi

for file in "$@"; do
    dst="$output_dir/${file##*/}"
    if [[ "$dry_run" == true ]]; then
        echo "[DRY-RUN] Would copy: $file -> $dst"
    else
        cp "$file" "$dst"
        echo "Copied: $file -> $dst"
    fi
done
```

## 注意点・よくある罠
- **値付きオプションは `$# -lt 2` を確認してから `shift 2`**：`-o` の直後に値がない状態で `$2` を参照すると、`set -u` 下では未定義変数エラーで落ちてしまう。必ず個数を確認してから値を受け取り、`shift 2` でオプション名と値の 2 つを消費する。
- **`usage` の出力先使い分け**：`usage()` 本体は標準出力にしておき、`-h|--help` 時は `usage; exit 0`、エラー時は `usage >&2; exit 1` のように関数呼び出し単位で出力先を切り替えられる。
- **`getopts` との違い**：bash 組み込みの `getopts` は短いオプション（`-h`, `-o`）専用で、`--dry-run` のような長いオプションに非対応。長いオプションも扱う実用スクリプトでは `while` × `case` × `shift` 方式が主流。
