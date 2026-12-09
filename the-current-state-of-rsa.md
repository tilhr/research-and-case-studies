# The Current State of RSA

## What the latest cryptanalysis means for the security of digital infrastructure

Tyler Rodgers · December 8, 2026 · Research note · Draft 0.4

**Evidence status:** tested, synthetic, proposed, unrun

[← Back to research index](README.md#published-research)

## Abstract

Public evidence reviewed through December 8, 2026, does not establish a practical break of RSA-2048. It does, however, show that the cost of attacking older cryptography is changing. Two RSA factoring records fell in September, quantum computing researchers have reduced their estimates of the resources needed to attack RSA-2048, and OpenAI and Anthropic have disclosed mathematical weaknesses in some internet cryptography. Governments and technology companies are accelerating the transition to post-quantum cryptography. The engineering question is whether the systems that depend on RSA can retire it before it becomes unsafe to rely on.

## 1. Why RSA matters

RSA protects more than confidential messages. It can establish who signed a software update, authenticate a server and protect the exchange of encryption keys. If an attacker recovers an RSA private key, the consequences depend on what that key is authorized to do.

The mathematics behind RSA is easy to describe. Two large prime numbers, multiplied together, produce a public number called the modulus. Recovering the original primes from that number is difficult. For a correctly generated RSA key, successfully recovering those primes enables recovery of its private key.

The important question is not whether factoring is possible. It is whether an attacker can do it with available resources in a useful amount of time.

A flaw in one RSA implementation is different from an efficient attack against RSA itself. Weak random-number generation, flawed padding or information leaked by hardware can expose individual keys without solving the general factoring problem. Throughout this note, an RSA-2048 break means a practical attack against correctly generated, production-strength RSA keys, not merely a vulnerable implementation.

## 2. Classical factoring is becoming more accessible

The comparison begins with RSA-250, factored in 2020. Two larger challenge numbers were factored within 16 days in September 2026.

| Challenge | Size | Date factored | Published evidence |
| --- | ---: | --- | --- |
| RSA-250 | 829 bits | February 2020 | Number field sieve [Boudot et al.][rsa250] |
| RSA-260 | 862 bits | September 3, 2026 | AI-assisted GPU sieving [Eric Lu][rsa260] |
| RSA-896 | 896 bits | September 19, 2026 | Claude-assisted GPU implementation of CADO-NFS [Stephen A. Weis][rsa896] |

The names use different conventions: RSA-250 and RSA-260 refer to decimal digits; RSA-896 refers to bits.

Lu and Weis used AI to help develop specialized software capable of running existing factoring methods on GPUs. Weis did not claim to have discovered a fundamentally new factoring algorithm. His assessment was that access to large GPU fleets makes attacking older RSA-1024 keys feasible for more organizations. That is an assessment of attack cost, not a demonstrated RSA-1024 factorization.

**Independent arithmetic check.** On December 8, 2026, the published factors of RSA-260 and RSA-896 were multiplied and matched against their respective published moduli. All four factors passed SymPy 1.14.0's primality test. This confirms the published arithmetic; it does not independently reproduce the factoring computations, establish their resource costs or constitute a formal primality proof. The original inputs are available in the linked research accounts.

The significance of these results is not that RSA-2048 is next in a predictable sequence. Factoring cost grows nonlinearly with key size. Moving from 896 bits to 2,048 bits cannot be treated as a straightforward increase in GPU count or runtime.

What changed is the economics of attacking older cryptography. AI-assisted programming and existing compute fleets can make complex cryptanalytic work more accessible without changing the underlying mathematics. Retiring RSA-1024 is an immediate priority; using larger RSA keys can improve classical resistance but cannot eliminate the quantum threat.

## 3. The quantum computing threat

In 1994, Peter Shor published a quantum algorithm that can factor large integers in polynomial time. A sufficiently capable quantum computer could therefore defeat RSA without relying on the classical factoring methods discussed above. [Shor][shor]

Researchers have since estimated the hardware and time needed to factor RSA-2048:

| Study | Estimated physical qubits | Estimated runtime |
| --- | ---: | ---: |
| Gidney and Ekerå, 2021 [Paper][gidney2021] | 20 million noisy qubits | 8 hours |
| Gidney, 2025 [Preprint][gidney2025] | Under 1 million noisy qubits | Under 1 week |
| Pappalardo et al., 2026 [Preprint][catqubits] · [Research team][alicebob] | 22,593 cat qubits | 3.14 days |

These are designs and resource estimates, not records of completed RSA-2048 attacks. The studies use different hardware architectures, error-correction methods and runtime assumptions. Their qubit counts are not directly interchangeable.

The broader significance is that the estimated engineering requirements are not fixed. Better algorithms, circuit designs and error correction can change the amount of hardware an attack would require. Building a machine capable of sustaining the computation remains a separate challenge.

The same distinction applies to cryptocurrency. Bitcoin uses elliptic-curve signatures based on secp256k1, not RSA. Shor's algorithm threatens both mathematical families, but an RSA factoring result cannot establish that Bitcoin's signatures have been broken.

## 4. What happened in November and December 2026?

Recent announcements have made it harder to separate demonstrated results from speculation. The chronology matters.

**November 30 — Germany's cybersecurity agency investigates.** Reuters reported that the Federal Office for Information Security (BSI) was examining claims that RSA-2048 had been cracked. No public production-strength factorization accompanied the report. [Reuters][bsi]

**November 30–December 1 — Anthropic publishes lattice research.** The work concerns mathematical problems relevant to certain lattice-based cryptographic schemes, not RSA factoring. Britain's National Cyber Security Centre assessed that the specific disclosed research posed no practical threat to deployed ML-KEM or ML-DSA. [Anthropic's research][lattices] · [NCSC][ncsc]

**December 2 — US agencies call for faster migration.** The Office of the National Cyber Director, NSA and CISA acknowledged discoveries affecting some cryptography currently in use. Their assessment was that the recent advances did not present an immediate, widespread threat. NSA separately urged national security system owners to move to post-quantum cryptography. Neither announcement identified a demonstrated RSA-2048 break. [Joint assessment][jointgov] · [NSA guidance][nsa]

**December 3 — NIST reaffirms its standards.** Following its assessment of recent research, NIST reaffirmed confidence in its post-quantum standards and urged organizations to accelerate adoption. [NIST assessment][nistassessment]

**December 5 — OpenAI and Anthropic disclose separate findings.** Researchers at both companies identified mathematical weaknesses in some internet cryptography while testing unreleased models. The joint statement did not identify which algorithms were affected or publish attack methods. It said the findings were unrelated to the November lattice papers and did not affect NIST's post-quantum standards. Both companies moved their own migration targets forward to the first half of 2027, with critical systems earlier. These are announced targets, not completed migrations. [Joint statement][labs]

Taken together, the disclosures are a reason to take migration seriously. They are not enough to conclude that RSA-2048 has already been broken. The most consequential unknown is whether the undisclosed findings materially reduce the cost of attacking widely deployed cryptography.

## 5. Why migration is an infrastructure problem

Replacing RSA involves more than installing cryptographic software. Every system that depends on an old key must be able to recognize, use or verify its replacement.

NIST finalized three relevant standards in August 2024:

- **ML-KEM (FIPS 203):** establishes shared encryption keys.
- **ML-DSA (FIPS 204):** creates and verifies digital signatures using lattice-based cryptography.
- **SLH-DSA (FIPS 205):** creates and verifies signatures using hash-based cryptography.

These algorithms run on conventional computers. They address different cryptographic functions and cannot substitute for one another. [NIST standards][nistpqc]

For example, a website can use post-quantum key agreement while continuing to authenticate itself with an RSA certificate. That protects one part of the connection, but does not eliminate RSA from the trust model.

| Area | Question an operator must answer |
| --- | --- |
| Network connections | Which key-agreement and authentication algorithms do peers actually use? |
| Certificates and identity | Will every system relying on an existing certificate trust and validate its replacement? |
| Software and firmware | Can update, boot and recovery mechanisms verify the new signatures? |
| Stored and recorded data | Which historical data still depend on vulnerable keys, and how long must they remain confidential? |
| Automated authorization | Can an older or weaker authorization path bypass the new one? |
| External systems | Which vendors, clients or other dependencies still require legacy cryptography? |

There are measurable signs of progress. Cloudflare reported on December 1 that 73% of human traffic reaching its network used post-quantum encryption. This measures a particular portion of network traffic, not the entire internet or every certificate used to authenticate those connections. OpenSSH and OpenSSL also provide tools for deploying post-quantum protection. Availability is different from adoption. [Cloudflare][cloudflare] · [OpenSSH][ssh] · [OpenSSL][openssl]

Some components are much harder to migrate than others. An unchangeable hardware trust anchor cannot be updated simply by upgrading a software library. NIST's transition roadmap and NSA's guidance recognize this problem, particularly for high-impact systems and firmware verification. [NIST roadmap][roadmap] · [NSA guidance][nsa]

Time also matters for confidentiality. An adversary can record encrypted traffic now and attempt to decrypt it later. Recorded sessions that used RSA key transport may become readable if the relevant private key is recovered. Forward-secret sessions using ephemeral Diffie–Hellman are not exposed merely by recovering their RSA authentication key, although their key agreement faces its own future quantum threat. Migrating today does not retroactively protect an older recording.

## 6. Detecting the failure before it happens

A service can continue responding normally even when the keys it trusts are no longer trustworthy. An availability check alone cannot detect a forged signature or prove that an encryption upgrade is working.

The intervention-margin concept developed in [Before the Alarm](before-the-alarm.md) provides a way to think about this problem: how much time remains before harm, compared with how long an operator needs to decide, act and verify?

No credible date for a practical RSA-2048 break is established by this review. Instead of guessing one, an operator can measure how long it takes to migrate and verify cryptographic dependencies, then evaluate preparedness against several hypothetical threat timelines.

A proposed experiment would use an isolated test service and synthetic keys:

1. Record the cryptographic algorithms the service actually accepts and establish which keys authorize which operations.
2. Introduce the approved replacement for a limited test group. Check compatibility, resource use, normal operations and recovery.
3. Attempt operations using obsolete credentials, incompatible peers and outdated policies. Confirm that rejected operations leave system state unchanged.
4. Independently verify which algorithms and credentials the service accepts after migration. Record failures, exceptions, the tested revision and the time required.
5. Test rollback separately. Restoring service must not silently restore an authorization path that the migration prohibited.

The full experiment has not been run. The limited local TLS negotiation follow-up below exercises one part of it, not complete migration readiness.

### Follow-up: the authorization boundary (December 8, 2026)

Successful signature or message-authentication verification can support the authenticity of a statement under the relevant key and trust assumptions. It does not establish that the corresponding action remains authorized. In a migration, an older approval, a changed policy revision or a replayed operation can survive a superficially successful compatibility check.

**Claim:** Test revocation, exact request binding and replay resistance at the point where an operation changes state, in addition to verifying the permitted cryptographic algorithms.

**Evidence:** The separate [Evidence Before Execution](evidence-before-execution.md) experiment compared cached approval with local transactional checks. Unsafe synthetic writes fell from 308 to 38, then to seven with a two-of-three witness policy, out of 405 unsafe requests per architecture. The quorum failed under two or more dishonest witnesses. This supports testing a migration's authorization boundary and shared trust dependencies rather than treating a passing signature check as sufficient.

**Limit:** The experiment uses HMAC-SHA-256 with public fixture keys; it does not test RSA, post-quantum algorithms, certificate validation, algorithm negotiation or cryptographic rollback. It supplies no new evidence about factoring capability or quantum timelines. The full migration protocol above remains unrun. A follow-up lab should explicitly verify that a policy change invalidates outstanding approvals, retired fallback paths stay disabled after rollback, and accepted operations use the intended current trust policy.

### Follow-up: hybrid negotiation and rollback (December 8, 2026)

**Claim:** Verify the negotiated key agreement separately from authentication, and check that rollback cannot reintroduce retired algorithms.

**Evidence:** In 12 actual local TLS 1.3 negotiation cases using OpenSSL 3.5.9, a hybrid-only X25519MLKEM768 server configuration rejected an X25519-only client. Restoring the older configuration allowing both groups restored classical-only acceptance. Keeping the hybrid-only group configuration rejected that client again. Hybrid-capable clients negotiated the hybrid group in all eight tested offers/configurations. All ten successful connections still used RSA-PSS authentication with a disposable RSA certificate. See the [follow-up experiments](examples/evidence_before_execution/followup_v02/README.md); the hybrid groups are described in [RFC 10024](https://www.ietf.org/ietf-ftp/rfc/rfc10024.html).

**Limit:** This is one implementation on one machine and a controlled configuration comparison, not a deployed rollback system or PKI migration. It does not establish a quantum-resistant authentication path, performance, interoperability across vendors, or new RSA cryptanalytic results. The full migration protocol remains incomplete.

## Conclusion

As of December 8, 2026, the reviewed evidence supports three conclusions:

- Classical factoring has advanced, but publicly demonstrated factoring records do not establish a practical RSA-2048 break.
- Quantum resource estimates and AI-assisted cryptanalysis are reasons to reconsider migration timelines, not reliable predictions of when a production key will be compromised.
- Post-quantum standards and implementations already exist. Protecting a system requires verifying that its actual communications, signatures and authorization paths use the intended safeguards.

The evidence most likely to change this assessment would be a verified production-strength factorization, a reproducible general attack with measured resources, or an authoritative disclosure identifying the affected cryptography. Operational readiness requires a different kind of evidence: tested replacements, confirmed adoption and the retirement of vulnerable fallback paths.

The objective is to preserve trust in the system even when an algorithm it once depended on is no longer safe. That requires measuring what the system actually trusts, not merely what its software supports.

## Evidence and scope

This note consolidates the author's December 2026 research on quantum cryptography and digital-asset security, supplemented by selected public sources. The RSA-260 and RSA-896 factor-product checks remain its only new cryptanalytic numerical verification. The first follow-up cites a separate synthetic authorization study; a later follow-up reports limited local TLS negotiation results, not new cryptanalysis. Hardware estimates, government assessments and company disclosures are attributed to their respective sources. No live keys, services or private infrastructure were tested. The review cannot establish what unpublished or classified research has discovered.

[rsa250]: https://arxiv.org/abs/2006.06197
[rsa260]: https://cognition.com/blog/factoring-rsa-260
[rsa896]: https://saweis.net/posts/rsa-896.html
[shor]: https://doi.org/10.1109/SFCS.1994.365700
[gidney2021]: https://quantum-journal.org/papers/q-2021-04-15-433/
[gidney2025]: https://arxiv.org/abs/2505.15917
[bsi]: https://www.reuters.com/business/media-telecom/german-cybersecurity-agency-examines-claim-rsa-2048-encryption-was-cracked-2026-11-30/
[lattices]: https://github.com/anthropics/formal-math/tree/main/lattices
[ncsc]: https://www.ncsc.gov.uk/news/ncsc-statement-on-recent-post-quantum-cryptography-research
[jointgov]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/
[nsa]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/
[nistassessment]: https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security
[labs]: https://openai.com/index/joint-statement-recent-advances-cryptography/
[nistpqc]: https://www.nist.gov/news-events/news/2024/08/nist-releases-first-3-finalized-post-quantum-encryption-standards
[cloudflare]: https://blog.cloudflare.com/pq-is-still-safe/
[ssh]: https://www.openssh.org/pq.html
[openssl]: https://openssl-library.org/post/2025-04-08-openssl-35-final-release/index.html
[roadmap]: https://www.nist.gov/news-events/news/2026/10/nist-report-provides-guidelines-transition-post-quantum-cryptography
[catqubits]: https://eprint.iacr.org/2026/2665
[alicebob]: https://alice-bob.com/blog/our-estimate-for-factoring-rsa-2048-with-cat-qubits-pushing-the-frontier-between-size-and-speed/
