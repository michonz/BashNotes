---
title: 変数とクォート ('...', "...", ${var})
categories: [変数・引数, 罠・安全対策]
---

変数の代入・参照の基本と、シングルクォート `'...'`・ダブルクォート `"..."`・`${変数}` の使い分け。

## 基本ルール
- **代入**：`name="value"` のように `=` の前後に**スペースを入れない**
- **参照**：空白による分割を防ぐため、基本は `"$var"` でダブルクォートする
- **ダブルクォート `"..."`**：中の `$var` が**展開される**
- **シングルクォート `'...'`**：中の `$var` は展開されず**文字のまま**出力される
- **境界の明示 `${var}`**：変数の直後に英数字や `_` をつなげるときに使う

## 使用例

```bash
# 変数の定義（= の前後にスペースを入れない）
user_name="michi"
dir_name="my work"
base_name="memo"

# "..." は展開され、'...' はそのまま出力される
echo "User: $user_name"    # → User: michi
echo 'Raw: $user_name'     # → Raw: $user_name

# 空白を含むパスも "..." で囲めば 1つの引数として扱われる
mkdir -p "$dir_name"

# 後ろに _ や文字をつなぐときは ${変数} で境界を明示する
echo "first draft" > "$dir_name/${base_name}_draft.txt"
cp "$dir_name/${base_name}_draft.txt" "$dir_name/${base_name}_final.txt"
```

## 注意点
- **`x = 1` はエラーになる**：`=` の前後にスペースがあると、`x` というコマンドを実行しようとして失敗する。
- **`"$base_name_draft.txt"` の罠**：`$` の直後から英数字と `_` が続く限り変数名とみなされるため、`base_name_draft` という存在しない変数を探して空になる。必ず `"${base_name}_draft.txt"` と書く。
- **クォートなしの変数参照は避ける**：`cat $dir_name/memo.txt` のようにクォートを外すと、値に空白が含まれたときに `my` と `work/memo.txt` に分裂してエラーになる。
