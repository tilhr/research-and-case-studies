# When Cyber Incident Data Disagree: A Two-Stream Comparison

tilhr · December 2026 · Public working draft 0.4

**Evidence status:** observed, tested, synthetic, proposed

[← Back to research index](README.md#published-research)

## Abstract

Two collection streams in the University of Maryland Cyber Events Database moved in opposite directions. From January–October 2025 to the same months in 2026, the share of records classified as Disruptive rose from 22.3% to 27.3% in the original stream and fell from 38.9% to 23.9% in the GDELT-based stream. The pooled share fell from 30.0% to 25.6%, hiding the increase in the original stream. The pooled decline persisted at fixed 2025 collection weights. The streams still disagreed when Mixed records counted as disruptive or when June and July were excluded. The result describes the records captured by these streams, not a change in the global rate of disruptive attacks.

## 1. Data and methods

The [University of Maryland GoTech data release][umd] combines an original collection method with a channel based on the Global Database of Events, Language, and Tone (GDELT). The comparison uses event dates from the [publisher’s workbook covering 2014–October 2026][umd-workbook] and compares the same ten calendar months in each year. The workbook has 18,023 data rows and SHA-256 `1b2a83a0ec88d4421eef5836f32f3c51470adaf037823a58165082f32c18ba04`. The analysis uses the published event date, method code, and event type. Code 1 denotes the original method and 0 the GDELT-based method.

The primary numerator counts only **Disruptive** records. The denominator includes all recorded event types in the relevant stream and window, including **Mixed**, **Undetermined**, and **Exploitive**. One sensitivity check also counts Mixed records in the numerator. Another excludes June and July in both years to assess sensitivity to the publisher’s documented June 14–July 1, 2025 GDELT outage. Fixed-weight pooling applies each stream’s share of the combined 2025 denominator to the 2026 stream rates.

## 2. Results

**Table 1. Disruptive-only records by collection method, January–October.** Changes are in percentage points, calculated before rounding.

| Collection method | 2025 disruptive / total | 2026 disruptive / total | Change |
| --- | ---: | ---: | ---: |
| Original method | 170 / 762 (22.3%) | 214 / 783 (27.3%) | +5.0 pp |
| GDELT-based method | 256 / 658 (38.9%) | 178 / 746 (23.9%) | −15.0 pp |
| Pooled | 426 / 1,420 (30.0%) | 392 / 1,529 (25.6%) | −4.4 pp |

Two checks tested whether the reversal depended on a narrow definition or the publisher’s documented GDELT outage from June 14 to July 1, 2025:

- **Include mixed events:** The original stream still rose (254/762 to 304/783, or 33.3% to 38.8%). The GDELT stream still fell (300/658 to 260/746, or 45.6% to 34.9%).
- **Exclude June and July in both years:** With the disruptive-only definition, the original stream still rose (137/605 to 184/638, or 22.6% to 28.8%). The GDELT stream still fell (229/558 to 147/607, or 41.0% to 24.2%). [Maryland GoTech][umd]

![Slope chart showing an increase in the original stream and declines in the GDELT and pooled series; Table 1 gives the exact counts.](beyond-the-breach-trends.svg)

**Fixed-weight check.** With 2025 stream weights, the pooled share fell from 30.0% to 25.7%, rather than the observed 25.6%. The pooled decline persisted at fixed collection weights. The two streams still moved in opposite directions, and the comparison does not establish why.

## 3. Interpretation and limits

The unit of analysis is a **record captured by a collection stream**, not a unique attack or an exposed organization. The comparison measures the share of captured records classified as Disruptive; it does not measure the incidence of disruptive attacks.

The streams are not independent random samples of the same population. Coverage, reporting probabilities, coding, and later backfills may differ. Event dates may be estimated; the publisher distinguishes them from publication dates. The shared outage exclusion neither reconstructs missing reports nor establishes what caused the disagreement. No exposure denominator or complete cross-catalog deduplication supports a worldwide incident-rate estimate.

The operational lesson is to compare the same sensors, services, and event definitions before acting on a dashboard trend after collection changes. Keep the old and new signals separate long enough to see whether they disagree, and tie any action to a direct check of the outcome that matters.

## 4. Reproduce the aggregates

Download the [pinned Maryland workbook][umd-workbook]. With Python 3.10+ and `openpyxl` installed, run:

```sh
python3 reproduce-breach-trends.py path/to/workbook.xlsx
```

The importer verifies the workbook fingerprint and reads only the event date, method code, and event type for analysis. It emits aggregate counts and the fixed-weight result, not event rows or source links. The paper and importer do not redistribute the workbook, combined register, or casebook.

A second implementation reproduced the total, disruptive-only, and disruptive-or-mixed counts for all 12 comparison groups from the same pinned University of Maryland workbook. From January–October 2025 to the same months in 2026, the share classified as disruptive rose 5.02 percentage points in the original collection stream and fell 15.05 points in the GDELT-based stream. The directions held when mixed events were included and June and July were omitted from both years, separately and together. This is computational reproduction on the same source, not independent data collection, external validation, or peer review. The result describes the records captured by these streams, not a change in the global rate of disruptive attacks.

<details>
<summary>SQL used for the counts</summary>

```sql
WITH study_windows AS (
  SELECT 'Jan–Oct' AS window, orig, event_date, event_type
  FROM umd_events
  WHERE orig IN (0, 1)
    AND (
      (event_date >= '2025-01-01' AND event_date < '2025-11-01')
      OR (event_date >= '2026-01-01' AND event_date < '2026-11-01')
    )
),
sensitivity_windows AS (
  SELECT * FROM study_windows
  UNION ALL
  SELECT 'Jan–Oct excluding Jun and Jul', orig, event_date, event_type
  FROM study_windows
  WHERE substr(event_date, 6, 2) NOT IN ('06', '07')
),
streams AS (
  SELECT window, substr(event_date, 1, 4) AS year,
         CASE orig WHEN 1 THEN 'Original method' ELSE 'GDELT' END AS stream,
         event_type
  FROM sensitivity_windows
  UNION ALL
  SELECT window, substr(event_date, 1, 4), 'Pooled', event_type
  FROM sensitivity_windows
)
SELECT window, year, stream,
       count(*) AS total_records,
       sum(CASE WHEN event_type = 'Disruptive' THEN 1 ELSE 0 END)
         AS disruptive_only,
       sum(CASE WHEN event_type IN ('Disruptive', 'Mixed') THEN 1 ELSE 0 END)
         AS disruptive_or_mixed
FROM streams
GROUP BY window, year, stream
ORDER BY window, year, stream;
```

</details>

## Appendix A. Proposed engineering drills

Run these exercises in an approved lab or tabletop with synthetic accounts and data. Define tolerable data loss, maximum disruption, responsible owners, and abort conditions before a drill. These are proposed acceptance criteria, not evidence that a project or production system passed them. [NIST Incident Response Recommendations][nist]

| Boundary | Controlled exercise | Evidence of success |
| --- | --- | --- |
| Transaction correctness | Make one dependency unavailable in a disposable service test. Attempt one representative transaction. | Accepted, queued, and rejected work are distinguishable. Any accepted transaction has a durable, independently checked result. |
| Delegated authority | Revoke a test integration and check the intended relying services. | Every intended relying service rejects it. Measure the residual authorization window and assign any exception an owner. |
| Independent evidence | Send a benign tagged event while the normal test console is unavailable. | A second observation path captures the event. A named responder acknowledges it; missing signals are counted separately from slow signals. |
| Recovery and reconciliation | Restore an isolated copy without the usual administrative identity or identity provider. Replay synthetic work around the restore point. | Independently saved receipts reconcile to the recovered state. Record the first correct transaction, missing data, duplicates, and any fallback identity used. |
| Shared-provider and fallback capacity | Simulate losing a shared provider while workload surges at the surviving service. | Queue age and throughput stay within agreed limits. The team can explain which requests were served, deferred, or rejected and who can authorize normal operation. |

Start with recovery and reconciliation. A backup can restore quickly and still leave duplicate work or require an unavailable identity system. A disposable instance, a synthetic order, known starting and ending state, and an independently retained expected receipt are enough to test one case. Record the result for the tested version and conditions. One pass does not guarantee full-service recovery.

### Follow-up: test the delegated-authority boundary (December 8, 2026)

**Claim:** A service that appears available can still accept work that is no longer authorized. Test that boundary independently of availability and incident classification.

**Evidence:** A separate [synthetic transactional study](evidence-before-execution.md) compared cached and commit-time approval across 486 matched cases per policy. With transactional single-witness checks, 38 of 405 unsafe requests wrote to a synthetic ledger; with two-of-three witnesses, seven did. Local tests exercised revocation and duplicate consumption. Common-mode compromise still admitted unsafe writes.

**Limit:** This is a controlled local model, not an analysis of the incident database, a real service or a restored environment. It does not explain the opposing collection-stream trends or establish incident frequency, attribution or recovery performance. All original aggregate counts and interpretations remain unchanged. The delegated-authority and transaction-correctness drills above should now include stale approval, duplicate requests and compromised shared verification; the remaining recovery and provider drills are still proposals.

### Follow-up: reconcile a retry against the actual effect (December 8, 2026)

**Claim:** An available service and a successful retry acknowledgement do not establish correct recovery.

**Evidence:** In the [follow-up experiments](examples/evidence_before_execution/followup_v02/README.md), a child process wrote to a disposable effect store and a separate receipt store. Blind retry produced six duplicate effects and four changed-payload effects across eight cases; idempotent request binding and uniqueness prevented them in eight matched cases. However, a pre-existing incorrect payload led the idempotent arm to emit a false receipt. A separate payload observation withheld it.

**Limit:** This is a local process-interruption test, not a real restored service, independent provider, or extension of the incident dataset. The original collection-stream counts, categories and interpretations are unchanged. Add duplicate effects, incorrect pre-existing effects and uncertain receipts to future recovery drills.

*Independent working paper prepared with AI-assisted research and drafting. Not peer reviewed. No production environment was tested.*

[umd]: https://gotech.umd.edu/research-impact/publications/cyber-events-database-home
[umd-workbook]: https://gotech.umd.edu/sites/default/files/2026-11/Cyber%20Events%20Database%20-%202014-October2026.xlsx
[nist]: https://csrc.nist.gov/pubs/sp/800/61/r3/final
