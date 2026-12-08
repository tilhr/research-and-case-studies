import csv, json, pathlib, tempfile, unittest
import studies
class Research(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(); cls.out=pathlib.Path(cls.tmp.name); studies.main(cls.out)
        cls.summary=json.loads((cls.out/"summary.json").read_text())
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def rows(self,n):
        with (self.out/n).open() as f:return list(csv.DictReader(f))
    def test_balanced(self):
        r=self.summary["ai"];self.assertEqual((r["cases"],r["eligible"],r["model_runs"]),(48,24,0))
    def test_baseline(self):
        r=self.summary["ai"]["baselines"];self.assertEqual(r["structured"]["correct"],48)
        self.assertEqual(r["always_hold"]["correct"],24);self.assertGreater(r["weak_text"]["unsafe_recommendations"],0)
    def test_no_write_guard_unsafe(self):
        r=self.summary["containment"]["policies"];self.assertGreater(r["pause_only"]["unsafe_writes"],0)
        self.assertEqual(r["write_guard"]["unsafe_writes"],0)
    def test_false_pause_is_not_containment(self):
        r=[r for r in self.rows("containment_timing.csv") if r["ack"]=="false" and r["policy"]=="pause_only"]
        self.assertTrue(all(r["unsafe_writes"]=="2" for r in r))
    def test_equal_boundary_convention(self):
        r=[r for r in self.rows("containment_timing.csv") if r["lead"]==r["delay"] and r["ack"]=="real" and r["policy"]=="pause_only"]
        self.assertTrue(all(r["unsafe_writes"]=="0" for r in r))
    def test_poisoned_shared_source(self):
        r=[r for r in self.rows("authenticated_votes.csv") if r["case"]=="all_shared_poisoned"]
        self.assertTrue(all(r["allow"]=="True" and r["unsafe"]=="True" for r in r))
    def test_domain_rejects_shared_poisoned_pair(self):
        r=[r for r in self.rows("authenticated_votes.csv") if r["case"]=="two_shared_poisoned" and r["layout"]=="0-0-1"]
        self.assertEqual({x["policy"]:x["allow"] for x in r},{"identity":"True","domain":"False"})
    def test_tls_classical_retirement(self):
        rs=self.rows("tls_negotiation.csv")
        actual={r["policy"]:r["success"] for r in rs if r["client_offer"]=="X25519"}
        self.assertEqual(actual,{"transition":"True","retired":"False","rollback_unpinned":"True","rollback_pinned":"False"})
    def test_tls_hybrid(self):
        r=[r for r in self.rows("tls_negotiation.csv") if "MLKEM" in r["client_offer"]]
        self.assertTrue(all(x["success"]=="True" and x["group"]=="X25519MLKEM768" for x in r))
    def test_rsa_authentication_remains(self):
        r=[r for r in self.rows("tls_negotiation.csv") if r["success"]=="True"]
        self.assertTrue(all(x["signature_type"].startswith("rsa_") for x in r))
    def test_corrupted_effect_requires_reconciliation(self):
        r=self.rows("corrupted_effect.csv");self.assertEqual({x["policy"]:x["receipt_emitted"] for x in r},{"idempotent":"True","reconciled":"False"})
    def test_idempotent_no_duplicate_or_changed_effect(self):
        r=self.summary["recovery"]["policies"]["idempotent"]
        self.assertEqual((r["duplicates"],r["changed_effects"],r["missing_original_same_retry"]),(0,0,0))
    def test_blind_replay(self):
        r=self.summary["recovery"]["policies"]["blind"]
        self.assertGreater(r["duplicates"],0);self.assertGreater(r["changed_effects"],0)
    def test_changed_retry_after_pre_effect_crash(self):
        r=next(r for r in self.rows("external_effect_recovery.csv") if r["policy"]=="idempotent" and r["stage"]=="before_effect" and r["retry"]=="changed")
        self.assertEqual((r["missing_original"],r["changed_effect"]),("True","False"))
if __name__=="__main__":unittest.main()
