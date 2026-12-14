"""公式 API で取り直した投稿と、分類結果を突き合わせて、公開に使う集計(data/chousa.json)を作る。
使い方: python3 scripts/recount.py --official <posts_official.jsonl> --classified <posts_分類.csv> --cost-usd 6.43 --out data/chousa.json
"""
import argparse
import csv
import json
import pathlib

COLLECTED = "2026-11-30〜2026-12-14"
QUERIES = 12
SOURCE_NOTE = "候補は検索サービスで集め、{total:,} 件のうち {verified:,} 件を X 公式 API で取り直して確認(残りは削除済み)。"
# 失敗談の例(他人の投稿の要約)は公開側に置かない。依頼先の一覧(非公開)にある。
ARTICLES = {"articles_total": 52, "articles_funnel": 12, "articles_substantive": 34}


def load_official(path: pathlib.Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").split("\n"):  # splitlines は U+2028 で割れる
        if line.strip():
            rows.append(json.loads(line))
    return rows


def load_classified(path: pathlib.Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def summarize(official_rows: list[dict], classified_rows: list[dict]) -> dict:
    have = {str(r["id"]) for r in official_rows}
    rows = [r for r in classified_rows if str(r["id"]) in have]
    cat = lambda name: sum(1 for r in rows if r.get("category") == name)  # noqa: E731
    return {
        "collected": COLLECTED,
        "queries": QUERIES,
        "total": len(classified_rows),
        "verified_official": len(rows),
        "missing": len(classified_rows) - len(rows),
        "with_reward_screenshot": sum(1 for r in rows if "報酬画面" in (r.get("evidence") or "")),
        "with_any_screenshot": sum(1 for r in rows if "画面" in (r.get("evidence") or "")),
        "funnel": cat("講座・note誘導"),
        "substantive": cat("中身で完結"),
        "undecidable": cat("判断できない"),
        "out_of_scope": cat("対象外"),
        "reproducible_high": sum(1 for r in rows if r.get("category") == "中身で完結" and r.get("reproducible") == "高"),
        **ARTICLES,
        "source_note": SOURCE_NOTE.format(total=len(classified_rows), verified=len(rows)),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--official", required=True)
    ap.add_argument("--classified", required=True)
    ap.add_argument("--cost-usd", type=float, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s = summarize(load_official(pathlib.Path(a.official)), load_classified(pathlib.Path(a.classified)))
    s["cost_usd"] = a.cost_usd
    pathlib.Path(a.out).write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: s[k] for k in ("total", "verified_official", "missing", "with_reward_screenshot", "funnel", "substantive")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
