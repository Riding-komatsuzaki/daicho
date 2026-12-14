import unittest

from scripts.lint_copy import lint

BIO = ("AI で稼ぐ投稿 1,286 件を数えたら、報酬の画面つきは 0 件。\n"
       "だから、稼げなかった実数を集めて毎月 1 つの型にします。無料。\n"
       "自分も挑戦中: 顔出しなし YouTube、2027 年 6 月に撤退判定。\n"
       "元消防士 → 元プロキックボクサー → 1 人 CTO。自動化と検証の相談は個人で受けます。")


class TestLint(unittest.TestCase):
    def test_ok_bio_passes(self):
        self.assertEqual(lint(BIO, "bio"), [])

    def test_bio_over_160_fails(self):
        self.assertTrue(lint("あ" * 161, "bio"))

    def test_name_over_50_fails(self):
        self.assertTrue(lint("あ" * 51, "name"))

    def test_post_over_280_fails(self):
        self.assertTrue(lint("あ" * 281, "post"))

    def test_banned_phrase_fails(self):
        self.assertTrue(lint("成功の証拠は 0 件でした", "post"))

    def test_estimated_income_fails_without_actual_marker(self):
        self.assertTrue(lint("この手法なら月 30万円 稼げる", "post"))
        self.assertTrue(lint("月収 50 万円も夢じゃない", "post"))
        self.assertEqual(lint("本人の実測: 月 0 円", "post"), [])


if __name__ == "__main__":
    unittest.main()


class TestWeighted(unittest.TestCase):
    def test_japanese_counts_double(self):
        from scripts.lint_copy import weighted_len
        self.assertEqual(weighted_len("あいう"), 6)
        self.assertEqual(weighted_len("abc"), 3)

    def test_post_limit_uses_weighted_count(self):
        self.assertTrue(lint("あ" * 141, "post"))
        self.assertEqual(lint("あ" * 140, "post"), [])

    def test_company_name_comes_from_private_file(self):
        from scripts.lint_copy import lint as lint2
        self.assertTrue(lint2("社名テスト の CTO です", "post", extra_banned=["社名テスト"]))
