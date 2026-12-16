"""台帳の CSV から公開用の 1 ページ(docs/index.html)を作る。標準ライブラリのみ。
使い方: python3 scripts/build_site.py [--today YYYY-MM-DD]
"""
import argparse
import datetime
import html
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts import daicho_io as io  # noqa: E402

TITLE = "AI副業で稼げなかった台帳"
BLANK_ROW = "画面ありで 得た金額 > 費用: 未記入"
DELETE_LINE = "消してほしいときは、X の DM で「台帳 #n を消して」と送ってください。48 時間以内に消します。"
CSS = """body{font-family:-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;margin:0 auto;max-width:1100px;padding:16px;line-height:1.6;color:#222}
h1{font-size:1.5rem;margin:.2em 0}.fuda{display:inline-block;border:2px solid #222;padding:.3em .8em;font-weight:700;margin:.4em 0 1em}
.wrap{overflow-x:auto}table{border-collapse:collapse;min-width:900px;font-size:.9rem}
th,td{border:1px solid #bbb;padding:.35em .5em;vertical-align:top;text-align:left}th{background:#f3f3f3;white-space:nowrap}
tr.blank td{color:#888;font-style:italic;background:#fafafa}
h2{font-size:1.15rem;margin-top:1.6em}.notice p{margin:.4em 0}footer{color:#666;font-size:.85rem;margin-top:2em}"""

DAICHO_HEAD = ["#", "手法", "期間", "費用", "得た金額", "止まった原因", "画面", "次に試すこと", "状態", "名前", "出典"]
KOUHO_HEAD = ["手法", "費用の見込み", "必要な条件", "本人が試せるか", "反応", "出典"]


def e(s) -> str:
    return html.escape(str(s or ""))


def _name(row: dict) -> str:
    return "(匿名)" if io.is_anonymous(row) else e(row.get("name"))


def _link(url: str) -> str:
    if not url or not io.valid_source_url(url):
        return ""
    return f'<a href="{e(url)}" rel="nofollow noopener">出典</a>'


def _yen(v: str) -> int:
    digits = "".join(ch for ch in str(v) if ch.isdigit())
    return int(digits) if digits else 0


def _daicho_table(rows: list[dict]) -> str:
    out = ["<div class=wrap><table><thead><tr>" + "".join(f"<th>{h}</th>" for h in DAICHO_HEAD) + "</tr></thead><tbody>"]
    for r in rows:
        reason = e(r.get("reason")) + (f"<br><small>{e(r.get('reason_note'))}</small>" if r.get("reason_note") else "")
        cells = [e(r.get("no")), e(r.get("method")), e(r.get("period")), e(r.get("cost_yen")), e(r.get("earned_yen")),
                 reason, e(r.get("evidence")), e(r.get("next")), e(r.get("status")), _name(r),
                 "" if io.is_anonymous(r) else _link(r.get("source_url", ""))]  # 匿名の行は出典も出さない
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    out.append(f'<tr class=blank><td>{len(rows) + 1}</td><td colspan={len(DAICHO_HEAD) - 1}>{e(BLANK_ROW)}</td></tr>')
    out.append("</tbody></table></div>")
    return "\n".join(out)


def _kouho_table(rows: list[dict]) -> str:
    if not rows:
        return "<p>まだありません。毎日の収集から拾って足します。</p>"
    out = ["<div class=wrap><table><thead><tr>" + "".join(f"<th>{h}</th>" for h in KOUHO_HEAD) + "</tr></thead><tbody>"]
    for r in rows:
        cells = [e(r.get("method")), e(r.get("cost_estimate")), e(r.get("conditions")), e(r.get("can_try")),
                 e(r.get("votes")), _link(r.get("source_url", ""))]
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)


def _md_paragraphs(md: str) -> str:
    parts = []
    for block in md.strip().split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("## "):
            parts.append(f"<h3>{e(block[3:])}</h3>")
        else:
            parts.append(f"<p>{e(block)}</p>")
    return "\n".join(parts)


def render(daicho_rows: list[dict], kouho_rows: list[dict], notice_md: str, today: str, count: dict | None = None) -> str:
    n = len(daicho_rows)
    screen = sum(1 for r in daicho_rows if r.get("evidence") == "画面あり")
    earned = sum(_yen(r.get("earned_yen", "")) for r in daicho_rows)
    fuda = f"台帳 {n} 行 / 得た金額 計 {earned:,} 円 / 画面あり {screen} 行"
    count_line = ""
    if count:
        count_line = (f"<p class=count>数えた投稿 累計 {int(count.get('total', 0)):,} 件(今日 {int(count.get('today', 0)):,} 件)。"
                      f"そのうち報酬まで画面で示したと確認できたもの {int(count.get('screens', 0)):,} 件"
                      f"(確認待ち {int(count.get('pending', 0)):,} 件)。</p>")
    notice = _md_paragraphs(notice_md)
    if "消してほしい" not in notice:
        notice += f"\n<p>{e(DELETE_LINE)}</p>"
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE} {n} 行</title><style>{CSS}</style></head>
<body>
<h1>{TITLE} {n} 行</h1>
<div class=fuda>{e(fuda)}</div>
{count_line}
<p>「AI で作ったものをお金に変える」で赤字か撤退になった実数を、1 人 1 行で並べています。最後の行は、まだ誰も書いていない行です。</p>
<h2>台帳</h2>
{_daicho_table(daicho_rows)}
<h2>次の実験の候補</h2>
{_kouho_table(kouho_rows)}
<h2>約束</h2>
<div class=notice>
{notice}
</div>
<footer>更新 {e(today)}。持ち寄りの型: 手法 / 期間 / 費用 / 得た金額 / 止まった原因。X の投稿への返信で受け付けています。</footer>
</body></html>
"""


def _count(today: str) -> dict | None:
    """data/count_daily.json(毎日の件数)と data/chousa.json(画面つきの件数)から札の数字を作る。無ければ出さない。"""
    import json
    log_path, chousa_path = io.DATA / "count_daily.json", io.DATA / "chousa.json"
    if not log_path.exists():
        return None
    log = json.loads(log_path.read_text(encoding="utf-8"))
    days = log.get("days", [])
    chousa = json.loads(chousa_path.read_text(encoding="utf-8")) if chousa_path.exists() else {}
    last = max(days, key=lambda d: d["day"]) if days else None
    return {"total": int(log.get("base", 0)) + sum(int(d.get("collected") or 0) for d in days),
            "today": int(last["collected"]) if last and last["day"] == today else 0,
            "screens": int(chousa.get("with_reward_screenshot", 0)),
            "pending": sum(int(d.get("reward_candidates") or 0) for d in days)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    daicho = io.read_csv(io.DATA / "daicho.csv", io.DAICHO_COLUMNS)
    bad = [(r.get("no"), p) for r in daicho for p in io.validate_daicho_row(r)]
    if bad:
        sys.exit(f"台帳に載せられない行があります: {bad}")
    kouho = io.read_csv(io.DATA / "kouho.csv", io.KOUHO_COLUMNS)
    notice = (io.ROOT / "copy" / "notice.md").read_text(encoding="utf-8")
    out = io.ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(render(daicho, kouho, notice, a.today, _count(a.today)), encoding="utf-8")
    print(f"{out} を書きました(台帳 {len(daicho)} 行)")


if __name__ == "__main__":
    main()
