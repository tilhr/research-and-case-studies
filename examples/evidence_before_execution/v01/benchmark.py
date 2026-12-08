"""Deterministic, synthetic benchmark of warning and containment policies.
No network, real market data, live infrastructure, AI model, or external dependencies.
"""
from dataclasses import dataclass, asdict
import argparse
import csv
import json
from pathlib import Path

HORIZON=18
CADENCE=2
TTL=8
PAUSE_DELAY=2
VERIFY_DELAY=3
POLICIES=("http", "expiry", "missed_refresh")

@dataclass(frozen=True)
class Scenario:
    name:str
    failures:tuple[int,...]=()
    http_errors:tuple[int,...]=()
    unknown_at:tuple[int,...]=()
    trades:tuple[int,...]=(3,9,13)
    closed_at:int|None=None
    ttl:int=TTL
    description:str=""

CASES=(
    Scenario("healthy",description="Scheduled refreshes deliver current timestamps."),
    Scenario("single_miss",(2,),description="One missed refresh resolves before expiration."),
    Scenario("two_miss_recover",(2,4),description="Two misses trigger warning; recovery before expiry."),
    Scenario("stale_success",(2,4,6,8,10,12,14,16,18),description="HTTP remains successful but timestamp never advances."),
    Scenario("transport_failure",(2,4,6,8,10,12,14,16,18),(2,4,6,8,10,12,14,16,18),description="Refreshes fail with explicit transport errors."),
    Scenario("sustained_then_recover",(2,4,6,8),description="A stale write becomes possible before a later successful refresh."),
    Scenario("closed",closed_at=6,trades=(3,),description="Market closure suppresses refresh expectations and new trades."),
    Scenario("fast_expiry",(2,4,6,8,10,12,14,16,18),trades=(3,5,9),ttl=3,description="Expiration happens before two misses can provide warning."),
    Scenario("unknown_timestamp",unknown_at=(4,),trades=(5,9),description="Successful transport delivers a quote without a source timestamp."),
    Scenario("quiet_lapse",(2,4,6,8),trades=(3,13),description="Warning possible, but no scheduled stale write in reference run."),
)

def state_at(s:Scenario):
    """Return per-tick feed state; schedule is fixed before each replay."""
    source=0
    misses=0
    timeline=[]
    for t in range(HORIZON+1):
        active=s.closed_at is None or t<s.closed_at
        http_ok=True
        if active and t and t%CADENCE==0:
            http_ok=t not in s.http_errors
            if t in s.unknown_at:
                source=None
                misses+=1
            elif t in s.failures or not http_ok:
                misses+=1
            else:
                source=t
                misses=0
        valid=active and source is not None and 0<=t-source<s.ttl
        timeline.append((t,active,http_ok,source,misses,valid))
    return timeline

def reference_harm(s, timeline):
    """First scheduled active trade using an invalid quote, no controls."""
    return next((t for t,active,_,_,_,valid in timeline if t in s.trades and active and not valid),None)

def alert_for(policy, row):
    t,active,http_ok,source,misses,valid=row
    if not active: return False
    if policy=="http": return not http_ok
    if policy=="expiry": return not valid
    if policy=="missed_refresh": return misses>=2 and valid
    raise ValueError(policy)

def attempt_trade(ledger,t,source,valid,paused,guard):
    """The simulated write boundary; returns a reason and mutates only on allow."""
    if paused:
        return "pause"
    if guard and not valid:
        return "guard"
    ledger.append({"time":t,"source":source,"valid":valid})
    return "write"

def verify_pause(timeline,pause,verified,guard):
    """Probe the write path with a valid fixture; do not count a guard rejection."""
    if verified is None:
        return False
    isolated=[]
    paused=pause is not None and verified>=pause
    reason=attempt_trade(isolated,verified,verified,True,paused,guard)
    # A read of the model state is independent of the write policy.
    displayed=next((r for r in timeline if r[0]==verified),None)
    return reason=="pause" and not isolated and displayed is not None

def replay(s,policy,guard):
    timeline=state_at(s)
    harm=reference_harm(s,timeline)
    alert=next((r[0] for r in timeline if alert_for(policy,r)),None)
    pause=alert+PAUSE_DELAY if alert is not None and alert+PAUSE_DELAY<=HORIZON else None
    verified=alert+VERIFY_DELAY if pause is not None and alert+VERIFY_DELAY<=HORIZON else None
    ledger=[]
    blocked_pause=blocked_guard=0
    for t,active,_,source,_,valid in timeline:
        if t not in s.trades or not active: continue
        result=attempt_trade(ledger,t,source,valid,pause is not None and t>=pause,guard)
        blocked_pause+=result=="pause"
        blocked_guard+=result=="guard"
    # Verify the pause independently of the invalid-quote guard using a synthetic
    # valid request at its scheduled verification time. Read-only display is
    # modelled as an available operation; no live endpoint is queried.
    pause_probe_pass=verify_pause(timeline,pause,verified,guard)
    if not pause_probe_pass: verified=None
    return {
        "scenario":s.name,"policy":policy,"execution_guard":guard,
        "reference_harm":harm,"first_alert":alert,"pause_time":pause,
        "verified_time":verified,
        "intervention_margin":harm-verified if harm is not None and verified is not None else None,
        "timely_verified":harm is not None and verified is not None and verified<=harm,
        "missed_alert":harm is not None and alert is None,
        "no_harm_pause":harm is None and pause is not None,
        "invalid_writes":sum(not entry["valid"] for entry in ledger),
        "valid_writes":sum(entry["valid"] for entry in ledger),
        "blocked_pause":blocked_pause,"blocked_guard":blocked_guard,
        "pause_probe_pass":pause_probe_pass,"ledger":ledger,
    }

def evaluate():
    return [replay(s,p,g) for s in CASES for p in POLICIES for g in (False,True)]

def summarize(rows):
    output=[]
    for policy in POLICIES:
        for guard in (False,True):
            items=[r for r in rows if r["policy"]==policy and r["execution_guard"]==guard]
            harms=sum(r["reference_harm"] is not None for r in items)
            controls=len(items)-harms
            output.append({"policy":policy,"execution_guard":guard,"scenarios":len(items),
                "harm_cases":harms,"controls":controls,
                "timely_verified":sum(r["timely_verified"] for r in items),
                "missed_alerts":sum(r["missed_alert"] for r in items),
                "no_harm_pauses":sum(r["no_harm_pause"] for r in items),
                "invalid_writes":sum(r["invalid_writes"] for r in items),
                "guard_blocks":sum(r["blocked_guard"] for r in items),
                "pause_blocks":sum(r["blocked_pause"] for r in items)})
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("results"))
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows=evaluate()
    payload={"version":"0.1","clock_unit":"synthetic seconds","timing":{"horizon":HORIZON,"cadence":CADENCE,"default_ttl":TTL,"pause_delay":PAUSE_DELAY,"verify_delay":VERIFY_DELAY},"scenarios":[asdict(s) for s in CASES],"rows":rows,"summary":summarize(rows)}
    (args.out/"results.json").write_text(json.dumps(payload,indent=2)+"\n")
    with (args.out/"summary.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(payload["summary"][0]));w.writeheader();w.writerows(payload["summary"])
    for r in payload["summary"]: print(r)

if __name__=="__main__":main()
