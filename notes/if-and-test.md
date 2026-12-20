---
title: 条件分岐 (if / [[ ... ]])
categories: [制御構文, 罠・安全対策]
---

条件に応じて処理を分ける制御構文。bash では `[[ ... ]]` を使うのが標準。

## 基本構文

```bash
if [[ 条件1 ]]; then
    処理1
elif [[ 条件2 ]]; then
    処理2
else
    それ以外の処理
fi
```

## `[[ ... ]]` でよく使う比較・判定
- **数値の比較**：
  - `-eq`：等しい
  - `-ne`：等しくない
  - `-gt`：より大きい
  - `-ge`：以上
  - `-lt`：より小さい
  - `-le`：以下
- **文字列の比較**：
  - `==`：等しい（右辺をクォートしないとパターン・正規表現）
  - `!=`：等しくない
  - `-z`：文字列の長さが 0（空文字）であれば真（例：`[[ -z "$str" ]]`）
  - `-n`：文字列の長さが 0 より大きければ真（例：`[[ -n "$str" ]]`）
  - `=~`：正規表現に一致すれば真（例：`[[ "$name" =~ ^t ]]`）
  - `<` / `>`：辞書順（文字順）で大小を比較する
- **ファイル・ディレクトリ判定**：
  - `-f`：通常ファイルが存在する
  - `-d`：ディレクトリが存在する
  - `-e`：種類を問わず存在する
  - `-r`：読み取り可能であれば真
  - `-w`：書き込み可能であれば真
  - `-x`：実行可能であれば真
  - `-s`：ファイルが存在し、空ファイルでなければ真
- **条件の組み合わせ（論理演算）**：
  - `&&`：かつ（両方とも真なら真）
  - `||`：または（どちらか一方が真なら真）
  - `!`：ではない（条件を反転する。例：`[[ ! -f "$target" ]]` は「ファイルが存在しない」）

## 使用例

```bash
#!/usr/bin/env bash

# ガード節：引数の個数やファイル存在を先にチェックして抜ける
if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <file>"
    exit 1
fi

target="$1"

if [[ ! -f "$target" ]]; then
    echo "Error: file not found: $target"
    exit 1
fi

# 数値の比較による多段階分岐
lines=$(wc -l < "$target")
if [[ $lines -ge 20 ]]; then
    echo "Large file: $lines lines"
elif [[ $lines -ge 10 ]]; then
    echo "Medium file: $lines lines"
else
    echo "Small file: $lines lines"
fi
```

```bash
# コマンドを直接書いて、終了ステータス（0 か 0以外か）で分岐する
if grep -q "ERROR" "$target"; then
    echo "Found: ERROR"
else
    echo "Not found: ERROR"
fi
```

```bash
# 複数条件の組み合わせ（&& / ||）
if [[ $lines -ge 10 && $lines -lt 20 ]]; then
    echo "Medium"
fi

if [[ "$mode" == "prod" || "$mode" == "staging" ]]; then
    echo "Deploy target"
fi

# 文字列チェック（== / -z / =~）
if [[ "$file" == *.txt ]]; then
    echo "End with .txt"
fi

if [[ -z "$name" ]]; then
    echo "Empty"
elif [[ "$name" =~ ^t ]]; then
    echo "Starts with t"
fi
```

## 注意点
- **スペースが必須**：`[[` の直後、`]]` の直前、および比較演算子の前後には必ずスペースを入れる（`[[-f "$target"]]` はエラー）。
- **数値比較に `>` や `==` を使わない**：`>` は文字順（辞書順）比較になり、`==` は `"05"` と `"5"` や先頭空白を含む文字列を不一致と判定する。数値は `-eq` / `-ge` 等を使う。
- **`==` / `=~` の右辺のクォート**：`[[ "$file" == *.log ]]` や `[[ "$name" =~ ^t ]]` のように右辺をクォートしないとパターン・正規表現として評価される。右辺を `"..."` で囲むと通常の文字列一致として扱われる。
- **ガード節は独立させる**：冒頭のエラーチェックは `elif` で本処理につなげず、単体の `if ... exit 1; fi` で閉じてから次の処理を書くと見通しが良くなる。
- **`A && B || C` は `if-then-else` の完全な代わりにはならない**：`A` が成功しても `B` が失敗すると `C` が実行される（ShellCheck では `SC2015` 警告になる）。分岐を正確に書きたいときは `if A; then B; else C; fi` を使うか、`A || exit 1` と次の行に分けて書く。
