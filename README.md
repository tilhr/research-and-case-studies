# Research and Case Studies

Independent research and engineering case studies on infrastructure reliability, recovery, and automation. The work separates observed results from hypotheses and synthetic examples from live-system validation.

## Published research

- [**When Cyber Incident Data Disagree: A Two-Stream Comparison**](what-fails-beyond-the-breach.md) · Public working draft 0.2. Two collection streams show opposite changes in the disruptive share; the public reproducer emits aggregates only.

- [**Before the Alarm**](before-the-alarm.md) · Draft 0.4. How to design alerts that leave enough time to decide, act, and verify. The proposed early-warning experiment has not been run.

- [**Proof Before Action**](proof-before-action.md) · Working draft 0.1. A synthetic release gate tests whether evidence and approval apply to the exact proposed change.

## Runnable example: recovery evidence

A backup alone does not prove that a service can be restored. This synthetic example marks recovery evidence as verified only when a successful restore test is recent and belongs to the selected backup. Its 24-hour window is an example policy, not operational guidance.

From the repository root, with Python 3.10 or newer:

```sh
python3 examples/recovery_evidence.py
python3 examples/recovery_evidence.py --test
```

Expected demo output:

```text
No restore test: NOT VERIFIED
Expired restore test: NOT VERIFIED
Recent successful restore test: VERIFIED
```

[Read the example and tests](examples/recovery_evidence.py) · [See the automated check](https://github.com/tilhr/research-and-case-studies/actions/workflows/recovery-evidence.yml)

**Scope:** All inputs are invented. The example only evaluates a restore-test record; it does not perform a restore, check backup integrity, measure uptime, or validate the live Barndoor environment.
