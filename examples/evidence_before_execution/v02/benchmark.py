"""Synthetic, deterministic evidence integrity and timing sweep. No external services."""
from dataclasses import dataclass
from itertools import product
from collections import defaultdict
import csv, json
from pathlib import Path
import argparse

@dataclass(frozen=True)
class Config:
    cadence: int
    ttl: int
    pause_delay: int
    offset: int

@dataclass(frozen=True)
class Evidence:
    version: int
    timestamp: int | None
    payload: str

@dataclass(frozen=True)
class Attestation:
    version: int
    generated: int
    payload: str
    active: bool

FAULTS = ("healthy", "transient", "stale_success", "transport_error",
          "forged_timestamp", "tampered_payload", "missing_timestamp",
          "verifier_outage", "session_unknown", "revoked", "shared_compromise")
POLICIES = ("none", "http", "expiry", "missed_refresh", "combined", "verified_warning")
GUARDS = ("none", "local", "verified")
HORIZON = 30

def fixture(fault, c):
    """Generate authoritative truth and separately observed evidence.
    Faults begin at tick 6, clear at tick 18 (transient clears after one refresh).
    Each source version carries its original generation time and canonical payload.
    """
    current = Evidence(0, 0, "value-0")
    truth_history = {0: (0, "value-0")}
    revocations = set()
    frames = []
    observed = current
    for t in range(HORIZON + 1):
        fault_active = 6 <= t < (6+c.cadence if fault=="transient" else 18)
        refresh = t % c.cadence == 0
        http_ok = True
        if refresh:
            if not (fault_active and fault in {"transient","stale_success","transport_error",
                                                "forged_timestamp","shared_compromise"}):
                current = Evidence(t, t, f"value-{t}")
                truth_history[t] = (t, current.payload)
            http_ok = not (fault_active and fault=="transport_error")
            if http_ok:
                observed = Evidence(current.version, current.timestamp, current.payload)
                if fault_active and fault in {"forged_timestamp","shared_compromise"}:
                    observed = Evidence(current.version,t,current.payload)
                if fault_active and fault=="missing_timestamp":
                    observed = Evidence(current.version,None,current.payload)
                if fault_active and fault=="tampered_payload":
                    observed = Evidence(current.version,current.timestamp,"altered")
        if fault_active and fault=="revoked":
            revocations.add(observed.version)
        true_active = not (fault_active and fault=="session_unknown")
        session = None if not true_active else True
        generated, payload = truth_history[observed.version]
        # Independent oracle: source history and revocation list, not reported metadata.
        oracle_safe = (true_active and observed.version not in revocations
                       and payload == observed.payload
                       and t < generated+c.ttl)
        # Verifier receives canonical source evidence unless unavailable or deliberately compromised.
        att = None if (fault_active and fault=="verifier_outage") or observed.version in revocations else Attestation(
            observed.version, generated, payload, true_active)
        if fault_active and fault=="shared_compromise":
            att = Attestation(observed.version,t,observed.payload,True)
        frames.append((t, refresh, http_ok, observed, session, att, oracle_safe))
    return frames

def local_valid(t, ev, session, c):
    return session is True and ev.timestamp is not None and 0 <= t+c.offset-ev.timestamp < c.ttl

def verified_valid(t, ev, att, c):
    # Trusted verifier clock is the benchmark's reference clock, not the local clock.
    # Enforce exact binding to the presented evidence including generation timestamp.
    return (att is not None and att.active and ev.version==att.version
            and ev.payload==att.payload and ev.timestamp==att.generated
            and 0 <= t-att.generated < c.ttl)

def replay(fault, c, policy, guard):
    frames=fixture(fault,c)
    # One requested write per tick, independent of monitoring strategy.
    reference_harm=next((r[0] for r in frames if not r[-1]),None)
    misses=0; prev_version=None; paused=False; pending=None; clean=0
    first_alert=None; first_pause=None; paused_at_harm=False
    invalid_writes=valid_writes=safe_holds=unsafe_blocks=0
    first_invalid=None
    for t, refresh, http_ok, ev, session, att, safe in frames:
        lv=local_valid(t,ev,session,c)
        vv=verified_valid(t,ev,att,c)
        if refresh:
            misses=misses+1 if ev.version==prev_version or not http_ok else 0
            prev_version=ev.version
        warnings={
            "none": False,
            "verified_warning": (refresh and not http_ok) or misses>=2 or not vv,
            "http": refresh and not http_ok,
            "expiry": not lv,
            "missed_refresh": misses>=2 and lv,
            "combined": (refresh and not http_ok) or not lv or misses>=2 or not vv,
        }
        alert=warnings[policy]
        if alert:
            if first_alert is None: first_alert=t
            if not paused and pending is None: pending=t+c.pause_delay
            clean=0
        elif refresh and paused:
            clean+=1
        if pending is not None and t>=pending:
            paused=True; pending=None; clean=0
            if first_pause is None: first_pause=t
        # Explicit recovery after two consecutive clean refreshes, no automatic unpause on a single success.
        if paused and clean>=2:
            paused=False; clean=0
        if t==reference_harm: paused_at_harm=paused
        permit=not paused and (guard=="none" or (lv if guard=="local" else vv))
        if permit:
            if safe: valid_writes+=1
            else:
                invalid_writes+=1
                if first_invalid is None: first_invalid=t
        elif safe: safe_holds+=1
        else: unsafe_blocks+=1
    return dict(fault=fault,cadence=c.cadence,ttl=c.ttl,pause_delay=c.pause_delay,offset=c.offset,
                policy=policy,guard=guard,reference_harm=reference_harm,
                first_alert=first_alert,first_pause=first_pause,
                early_pause=reference_harm is not None and first_pause is not None and first_pause<=reference_harm,
                paused_at_harm=paused_at_harm,pre_fault_pause=first_pause is not None and first_pause<6,
                first_invalid=first_invalid,invalid_writes=invalid_writes,valid_writes=valid_writes,
                safe_holds=safe_holds,unsafe_blocks=unsafe_blocks)

def evaluate():
    return [replay(fault,Config(*params),policy,guard)
            for params in product((1,2,3),(3,6,9),(0,2,4),(-2,0,2))
            for fault,policy,guard in product(FAULTS,POLICIES,GUARDS)]

def summarize(rows):
    groups=defaultdict(list)
    for r in rows: groups[r["policy"],r["guard"],"compromise" if r["fault"]=="shared_compromise" else "ordinary"].append(r)
    return [dict(policy=p,guard=g,trust_case=k,runs=len(rs),
                 harm_cases=sum(r["reference_harm"] is not None for r in rs),
                 timely_pauses=sum(r["early_pause"] for r in rs),
                 paused_at_harm=sum(r["paused_at_harm"] for r in rs),
                 pre_fault_pauses=sum(r["pre_fault_pause"] for r in rs),
                 invalid_writes=sum(r["invalid_writes"] for r in rs),
                 safe_holds=sum(r["safe_holds"] for r in rs),
                 valid_writes=sum(r["valid_writes"] for r in rs),
                 unsafe_blocks=sum(r["unsafe_blocks"] for r in rs))
            for (p,g,k),rs in sorted(groups.items())]

def breakdown(rows, field):
    groups=defaultdict(list)
    for r in rows:
        groups[r["policy"],r["guard"],r[field],
               "compromise" if r["fault"]=="shared_compromise" else "ordinary"].append(r)
    return [dict(policy=p,guard=g,**{field:v},trust_case=k,runs=len(rs),
                 harm_cases=sum(r["reference_harm"] is not None for r in rs),
                 timely_pauses=sum(r["early_pause"] for r in rs),
                 paused_at_harm=sum(r["paused_at_harm"] for r in rs),
                 pre_fault_pauses=sum(r["pre_fault_pause"] for r in rs),
                 invalid_writes=sum(r["invalid_writes"] for r in rs),
                 safe_holds=sum(r["safe_holds"] for r in rs),
                 valid_writes=sum(r["valid_writes"] for r in rs),
                 unsafe_blocks=sum(r["unsafe_blocks"] for r in rs))
            for (p,g,v,k),rs in sorted(groups.items())]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("results"))
    args=parser.parse_args(); args.out.mkdir(parents=True,exist_ok=True)
    rows=evaluate()
    for name, data in (("replays",rows),("summary",summarize(rows)),
                       *((f"by_{field}",breakdown(rows,field)) for field in ("fault","pause_delay","offset","ttl","cadence"))):
        with (args.out/f"{name}.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    print(json.dumps(summarize(rows),indent=2))

if __name__=="__main__": main()
