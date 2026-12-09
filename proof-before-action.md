# Proof Before Action

**tilhr · Working draft 0.3 · December 8, 2026**

**Evidence status:** synthetic, tested

[← Back to research index](README.md#published-research)

An automated review reports that a change passed its checks. The report is accurate, but the checks ran against a different revision. Treating that green result as permission to act could promote something no one reviewed. This note separates three questions: What did the check establish? Who approved the proposed action? What actually happened afterward?

> Secure systems give the people responsible for them high visibility into evidence, decisions, and outcomes. That visibility is for the operator, not the public internet.

This note draws on the design of Barndoor, an independent infrastructure project. The walkthrough uses invented records and makes no claim about the live system.

## Make the evidence and the approval visible

| Question | What the operator should be able to inspect |
|---|---|
| What is being proposed? | The exact candidate, operation, and target. A human or an assistant can make a proposal; neither grants itself permission by writing one. |
| What did the check establish? | The source, observation time, exact scope, and result. A passing result for another candidate does not count. |
| Who authorized this action? | A separate decision tied to the same scope and an expiration time. Missing, stale, or mismatched records hold the change and give the operator a reason to investigate. |
| What actually happened? | An observation separate from the execution request. A tool saying it finished is not the same as an independent check showing the expected result. |

The public can inspect the decision rule, its assumptions, and repeatable tests. Authorized operators need more: the underlying evidence and enough context to explain a hold, challenge a decision, or verify recovery. Public visibility into the method is not a reason to publish live evidence.

## Reproduce the decision

From the repository root, run the [companion example](examples/proof_before_action.py) with Python 3.10 or newer; there are no external dependencies:

```sh
python3 examples/proof_before_action.py
python3 examples/proof_before_action.py --test
```

Expected demo output:

```text
Passing check for a different revision: HOLD: scope mismatch
Matching check, no approval: HOLD: missing record
Matching check, expired approval: HOLD: invalid time or expired record
Matching check and separate current approval: ELIGIBLE FOR SYNTHETIC HANDOFF
```

The tests also cover wrong action or target, failed checks, unauthorized sources, self-approval, missing scope, and time boundaries. A fixed clock makes the result repeatable. The 15-minute freshness window is a fixture, not a recommended production setting.

## What this does and does not show

The fixture demonstrates that a passing check is insufficient by itself and that a reviewer can see why the gate held. The last line means the example’s decision rule passed. It does not mean a release occurred or that a running service was verified.

The fixture assumes trusted inputs. String labels stand in for already authenticated identities; different labels do not prove independence. A real implementation would need to authenticate the evidence and approval, bind them to an immutable candidate, enforce permissions where the action occurs, account for state changes between check and action, and verify the outcome independently. No network calls, live records, or deployment steps are involved.

## Follow-up: authority must survive the write boundary

The original example decides whether an action is eligible for handoff. A later local experiment asks what happens if approval changes between that decision and the write.

**Claim:** Cached approval is not enough. Recheck current authority, the exact request, freshness and replay status where a state change occurs.

**Evidence:** In 486 matched synthetic cases per architecture (405 unsafe, 81 otherwise safe), cached single-witness approval allowed 308 unsafe writes; a transactional single-witness gate allowed 38; a transactional two-of-three gate allowed seven. The quorum allowed no unsafe writes in the 360 cases with at most one dishonest witness. It also held 61 otherwise-safe requests, compared with 29 for either single-witness design. Local SQLite thread tests exercised duplicate consumption, revocation and expiry while waiting for a write lock.

**Limit:** A quorum is not proof of independent evidence. Two dishonest identities could authorize a false request. The test uses public fixture authentication keys, stipulated witness behavior and a trusted local enforcement boundary; it does not test distributed consensus, real key management or a remote action. Several defenses changed together, so the aggregate improvement cannot be attributed to atomicity alone.

Treat eligibility, enforceable authorization and verified outcome as separate records. Keep an independent outcome check even after the write gate passes. The [experimental paper and runnable cases](evidence-before-execution.md) extend the original example without replacing it.

## Follow-up: authenticated evidence and correct effects

**Claim:** Authenticated witnesses may agree on false evidence, and a duplicate-free receipt may still describe the wrong effect.

**Evidence:** In the [follow-up experiments](examples/evidence_before_execution/followup_v02/README.md), local child processes authenticated their observations using separately generated disposable HMAC keys. Requiring two mapped domains rejected a poisoned pair from the same domain, but when every child received false affirmative evidence, all four layout/policy arms accepted it. In separate local recovery tests, idempotent retry prevented duplicate and changed-payload effects across eight ordinary cases. When a wrong payload already existed for the request identity, idempotency alone emitted a false receipt; checking the stored payload before issuing a receipt withheld it.

**Limit:** Shared administration, the fixture's domain mapping and the local effect store are trusted. The tests do not prove witness independence, remote attestation, distributed exactly-once execution or correctness after a concurrent state change. Record the action, its intended payload and a separately observed result; do not equate any one record with the others.

Related: [Before the Alarm](https://github.com/tilhr/research-and-case-studies/blob/main/before-the-alarm.md) asks whether an alert leaves enough time to act. This note asks what evidence a proposed action needs before it can go ahead.
