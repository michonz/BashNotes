---
title: awk
categories: [テキスト処理, ワンライナー]
---

1行を区切り文字で列（フィールド）に自動分割し、条件による絞り込み・列の整形・数値の集計までを 1 コマンドで行えるテキスト処理ツール。

## よく使うオプション・組み込み変数
- `-F ','`：列の区切り文字を指定する（省略時は空白・タブ区切り）
- `-v var="$val"`：bash の変数を `awk` 内の変数として安全に渡す
- `$1`, `$2`, ...：1列目、2列目、… の値（`$0` は行全体）
- `NR`：全ファイルを通した現在の行番号（1ファイルのみのとき `NR > 1` で 1行目の見出しをスキップできる）
- `FNR`：現在のファイル内での行番号（複数ファイルを渡したとき、次のファイルに移ると `1` に戻る。各ファイルの見出し行をスキップするときは `FNR > 1`）
- `BEGIN { ... }` / `END { ... }`：全ファイルの読み込み前 / 読み込み後に 1 回だけ実行するブロック

## 使用例

```bash
# CSV の1行目（見出し）を飛ばし、3列目が min_price 以上の行を整形出力する
awk -F ',' -v min="$min_price" 'NR > 1 && $3 >= min { print $2 " [" $4 "]: " $3 " yen" }' "$csv_file"

# printf を使うと桁揃えや連結がすっきり書ける（末尾の \n を明示する）
awk -F ',' -v min="$min_price" 'NR > 1 && $3 >= min { printf "%s [%s]: %s yen\n", $2, $4, $3 }' "$csv_file"
```

```bash
# 複数行で書き、END ブロックで件数・合計・平均（小数第1位）を集計する
awk -F ',' -v target="$dept" '
NR > 1 && $4 == target {
    count++
    sum += $3
}
END {
    if (count == 0) {
        printf "No records for dept: %s\n", target
    } else {
        printf "Dept: %s\nCount: %d\nTotal: %d yen\nAverage: %.1f yen\n", target, count, sum, sum / count
    }
}
' "$csv_file"
```

```bash
# BEGIN ブロック：読み込み前に見出しを出力する
awk -F ',' '
BEGIN { print "=== High Price Items ===" }
NR > 1 && $3 >= 3000 { print $2 ": " $3 " yen" }
' items.csv

# BEGIN ブロック：入力 (FS) と出力 (OFS) の区切り文字を指定する（CSV → タブ区切り）
awk 'BEGIN { FS = ","; OFS = "\t" } { print $2, $3 }' items.csv

# BEGIN ブロック：ファイルを読まずに小数計算をする（電卓代わり）
awk 'BEGIN { printf "%.2f\n", 100 / 3 }'
```

```bash
# awk の結果（1 つ）を bash 変数に取り出す（コマンド置換）
total=$(awk -F ',' 'NR > 1 { sum += $2 } END { print sum + 0 }' sales.csv)

# awk の結果（複数）をまとめて bash 変数に取り出す（read + プロセス置換）
read -r count total < <(awk -F ',' 'NR > 1 { c++; sum += $2 } END { print c + 0, sum + 0 }' sales.csv)
```

```bash
# 複数ファイルをまとめて 1 回で集計する（各ファイルの 1 行目を飛ばすときは FNR > 1）
# END ブロックは全ファイルを読み終わった一番最後に 1 回だけ実行される
awk -F ',' '
FNR > 1 && $4 == "completed" {
    count++
    total += $3
    if (count == 1 || max < $3) max = $3
}
END {
    if (count == 0) {
        print "No completed orders."
    } else {
        printf "Completed: %d\nTotal: %d yen\nAverage: %.1f yen\nMax: %d yen\n", count, total, total / count, max
    }
}
' "$output_dir"/*_clean.csv
```

```bash
# 最大値・最小値を安全に求める（最初の 1 件目で初期化する）
awk -F ',' '
NR > 1 {
    count++
    if (count == 1 || max < $4) max = $4
    if (count == 1 || min > $4) min = $4
}
END {
    if (count > 0) printf "Min: %d, Max: %d\n", min, max
}
' data.csv
```

## 注意点
- **スクリプト本体は必ずシングルクォート `'...'` で囲む**：ダブルクォートで囲むと `$1` や `$2` が bash の引数として先に展開されて壊れる。bash の変数を渡したいときは必ず `-v 変数名="$bash変数"` を使う。
- **数値変数の初期化は不要**：`awk` の変数は未定義の状態で `count++` や `sum += $3` を実行しても自動で `0` から始まる。
- **0 除算を防ぐ**：該当行が 0 件のときに `sum / count` を実行するとエラーになるため、`END` ブロック内で `if (count == 0)` の分岐を入れておく。
- **`printf` は改行を自動付与しない**：`print` と違い、`printf` を使うときは末尾に `\n` を自分で書く。また、`%` を文字として出力したいときは `%%` と書く（例：`printf "%d%%\n", cpu`）。
- **複数ファイルを渡したときの `BEGIN` / `END` と `NR` / `FNR`**：`awk '...' file1.csv file2.csv` や `awk '...' "$dir"/*.csv` のように複数ファイルを渡すと、`BEGIN` は最初のファイルの前、`END` は全ファイルを読み終わった最後に 1 回だけ実行される。各ファイルの見出し行（1行目）を飛ばしたい場合は、通し番号の `NR > 1` ではなくファイル内行番号の `FNR > 1` を使う。
- **`NR > 1` を使うタイミング**：1行目に見出しがあるファイル（CSV 等）専用。前段の `sed` 等でコメント行や不要行をすでに削除している場合は `NR > 1` を書くとデータの 1 件目まで飛ばしてしまう。
- **`awk` 内の変数を bash へ取り出す方法**：`awk` は別プロセスで動くため、中の変数を bash 側で直接参照することはできない。`END` で `print` して標準出力へ出し、値が 1 つならコマンド置換 `$(...)`、複数なら `read -r a b < <(...)` で受け取る。変数名ではなく「出力された値の順番」で受け渡すため、`awk` 側と bash 側で変数名が違っていてもよい（`sum + 0` のように `+ 0` を付けておくと、該当 0 件でも空文字にならず `0` が出力される）。
- **最大値・最小値は最初の 1 件目（`count == 1`）で初期化する**：未初期化の変数（`0` 扱い）のまま比較すると、データがすべて負の数のときに最大値が `0` になったり、正の数の最小値が `0` に引っ張られたりする。`if (count == 1 || max < $4) max = $4` の形にしておくと安全。また、明示的に変数を初期化したい場合は毎行ブロック内ではなく `BEGIN { ... }` に書く（毎行ブロック内に `max = 0` と書くと 1 行ごとにリセットされてしまう）。
