"""毎日の収集結果(JSONL)から「次の実験の候補」の下書き行を作り、data/weekly/kouho_pending.csv(非公開、.gitignore)に足す。
持ち主が手法名を一般名に書き直して data/kouho.csv(公開)に移す。他人の本文の断片は公開側に入れない。
使い方: python3 scripts/extract_kouho.py --posts data/weekly/2026-12-16.jsonl
"""
import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts import daicho_io as io  # noqa: E402

# 数字に単位がついたもの(本数・日数・金額・率)だけを「実数」と見る
PENDING_PATH = io.DATA / "weekly" / "kouho_pending.csv"
HANDLE_RE = re.compile(r"@[A-Za-z0-9_]+")
NUMBER_RE = re.compile(r"\d[\d,.]*\s?(本|日|週|か月|ヶ月|円|万|%|％|回|件|videos?|days?|weeks?|months?|views?|clicks?)|[$¥￥]\s?\d")
# 「AI」だけでは株や雑談も拾うので、動画に関わる語を必須にする
TOPIC_RE = re.compile(r"動画|ショート|YouTube|TikTok|Shorts|faceless|video|Seedance|Veo|Kling|Sora|Muse|Higgsfield|アニメ|VTuber", re.I)
EXPERIMENT_RE = re.compile(r"撤退|稼げなかった|0\s?円|収益化|検証|試した|やめた|止めた|赤字|売上|クリック|quit|failed|demonetiz|tested|tried|experiment|earned|revenue|lost money|no sales|gave up", re.I)
FUNNEL_WORDS = ["講座", "スクール", "コンサル", "LINE", "lin.ee", "note.com", "http", "DM", "プレゼント", "無料配布", "course", "coaching", "link in bio"]


def extract_kouho(posts: list[dict]) -> list[dict]:
    rows, seen = [], set()
    for p in posts:
        text = (p.get("text") or "").replace("\n", " ").strip()
        url = p.get("url") or f"https://x.com/i/web/status/{p.get('id')}"
        if url in seen or not NUMBER_RE.search(text) or not EXPERIMENT_RE.search(text) or not TOPIC_RE.search(text):
            continue
        if any(w.lower() in text.lower() for w in FUNNEL_WORDS):
            continue
        seen.add(url)
        method = HANDLE_RE.sub("", text)  # ハンドルは残さない
        method = re.sub(r"^[^\w\u3040-\u9fff]+", "", method).strip()[:40]  # 先頭の絵文字・記号を落とす
        rows.append({"method": io.csv_safe(method), "source_url": url, "cost_estimate": "", "conditions": "",
                     "can_try": "", "votes": "", "added": (p.get("created") or "")[:10]})
    return rows


def merge_pending(existing: list[dict], new: list[dict]) -> list[dict]:
    have = {r["source_url"] for r in existing}
    return existing + [r for r in new if r["source_url"] not in have]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--posts", required=True)
    ap.add_argument("--pending", default=str(PENDING_PATH))
    a = ap.parse_args()
    posts = [json.loads(l) for l in pathlib.Path(a.posts).read_text(encoding="utf-8").split("\n") if l.strip()]
    pending = pathlib.Path(a.pending)
    existing = io.read_csv(pending, io.KOUHO_COLUMNS) if pending.exists() else []
    merged = merge_pending(existing, extract_kouho(posts))
    io.write_csv(pending, io.KOUHO_COLUMNS, merged)
    print(f"候補の下書き: {len(merged) - len(existing)} 行追加(計 {len(merged)} 行)→ {pending}")


if __name__ == "__main__":
    main()
