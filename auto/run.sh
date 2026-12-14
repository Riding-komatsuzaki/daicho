#!/bin/bash
# 台帳の毎朝の仕事(2026-12-15。持ち主の決定: 日 1 本を自動下書き、投稿は手で)。
# launchd(local.daicho.draft.plist)が毎朝 8 時 5 分に呼ぶ。claude は呼ばない。
#   月曜なら 週 1 の収集(weekly_collect.sh)→ 毎日 台帳の検証とページ(build_site.py)→ 下書き(draft_daily.py)→ 変更があれば commit → 通知。
#   push は持ち主が行う。止めたい時は auto/休む というファイルを置く(中身は何でもよい)。消すと戻る。
#   bash auto/run.sh            ふだん
#   bash auto/run.sh --weekly   曜日に関係なく週 1 の収集も回す(試し)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AUTO="$ROOT/auto"
LOGDIR="$AUTO/logs"
LOCK="$AUTO/run.lock"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
mkdir -p "$LOGDIR"
DAYLOG="$LOGDIR/$(date +%Y-%m-%d).log"
log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$DAYLOG"; }
notify() { # $1 見出し、$2 本文。auto/知らせ.md に残し、画面の通知も出す
  printf -- '- %s **%s** %s\n' "$(date '+%Y-%m-%d %H:%M')" "$1" "$2" >> "$AUTO/知らせ.md"
  /usr/bin/osascript -e 'on run argv' -e 'display notification (item 2 of argv) with title (item 1 of argv)' -e 'end run' \
    "台帳: $1" "$2" >/dev/null 2>&1 || true
}

[ -e "$AUTO/休む" ] && { log "休む があるので何もしない"; exit 0; }
if ! mkdir "$LOCK" 2>/dev/null; then
  pid="$(cat "$LOCK/pid" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then log "前の実行が動いているので抜ける"; exit 0; fi
  rm -rf "$LOCK"; mkdir "$LOCK"
fi
echo $$ > "$LOCK/pid"
trap 'rm -rf "$LOCK"' EXIT

cd "$ROOT" || exit 1
TODAY="$(date +%F)"
log "開始"

if [ "$(date +%u)" = "1" ] || [ "${1:-}" = "--weekly" ]; then
  log "週 1 の収集"
  bash scripts/weekly_collect.sh >> "$DAYLOG" 2>&1 || notify "収集で止まりました" "auto/logs/$TODAY.log を見てください"
fi

if ! python3 scripts/build_site.py --today "$TODAY" >> "$DAYLOG" 2>&1; then
  notify "台帳の検証で止まりました" "auto/logs/$TODAY.log を見てください(載せられない行があるか、CSV が壊れています)"
  log "ページ生成失敗。commit しない"; exit 1
fi

if ! python3 scripts/draft_daily.py --today "$TODAY" >> "$DAYLOG" 2>&1; then
  notify "下書きが作れません" "auto/logs/$TODAY.log を見てください"; log "下書き失敗"; exit 1
fi

# この仕事が作るファイルだけを commit する(台帳 daicho.csv は持ち主が手で commit する)
GEN="data/draft_log.json data/api_cost.json docs/index.html"
if ! git diff --quiet -- $GEN; then
  git add $GEN && git commit -q -m "chore: 台帳 $TODAY" && log "commit した(push は持ち主)"
fi
KIND="$(head -1 "drafts/$TODAY.md" | sed 's/^# 下書き //')"
notify "下書きができました($KIND)" "drafts/$TODAY.md を読んで投稿してください"
log "終了"
