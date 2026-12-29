---
title: set -euo pipefail（安全モード）
categories: [罠・安全対策, 制御構文]
---

スクリプト冒頭に指定し、コマンド失敗・未定義変数の参照・パイプ途中のエラーを見逃さずに即停止させる安全設定。

## 各オプションの意味

| オプション | 正式名称 | 効果 |
| :--- | :--- | :--- |
| `-e` | `errexit` | 終了ステータスが `0` 以外のコマンドが発生した時点でスクリプトを即終了する |
| `-u` | `nounset` | 未定義の変数を参照した時点でエラー終了する（タイプミスによる空文字暴走を防ぐ） |
| `-o pipefail` | `pipefail` | パイプ `A \| B` の途中で失敗したコマンドがあれば、最後のコマンドが成功してもパイプ全体をエラー扱いにする |

## 使用例

```bash
#!/usr/bin/env bash
set -euo pipefail

# 引数チェック → 変数代入 → 存在チェックの順番を守る
if [[ $# -lt 1 || $# -gt 2 ]]; then
    echo "Usage: $0 <log_file> [keyword]" >&2
    exit 1
fi

log_file="$1"
keyword="${2:-ERROR}"

if [[ ! -f "$log_file" ]]; then
    echo "Error: File not found: $log_file" >&2
    exit 1
fi

# set -e 下で 0 件ヒットを許容して件数を受け取る
matches=$(grep -c -- "$keyword" "$log_file" || true)
echo "Matches: $matches"
```

```bash
# if 条件式に書いたコマンドは set -e の例外で止まらない
if grep -q -- "ERROR" "$log_file"; then
    echo "ERROR が見つかった"
fi
```

```bash
# パイプ途中で grep が 0 件になる場合は || true で打ち消す（件数だけなら grep -c がシンプル）
{ grep -- "ERROR" "$log_file" || true; } | wc -l
```

## 注意点・よくある罠
- **`set -u` と引数チェックの順番**：`$#` チェックより前に `file="$1"` を書くと、引数不足時に Usage を出す前に `unbound variable` で落ちる。必ず「`$#` チェック → 変数代入 → 存在チェック」の順にし、省略可能な引数は `${2:-default}` でデフォルト値を指定する。
- **`set -e` と `grep` の 0 件**：`grep` は一致が 0 件のときに終了ステータス `1` を返す。そのため `|| true` を付けずに `matches=$(grep -c ...)` と書くと、0 件のときにスクリプトが異常終了する。
- **`set -e` と `(( count++ ))`**：`count=0` のときに後置インクリメント `(( count++ ))` を実行すると、評価結果が `0`（終了ステータス `1`）になり即終了する。加算には `(( count += 1 ))` または `count=$(( count + 1 ))` を使う。
