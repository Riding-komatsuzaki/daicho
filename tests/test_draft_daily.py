import json
import pathlib
import re
import unittest
from datetime import date

from scripts.draft_daily import Draft, Sources, pick, render_draft
from tests.test_daicho_io import ROW

CHOUSA = json.loads((pathlib.Path(__file__).parent.parent / "data" / "chousa.json").read_text(encoding="utf-8"))
SHUHO = [{"week": "2026-W51", "videos": "2", "cost_yen": "1200", "views": "31", "clicks": "0", "earned_yen": "0",
          "changed": "題名を質問文にした", "hours": "2"}]
KOUHO = [{"method": "AI ショートを 40 本検証して売上 0 円", "source_url": "https://x.com/i/web/status/5", "cost_estimate": "",
          "conditions": "", "can_try": "", "votes": "", "added": "2026-12-14"}]
S = Sources(daicho=[ROW], kouho=KOUHO, shuho=SHUHO, chousa=CHOUSA)
RECRUIT_END = "止まった原因"


class TestDraft(unittest.TestCase):
    def test_wednesday_is_shuho(self):
        self.assertEqual(pick(date(2026, 12, 16), S, []).kind, "週報")

    def test_saturday_is_kouho(self):
        self.assertEqual(pick(date(2026, 12, 19), S, []).kind, "候補")

    def test_draft_never_empty(self):
        d = pick(date(2026, 12, 17), Sources(daicho=[], kouho=[], shuho=[], chousa=CHOUSA), [])
        self.assertTrue(d.text.strip())
        self.assertEqual(d.kind, "調査")

    def test_no_repeat_within_14_days(self):
        src = Sources(daicho=[], kouho=[], shuho=[], chousa={"with_reward_screenshot": 0, "funnel": 103, "source_note": "x"})
        log = [{"day": "2026-12-10", "kind": "調査", "number_key": "chousa:with_reward_screenshot"}]
        self.assertEqual(pick(date(2026, 12, 17), src, log).number_key, "chousa:funnel")

    def test_daicho_row_before_chousa(self):
        self.assertEqual(pick(date(2026, 12, 17), S, []).number_key, "daicho:2")

    def test_one_number_per_post(self):
        first = pick(date(2026, 12, 17), S, []).text.split("\n")[0]
        self.assertEqual(len(re.findall(r"\d[\d,]*", first)), 1, first)

    def test_recruit_line_at_end(self):
        self.assertTrue(pick(date(2026, 12, 17), S, []).text.rstrip().endswith(RECRUIT_END))

    def test_banned_phrase_absent(self):
        for day in (16, 17, 19):
            self.assertNotIn("成功の証拠は 0 件", render_draft(pick(date(2026, 12, day), S, [])))

    def test_shuho_uses_template_fields(self):
        t = pick(date(2026, 12, 16), S, []).text
        self.assertIn("題名を質問文にした", t)
        self.assertIn("| 本数 | 2 |", t)

    def test_render_has_header(self):
        out = render_draft(Draft(kind="調査", number_key="k", text="本文"))
        self.assertTrue(out.startswith("# 下書き 調査"))


if __name__ == "__main__":
    unittest.main()


class TestKouhoSource(unittest.TestCase):
    def test_saturday_uses_only_approved_kouho(self):
        d = pick(date(2026, 12, 19), Sources(daicho=[ROW], kouho=[], shuho=SHUHO, chousa=CHOUSA), [])
        self.assertNotEqual(d.kind, "候補")


class TestRotation(unittest.TestCase):
    def _run_days(self, src, start, n):
        log, keys = [], []
        for i in range(n):
            d = start + __import__("datetime").timedelta(days=i)
            dr = pick(d, src, log)
            log.append({"day": d.isoformat(), "kind": dr.kind, "number_key": dr.number_key})
            keys.append(dr.number_key)
        return keys

    def test_no_consecutive_same_key_over_30_days(self):
        keys = self._run_days(S, date(2026, 12, 15), 30)
        for a, b in zip(keys, keys[1:]):
            self.assertNotEqual(a, b, keys)

    def test_exhausted_pool_picks_least_recently_used(self):
        src = Sources(daicho=[], kouho=[], shuho=[], chousa={"with_reward_screenshot": 0, "funnel": 103, "source_note": "x"})
        keys = self._run_days(src, date(2026, 12, 15), 6)
        self.assertEqual(keys, ["chousa:with_reward_screenshot", "chousa:funnel"] * 3)

    def test_same_day_rerun_returns_same_key(self):
        log = [{"day": "2026-12-17", "kind": "台帳", "number_key": "daicho:2"}]
        self.assertEqual(pick(date(2026, 12, 17), S, log).number_key, "daicho:2")

    def test_shuho_not_repeated_when_unchanged(self):
        log = [{"day": "2026-12-16", "kind": "週報", "number_key": "shuho:2026-W51"}]
        self.assertNotEqual(pick(date(2026, 12, 23), S, log).number_key, "shuho:2026-W51")


class TestDraftSafety(unittest.TestCase):
    def test_banned_row_is_refused_in_draft(self):
        from scripts.draft_daily import DraftError
        bad = Sources(daicho=[dict(ROW, reason_note="詳しくは講座で")], kouho=[], shuho=[], chousa=CHOUSA)
        with self.assertRaises(DraftError):
            pick(date(2026, 12, 17), bad, [])

    def test_banned_kouho_is_refused_in_draft(self):
        from scripts.draft_daily import DraftError
        bad = Sources(daicho=[], kouho=[dict(KOUHO[0], source_url="javascript:alert(1)")], shuho=[], chousa=CHOUSA)
        with self.assertRaises(DraftError):
            pick(date(2026, 12, 19), bad, [])

    def test_chousa_line_has_no_digit_range_but_a_scope(self):
        d = pick(date(2026, 12, 17), Sources(daicho=[], kouho=[], shuho=[], chousa=CHOUSA), [])
        self.assertIn("直近", d.text)

    def test_long_draft_gets_warning_header(self):
        from scripts.draft_daily import render_draft
        out = render_draft(Draft(kind="台帳", number_key="k", text="あ" * 200))
        self.assertIn("字数", out.split("\n")[0])


class TestLength(unittest.TestCase):
    def test_chousa_drafts_fit_x_limit(self):
        from scripts.lint_copy import weighted_len
        src = Sources(daicho=[], kouho=[], shuho=[], chousa=CHOUSA)
        log = []
        for i in range(5):
            d = date(2026, 12, 17) + __import__("datetime").timedelta(days=i)
            dr = pick(d, src, log)
            log.append({"day": d.isoformat(), "kind": dr.kind, "number_key": dr.number_key})
            self.assertLessEqual(weighted_len(dr.text), 280, dr.text)
