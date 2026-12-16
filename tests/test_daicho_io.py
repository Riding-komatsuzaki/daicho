import pathlib
import tempfile
import unittest

from scripts import daicho_io as io

ROW = dict(no="2", method="AI ショート × アフィ", period="2 か月", cost_yen="30000", earned_yen="0",
           reason="再生はあるが売上 0", reason_note="40 本でクリック 0", count="40", evidence="自己申告",
           next="1 コマ目の差し替え", status="撤退", name="@someone",
           source_url="https://x.com/i/web/status/1", added="2026-12-20")


class TestIO(unittest.TestCase):
    def test_valid_row_passes(self):
        self.assertEqual(io.validate_daicho_row(ROW), [])

    def test_reject_row_with_link_or_course(self):
        for bad in ["https://t.co/x", "〇〇講座", "lin.ee/abc", "@shop"]:
            self.assertTrue(io.validate_daicho_row(dict(ROW, reason_note=bad)), bad)

    def test_reject_unknown_reason(self):
        self.assertTrue(io.validate_daicho_row(dict(ROW, reason="飽きた")))

    def test_evidence_only_two_values(self):
        self.assertTrue(io.validate_daicho_row(dict(ROW, evidence="たぶん")))
        self.assertEqual(io.validate_daicho_row(dict(ROW, evidence="画面あり")), [])

    def test_csv_roundtrip_special_chars(self):
        r = dict(ROW, reason_note="a,b\nc d")
        p = pathlib.Path(tempfile.mkdtemp()) / "t.csv"
        io.write_csv(p, io.DAICHO_COLUMNS, [r])
        self.assertEqual(io.read_csv(p, io.DAICHO_COLUMNS), [r])

    def test_reasons_are_seven(self):
        self.assertEqual(len(io.REASONS), 7)
        self.assertEqual(io.REASONS[0], "条件に届かない")


if __name__ == "__main__":
    unittest.main()


class TestSourceUrl(unittest.TestCase):
    def test_source_url_must_be_https_x(self):
        for bad in ["javascript:alert(1)", "http://x.com/i/web/status/1", "https://evil.example/x", "https://x.com/a b"]:
            self.assertTrue(io.validate_daicho_row(dict(ROW, source_url=bad)), bad)
        for ok in ["", "https://x.com/i/web/status/1", "https://twitter.com/i/web/status/1"]:
            self.assertEqual(io.validate_daicho_row(dict(ROW, source_url=ok)), [], ok)

    def test_source_url_rejects_userinfo_and_backslash(self):
        for bad in ["https://evil.example\\@x.com/", "https://x.com@evil.example/", "https://x.com:443@evil.example/", "https://user@x.com/a"]:
            self.assertTrue(io.validate_daicho_row(dict(ROW, source_url=bad)), bad)


class TestAnonymity(unittest.TestCase):
    def test_anonymous_row_must_not_keep_source_url(self):
        self.assertTrue(io.validate_daicho_row(dict(ROW, name="匿名で", source_url="https://x.com/i/web/status/1")))
        self.assertEqual(io.validate_daicho_row(dict(ROW, name="匿名で", source_url="")), [])

    def test_any_name_containing_tokumei_is_anonymous(self):
        for n in ["匿名でお願いします", "匿名", " 匿名で ", "", "ﾄｸﾒｲ以外"]:
            self.assertEqual(io.is_anonymous({"name": n}), "匿名" in n or n.strip() == "", n)

    def test_name_must_be_handle_or_honnin_or_anonymous(self):
        for bad in ["山田太郎", "someone"]:
            self.assertTrue(io.validate_daicho_row(dict(ROW, name=bad)), bad)
        for ok in ["@someone", "本人"]:
            self.assertEqual(io.validate_daicho_row(dict(ROW, name=ok)), [], ok)

    def test_anonymous_row_stores_only_fixed_marker(self):
        for bad in ["@someone 匿名で", "山田太郎(匿名)"]:
            self.assertTrue(io.validate_daicho_row(dict(ROW, name=bad, source_url="")), bad)
        for ok in ["", "匿名", "匿名で"]:
            self.assertEqual(io.validate_daicho_row(dict(ROW, name=ok, source_url="")), [], ok)


class TestBannedNormalization(unittest.TestCase):
    def test_fullwidth_and_case_variants_are_banned(self):
        for bad in ["＠shop", "ＬＩＮＥで配布", "ｈｔｔｐｓ://t.co/x", "line で配布", "bit.ly/abc", "youtu.be/abc"]:
            self.assertTrue(io.validate_daicho_row(dict(ROW, reason_note=bad)), bad)

    def test_validate_kouho_row(self):
        ok = {"method": "AI ショート量産", "source_url": "https://x.com/i/web/status/5", "cost_estimate": "3 万円",
              "conditions": "", "can_try": "可", "votes": "", "added": "2026-12-14"}
        self.assertEqual(io.validate_kouho_row(ok), [])
        self.assertTrue(io.validate_kouho_row(dict(ok, source_url="javascript:alert(1)")))
        self.assertTrue(io.validate_kouho_row(dict(ok, method="〇〇講座 で 40 本")))
        self.assertTrue(io.validate_kouho_row(dict(ok, method="")))


class CsvSafeTest(unittest.TestCase):
    def test_formula_prefix_is_neutralised(self):
        from scripts.daicho_io import csv_safe
        for bad in ["=1+1", "+1", "-1", "@SUM", "\tx", "\rx", "＝1", "＋1", "－1", "＠x"]:
            self.assertTrue(csv_safe(bad).startswith("'"), bad)
        self.assertEqual(csv_safe("ふつうの文"), "ふつうの文")
