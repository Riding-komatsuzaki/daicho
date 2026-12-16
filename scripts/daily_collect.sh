#!/bin/bash
# 毎日、「AI で稼ぐ」投稿を 1,000 件以上集めて数える(2026-12-16。持ち主の決定: 自己紹介の「毎日 1,000 件以上」を事実にする)。
#   集める → data/count_daily.json に件数(公開) → data/weekly/要確認_<日付>.csv に報酬の画面かもしれない投稿(非公開)
#   → 「次の実験の候補」の下書き(data/weekly/kouho_pending.csv、非公開)に足す。
# 費用は api_budget.py が月 $10 で止める。生データ(本文を含む)は data/weekly/ に置き、公開リポジトリには入れない(.gitignore)。
#   bash scripts/daily_collect.sh            ふだん(見積りが上限を超えると何もしない)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RESEARCH="/Users/shogokomatsuzaki/Project/自動化チャンネル/research_notes/X調査_動画生成で自動収益"
DAY="${1:-$(date +%F)}"
OUT="$ROOT/data/weekly/$DAY.jsonl"
mkdir -p "$ROOT/data/weekly"
cd "$ROOT" || exit 1

# 見積り: 9 クエリ × 最大 10 ページ × 20 件、上限 1,500 件 × $0.00015 ≒ $0.23。切り上げて $0.25 で確かめる
if ! python3 scripts/api_budget.py check --usd 0.25; then
  echo "今月の API 費用が上限に近いので、今日の収集は見送ります"; exit 0
fi

python3 "$RESEARCH/scripts/collect_posts.py" --queries data/queries_daily.json --pages 10 --max-total 1500 --days 1 \
  --out "$OUT" --seen data/weekly/seen.txt | tee "$ROOT/data/weekly/last_run.log"
# 実費は collect_posts.py の最終行「費用の目安: $x.xxx」から拾う。拾えなければ見積りを記す
COST="$(grep -o '費用の目安: \$[0-9.]*' "$ROOT/data/weekly/last_run.log" | grep -o '[0-9.]*$')"
python3 scripts/api_budget.py add --service twitterapi --usd "${COST:-0.23}" --note "毎日の収集 $DAY"
[ -s "$OUT" ] || { echo "新しい投稿が 0 件でした(seen で全部除外か、API が空)"; exit 0; }
python3 scripts/count_daily.py --posts "$OUT" --day "$DAY"
python3 scripts/extract_kouho.py --posts "$OUT"
