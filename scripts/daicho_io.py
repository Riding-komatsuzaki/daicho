"""台帳の CSV の読み書きと、行の検証。他の全スクリプトがここを使う。標準ライブラリのみ。"""
import csv
import json
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

DAICHO_COLUMNS = ["no", "method", "period", "cost_yen", "earned_yen", "reason", "reason_note", "count",
                  "evidence", "next", "status", "name", "source_url", "added"]
KOUHO_COLUMNS = ["method", "source_url", "cost_estimate", "conditions", "can_try", "votes", "added"]
SHUHO_COLUMNS = ["week", "videos", "cost_yen", "views", "clicks", "earned_yen", "changed", "hours"]

REQUIRED = ["method", "period", "cost_yen", "earned_yen", "reason"]
EVIDENCE_VALUES = ("画面あり", "自己申告")
# source_url 列は対象外。手法名・一言・名前などにリンクや講座名が入った行は載せない。
BANNED_PATTERNS = ["http", "note.com", "lin.ee", "@", "講座", "スクール", "コンサル", "line"]
DOMAIN_RE = re.compile(r"[a-z0-9-]+\.(com|net|jp|ly|be|me|io|co|app|link)(/|\b)")
URL_COLUMNS = {"source_url"}
NAME_COLUMNS = {"name"}  # ハンドルは @ で始まるので、name 列だけ @ を許す


def valid_source_url(url: str) -> bool:
    """空か、https の x.com / twitter.com の素直な URL だけを許す(href に入るので javascript: や userinfo を止める)。"""
    if not url:
        return True
    return re.fullmatch(r"https://(?:x|twitter)\.com/[A-Za-z0-9_/?=&%.\-]*", url) is not None


def is_anonymous(row: dict) -> bool:
    """名前が空か「匿名」を含めば匿名(閉じる側に倒す)。"""
    n = unicodedata.normalize("NFKC", row.get("name") or "").strip()
    return not n or "匿名" in n


def _load_reasons() -> list[str]:
    with open(DATA / "reasons.json", encoding="utf-8") as f:
        return [r["key"] for r in json.load(f)["reasons"]]


REASONS: list[str] = _load_reasons()


def read_csv(path: pathlib.Path, columns: list[str]) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != columns:
            raise ValueError(f"{path}: 列が違います。期待 {columns} / 実際 {reader.fieldnames}")
        return [dict(r) for r in reader]


def write_csv(path: pathlib.Path, columns: list[str], rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in columns})


def validate_daicho_row(row: dict) -> list[str]:
    problems = []
    for c in REQUIRED:
        if not str(row.get(c, "")).strip():
            problems.append(f"{c} が空")
    if row.get("reason") and row["reason"] not in REASONS:
        problems.append(f"reason が 7 択にない: {row['reason']}")
    if row.get("evidence", "") not in EVIDENCE_VALUES:
        problems.append(f"evidence は {EVIDENCE_VALUES} のどれか")
    name = unicodedata.normalize("NFKC", row.get("name") or "").strip()
    if not (is_anonymous(row) or name == "本人" or re.fullmatch(r"@[A-Za-z0-9_]{1,15}", name)):
        problems.append("name は @ハンドル か 本人 か 匿名")
    if is_anonymous(row) and name not in ("", "匿名", "匿名で"):
        problems.append("匿名の行の name は 空 か 匿名 か 匿名で だけ(ハンドルを残さない)")
    if is_anonymous(row) and str(row.get("source_url", "")).strip():
        problems.append("匿名の行に source_url は残せない(CSV も公開されるため)")
    if not valid_source_url(str(row.get("source_url", ""))):
        problems.append("source_url は https://x.com/... か https://twitter.com/... だけ")
    problems.extend(_banned_in_cells(row, skip_at_for=NAME_COLUMNS))
    return problems


def _norm(v) -> str:
    return unicodedata.normalize("NFKC", str(v or "")).casefold()


def _banned_in_cells(row: dict, skip_at_for: set = frozenset()) -> list[str]:
    """source_url 以外の列に、リンク・講座名・ハンドルらしき文字列があれば列挙する(全角・大文字も同じに見る)。"""
    out = []
    for c, v in row.items():
        if c in URL_COLUMNS:
            continue
        t = _norm(v)
        for pat in BANNED_PATTERNS:
            if pat == "@" and c in skip_at_for:
                continue
            if pat in t:
                out.append(f"{c} に載せない語: {pat}")
        if DOMAIN_RE.search(t):
            out.append(f"{c} にリンクらしき文字列")
    return out


def validate_kouho_row(row: dict) -> list[str]:
    problems = []
    if not str(row.get("method", "")).strip():
        problems.append("method が空")
    if not valid_source_url(str(row.get("source_url", ""))):
        problems.append("source_url は https://x.com/... か https://twitter.com/... だけ")
    problems.extend(_banned_in_cells(row))
    return problems


def csv_safe(text: str) -> str:
    """他人の投稿本文を CSV に書くとき、表計算ソフトが式として実行しないように先頭を無害にする。"""
    text = str(text or "")
    if text.startswith(("=", "+", "-", "@", "\t", "\r", "＝", "＋", "－", "＠")):
        return "'" + text
    return text
