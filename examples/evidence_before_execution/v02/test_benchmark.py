import unittest
from benchmark import *

class Tests(unittest.TestCase):
    def setUp(self):
        self.c=Config(2,6,2,0)
    @classmethod
    def setUpClass(cls):
        cls.rows=evaluate()
    def test_factorial(self):
        self.assertEqual(len(self.rows),81*len(FAULTS)*len(POLICIES)*len(GUARDS))
    def test_replay_deterministic(self):
        self.assertEqual(replay("forged_timestamp",self.c,"combined","verified"),
                         replay("forged_timestamp",self.c,"combined","verified"))
    def test_reference_invariant(self):
        refs=defaultdict(set)
        for r in self.rows:
            refs[tuple(r[k] for k in ("fault","cadence","ttl","pause_delay","offset"))].add(r["reference_harm"])
        self.assertTrue(all(len(v)==1 for v in refs.values()))
    def test_conservation(self):
        for r in self.rows:
            self.assertEqual(sum(r[k] for k in ("invalid_writes","valid_writes","safe_holds","unsafe_blocks")),HORIZON+1)
    def test_oracle_independent_of_forged_timestamp(self):
        frames=fixture("forged_timestamp",self.c)
        self.assertTrue(any(local_valid(t,e,s,self.c) and not safe for t,_,_,e,s,_,safe in frames))
    def test_tampering(self):
        rows=fixture("tampered_payload",self.c)
        t,_,_,e,s,a,safe=rows[8]
        self.assertFalse(safe); self.assertTrue(local_valid(t,e,s,self.c)); self.assertFalse(verified_valid(t,e,a,self.c))
    def test_missing_attestation(self):
        r=fixture("verifier_outage",self.c)[8]
        self.assertTrue(r[-1]); self.assertIsNone(r[-2]); self.assertFalse(verified_valid(r[0],r[3],r[-2],self.c))
    def test_revocation(self):
        r=fixture("revoked",self.c)[8]
        self.assertFalse(r[-1]); self.assertIsNone(r[-2])
    def test_verified_guard_ordinary(self):
        self.assertEqual(sum(r["invalid_writes"] for r in self.rows if r["guard"]=="verified" and r["fault"]!="shared_compromise"),0)
    def test_shared_compromise_counterexample(self):
        self.assertGreater(sum(r["invalid_writes"] for r in self.rows if r["guard"]=="verified" and r["fault"]=="shared_compromise"),0)
    def test_clock_offset(self):
        e=Evidence(2,2,"value-2"); a=Attestation(2,2,"value-2",True)
        c=Config(2,6,2,-2)
        self.assertFalse(local_valid(2,e,True,c)); self.assertTrue(verified_valid(2,e,a,c))
    def test_guard_only(self):
        r=replay("verifier_outage",self.c,"none","verified")
        self.assertIsNone(r["first_pause"]); self.assertEqual(r["invalid_writes"],0); self.assertGreater(r["safe_holds"],0)
    def test_healthy_without_skew(self):
        r=replay("healthy",self.c,"verified_warning","verified")
        self.assertEqual(r["safe_holds"],0); self.assertEqual(r["valid_writes"],31)
    def test_session_unknown(self):
        r=fixture("session_unknown",self.c)[8]
        self.assertIsNone(r[4]); self.assertFalse(r[-1]); self.assertFalse(verified_valid(r[0],r[3],r[-2],self.c))
    def test_recovery(self):
        r=replay("transport_error",self.c,"http","none")
        self.assertGreater(r["valid_writes"],6); self.assertGreater(r["safe_holds"],0)

if __name__=="__main__": unittest.main()
