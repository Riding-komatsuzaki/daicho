import unittest

from scripts.build_header import fuda_lines, headline, render_header
from tests.test_daicho_io import ROW


class HeaderTextTest(unittest.TestCase):
    def test_headline_uses_daily_count(self):
        self.assertEqual(headline(2185), "AI で稼ぐ投稿を、毎日 1,000 件数えています。")

    def test_fuda_lines_from_rows_and_screens(self):
        self.assertEqual(fuda_lines([ROW, dict(ROW, no="2", earned_yen="1200", evidence="画面あり", cost_yen="5000")], screens=0),
                         ["台帳 2 行", "得た金額 計 1,200 円", "得た金額 > 費用: まだ 0 行"])

    def test_render_is_1500x500(self):
        im = render_header(2185, [ROW], screens=0)
        self.assertEqual(im.size, (1500, 500))


if __name__ == "__main__":
    unittest.main()
