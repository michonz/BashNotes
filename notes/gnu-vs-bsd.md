---
title: GNU (Linux) と BSD (macOS) のコマンド差異まとめ
categories: [罠・安全対策, まとめ]
---

Linux に標準搭載されている GNU 版コマンドと、macOS に標準搭載されている BSD 版コマンドでは、同じコマンド名でもオプションや出力形式が異なることがある。両環境で壊れにくい書き方と主な違いをまとめる。

## 主な違い一覧

| コマンド / 要素 | Linux (GNU) | macOS 標準 (BSD) | 両環境で安全な書き方 |
| --- | --- | --- | --- |
| `sed -i`（直接上書き） | `sed -i 's/a/b/g' f` | `sed -i '' 's/a/b/g' f`（`''` 必須） | 一時ファイル経由：`sed ... f > f.tmp && mv f.tmp f` |
| `sed` 拡張正規表現 | `-r` / `-E` | `-E`（`-r` 不可） | 共通の `-E` を使う |
| `date`（相対日付） | `date -d "yesterday"` | `date -v-1d` | 現在日時の `date +%Y-%m-%d` は共通 |
| `wc -l < file` | `5`（数字のみ） | `       5`（先頭に空白が付く） | 数値比較（`-eq` 等）や算術評価で扱う |
| `ls` | `--all`, `--color=auto` 可 | `--all` 不可、色付けは `-G` | 短いオプション（`ls -la` 等）を使う |
| `find` | `find` のみ（パス省略）可 | パス省略不可、`find dir/` で `dir//a` になることあり | `find .` や `find dir`（末尾 `/` なし）と書く |
| `xargs`（入力 0 件時） | 空でも 1 回実行する | 空なら実行しない | `-r`（`--no-run-if-empty`）を付ける |
| `grep` | `-P`（PCRE）可 | `-P` 不可 | 共通の `-E`（拡張正規表現）を使う |
| `bash` バージョン | 5.x など新しめ | `/bin/bash` は **3.2**（古い） | シバンは `#!/usr/bin/env bash` にする |

## 使用例

```bash
# sed で直接上書きせず、一時ファイル経由で両環境対応する
sed -e '/^#/d' -e 's/old/new/g' app.conf > app.conf.tmp && mv app.conf.tmp app.conf

# 拡張正規表現は sed / grep ともに共通の -E を使う
sed -E 's/[0-9]+/NUM/g' data.txt
grep -E "ERROR|WARN" app.log
```

```bash
# find はパスを省略せず、末尾の / も付けずに書く
find . -type f -name "*.log" -print0 | xargs -0 -r grep -Hn "ERROR"
```

```bash
# wc -l < file の先頭空白に影響されない書き方
lines=$(wc -l < "$file")

# 数値比較（-ge など）や算術評価なら先頭空白があっても正しく比較できる
if [[ $lines -ge 10 ]]; then
    echo "10行以上"
fi

# 文字列として表示するときに空白を消したい場合は算術展開を通す
lines=$(( $(wc -l < "$file") ))
echo "Lines: $lines"
```

```bash
# シバンは /bin/bash を固定せず env 経由にする
# macOS で Homebrew 等から新しい bash を入れた場合、新しい方が使われる
#!/usr/bin/env bash
```

## 注意点
- **長いオプション（`--...`）の互換性**：GNU 版は `--all` や `--recursive` のような長いオプションが豊富だが、BSD 版には存在しないことが多い。スクリプト内では `-a` や `-r` のような短いオプション（POSIX 標準）を使うと互換性が高い。
- **オプションの並び順**：GNU 版は `ls file.txt -l` のように引数の後ろにオプションを書いても動くことが多いが、BSD 版ではオプションがファイル名として解釈されてエラーになる。**オプションは必ず引数の前**（`ls -l file.txt`）に書く。
- **macOS 標準の bash 3.2**：ライセンス上の理由により macOS 標準の `/bin/bash` は 3.2 で止まっており、連想配列（`declare -A`）や大文字・小文字変換のパラメータ展開（`${var,,}` / `${var^^}`）などが使えない。これらを使う場合は新しい bash を導入するか、Linux 環境で実行する前提にする。
- **macOS で GNU 版コマンドを使う方法**：Homebrew で `coreutils`、`gnu-sed`、`grep`、`findutils` 等を入れると `gsed` / `ggrep` / `gfind`（または PATH 設定で `sed` / `grep` / `find`）として GNU 版を使える。ただし他人の環境や CI でも動かすスクリプトは、両対応の書き方を心がけるのが安全。
