"""X のヘッダー画像(1500×500)を、台帳の数字から作る。Pillow と macOS のヒラギノを使う。
使い方: python3 scripts/build_header.py [--today YYYY-MM-DD] [--out docs/header.png]
数字の出どころ: data/count_daily.json(累計)、data/daicho.csv(行数・得た金額)、data/chousa.json(画面つきの件数)。
左下はプロフィール写真が重なるので空けておく。
"""
import argparse
import datetime
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from scripts import daicho_io as io  # noqa: E402
from scripts.build_site import _yen  # noqa: E402

W, H = 1500, 500
BG, INK, SUB, NAVY = (244, 244, 242), (26, 26, 26), (90, 90, 90), (31, 42, 68)
FONT_DIR = pathlib.Path("/System/Library/Fonts")


def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    cands = sorted(FONT_DIR.glob(f"*W{weight}.ttc")) or sorted(FONT_DIR.glob("Hiragino*.ttc"))
    if not cands:
        return ImageFont.load_default(size)
    return ImageFont.truetype(str(cands[0]), size)


def headline(total: int) -> str:
    return "AI で稼ぐ投稿を、毎日 1,000 件数えています。"


def fuda_lines(rows: list[dict], screens: int) -> list[str]:
    earned = sum(_yen(r.get("earned_yen", "")) for r in rows)
    proven = sum(1 for r in rows if r.get("evidence") == "画面あり" and _yen(r.get("earned_yen", "")) > _yen(r.get("cost_yen", "")))
    return [f"台帳 {len(rows)} 行", f"得た金額 計 {earned:,} 円", f"得た金額 > 費用: まだ {proven} 行"]


def render_header(total: int, rows: list[dict], screens: int) -> Image.Image:
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # 左: 何の人か → 見出し 2 行 → 累計
    d.text((80, 62), "AI副業のリアルを公開", font=_font("6", 32), fill=NAVY)
    d.text((80, 112), "AI で稼ぐ投稿を、", font=_font("8", 60), fill=INK)
    d.text((80, 190), "毎日 1,000 件数えています。", font=_font("8", 60), fill=INK)
    d.text((80, 290), f"累計 {total:,} 件。2026-12-14 から数えています。", font=_font("4", 28), fill=SUB)
    # 右: 「報酬の画面」の札(この分野の定番は報酬額のスクショ。同じ形で 0 件を見せる)
    cx0, cy0, cx1, cy1 = 960, 52, 1420, 350
    d.rounded_rectangle((cx0 + 6, cy0 + 8, cx1 + 6, cy1 + 8), radius=18, fill=(214, 214, 210))
    d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=18, fill=(255, 255, 255), outline=(200, 200, 196), width=2)
    f_l, f_n, f_u = _font("6", 30), _font("8", 170), _font("6", 54)
    d.text((cx0 + 36, cy0 + 30), "報酬まで画面で示したもの", font=f_l, fill=SUB)
    num = f"{screens:,}"
    nw, uw = d.textlength(num, font=f_n), d.textlength("件", font=f_u)
    nx = cx1 - 40 - (nw + 14 + uw)
    d.text((nx, cy0 + 70), num, font=f_n, fill=INK)
    d.text((nx + nw + 14, cy0 + 196), "件", font=f_u, fill=INK)
    # 下段: 札 3 枚(左下はプロフィール写真が重なるので x ≥ 430)
    f_f = _font("6", 30)
    x, y = 430, 400
    for line in fuda_lines(rows, screens):
        tw = d.textlength(line, font=f_f)
        d.rectangle((x, y, x + tw + 36, y + 58), outline=INK, width=3)
        d.text((x + 18, y + 11), line, font=f_f, fill=INK)
        x += tw + 36 + 18
    return im


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    ap.add_argument("--out", default=str(io.ROOT / "docs" / "header.png"))
    a = ap.parse_args()
    rows = io.read_csv(io.DATA / "daicho.csv", io.DAICHO_COLUMNS)
    p = io.DATA / "count_daily.json"
    log = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"base": 1286, "days": []}
    total = int(log.get("base", 0)) + sum(int(x.get("collected") or 0) for x in log.get("days", []))
    chousa = json.loads((io.DATA / "chousa.json").read_text(encoding="utf-8"))
    im = render_header(total, rows, int(chousa.get("with_reward_screenshot", 0)))
    pathlib.Path(a.out).parent.mkdir(exist_ok=True)
    im.save(a.out)
    print(f"{a.out} を書きました(累計 {total:,} 件、台帳 {len(rows)} 行)")


if __name__ == "__main__":
    main()
