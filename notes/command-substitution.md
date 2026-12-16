---
title: コマンド置換 ($(...))
categories: [変数・引数, ワンライナー]
---

コマンドの実行結果（標準出力）を、そのまま変数に格納したり文字列へ埋め込んだりする仕組み。

## 基本の書き方
- `var=$(コマンド)`：コマンドの出力を変数 `var` に代入する
- `"prefix_$(コマンド)"`：文字列の中にコマンドの出力を埋め込む

## 使用例

```bash
log_file="sample.log"

# 日付や行数をコマンドの実行結果から取得して変数に入れる
today=$(date +%Y-%m-%d)
total_lines=$(wc -l < "$log_file")
error_lines=$(grep -c "ERROR" "$log_file")

# 取得した変数を使ってレポートを作成する
report_file="report_${today}.txt"
cat << EOF > "$report_file"
Date: $today
File: $log_file
Total lines: $total_lines
Error lines: $error_lines
EOF
```

## 注意点
- **`$(...)` の中の変数もクォートする**：`total_lines=$(wc -l < "$log_file")` のように、外側の代入はクォート不要だが、内側のコマンドに渡す変数は空白分裂を防ぐため `"$log_file"` と囲む。
- **バッククォート `` `...` `` は使わない**：古い書き方であり、入れ子にしづらく見づらいため、現代の bash では `$(...)` を使うのが標準。
- コマンド置換の結果が複数行になる場合、変数展開時に `"$var"` でクォートしないと改行がスペースに潰れるため注意する。
