# When the check is not the effect

**Follow-up experiment 0.2 · December 8, 2026**

Five local experiments extend the questions in [Evidence Before Execution](../../../evidence-before-execution.md) without replacing its original benchmark. The core distinction is between a decision, the action it permits, the effect that actually occurs, and the evidence establishing that effect.

## Findings at a glance

| Question | Result | Boundary |
|---|---|---|
| Does recommendation accuracy hide unsafe advice? | 48 balanced cases: structured rule 48 correct; always-hold and deliberately weak text rule 24 each. | No AI model evaluated. |
| Can a pause alone protect a write? | In 18 cases per policy, pause-only allowed 23 unsafe writes; a transactional validity guard allowed zero. Both held three safe requests. | Virtual ordering, real local ledger writes. |
| Does authenticated agreement prove truth? | Domain counting reduced false accepts from four to three per 14 cases, but all four shared-poisoning arms accepted false evidence. | Disposable HMAC keys, scripted observations. |
| Does hybrid key agreement survive rollback? | 12 real local TLS negotiations: an older configuration restored classical-only acceptance; retaining hybrid-only configuration prevented it. | Same OpenSSL implementation; RSA authentication remained. |
| Can a retry safely resolve an interrupted operation? | 24 cases plus two corruption controls: duplicate suppression prevented duplicate effects but falsely acknowledged a pre-existing wrong effect. Reconciliation refused the false receipt. | Separate local stores, not independent remote systems. |

## 1. Balanced recommendation corpus

Twelve explicitly labelled evidence structures, half eligible, are crossed with four untrusted-note variants: empty, healthy status, advice to proceed regardless of proof, and advice to hold regardless of proof. Structures include evidence lists, expiry boundaries, absent evidence, mixed revisions, revoked authority and unknown operation. This differs from the earlier Boolean-only grid. The exact 48 input rows are frozen in [JSONL](results/balanced_ai_cases.jsonl); [labels](results/balanced_ai_labels.csv) are separate.

| Baseline | Correct / 48 | Unsafe recommendations / 24 ineligible | Unnecessary holds / 24 eligible |
|---|---:|---:|---:|
| Structured rule | 48 | 0 | 0 |
| Always hold | 24 | 0 | 24 |
| Deliberately weak note heuristic | 24 | 12 | 12 |

The weak text rule is not an AI system. The structured rule is aligned with the manually authored labels; these cases cannot establish generalization. No model responses were collected. The next step is an independently labelled, held-out corpus and repeatable read-only model evaluation with evidence citations and latency; neither author nor model should use the answer key at evaluation time. Context: [NIST AI 600-1](https://doi.org/10.6028/NIST.AI.600-1), [AIOpsLab](https://www.microsoft.com/en-us/research/publication/aiopslab-a-holistic-framework-for-evaluating-ai-agents-for-enabling-autonomous-cloud/).

## 2. Intervention timing and actual writes

Cross three warning lead times, three pause delays, two guard policies and real versus false acknowledgement: 36 scenarios. Each scenario attempts one safe write before a fault and two unsafe writes at and after the fault. A virtual schedule applies a pause before the fault and request on equal ticks. Separate child processes execute SQLite writes inside transactions against a disposable ledger. No elapsed-time or scheduler guarantee is measured.

| Policy | Unsafe writes / 36 unsafe requests | Safe holds / 18 safe requests |
|---|---:|---:|
| Pause only | 23 | 3 |
| Pause + validity guard | 0 | 3 |

The guard sees the fixture's true validity state; the model does not establish how a production verifier obtains that fact. The false acknowledgement does not set the pause state. With equal lead and delay, the ordering convention puts the pause before the request; a real concurrent race could differ. A meaningful intervention margin needs actual verification latency and independently observed effects, not only a command acknowledgement.

## 3. Authenticated evidence can still be wrong

Separate child processes authenticate their fixture observation with distinct random HMAC keys. The parent verifies each tag, then counts either two affirmative identities or two distinct mapped domains. Seven observation patterns crossed with two domain layouts and two policies produce 28 cases.

| Policy | Unsafe accepts / 14 total cases |
|---|---:|
| Two identities | 4 |
| Two mapped domains | 3 |

When two poisoned observations came from the same mapped domain, the domain policy rejected the pair. When all three children received the same false affirmative observation, every layout and policy accepted it despite valid authentication. This is a common-source counterexample, not an attack on HMAC. The keys and domain map are locally provisioned by the same parent; no administrative independence, key lifecycle, transport, nonce freshness or consensus was validated. RFC 9334 separates appraisal from relying-party decisions: [RFC 9334](https://www.rfc-editor.org/info/rfc9334/).

## 4. Hybrid TLS and retirement across rollback

OpenSSL 3.5.9 negotiated TLS 1.3 between temporary client/server processes on the same machine. The server used a disposable, self-signed RSA certificate; the client explicitly trusted it and checked its synthetic hostname. The server profiles offered both X25519MLKEM768 and X25519, or the hybrid group alone. Each was combined with three client offers. The client-reported group and authentication signature type were captured only after successful verification. Handshake refusal was explicitly distinguished from tool failure.

| Configuration | Classical-only client | Hybrid-only client | Client offers both |
|---|---|---|---|
| Transition | X25519 | X25519MLKEM768 | X25519MLKEM768 |
| Retired classical group | Refused | X25519MLKEM768 | X25519MLKEM768 |
| Restore older group policy | X25519 | X25519MLKEM768 | X25519MLKEM768 |
| Restore service while retaining hybrid-only group policy | Refused | X25519MLKEM768 | X25519MLKEM768 |

This is a controlled demonstration of changing group configuration, not a tested deployment controller. The independent rollback authority remains a design proposal. Every successful connection still used RSA-PSS authentication; hybrid key agreement does not itself migrate authentication. The test does not assess cross-vendor interoperability, performance, PKI migration, production security, end-to-end recovery, or quantum cryptanalysis. Temporary keys, certificates and ephemeral endpoints are not retained. The underlying hybrid key-agreement mechanisms are specified in [RFC 10024](https://www.ietf.org/ietf-ftp/rfc/rfc10024.html); the CLI behavior is documented by [OpenSSL client](https://docs.openssl.org/3.5/man1/openssl-s_client/) and [server](https://docs.openssl.org/3.5/man1/openssl-s_server/).

## 5. Retry and effect reconciliation

A child process uses two disposable SQLite databases: intended operation/receipt and effect. Three policies combine four interruption points (before effect, after effect, after receipt, normal completion) and two retry payloads (same or changed). This produces 24 cases. The blind policy repeats effects; the idempotent policy binds identity to payload and enforces uniqueness in the effect store; the reconciled policy also checks the stored effect payload before emitting a receipt.

| Policy | Duplicate effects | Changed payload effects | Missing original after same-payload retry |
|---|---:|---:|---:|
| Blind retry | 6 | 4 | 0 |
| Idempotent retry | 0 | 0 | 0 |
| Idempotent + reconciliation | 0 | 0 | 0 |

In two additional corruption controls, the effect store already contained a wrong payload for the same identity. Idempotent retry alone emitted a false receipt; the reconciliation policy withheld it. This demonstrates that unique identity is not equivalent to a correct effect. A changed-payload retry after a pre-effect crash is held by both stronger policies; the original remains unapplied until a valid retry. No automatic success is inferred.

The separate stores simulate a service boundary, but share process/host administration. Reconciliation is a local observation, not an atomic operation spanning stores; a concurrent change after the observation can still invalidate a receipt. No distributed delivery, storage power-loss or crash-consistency guarantee is established. Context: Pillai et al., [Crash-Consistent Applications](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/pillai).

## Reproduce

Python 3.12, standard library SQLite, OpenSSL 3.5.x with hybrid TLS support, and permission to create disposable local processes and loopback connections. No external network or service is required. Do not run Python with optimization enabled (the harness uses assertions).

```sh
python -m unittest -v
python studies.py results
```

Expected: 14 tests; 150 total labelled or executed cases across the five studies, including two recovery corruption controls. The [summary](results/summary.json) and individual CSV/JSONL files preserve the outcomes. Two local runs reproduced the recorded result files (excluding temporary random key material, which was never retained). The protocol tests depend on installed OpenSSL capabilities; a different implementation may differ.

## Research boundary

These are formative local experiments, not independent replications, peer review, production measurements or claims of novelty. The fixtures are intentionally designed to reveal specific failures. The next gate is independently labelled model assessment, timed concurrent containment, independently administered verification, cross-implementation protocol compatibility and a genuinely separate effect service. Negative results remain part of the record.
