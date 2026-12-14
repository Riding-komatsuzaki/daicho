#!/bin/bash
# 週 1 回、失敗談の投稿を集めて「次の実験の候補」の下書き(data/kouho_pending.csv)に足す。
# 費用は api_budget.py が月 $10 で止める。生データ(本文を含む)は data/weekly/ に置き、公開リポジトリには入れない(.gitignore)。
#   bash scripts/weekly_collect.sh            ふだん(見積りが上限を超えると何もしない)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RESEARCH="/Users/shogokomatsuzaki/Project/自動化チャンネル/research_notes/X調査_動画生成で自動収益"
WEEK="$(date +%G-W%V)"
OUT="$ROOT/data/weekly/$WEEK.jsonl"
mkdir -p "$ROOT/data/weekly"
cd "$ROOT" || exit 1

# 見積り: 6 クエリ × 2 ページ × 20 件 × $0.00015 ≒ $0.036。切り上げて $0.05 で確かめる
if ! python3 scripts/api_budget.py check --usd 0.05; then
  echo "今月の API 費用が上限に近いので、今週の収集は見送ります"; exit 0
fi

python3 "$RESEARCH/scripts/collect_posts.py" --queries data/queries_weekly.json --pages 2 --max-total 200 --days 7 \
  --out "$OUT" --seen data/weekly/seen.txt | tee "$ROOT/data/weekly/last_run.log"
# 実費は collect_posts.py の最終行「費用の目安: $x.xxx」から拾う。拾えなければ見積りを記す
COST="$(grep -o '費用の目安: \$[0-9.]*' "$ROOT/data/weekly/last_run.log" | grep -o '[0-9.]*$')"
python3 scripts/api_budget.py add --service twitterapi --usd "${COST:-0.036}" --note "週次収集 $WEEK"
[ -s "$OUT" ] && python3 scripts/extract_kouho.py --posts "$OUT"
