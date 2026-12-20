<!-- provenloom-banner:start -->
<picture>
  <source media="(max-width: 520px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tilhr/research-and-case-studies/main/assets/readme-banner/v2-thin/proof-lines/compact-dark.svg">
  <source media="(max-width: 520px)" srcset="https://raw.githubusercontent.com/tilhr/research-and-case-studies/main/assets/readme-banner/v2-thin/proof-lines/compact-light.svg">
  <source media="(max-width: 760px) and (prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tilhr/research-and-case-studies/main/assets/readme-banner/v2-thin/proof-lines/medium-dark.svg">
  <source media="(max-width: 760px)" srcset="https://raw.githubusercontent.com/tilhr/research-and-case-studies/main/assets/readme-banner/v2-thin/proof-lines/medium-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/tilhr/research-and-case-studies/main/assets/readme-banner/v2-thin/proof-lines/wide-dark.svg">
  <img width="100%" alt="Research &amp; Case Studies decorative banner." src="https://raw.githubusercontent.com/tilhr/research-and-case-studies/main/assets/readme-banner/v2-thin/proof-lines/wide-light.svg">
</picture>
<!-- provenloom-banner:end -->

# Research and Case Studies

Independent research and engineering case studies on infrastructure reliability, recovery, and automation. The work separates observed results from hypotheses and synthetic examples from live-system validation.

## Start here

- [**Browse the Research Overview**](https://tilhr.github.io/research-and-case-studies/overview/): Explore the working drafts and what their evidence supports.
- [**Read Before the Alarm**](https://tilhr.github.io/research-and-case-studies/reader/before-the-alarm/): Design warnings that leave enough time to act and verify.
- [**Explore Engineering Challenges**](https://tilhr.github.io/research-and-case-studies/labs/): Run interactive experiments in cooling, power redundancy, event ordering, scheduling, and quantum measurement.
- [**Run the recovery example**](#runnable-example-recovery-evidence): See when synthetic restore evidence does and does not count.

## Published research

These are public working drafts, research notes, and case studies. Evidence labels describe the scope of the work; they do not imply peer review or production validation.

- [**When Cyber Incident Data Disagree: A Two-Stream Comparison**](what-fails-beyond-the-breach.md) · Public working draft 0.4 · **Aggregate comparison.** Two collection streams show opposite changes in the disruptive share; the public reproducer emits aggregates only. A follow-up links a separate synthetic authority experiment. **Limit / next gate:** Observational dataset comparison; independently rerun aggregation and assess collection bias; no global incidence inference. [Inspected revision](https://github.com/tilhr/research-and-case-studies/blob/7d856f6c241eef11b33b70e2e85190915437a638/what-fails-beyond-the-breach.md).

- [**Before the Alarm**](before-the-alarm.md) · Draft 0.6 · **Synthetic experiments.** How to design alerts that leave enough time to decide, act, and verify. Synthetic warning and containment experiments are available; the product-specific Haystack experiment remains unrun. **Limit / next gate:** Synthetic/local evidence; Haystack experiment unrun; maintainer history is not live validation. [Inspected revision](https://github.com/tilhr/research-and-case-studies/blob/7d856f6c241eef11b33b70e2e85190915437a638/before-the-alarm.md).

- [**Proof Before Action**](proof-before-action.md) · Working draft 0.3 · **Synthetic release gate.** A synthetic release gate tests whether evidence and approval apply to the exact proposed change; the follow-up evaluates local transactional authority. **Limit / next gate:** Local model, not production deployment; test stale approvals, concurrency and fail-closed behavior. [Inspected revision](https://github.com/tilhr/research-and-case-studies/blob/7d856f6c241eef11b33b70e2e85190915437a638/proof-before-action.md).

- [**The Current State of RSA**](the-current-state-of-rsa.md) · Research note, draft 0.4 · **Arithmetic check and local TLS test.** Reviews factoring records, quantum resource estimates and recent cryptographic disclosures; the factor arithmetic was checked, and the full migration experiment remains incomplete. A limited local TLS negotiation follow-up distinguishes hybrid agreement from RSA authentication. **Limit / next gate:** Does not establish production migration readiness or a successful cryptographic break; migration experiment unrun. [Inspected revision](https://github.com/tilhr/research-and-case-studies/blob/7d856f6c241eef11b33b70e2e85190915437a638/the-current-state-of-rsa.md).

- [**Evidence Before Execution**](evidence-before-execution.md) · Working draft 0.4 · **Synthetic experiments and local pilots.** Three reproducible synthetic experiments and five local follow-up pilots compare warning, authorization, authenticated evidence, TLS negotiation and recovery. No production or AI system was evaluated. **Limit / next gate:** Cached, single-witness and quorum policies permitted 308, 38 and 7 unsafe writes respectively out of 405 unsafe requests per policy (486 matched cases per policy). Stricter checks trade availability for safety; no AI model, real distributed deployment or external replication. [Inspected revision](https://github.com/tilhr/research-and-case-studies/blob/7d856f6c241eef11b33b70e2e85190915437a638/evidence-before-execution.md).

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

<a name="runnable-examples-reliability-simulation-labs"></a>

## Runnable examples: Engineering Challenges

[**Open the lab gallery**](https://tilhr.github.io/research-and-case-studies/labs/)

All six labs use fictional inputs. The results explain the model, not a live system, and are not operating guidance.

### Runnable example: Cooling Lab

Compare three fan policies against the same fictional heat burst. Test which settings stay within both a temperature limit and a switching budget. Documented baseline exposes constraint failures. **Limit:** Simplified model; not a validated facility thermal design.

[**Run simulation**](https://tilhr.github.io/research-and-case-studies/cooling-lab/) · [Methods and source](examples/cooling-lab/README.md)

### Runnable example: Redundancy on Paper

Rewire a fictional rack and replay the same feed failure. Test whether the second path is independent and has enough capacity to keep critical loads online. **Limit:** Fictional infrastructure; not a real redundancy assessment.

[**Run simulation**](https://tilhr.github.io/research-and-case-studies/labs/redundancy-on-paper.html) · [Methods and source](examples/simulation-labs/README.md)

### Runnable example: The Clock Is Lying

Align three fictional clocks using shared anchors. Separate event orderings supported by the evidence from pairs that are too close to call. **Limit:** Simplified clocks; not validated distributed logging.

[**Run simulation**](https://tilhr.github.io/research-and-case-studies/labs/the-clock-is-lying.html) · [Methods and source](examples/simulation-labs/README.md)

### Runnable example: Finish by Dawn

Compare schedulers under the same changing power cap. Test how each policy trades off urgent deadlines and background progress. Default simulated scheduling comparison: FIFO 0/5 urgent tasks on time; deadline-first 5/5; custom 5/5 with all three background tasks served. **Limit:** Specific synthetic fixture; no general optimality or real scheduler guarantee.

[**Run simulation**](https://tilhr.github.io/research-and-case-studies/labs/finish-by-dawn.html) · [Methods and source](examples/simulation-labs/README.md)

### Runnable example: Superposition Lab

Compare direct measurement with interference, then distinguish two mystery preparations. **Limit:** Ideal single-qubit simulation, not a hardware experiment.

[**Run simulation**](https://tilhr.github.io/research-and-case-studies/labs/superposition/) · [Source](examples/simulation-labs/superposition.html)

### Runnable example: Same Bits, Different State

Compare joint outcomes from two mystery sources in multiple detector settings. **Limit:** Distinguishes two specified ideal preparations; not a Bell-inequality test or hardware experiment.

[**Run simulation**](https://tilhr.github.io/research-and-case-studies/labs/same-bits/) · [Source](examples/simulation-labs/same-bits.html)

## Publication check

From the repository root, run `python3 scripts/check_publication.py`. The check compares draft versions in this index with paper bylines, checks each indexed paper's evidence status, and verifies repository-relative file targets in Markdown. Use the evidence labels to distinguish observations and tested examples from proposals or experiments not yet run. A label describes the work; it does not validate a claim.

Targeted disclosure warnings report only a location and category, never matched text. Review warnings before merging. This is an offline check of tracked public text, not a secret scanner, a history audit, a validator for external sites or heading fragments, or a substitute for human review. The workflow uses no deployment credentials and does not publish or merge anything.
