# Evidence Before Execution
## Testing the integrity of automated infrastructure decisions

**tilhr · Working draft 0.4 · December 8, 2026**

**Evidence status:** synthetic, tested, proposed, unrun

[← Back to research index](README.md#published-research)

## Abstract

An automated system cannot safely act merely because its observations look healthy or a verifier previously approved a request. Evidence may be stale, contradictory, or compromised; authorization can change before an action takes effect. This study examines those problems through three progressively stronger synthetic experiments. The latest experiment implements a local transactional write boundary and tests approval freshness, revocation, replay, request binding, and verifier compromise. Across 486 matched cases per architecture, cached approval admitted 308 unsafe writes, transactional single-verifier approval admitted 38, and transactional two-of-three approval admitted seven. The quorum prevented every unsafe write in the tested cases with at most one dishonest witness, while denying more otherwise-safe requests. These findings establish bounded properties within the model—not production reliability, distributed source independence, or AI safety.

## 1. Why this matters

Infrastructure automation must answer three different questions:

1. **Observation:** What does the system report?
2. **Verification:** What evidence supports that report?
3. **Authority:** Is this exact action still permitted at the moment it is performed?

The third question cannot be reduced to the first two. This distinction is consistent with separation of policy decisions and enforcement in NIST SP 800-207 [1], the distinction between evidence and appraisal in RFC 9334 [2], and MITRE's description of races between checking a resource and using it [3]. The contribution here is a small, runnable experiment combining these concepts, not a claim to invent the underlying principles.

## 2. What prior experiments established

| Revision | Scope | Finding |
|---|---|---|
| 0.1 | 60 synthetic replays; 13 tests | Early warning and execution guarding address different failure modes. |
| 0.2 | 16,038 replays; 15 tests | Modeled verified guards blocked all ordinary unsafe writes; correlated compromise defeated every tested monitoring/guard combination. |
| 0.3 | 1,458 matched cases; 15 tests | Transactional approval and multiple witness identities reduced unsafe writes, but did not eliminate common-mode compromise. |

In v0.1, missed-refresh monitoring produced three timely modeled verified pauses in five harm cases, compared with one for HTTP monitoring and none for expiry monitoring. The separate modeled execution guard blocked all unsafe writes in the tested cases. Neither result establishes an external pause effect.

In v0.2, each ordinary monitoring/guard arm had 4,896 ground-truth unsafe and 20,214 otherwise-safe requests. A verified guard without monitoring denied 2,268 otherwise-safe requests; aggressive combined monitoring denied 9,802. Both blocked all ordinary unsafe requests. Verified-warning monitoring held 3,933 otherwise-safe requests and had a pause active at the first unsafe request in 264 of 504 harm cases. Under correlated compromise, even the combined-monitoring and verified-guard arm allowed 19 unsafe writes; the verified-warning and verified-guard arm allowed 39. However, the verifier and oracle drew from one simulator, no external pause was verified, and no cryptographic or transaction boundary existed. Consequently, v0.2 demonstrated the behavior of a modeled predicate—not independent verification in a deployed system.

The warning and authorization questions extend [Before the Alarm](before-the-alarm.md) and [Proof Before Action](proof-before-action.md). The operational implications also inform the proposed drills in the [cyber incident comparison](what-fails-beyond-the-breach.md) and the migration protocol in [The Current State of RSA](the-current-state-of-rsa.md); neither is validated by this experiment.

## 3. Research question and testable hypotheses

Does checking the exact request inside a transactional write boundary, with more than one authorized witness, reduce unsafe writes relative to cached approval?

- H1: Rechecking current authority and request binding inside a transaction prevents the modeled stale-approval, replay and mutation failures.
- H2: Two distinct affirmative witnesses prevent acceptance of a false request when at most one witness is dishonest and honest witnesses reject false requests.
- H3: The stronger authorization rule increases safe holds when witnesses are unavailable.
- Falsification: Two dishonest witnesses can authorize false evidence; if this occurs, an unrestricted safety claim fails.

These hypotheses are evaluated against deliberately constructed fixtures. They are not predictions of production failure rates.

## 4. Experimental design

Each case proposes a synthetic ledger update. Canonical payload correctness comes from a fixture independent of the decisions returned by witnesses. The three witnesses are each honest, unavailable or dishonest. Honest witnesses approve correct payloads; dishonest witnesses may approve incorrect ones; unavailable witnesses supply no vote. Their identities are logically distinct, but physical or administrative independence is not established.

The nine transitions are stable state, changed authority revision, revocation, expiry, replay, changed payload, changed action, tampered authentication tag and duplicated signer identity.

27 witness configurations × 2 initial payload truth states × 9 transitions × 3 architectures = **1,458 cases**. Every architecture receives the same 486 fixtures, of which 405 are unsafe and 81 otherwise-safe under the stated oracle.

| Architecture | Behavior |
|---|---|
| Cached single | Uses an earlier affirmative decision; deliberately omits commit-time binding and duplicate prevention. |
| Transactional single | Checks current authority revision, active state, exact request binding, one unused nonce, and approval freshness inside a SQLite write transaction. |
| Transactional quorum | Same checks, requiring at least two distinct valid witness identities. |

The local prototype uses HMAC-SHA-256 as a test authentication mechanism with deliberately public deterministic keys. It is not a signature infrastructure, real key management or remote attestation implementation. The transaction samples the supplied clock after acquiring the write lock. Authorization state and the ledger share the same local database.

An unsafe write violates canonical payload or the requested operation's authority/freshness/one-shot semantics. A safe hold means an otherwise-safe requested action was denied, including deliberate rejection of missing or corrupted proof. Such a hold is not necessarily an error. Replay fixtures seed a previous ledger entry; only incremental writes from the tested request count.

## 5. Findings

| Architecture | Unsafe writes permitted (405 possible) | Safe holds (81 possible) | Safe writes | Unsafe requests blocked |
|---|---:|---:|---:|---:|
| Cached single | 308 | 29 | 52 | 97 |
| Transactional single | 38 | 29 | 52 | 367 |
| Transactional quorum | 7 | 61 | 20 | 398 |

The two transactional arms rejected every modeled revision change, revocation, expiry, replay, payload change and action substitution. This comparison bundles several defenses—atomicity, request binding, freshness and duplicate prevention—so their individual effects cannot be inferred from the aggregate difference alone.

### Trust boundary and availability

| Dishonest witnesses | Cases per architecture | Cached unsafe writes | Transactional single | Transactional quorum |
|---|---:|---:|---:|---:|
| 0 | 144 | 42 | 0 | 0 |
| 1 | 216 | 168 | 24 | 0 |
| 2 | 108 | 84 | 12 | 6 |
| 3 | 18 | 14 | 2 | 1 |

Under the fixture assumptions, with at most one dishonest witness, two affirmative identities must include at least one honest witness. That conditional argument explains the observed result; it is not Byzantine consensus or proof of real witness independence. Two dishonest witnesses defeat the policy.

For stable, otherwise-safe requests, single-verifier approval permitted 26 of 27 cases; quorum permitted 20 of 27. Across all transitions the quorum also held requests with duplicated identities or tampered proof, which is the intended fail-closed response.

### Concurrency

The executable tests include actual threads and separate connections to a temporary SQLite database. They attempt concurrent consumption of the same nonce and confirm exactly one ledger row. Another checks that revocation committed before authorization is evaluated is observed; a third advances a synthetic clock while the write lock is held and confirms expired approval is rejected after lock acquisition. These are controlled local tests, not distributed-system stress tests. They do not establish timing guarantees or crash recovery.

## 6. Claim / Evidence / Limit

- **Claim:** Cached approval is not sufficient at the execution boundary. **Evidence:** 308 unsafe writes in the deliberately weak arm versus 38 with transactional single-witness approval. **Limit:** Several checks change at once; the comparison does not isolate atomicity.
- **Claim:** Distinct witness identities can constrain a single dishonest witness under explicit assumptions. **Evidence:** No unsafe writes with at most one dishonest witness in the quorum arm. **Limit:** Shared upstream compromise, key theft, or two dishonest witnesses can invalidate the assumptions.
- **Claim:** Safety and availability are separate objectives. **Evidence:** Quorum reduced unsafe writes to seven while increasing safe holds from 29 to 61. **Limit:** Fixtures are equally weighted by design and do not represent a production workload.

## 7. Threats to validity

This is a local formative experiment, not a blinded or independently replicated study. The oracle and witnesses use the same authored fixture; honest verifier behavior is stipulated. The cases are exhaustive only over the declared finite grid and intentionally include severe faults. The verifier keys are public fixtures. There is no real clock synchronization, signature infrastructure, network partition, key rotation, remote actuator, power/cooling control, or crash-consistent external effect. Freshness is evaluated within the transaction, not continuously until a remote action completes. The local authority database and internal enforcement code are trusted. No AI model was run. No claim of novelty, production security, standards compliance or operational effectiveness is established.

## 8. Next research gate

Freeze a labeled evaluation corpus *before* collecting model outputs. Compare deterministic rules and read-only AI recommendations using identical evidence, including unknown-but-active states, source disagreement, malicious content, stale approvals and legitimate recovery. Score unsupported conclusions, harmful recommendations, correct abstention, unnecessary holds, latency and repeatability separately. AI must have no write authority. Then test independent source administration, failure recovery and genuinely external effects under a separate controlled environment.

A negative result is valuable if it makes a limitation explicit. Preserve unsuccessful tests and counterexamples.

## 9. Follow-up: when the check is not the effect

A separate set of five local studies tests the limits identified in the earlier benchmark. The original 1,458-case results remain unchanged.

| Boundary | New evidence | Limit |
|---|---|---|
| Recommendation | Balanced 48-case corpus: structured rule matched 48 labels; always-hold and weak text heuristic matched 24 each. | No AI model run; authored labels. |
| Containment | 36 clocked fixtures drove local writes; validity guard prevented 23 unsafe writes allowed by pause-only. | Virtual ordering and fixture validity. |
| Witnesses | 28 cases: domain count reduced unsafe accepts from four to three; shared-source false evidence defeated both. | Local HMAC authentication, no independent administration. |
| Migration | 12 actual local TLS negotiations exposed restored classical group acceptance. | One implementation; RSA authentication remained. |
| Recovery | 24 retry cases plus two corruption controls; duplicate suppression alone falsely acknowledged a wrong stored effect. | Separate local stores, not a distributed system. |

The [follow-up experiments](examples/evidence_before_execution/followup_v02/README.md) contain the complete methods, counterexamples, source and outcomes. The next gate remains independent model evaluation, actual concurrent timing, independently administered verification and external effects.

## Reproduce

Python 3.10+ and SQLite via the standard library; no network required.

```sh
cd examples/evidence_before_execution/v03
python -m unittest -v
python boundary.py --out results
```

Expected: 15 passing tests, 1,458 case rows, 12 summary rows. The prior experiments can also be reproduced:

| Revision | Source and instructions | Recorded aggregate |
|---|---|---|
| 0.1 | [Warning and guard comparison](examples/evidence_before_execution/v01/README.md) | [CSV](examples/evidence_before_execution/v01/results/summary.csv) |
| 0.2 | [Timing and compromise grid](examples/evidence_before_execution/v02/README.md) | [CSV](examples/evidence_before_execution/v02/results/summary.csv) |
| 0.3 | [Transactional boundary](examples/evidence_before_execution/v03/README.md) | [CSV](examples/evidence_before_execution/v03/results/summary.csv) |

The cases are generated locally; large replay tables are not stored in the repository.

## References

1. Rose, S., et al. (2020). *Zero Trust Architecture*, NIST SP 800-207, §3. https://doi.org/10.6028/NIST.SP.800-207
2. Birkholz, H., et al. (2023). *Remote ATtestation procedureS (RATS) Architecture*, RFC 9334, §10 and Appendix A. https://www.rfc-editor.org/rfc/rfc9334.html
3. MITRE. *CWE-367: Time-of-check Time-of-use (TOCTOU) Race Condition*. https://cwe.mitre.org/data/definitions/367.html

References explain established concepts; they do not validate the synthetic results.
