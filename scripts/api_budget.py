"""API 費用の帳面(data/api_cost.json)。twitterapi.io と公式 API の合計を月 $10 で止める。
使い方:
  python3 scripts/api_budget.py add --service official --usd 6.41 --note "取り直し 1286 件"
  python3 scripts/api_budget.py check --usd 0.5     # 超えるなら終了コード 1
  python3 scripts/api_budget.py show
"""
import argparse
import datetime
import json
import pathlib
import sys

CAP_USD = 10.0
DEFAULT_PATH = pathlib.Path(__file__).resolve().parent.parent / "data" / "api_cost.json"


class Budget:
    def __init__(self, path: pathlib.Path = DEFAULT_PATH):
        self.path = pathlib.Path(path)
        self.entries: list[dict] = []
        if self.path.exists():
            self.entries = json.loads(self.path.read_text(encoding="utf-8")).get("entries", [])

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"entries": self.entries}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def add(self, service: str, usd: float, note: str, day: str) -> None:
        self.entries.append({"day": day, "service": service, "usd": round(float(usd), 4), "note": note})
        self._save()

    def spent(self, month: str) -> float:
        return round(sum(e["usd"] for e in self.entries if e["day"].startswith(month)), 4)

    def can_spend(self, usd: float, day: str) -> bool:
        return self.spent(day[:7]) + float(usd) <= CAP_USD


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("--service", required=True); a.add_argument("--usd", type=float, required=True)
    a.add_argument("--note", default=""); a.add_argument("--day", default=datetime.date.today().isoformat())
    c = sub.add_parser("check"); c.add_argument("--usd", type=float, required=True); c.add_argument("--day", default=datetime.date.today().isoformat())
    sub.add_parser("show")
    ns = ap.parse_args()
    b = Budget()
    if ns.cmd == "add":
        b.add(ns.service, ns.usd, ns.note, ns.day)
        print(f"記帳: {ns.day} {ns.service} ${ns.usd:.3f}(今月 ${b.spent(ns.day[:7]):.2f} / {CAP_USD:.0f})")
    elif ns.cmd == "check":
        ok = b.can_spend(ns.usd, ns.day)
        print(f"今月 ${b.spent(ns.day[:7]):.2f} + ${ns.usd:.2f} → {'可' if ok else '上限超え'}")
        sys.exit(0 if ok else 1)
    else:
        month = datetime.date.today().isoformat()[:7]
        for e in b.entries:
            print(f"{e['day']} {e['service']:<10} ${e['usd']:.3f} {e['note']}")
        print(f"今月 ${b.spent(month):.2f} / {CAP_USD:.0f}")


if __name__ == "__main__":
    main()
