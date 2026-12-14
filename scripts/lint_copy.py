"""文面の検査。字数と禁止表現(会社名、言い過ぎ、推定の収益額)を止める。
使い方: python3 scripts/lint_copy.py copy/profile.md copy/pinned.md ...(問題があれば終了コード 1)
  ファイルの種類は見出しで決める: 「## 表示名」の下は name、「## 自己紹介」の下は bio、他は post。
"""
import pathlib
import re
import sys

LIMITS = {"name": 50, "bio": 160, "post": 280}  # post は X の重みつき(日本語 1 字 = 2)
BANNED = ["成功の証拠は 0 件", "成功の証拠は0件", "月収", "稼げる", "稼げます", "不労所得", "誰でも", "確実に"]
# 固有名(社名など)は公開リポジトリに書かないので、非公開のファイルから読む(1 行 1 語)
PRIVATE_BANNED_FILE = pathlib.Path(__file__).resolve().parent.parent / "data" / "weekly" / "banned.txt"
WIDE_RE = re.compile(r"[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe4f\uff00-\uff60\uffe0-\uffe6\U00020000-\U0003fffd]")


def weighted_len(text: str) -> int:
    """X の数え方に寄せる: 全角・漢字・かな・ハングルは 2、他は 1。URL の 23 字固定は扱わない(多めに数える)。"""
    return sum(2 if WIDE_RE.match(ch) else 1 for ch in text)


def private_banned() -> list[str]:
    if PRIVATE_BANNED_FILE.exists():
        return [l.strip() for l in PRIVATE_BANNED_FILE.read_text(encoding="utf-8").split("\n") if l.strip()]
    return []
ESTIMATE_RE = re.compile(r"月\s?\d[\d,]*\s?万?円")
ACTUAL_WORDS = ("実測", "本人", "台帳", "費用", "得た金額", "上限")
PLACEHOLDER_RE = re.compile(r"\{[a-z_]+\}|<[^>]+>|n 行")


def lint(text: str, kind: str, extra_banned: list[str] | tuple = ()) -> list[str]:
    problems = []
    body = PLACEHOLDER_RE.sub("", text)
    n = weighted_len(body) if kind == "post" else len(body)
    if n > LIMITS[kind]:
        problems.append(f"{kind}: {n} 字(上限 {LIMITS[kind]}{'、日本語は 1 字 2 で数える' if kind == 'post' else ''})")
    for b in list(BANNED) + list(extra_banned):
        if b in text:
            problems.append(f"禁止の語: {b}")
    for line in text.split("\n"):
        if ESTIMATE_RE.search(line) and not any(w in line for w in ACTUAL_WORDS):
            problems.append(f"推定の収益額に見える: {line.strip()[:40]}")
    return problems


def lint_file(path: pathlib.Path) -> list[str]:
    problems, kind, buf = [], "post", []

    def flush():
        if buf:
            problems.extend(f"{path.name} [{kind}] {p}" for p in lint("\n".join(buf).strip(), kind, private_banned()))
        buf.clear()

    for line in path.read_text(encoding="utf-8").split("\n"):
        if line.startswith("## "):
            flush()
            h = line[3:]
            kind = "name" if "表示名" in h else "bio" if "自己紹介" in h else "post"
            continue
        if line.startswith("# ") or line.startswith("<!--") or line.startswith("---"):
            flush()
            continue
        if line.strip() == "" and buf and kind == "post":
            flush()  # post は空行で区切る(1 投稿ずつ数える)
            continue
        buf.append(line)
    flush()
    return problems


def main() -> None:
    bad = []
    for arg in sys.argv[1:]:
        bad.extend(lint_file(pathlib.Path(arg)))
    for p in bad:
        print(p)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
