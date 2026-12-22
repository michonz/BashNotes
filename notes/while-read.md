---
title: 繰り返し処理 (while / while read)
categories: [制御構文, テキスト処理, 罠・安全対策]
---

条件を満たす間くり返す制御構文。特にファイルを1行ずつ安全に読み込む `while read` が定番。

## 基本構文

```bash
# 標準形
while IFS= read -r line; do
    処理
done < "$target_file"

# 最終行に改行がないファイルにも対応する完全形
while IFS= read -r line || [[ -n "$line" ]]; do
    処理
done < "$target_file"
```

## 各パーツの役割
- `IFS=`：行の先頭や末尾にある空白・タブが自動で削られるのを防ぐ。
- `-r`：行に含まれるバックスラッシュ（`\`）がエスケープ文字として解釈されるのを防ぐ。
- `|| [[ -n "$line" ]]`：最終行に改行がないファイルでも、`line` に文字が残っていれば最後の1行を取りこぼさず処理する。
- `done < "$target_file"`：ファイルの中身をループ全体へ入力リダイレクトする。

## 使用例

```bash
#!/usr/bin/env bash

# 空行と # コメント行をスキップし、有効行数と ERROR を含む行数を集計する
count=0
error_count=0

while IFS= read -r line || [[ -n "$line" ]]; do
    if [[ -z "$line" || "$line" == "#"* ]]; then
        continue
    fi

    (( count += 1 ))
    if [[ "$line" == *"ERROR"* ]]; then
        (( error_count += 1 ))
    fi
done < "$target_file"

echo "lines=$count, errors=$error_count"
```

## while ループのバリエーション

### 1. 条件式で繰り返す（カウンター制御）
```bash
# [[ ... ]] で条件を書く
i=1
while [[ $i -le 5 ]]; do
    echo "$i"
    (( i += 1 ))
done

# 算術評価 (( ... )) で書く
i=1
while (( i <= 5 )); do
    echo "$i"
    (( i += 1 ))
done
```

### 2. 無限ループ（`while true` / `while :`）
```bash
# 条件を満たしたら break で抜ける
while true; do
    read -r -p "Continue? (y/n): " ans
    if [[ "$ans" == "n" ]]; then
        break
    fi
done

# sleep と組み合わせた定期監視（Ctrl + C で終了）
while :; do
    date
    sleep 5
done
```

### 3. `until` ループ（条件が真になるまで繰り返す）
```bash
# ready.flag が作られるまで 1秒ごとに待つ
until [[ -f "ready.flag" ]]; do
    echo "Waiting..."
    sleep 1
done
echo "Ready!"
```

## 注意点
- **`cat file | while read ...` の罠**：パイプで `while` に渡すと、ループ側が別プロセス（サブシェル）で実行されるため、ループ内で加算したカウンター変数がループの外に残らない。ファイルを読むときは `done < "$file"` を使う。
- **最終行に改行がないファイルへの対策**：Windows のメモ帳や一部の GUI エディタで作られたファイルは末尾に改行がないことがある。外部から受け取るファイルを読む場合は `|| [[ -n "$line" ]]` を付けておくと安全。
- **Windows ファイルの改行コード（`CRLF`: `\r\n`）の罠**：Linux / macOS の改行は `LF`（`\n`）だが、Windows 由来のファイルは `CRLF`（`\r\n`）になっていることがある。そのまま読むと行末に目に見えない `\r` が残り、文字列比較が一致しない原因になるため、必要に応じて事前に `tr -d '\r'` や `dos2unix` で取り除く。
