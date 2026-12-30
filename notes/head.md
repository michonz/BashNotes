---
title: head
categories: [テキスト処理]
---

ファイルの先頭から指定した行数（デフォルトは 10 行）を表示する。

## よく使うオプション
- `-n N`: 先頭から `N` 行を表示する（例：`head -n 3 file`）

## 使用例

```bash
# 先頭 3 行だけ表示する
head -n 3 app.log

# tail と組み合わせて 4〜5 行目だけを抜き出す
head -n 5 fruits.txt | tail -n 2
```

```bash
# 2~5行目を表示(5行以内も可)
head -n 5 file.txt | tail -n +2

# sedで2～5行目を表示(簡潔)
sed -n '2,5p' file.txt
```

## 注意点
- CSV や大きなログの中身をちょっと覗きたいときは、`cat` ではなく `head` を使うと安全に構造を確認できる。
- 行間を抽出したいなら sed を使う方が簡潔
