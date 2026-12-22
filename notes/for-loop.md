---
title: 繰り返し処理 (for ループ)
categories: [制御構文, 罠・安全対策]
---

リストやスクリプトの引数、ワイルドカードに一致するファイルなどを1つずつ取り出して、同じ処理を繰り返す制御構文。

## 基本構文

```bash
for 変数 in 対象リスト; do
    処理
done
```

## ループ制御
- `continue`：現在の周をスキップし、次の要素の処理へ進む。
- `break`：ループ自体を途中で抜ける。

## 使用例

```bash
# リストを1つずつ処理する基本形
for item in apple banana orange; do
    echo "Fruit: $item"
done
```

```bash
# スクリプトに渡された全引数 ("$@") を1つずつ処理する
for file in "$@"; do
    if [[ -f "$file" ]]; then
        echo "[OK] $file: $(wc -l < "$file") lines"
    else
        echo "[SKIP] $file: not found"
    fi
done
```

```bash
# ワイルドカードと組み合わせてディレクトリ内の .log ファイルを巡回する
count=0
for file in "$target_dir"/*.log; do
    # 該当ファイルが0件のとき、ワイルドカード文字列のまま入ってくるのを防ぐ
    if [[ ! -f "$file" ]]; then
        continue
    fi

    echo "Checking: $file"
    (( count += 1 ))
done
```

## 連番・回数ループのバリエーション

### 1. 直接並べる・ブレース展開
```bash
# 値を直接並べる
for i in 1 2 3 4 5; do
    echo "$i"
done

# ブレース展開による連番（1〜5）
for j in {1..5}; do
    echo "$j"
done

# 増分を指定した連番（1, 3, 5, 7, 9）
for j in {1..10..2}; do
    echo "$j"
done
```

### 2. C言語風ループ（変数を上限にしたいときの推奨）
```bash
# 1〜5 まで繰り返す
for (( x = 1; x <= 5; x++ )); do
    echo "$x"
done

# 変数を上限に使う場合
max=10
for (( x = 1; x <= max; x++ )); do
    echo "$x"
done
```

### 3. `seq` コマンドを使う
```bash
# 1〜5 の連番
for n in $(seq 1 5); do
    echo "$n"
done

# 変数で範囲を指定する
for n in $(seq "$var1" "$var2"); do
    echo "$n"
done

# ゼロ埋め（01〜10）したいときにも便利
for n in $(seq -w 1 10); do
    echo "$n"
done
```

## 注意点
- **ワイルドカードとクォート**：`"$target_dir"/*.log` のように変数部分だけをダブルクォートで囲み、`*` はクォートしない。`"$target_dir/*.log"` と全体を囲むとワイルドカードとして展開されなくなる。
- **一致ファイルが 0 件のときの罠**：bash のデフォルト設定では、一致するファイルが 1 つもないと `"$target_dir"/*.log` が文字列のまま 1 回だけループに渡される。ループ先頭で `if [[ ! -f "$file" ]]; then continue; fi` を入れて防ぐ。
- **カウンター加算の罠**：`count=$(( count++ ))` と書くと後置インクリメントにより元の値（`0`）で上書きされて増えない。また、`(( count++ ))` は値が `0` のとき終了ステータス `1` を返すため `set -e` 環境でスクリプトが止まる。`count=$(( count + 1 ))` または `(( count += 1 ))` を使うと安全。
- **ブレース展開の連番に変数は使えない**：`{1..$max}` と書いても展開されない（ブレース展開が変数展開より先に実行されるため）。変数で回数を指定したいときは `for (( x = 1; x <= max; x++ ))` を使う。
- **増分指定 `{1..10..2}` のバージョン差**：bash 4.0 以降で対応しており、macOS 標準の古い bash 3.2 では動作しない。
- **`seq` より C言語風 `for (( ... ))` を優先**：単純な連番ループは外部コマンド `seq` を呼び出さない C言語風の方が高速で安全。`seq` はゼロ埋め（`seq -w`）などが必要なときに使う。
