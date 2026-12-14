import unittest

from scripts.extract_kouho import extract_kouho, merge_pending

P = lambda i, text, lang="ja": {"id": str(i), "text": text, "lang": lang, "url": f"https://x.com/i/web/status/{i}",  # noqa: E731
                                 "metrics": {"like": 3, "view": 500}, "created": "2026-12-15"}


class TestExtract(unittest.TestCase):
    def test_extract_requires_number(self):
        self.assertEqual(extract_kouho([P(1, "AI動画をやめました。理由は時間")]), [])
        self.assertEqual(len(extract_kouho([P(2, "AI動画を 40 本出して売上 0 円でした")])), 1)

    def test_extract_skips_funnel_words(self):
        for t in ["AI動画 40 本で 0 円。詳しくは講座で", "AI動画 40 本で 0 円。LINE で配布", "AI動画 40 本で 0 円 https://note.com/x"]:
            self.assertEqual(extract_kouho([P(3, t)]), [], t)

    def test_extract_dedups_by_url(self):
        rows = extract_kouho([P(4, "AI動画 40 本で 0 円"), P(4, "AI動画 40 本で 0 円")])
        self.assertEqual(len(rows), 1)

    def test_row_shape(self):
        r = extract_kouho([P(5, "AI ショートを 40 本出して売上 0 円。費用は 3 万円")])[0]
        self.assertEqual(r["source_url"], "https://x.com/i/web/status/5")
        self.assertTrue(r["method"].startswith("AI ショートを 40 本"))
        self.assertEqual(r["can_try"], "")
        self.assertEqual(r["added"], "2026-12-15")

    def test_merge_pending_skips_existing_urls(self):
        existing = [{"method": "m", "source_url": "https://x.com/i/web/status/5", "cost_estimate": "", "conditions": "", "can_try": "", "votes": "", "added": ""}]
        new = extract_kouho([P(5, "AI動画 40 本で 0 円"), P(6, "AI動画 20 本で 0 円")])
        merged = merge_pending(existing, new)
        self.assertEqual([r["source_url"] for r in merged], ["https://x.com/i/web/status/5", "https://x.com/i/web/status/6"])


if __name__ == "__main__":
    unittest.main()


class TestExtractStrict(unittest.TestCase):
    def test_requires_experiment_word_and_unit_number(self):
        self.assertEqual(extract_kouho([P(7, "【note（5243）】銘柄サクッと分析")]), [])
        self.assertEqual(extract_kouho([P(8, "AI動画の時代が来る 2026 年")]), [])
        self.assertEqual(len(extract_kouho([P(9, "AI ショートを 40 本検証して売上 0 円")])), 1)
        self.assertEqual(len(extract_kouho([P(10, "Tested 30 faceless videos, earned $0", "en")])), 1)

    def test_requires_topic_word(self):
        self.assertEqual(extract_kouho([P(11, "独立 Day 24 今日の収益: 0円。AI と作業")]), [])
        self.assertEqual(extract_kouho([P(12, "【銘柄分析】売上 400 万円を検証")]), [])
        self.assertEqual(len(extract_kouho([P(13, "独立 Day 24 今日の収益: 0円。AI動画を 3 本投稿")])), 1)

    def test_method_strips_leading_symbols(self):
        r = extract_kouho([P(14, "📊✅ AI動画 40 本で 0 円を検証")])[0]
        self.assertTrue(r["method"].startswith("AI動画"))

    def test_method_strips_handles(self):
        r = extract_kouho([P(15, "@someone AI動画 40 本で 0 円を検証 @other")])[0]
        self.assertNotIn("@", r["method"])

    def test_default_pending_path_is_ignored_dir(self):
        from scripts.extract_kouho import PENDING_PATH
        self.assertIn("weekly", str(PENDING_PATH))
