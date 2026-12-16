import unittest

from scripts.build_site import render
from tests.test_daicho_io import ROW


class TestRender(unittest.TestCase):
    def test_anonymous_row_hides_name(self):
        html = render([dict(ROW, name="匿名で")], [], "", "2026-12-20")
        self.assertNotIn("匿名で", html)
        self.assertIn("(匿名)", html)

    def test_named_row_shows_handle(self):
        self.assertIn("@someone", render([ROW], [], "", "2026-12-20"))

    def test_last_row_is_blank_unproven(self):
        html = render([ROW], [], "", "2026-12-20")
        self.assertIn("画面ありで 得た金額 &gt; 費用: 未記入", html)
        self.assertGreater(html.rfind("未記入"), html.rfind("@someone"))

    def test_counts_in_title(self):
        html = render([ROW, dict(ROW, no="3")], [], "", "2026-12-20")
        self.assertIn("台帳 2 行", html)
        self.assertIn("画面あり 0 行", html)

    def test_notice_and_delete_contact_present(self):
        html = render([ROW], [], "## 注意\n自己申告です。", "2026-12-20")
        self.assertIn("自己申告です。", html)
        self.assertIn("消してほしい", html)

    def test_real_notice_says_reply_is_public(self):
        import pathlib
        notice = (pathlib.Path(__file__).parent.parent / "copy" / "notice.md").read_text(encoding="utf-8")
        self.assertIn("返信そのものは X で公開", render([ROW], [], notice, "2026-12-20"))

    def test_escapes_html(self):
        self.assertIn("&lt;b&gt;", render([dict(ROW, reason_note="<b>")], [], "", "2026-12-20"))


if __name__ == "__main__":
    unittest.main()


class TestLinks(unittest.TestCase):
    def test_bad_scheme_not_rendered_as_link(self):
        html = render([dict(ROW, source_url="javascript:alert(1)")], [], "", "2026-12-20")
        self.assertNotIn("javascript:", html)

    def test_anonymous_row_has_no_source_link(self):
        html = render([dict(ROW, name="匿名で", source_url="https://x.com/i/web/status/99")], [], "", "2026-12-20")
        self.assertNotIn("status/99", html)


class CountFudaTest(unittest.TestCase):
    def test_count_line_shows_cumulative_and_screens(self):
        html = render([ROW], [], "", "2026-12-20", count={"total": 2496, "today": 1200, "screens": 0, "pending": 79})
        self.assertIn("数えた投稿 累計 2,496 件(今日 1,200 件)", html)
        self.assertIn("報酬まで画面で示したと確認できたもの 0 件(確認待ち 79 件)", html)

    def test_no_count_no_line(self):
        self.assertNotIn("数えた投稿", render([ROW], [], "", "2026-12-20"))
