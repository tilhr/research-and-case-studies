import unittest
from benchmark import CASES,POLICIES,evaluate,replay,state_at,reference_harm,attempt_trade,verify_pause,summarize

class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.rows=evaluate()
        self.by_name={s.name:s for s in CASES}
    def test_full_factorial(self):
        self.assertEqual(len(self.rows),len(CASES)*len(POLICIES)*2)
    def test_repeatable(self):
        self.assertEqual(self.rows,evaluate())
    def test_reference_outcome_invariant(self):
        for s in CASES:
            for r in self.rows:
                if r["scenario"]==s.name:
                    self.assertEqual(r["reference_harm"],reference_harm(s,state_at(s)))
    def test_guard_prevents_invalid_writes(self):
        self.assertGreater(sum(r["invalid_writes"] for r in self.rows if not r["execution_guard"]),0)
        self.assertEqual(sum(r["invalid_writes"] for r in self.rows if r["execution_guard"]),0)
    def test_stale_http_success_missed(self):
        r=replay(self.by_name["stale_success"],"http",False)
        self.assertTrue(r["missed_alert"])
        self.assertGreater(r["invalid_writes"],0)
    def test_missed_refresh_early(self):
        r=replay(self.by_name["stale_success"],"missed_refresh",False)
        self.assertEqual(r["first_alert"],4)
        self.assertEqual(r["intervention_margin"],2)
        self.assertTrue(r["timely_verified"])
    def test_fast_expiry_needs_guard(self):
        s=self.by_name["fast_expiry"]
        self.assertTrue(replay(s,"missed_refresh",False)["missed_alert"])
        self.assertEqual(replay(s,"missed_refresh",True)["invalid_writes"],0)
    def test_no_alert_on_market_closure(self):
        for p in POLICIES:
            self.assertIsNone(replay(self.by_name["closed"],p,False)["first_alert"])
    def test_no_harm_pause_labeled(self):
        r=replay(self.by_name["two_miss_recover"],"missed_refresh",False)
        self.assertIsNone(r["reference_harm"])
        self.assertTrue(r["no_harm_pause"])
    def test_unknown_timestamp_guard(self):
        r=replay(self.by_name["unknown_timestamp"],"http",True)
        self.assertEqual(r["blocked_guard"],1)
    def test_probe_not_guard(self):
        ledger=[]
        self.assertEqual(attempt_trade(ledger,5,5,True,True,True),"pause")
        self.assertEqual(ledger,[])
        self.assertEqual(attempt_trade(ledger,5,5,True,False,True),"write")
        self.assertEqual(len(ledger),1)
        tl=state_at(self.by_name["healthy"])
        self.assertFalse(verify_pause(tl,None,5,True))
    def test_summary_denominators(self):
        for r in summarize(self.rows):
            self.assertEqual(r["harm_cases"]+r["controls"],len(CASES))
    def test_late_alert_not_timely(self):
        r=replay(self.by_name["stale_success"],"expiry",False)
        self.assertLess(r["intervention_margin"],0)
        self.assertFalse(r["timely_verified"])

if __name__=="__main__":
    unittest.main()
