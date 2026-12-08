# Proof Before Action

**tilhr · Working draft 0.1**

**Evidence status:** synthetic, tested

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

Related: [Before the Alarm](https://github.com/tilhr/research-and-case-studies/blob/main/before-the-alarm.md) asks whether an alert leaves enough time to act. This note asks what evidence a proposed action needs before it can go ahead.
