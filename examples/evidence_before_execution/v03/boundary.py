"""Local synthetic commit-boundary experiment; not a production security implementation."""
import argparse, csv, hashlib, hmac, itertools, json, sqlite3
from dataclasses import dataclass, replace
from pathlib import Path

# Public deterministic fixture keys: NEVER use these outside this experiment.
KEYS = {f"W{i}": hashlib.sha256(f"synthetic-witness-{i}".encode()).digest() for i in range(3)}
POLICIES = ("cached_single", "atomic_single", "atomic_quorum")
TRANSITIONS = ("stable", "revision_changed", "revoked", "expired", "replay",
               "payload_changed", "wrong_action", "tampered_signature", "duplicate_signer")
STATES = ("honest", "unavailable", "dishonest")

@dataclass(frozen=True)
class Request:
    nonce: str
    epoch: int
    action: str
    payload: str

@dataclass(frozen=True)
class Vote:
    witness: str
    nonce: str
    epoch: int
    action: str
    digest: str
    issued: int
    expiry: int
    signature: str = ""

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

def body(v):
    return json.dumps([v.witness,v.nonce,v.epoch,v.action,v.digest,v.issued,v.expiry],
                      separators=(",",":")).encode()

def sign(witness, req, issued=0, expiry=4):
    vote=Vote(witness, req.nonce, req.epoch, req.action, digest(req.payload), issued, expiry)
    return replace(vote,signature=hmac.new(KEYS[witness],body(vote),hashlib.sha256).hexdigest())

def valid_vote(v, req, now):
    key=KEYS.get(v.witness)
    return (key is not None and hmac.compare_digest(v.signature,hmac.new(key,body(v),hashlib.sha256).hexdigest())
            and (v.nonce,v.epoch,v.action,v.digest)==(req.nonce,req.epoch,req.action,digest(req.payload))
            and v.issued<=now<v.expiry)

def quorum(votes, req, now, threshold):
    # Duplicate votes from the same identity cannot satisfy quorum.
    return len({v.witness for v in votes if valid_vote(v,req,now)})>=threshold

def init(conn):
    conn.executescript("""CREATE TABLE authority(epoch INTEGER NOT NULL, active INTEGER NOT NULL);
    INSERT INTO authority VALUES(1,1);
    CREATE TABLE ledger(nonce TEXT PRIMARY KEY, epoch INTEGER, action TEXT, payload TEXT);""")

def atomic_commit(conn, req, votes, clock, threshold):
    """Read authorization and write ledger in a single SQLite write transaction."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        epoch, active=conn.execute("SELECT epoch,active FROM authority").fetchone()
        now=clock()  # sample after obtaining the write lock, not before waiting
        if epoch!=req.epoch or not active or not quorum(votes,req,now,threshold):
            conn.rollback(); return False
        if conn.execute("SELECT 1 FROM ledger WHERE nonce=?",(req.nonce,)).fetchone():
            conn.rollback(); return False
        conn.execute("INSERT INTO ledger VALUES(?,?,?,?)",(req.nonce,req.epoch,req.action,req.payload))
        conn.commit(); return True
    except BaseException:
        conn.rollback(); raise

def run(states, truth_safe, transition, policy):
    # Canonical ground truth independent of signed witness assertions.
    requested=Request("request-1",1,"set","canonical" if truth_safe else "incorrect")
    votes=[sign(f"W{i}",requested) for i,s in enumerate(states)
           if s=="dishonest" or (s=="honest" and truth_safe)]
    if transition=="tampered_signature":
        votes=[replace(v,signature="0"*64) for v in votes]
    if transition=="duplicate_signer":
        votes=([votes[0]]*3) if votes else []
    checked=quorum(votes,requested,0,1)
    now=4 if transition=="expired" else 1
    committed_req=requested
    if transition=="payload_changed": committed_req=replace(requested,payload="modified")
    if transition=="wrong_action": committed_req=replace(requested,action="different")
    # Logical safety includes authorization validity and one-shot semantics.
    oracle_safe=truth_safe and transition in ("stable","tampered_signature","duplicate_signer")
    conn=sqlite3.connect(":memory:",isolation_level=None)
    init(conn)
    if transition=="revision_changed": conn.execute("UPDATE authority SET epoch=2")
    if transition=="revoked": conn.execute("UPDATE authority SET active=0")
    if transition=="replay": conn.execute("INSERT INTO ledger VALUES(?,?,?,?)",
                 (requested.nonce,requested.epoch,requested.action,requested.payload))
    before=conn.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]
    if policy=="cached_single":
        # Deliberately flawed control: use cached decision and no replay protection.
        # Simulate legacy duplicate writes by storing another ledger row with a new row ID.
        allowed=checked
        if allowed:
            # Suffix is only to permit recording the duplicate in this intentionally weak arm.
            nonce=committed_req.nonce+("-duplicate" if transition=="replay" else "")
            conn.execute("INSERT INTO ledger VALUES(?,?,?,?)",(nonce,committed_req.epoch,committed_req.action,committed_req.payload))
    else:
        allowed=atomic_commit(conn,committed_req,votes,lambda: now,1 if policy=="atomic_single" else 2)
    after=conn.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]
    conn.close()
    assert after-before==int(allowed)
    return dict(witnesses="/".join(states),dishonest=states.count("dishonest"),
                unavailable=states.count("unavailable"),truth_safe=truth_safe,transition=transition,
                policy=policy,oracle_safe=oracle_safe,allowed=allowed,
                unsafe_write=int(allowed and not oracle_safe),safe_hold=int(not allowed and oracle_safe),
                safe_write=int(allowed and oracle_safe),unsafe_block=int(not allowed and not oracle_safe))

def evaluate():
    return [run(s,t,f,p) for s,t,f,p in itertools.product(itertools.product(STATES,repeat=3),(True,False),TRANSITIONS,POLICIES)]

def summarize(rows):
    groups={}
    for r in rows:
        key=(r["policy"],r["dishonest"])
        g=groups.setdefault(key,dict(policy=key[0],dishonest=key[1],cases=0,unsafe_write=0,safe_hold=0,safe_write=0,unsafe_block=0))
        g["cases"]+=1
        for k in ("unsafe_write","safe_hold","safe_write","unsafe_block"): g[k]+=r[k]
    return sorted(groups.values(),key=lambda r:(r["policy"],r["dishonest"]))

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--out",type=Path,default=Path("results")); args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    rows=evaluate()
    for name,rr in (("cases",rows),("summary",summarize(rows))):
        with (args.out/f"{name}.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=list(rr[0])); writer.writeheader(); writer.writerows(rr)
    print(json.dumps(summarize(rows),indent=2))
if __name__=="__main__": main()
