---
title: パラメータ展開 (${var#...}, ${var%...}, ${var:-...})
categories: [変数・引数, テキスト処理]
---

外部コマンド（`cut` や `sed`、`basename` など）を呼び出さずに、変数の中身から前後の一部を削ったり、未設定・空のときのデフォルト値を指定したりする bash の機能。

## 主な展開パターン

| 書き方 | 意味 | 例（`file="dir/sub/app.tar.gz"`） |
| :--- | :--- | :--- |
| `${var#pattern}` | 前から**最短一致**で削除 | `${file#*/}` → `sub/app.tar.gz` |
| `${var##pattern}` | 前から**最長一致**で削除 | `${file##*/}` → `app.tar.gz`（ファイル名のみ） |
| `${var%pattern}` | 後ろから**最短一致**で削除 | `${file%.*}` → `dir/sub/app.tar`（末尾の拡張子を削除） |
| `${var%%pattern}` | 後ろから**最長一致**で削除 | `${file%%.*}` → `dir/sub/app`（`.` 以降をすべて削除） |
| `${var:-default}` | 未設定または空文字のとき `default` を使う | `ext="${2:-log}"` |

> **覚え方**：キーボード上段で **`#` が左（前から削る）**、**`%` が右（後ろから削る）**。記号 1 つ＝最短一致、2 つ＝最長一致。

## 使用例

```bash
# パスからファイル名・拡張子なし名・親ディレクトリを取り出す
src_file="/var/log/app/server.log"

file_name="${src_file##*/}"    # server.log
base_name="${file_name%.log}"  # server
dir_name="${src_file%/*}"      # /var/log/app
```

```bash
# for ループと組み合わせた一括バックアップ（*_bak.txt に変換してコピー）
for src_file in "$src_dir"/*.txt; do
    if [[ ! -f "$src_file" ]]; then
        continue
    fi

    file_name="${src_file##*/}"
    bak_file="$backup_dir/${file_name%.txt}_bak.txt"
    cp "$src_file" "$bak_file"
done
```

```bash
# 省略可能な第2引数にデフォルト値 "log" を設定する
ext="${2:-log}"
```

## 注意点
- **展開結果も必ずダブルクォートする**：ファイル名に空白が含まれていても分割されないよう、`"${file##*/}"` のように `"` で囲んで使う。
- **元の変数は書き換わらない**：`${file##*/}` は展開結果の文字列を返すだけで、元の変数 `file` の中身自体は変わらない。変更を保持したい場合は別変数または同じ変数に代入する。
