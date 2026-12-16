import unittest

from scripts.count_daily import summarize, reward_candidates, update_log, cumulative

P1 = {"id": "1", "text": "AI 副業で月 10 万円の報酬が振り込まれました", "media": 1, "url": "https://x.com/i/web/status/1", "created": "2026-12-16"}
P2 = {"id": "2", "text": "AI 副業の始め方を解説します", "media": 1, "url": "https://x.com/i/web/status/2", "created": "2026-12-16"}
P3 = {"id": "3", "text": "収益 5 万円でした(画像なし)", "media": 0, "url": "https://x.com/i/web/status/3", "created": "2026-12-16"}


class SummarizeTest(unittest.TestCase):
    def test_counts_collected_media_and_candidates(self):
        s = summarize([P1, P2, P3], "2026-12-16")
        self.assertEqual(s, {"day": "2026-12-16", "collected": 3, "with_media": 2, "reward_candidates": 1})

    def test_candidate_needs_media_and_reward_word(self):
        c = reward_candidates([P1, P2, P3])
        self.assertEqual([x["url"] for x in c], ["https://x.com/i/web/status/1"])

    def test_candidate_keeps_no_handle(self):
        p = dict(P1, text="@someone 報酬 3 万円を受け取った")
        self.assertNotIn("@someone", reward_candidates([p])[0]["text"])


class LogTest(unittest.TestCase):
    def test_same_day_replaces_entry(self):
        log = [{"day": "2026-12-15", "collected": 10, "with_media": 1, "reward_candidates": 0}]
        log = update_log(log, {"day": "2026-12-16", "collected": 1000, "with_media": 5, "reward_candidates": 1})
        log = update_log(log, {"day": "2026-12-16", "collected": 1200, "with_media": 6, "reward_candidates": 1})
        self.assertEqual([e["collected"] for e in log], [10, 1200])

    def test_cumulative_adds_base(self):
        log = [{"day": "2026-12-15", "collected": 10}, {"day": "2026-12-16", "collected": 1200}]
        self.assertEqual(cumulative(log, base=1286), 2496)


if __name__ == "__main__":
    unittest.main()


class StrictCandidateTest(unittest.TestCase):
    def test_reward_word_without_amount_is_not_candidate(self):
        p = dict(P1, text="収益化の始め方を画像で解説")
        self.assertEqual(reward_candidates([p]), [])

    def test_amount_without_reward_word_is_not_candidate(self):
        p = dict(P1, text="受講料 3 万円のコースです")
        self.assertEqual(reward_candidates([p]), [])
