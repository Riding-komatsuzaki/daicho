"""日 1 本の投稿の下書きを作る。1 投稿に数字 1 つ。水曜は週報、土曜は候補、他は台帳の 1 行か調査の数字。
使い方: python3 scripts/draft_daily.py [--today YYYY-MM-DD]  → drafts/YYYY-MM-DD.md、data/draft_log.json に追記
"""
import argparse
import dataclasses
import datetime
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts import daicho_io as io  # noqa: E402

RECRUIT = "赤字か撤退の実数を、この型で返信してください: 手法 / 期間 / 費用 / 得た金額 / 止まった原因"
NO_REPEAT_DAYS = 14
WED, SAT = 2, 5
LOG_PATH = io.DATA / "draft_log.json"
TEMPLATE_PATH = io.ROOT / "copy" / "shuho_template.md"

# 調査の数字: (鍵, 一文の型)。{n} に数字が入る。母数は本文に書かず、数字 1 つを守る
# 範囲(直近二週間・十二の検索語)は漢数字で書き、1 投稿 1 数字を守る
SCOPE = "直近二週間、十二の検索語で集めて X 公式 API で確かめた分で、"
CHOUSA_LINES = [
    ("with_reward_screenshot", SCOPE + "AI で稼ぐ投稿のうち報酬まで画面で示したものは {n} 件でした。"),
    ("funnel", SCOPE + "講座か note か LINE への誘導で終わる投稿は {n} 件ありました。"),
    ("substantive", SCOPE + "ツールと手順と数字が本文で完結していた投稿は {n} 件でした。"),
    ("reproducible_high", SCOPE + "今日そのままなぞれる手順が書いてあった投稿は {n} 件でした。作るまでの手順で、稼ぐ手順ではありません。"),
    ("articles_funnel", SCOPE + "長文記事のうち講座や LINE への誘導で終わるものは {n} 本でした。"),
]


class DraftError(Exception):
    pass


@dataclasses.dataclass
class Draft:
    kind: str
    number_key: str
    text: str


@dataclasses.dataclass
class Sources:
    daicho: list
    kouho: list  # 承認済み(data/kouho.csv)だけ。未承認の下書きは使わない
    shuho: list
    chousa: dict


def _last_used(log: list[dict]) -> dict[str, str]:
    """鍵 → 最後に使った日。"""
    out: dict[str, str] = {}
    for e in log:
        if e["day"] > out.get(e["number_key"], ""):
            out[e["number_key"]] = e["day"]
    return out


def _recent_keys(log: list[dict], today: datetime.date) -> set[str]:
    cutoff = today - datetime.timedelta(days=NO_REPEAT_DAYS)
    return {k for k, d in _last_used(log).items() if datetime.date.fromisoformat(d) > cutoff}


def _validate(src: "Sources") -> None:
    bad = [(r.get("no"), p) for r in src.daicho for p in io.validate_daicho_row(r)]
    bad += [(r.get("source_url"), p) for r in src.kouho for p in io.validate_kouho_row(r)]
    if bad:
        raise DraftError(f"載せられない行があります: {bad}")


def _shuho(src: Sources, recent: set[str]) -> Draft | None:
    if not src.shuho:
        return None
    r = src.shuho[-1]
    if f"shuho:{r.get('week', '')}" in recent:
        return None  # shuho.csv が更新されていない週は、同じ週報を出さない
    tpl = TEMPLATE_PATH.read_text(encoding="utf-8")
    text = tpl.format(changed=r.get("changed", ""), result=f"再生 {r.get('views', '')}、クリック {r.get('clicks', '')}",
                      videos=r.get("videos", ""), cost_yen=r.get("cost_yen", ""), views=r.get("views", ""),
                      clicks=r.get("clicks", ""), hours=r.get("hours", ""))
    return Draft("週報", f"shuho:{r.get('week', '')}", text.rstrip())


def _kouho(src: Sources, recent: set[str]) -> Draft | None:
    for r in src.kouho:
        key = f"kouho:{r['source_url']}"
        if key in recent:
            continue
        text = (f"次に試す候補: {r['method']}\nこれを試す価値はありますか。試した人がいれば、費用と結果を返信で教えてください。\n"
                f"出典: {r['source_url']}\n\n{RECRUIT}")
        return Draft("候補", key, text)
    return None


def _daicho_row(src: Sources, recent: set[str]) -> Draft | None:
    for r in src.daicho:
        key = f"daicho:{r['no']}"
        if key in recent or r.get("name") == "本人":
            continue
        who = "(匿名)" if io.is_anonymous(r) else r["name"]
        text = (f"{r['method']} で、得た金額は {r['earned_yen']} 円でした。\n"
                f"台帳 #{r['no']}。期間 {r['period']}、費用 {r['cost_yen']} 円。止まった原因は「{r['reason']}」。{r.get('reason_note', '')}\n"
                f"{who} さんの行です。\n\n{RECRUIT}")
        return Draft("台帳", key, text)
    return None


def _chousa(src: Sources, recent: set[str], last_used: dict[str, str]) -> Draft:
    candidates = [(k, t) for k, t in CHOUSA_LINES if k in src.chousa]
    fresh = [(k, t) for k, t in candidates if f"chousa:{k}" not in recent]
    if fresh:
        k, t = fresh[0]
    else:  # 全部出し尽くしたら、使ってから最も日が経ったものから
        k, t = min(candidates, key=lambda kt: last_used.get(f"chousa:{kt[0]}", ""))
    # 出どころは SCOPE の文で言っているので source_note は付けない(X の 280 に収める)
    return Draft("調査", f"chousa:{k}", f"{t.format(n=src.chousa[k])}\n\n{RECRUIT}")


def _by_key(today: datetime.date, src: Sources, key: str) -> Draft | None:
    """同じ日の 2 回目は、1 回目と同じ鍵で作り直す(数字を使い捨てない)。"""
    kind, _, rest = key.partition(":")
    if kind == "shuho":
        return _shuho(src, set())
    if kind == "kouho":
        return next((_kouho(Sources([], [r], [], {}), set()) for r in src.kouho if r["source_url"] == rest), None)
    if kind == "daicho":
        return next((_daicho_row(Sources([r], [], [], {}), set()) for r in src.daicho if r["no"] == rest), None)
    if kind == "chousa" and rest in src.chousa:
        return _chousa(Sources([], [], [], {rest: src.chousa[rest]}), set(), {})
    return None


def pick(today: datetime.date, src: Sources, log: list[dict]) -> Draft:
    _validate(src)
    same_day = [e for e in log if e["day"] == today.isoformat()]
    if same_day:
        d = _by_key(today, src, same_day[-1]["number_key"])
        if d:
            return d
    recent = _recent_keys(log, today)
    if today.weekday() == WED:
        d = _shuho(src, recent)
        if d:
            return d
    if today.weekday() == SAT:
        d = _kouho(src, recent)
        if d:
            return d
    return _daicho_row(src, recent) or _chousa(src, recent, _last_used(log))


def render_draft(d: Draft) -> str:
    from scripts.lint_copy import lint, private_banned, weighted_len
    head = f"# 下書き {d.kind}"
    problems = lint(d.text, "post", private_banned())
    if problems:
        head += f"(要修正: {'; '.join(problems)}。字数は X の数え方で {weighted_len(d.text)})"
    return f"{head}\n\n{d.text}\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    today = datetime.date.fromisoformat(a.today)
    src = Sources(
        daicho=io.read_csv(io.DATA / "daicho.csv", io.DAICHO_COLUMNS),
        kouho=io.read_csv(io.DATA / "kouho.csv", io.KOUHO_COLUMNS),
        shuho=io.read_csv(io.DATA / "shuho.csv", io.SHUHO_COLUMNS),
        chousa=json.loads((io.DATA / "chousa.json").read_text(encoding="utf-8")),
    )
    log = json.loads(LOG_PATH.read_text(encoding="utf-8")) if LOG_PATH.exists() else []
    try:
        d = pick(today, src, log)
    except DraftError as e:
        sys.exit(str(e))
    log = [e for e in log if e["day"] != today.isoformat()]  # 同じ日は 1 件だけ残す
    out = io.ROOT / "drafts" / f"{today.isoformat()}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(render_draft(d), encoding="utf-8")
    log.append({"day": today.isoformat(), "kind": d.kind, "number_key": d.number_key})
    LOG_PATH.write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{out}({d.kind})")


if __name__ == "__main__":
    main()
