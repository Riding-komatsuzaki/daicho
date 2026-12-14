import pathlib
import unittest

from scripts.recount import load_official, summarize

FIX = pathlib.Path(__file__).parent / "fixtures" / "official_sample.jsonl"
CLASSIFIED_5 = [
    {"id": "1", "category": "中身で完結", "reproducible": "高", "evidence": "画面あり(再生数)"},
    {"id": "2", "category": "中身で完結", "reproducible": "中", "evidence": ""},
    {"id": "3", "category": "講座・note誘導", "reproducible": "低", "evidence": ""},
    {"id": "4", "category": "講座・note誘導", "reproducible": "", "evidence": ""},
    {"id": "5", "category": "対象外", "reproducible": "", "evidence": ""},
    {"id": "6", "category": "中身で完結", "reproducible": "高", "evidence": "報酬画面"},  # official に無い → 数えない
]


class TestRecount(unittest.TestCase):
    def test_counts_only_ids_present_in_official(self):
        s = summarize(load_official(FIX), CLASSIFIED_5)
        self.assertEqual(s["verified_official"], 5)
        self.assertEqual(s["missing"], 1)
        self.assertEqual(s["funnel"], 2)
        self.assertEqual(s["substantive"], 2)
        self.assertEqual(s["reproducible_high"], 1)

    def test_reward_screenshot_is_zero_unless_flagged(self):
        s = summarize(load_official(FIX), CLASSIFIED_5)
        self.assertEqual(s["with_reward_screenshot"], 0)
        self.assertEqual(s["with_any_screenshot"], 1)

    def test_source_note_text(self):
        self.assertIn("X 公式 API で取り直して確認", summarize(load_official(FIX), CLASSIFIED_5)["source_note"])


if __name__ == "__main__":
    unittest.main()
