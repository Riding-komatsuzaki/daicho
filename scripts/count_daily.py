"""毎日の収集結果(JSONL)を数えて、公開用の件数(data/count_daily.json)と、持ち主が確かめる
「報酬の画面かもしれない投稿」の一覧(data/weekly/要確認_<日付>.csv、非公開)を書く。標準ライブラリのみ。
使い方: python3 scripts/count_daily.py --posts data/weekly/2026-12-16.jsonl --day 2026-12-16
公開側に本文は入れない。件数だけ。
"""
import argparse
import csv
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts import daicho_io as io  # noqa: E402

LOG_PATH = io.DATA / "count_daily.json"
CHECK_DIR = io.DATA / "weekly"
BASE = 1286  # 2026-12-14 の最初の調査(直近 14 日・12 の検索語)
REWARD_RE = re.compile(r"報酬|振込|振り込|入金|収益|売上|稼いだ|稼げた|earned|revenue|payout|paid out|made \$", re.I)
AMOUNT_RE = re.compile(r"[\d,]+\s?(万\s?)?円|[$€£]\s?[\d,]+|[\d,]+\s?(ドル|dollars?|usd)", re.I)
HANDLE_RE = re.compile(r"@[A-Za-z0-9_]+")


def _has_media(p: dict) -> bool:
    return int(p.get("media") or 0) > 0


def reward_candidates(posts: list[dict]) -> list[dict]:
    """画像か動画があり、報酬・収益の語と金額の両方がある投稿。持ち主が画面を見て「報酬まで示したか」を決める。"""
    out, seen = [], set()
    for p in posts:
        text = (p.get("text") or "").replace("\n", " ").strip()
        url = p.get("url") or f"https://x.com/i/web/status/{p.get('id')}"
        if url in seen or not _has_media(p) or not REWARD_RE.search(text) or not AMOUNT_RE.search(text):
            continue
        seen.add(url)
        out.append({"url": url, "text": io.csv_safe(HANDLE_RE.sub("", text)[:80].strip()), "created": (p.get("created") or "")[:10]})
    return out


def summarize(posts: list[dict], day: str) -> dict:
    return {"day": day, "collected": len(posts), "with_media": sum(1 for p in posts if _has_media(p)),
            "reward_candidates": len(reward_candidates(posts))}


def update_log(log: list[dict], entry: dict) -> list[dict]:
    return [e for e in log if e.get("day") != entry["day"]] + [entry]


def cumulative(log: list[dict], base: int = BASE) -> int:
    return base + sum(int(e.get("collected") or 0) for e in log)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--posts", required=True)
    ap.add_argument("--day", required=True)
    ap.add_argument("--log", default=str(LOG_PATH))
    a = ap.parse_args()
    posts = [json.loads(l) for l in pathlib.Path(a.posts).read_text(encoding="utf-8").split("\n") if l.strip()]
    log_path = pathlib.Path(a.log)
    log = json.loads(log_path.read_text(encoding="utf-8")).get("days", []) if log_path.exists() else []
    entry = summarize(posts, a.day)
    log = update_log(log, entry)
    log_path.write_text(json.dumps({"base": BASE, "days": log}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    cands = reward_candidates(posts)
    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    with (CHECK_DIR / f"要確認_{a.day}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["url", "text", "created"], quoting=csv.QUOTE_ALL)
        w.writeheader(); w.writerows(cands)
    print(f"{a.day}: 集めた {entry['collected']} 件 / 画像つき {entry['with_media']} 件 / 要確認 {entry['reward_candidates']} 件 / 累計 {cumulative(log):,} 件")


if __name__ == "__main__":
    main()
