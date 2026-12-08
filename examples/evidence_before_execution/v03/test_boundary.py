import tempfile, threading, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from boundary import *

class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows=evaluate()
    def test_factorial_and_partition(self):
        self.assertEqual(len(self.rows),27*2*9*3)
        for r in self.rows:
            self.assertEqual(sum(r[k] for k in ("unsafe_write","safe_hold","safe_write","unsafe_block")),1)
    def test_repeat(self): self.assertEqual(self.rows,evaluate())
    def test_positive(self):
        for p in POLICIES:
            self.assertTrue(run(("honest",)*3,True,"stable",p)["allowed"])
    def test_cached_race(self):
        for f in ("revision_changed","revoked","expired","replay","payload_changed","wrong_action"):
            self.assertTrue(run(("honest",)*3,True,f,"cached_single")["unsafe_write"])
    def test_atomic_state_binding(self):
        for p in ("atomic_single","atomic_quorum"):
            for f in ("revision_changed","revoked","expired","replay","payload_changed","wrong_action"):
                self.assertFalse(run(("honest",)*3,True,f,p)["allowed"])
    def test_quorum_bounded_dishonesty(self):
        self.assertFalse(any(r["unsafe_write"] for r in self.rows if r["policy"]=="atomic_quorum" and r["dishonest"]<=1))
    def test_quorum_compromise_counterexample(self):
        self.assertTrue(run(("dishonest","dishonest","honest"),False,"stable","atomic_quorum")["unsafe_write"])
    def test_single_compromise(self):
        self.assertTrue(run(("dishonest","honest","honest"),False,"stable","atomic_single")["unsafe_write"])
    def test_outage(self):
        self.assertTrue(run(("honest","honest","unavailable"),True,"stable","atomic_quorum")["allowed"])
        self.assertFalse(run(("honest","unavailable","unavailable"),True,"stable","atomic_quorum")["allowed"])
    def test_repeated_identity(self):
        self.assertFalse(run(("honest",)*3,True,"duplicate_signer","atomic_quorum")["allowed"])
    def test_tampered_signature(self):
        for p in POLICIES: self.assertFalse(run(("honest",)*3,True,"tampered_signature",p)["allowed"])
    def test_exact_binding(self):
        r=Request("a",1,"set","canonical"); v=sign("W0",r)
        self.assertTrue(valid_vote(v,r,0))
        for change in (dict(nonce="b"),dict(epoch=2),dict(action="other"),dict(payload="incorrect")):
            self.assertFalse(valid_vote(v,replace(r,**change),0))
        self.assertFalse(valid_vote(v,r,4))
        self.assertFalse(valid_vote(v,r,-1))
        self.assertFalse(valid_vote(replace(v,witness="W1"),r,0))
    def test_concurrent_duplicate(self):
        # Actual threads and two independent connections to one temporary SQLite database.
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite"
            with sqlite3.connect(db,isolation_level=None) as c: init(c)
            gate=threading.Barrier(2)
            r=Request("r",1,"set","canonical"); vs=[sign("W0",r),sign("W1",r)]
            def worker():
                c=sqlite3.connect(db,isolation_level=None,timeout=5)
                try:
                    gate.wait(timeout=5)
                    return atomic_commit(c,r,vs,lambda: 1,2)
                finally: c.close()
            with ThreadPoolExecutor(max_workers=2) as ex:
                a,b=ex.submit(worker),ex.submit(worker)
                self.assertEqual(sum([a.result(),b.result()]),1)
            with sqlite3.connect(db) as c:
                self.assertEqual(c.execute("SELECT COUNT(*) FROM ledger").fetchone()[0],1)
    def test_revocation_visible_after_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite"
            c=sqlite3.connect(db,isolation_level=None)
            init(c); c.execute("BEGIN IMMEDIATE"); c.execute("UPDATE authority SET active=0")
            start=threading.Event()
            r=Request("r",1,"set","canonical"); vs=[sign("W0",r),sign("W1",r)]
            def worker():
                worker_conn=sqlite3.connect(db,isolation_level=None,timeout=5)
                try:
                    start.set()
                    return atomic_commit(worker_conn,r,vs,lambda: 1,2)
                finally: worker_conn.close()
            with ThreadPoolExecutor(max_workers=1) as ex:
                fut=ex.submit(worker)
                self.assertTrue(start.wait(5))
                c.commit()
                self.assertFalse(fut.result())
            self.assertEqual(c.execute("SELECT COUNT(*) FROM ledger").fetchone()[0],0)
            c.close()

    def test_clock_sampled_after_lock(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite"
            c=sqlite3.connect(db,isolation_level=None)
            init(c); c.execute("BEGIN IMMEDIATE")
            start=threading.Event(); now=[1]
            r=Request("r",1,"set","canonical"); vs=[sign("W0",r),sign("W1",r)]
            def worker():
                worker_conn=sqlite3.connect(db,isolation_level=None,timeout=5)
                try:
                    start.set()
                    return atomic_commit(worker_conn,r,vs,lambda: now[0],2)
                finally: worker_conn.close()
            with ThreadPoolExecutor(max_workers=1) as ex:
                f=ex.submit(worker)
                self.assertTrue(start.wait(5))
                now[0]=4
                c.commit()
                self.assertFalse(f.result())
            self.assertEqual(c.execute("SELECT COUNT(*) FROM ledger").fetchone()[0],0)
            c.close()

if __name__=="__main__": unittest.main()
