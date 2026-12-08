# When Cyber Incident Data Disagree: A Two-Stream Comparison

tilhr · December 2026 · Public working draft 0.2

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

The importer verifies the workbook fingerprint and reads only the event date, method code, and event type for analysis. It emits aggregate counts and the fixed-weight result, not event rows or source links. A fresh import reproduced Table 1 and both sensitivity checks. The paper and importer do not redistribute the workbook, combined register, or casebook.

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

## Appendix A. Context only: other measurements and their limits

These aggregate figures are not inputs to the two-stream comparison and are not reproduced by its importer. The broader evidence register and curated casebook remain private; no case-level materials are distributed.

The broader evidence register contains **21,839 publisher records**: 3,414 from EuRepoC v1.3.2, 18,023 from Maryland GoTech, and 402 from the *Information is Beautiful* breaches worksheet. A separately curated casebook contains 48 entries. Of those, 44 met the register’s scope; three communications analogues and one provisional disclosure were retained for context only. The screened register contains 1,757 entries: the 44 reviewed cases and 1,713 publisher-coded entries after known matches were substituted. Screening rules differ by source. An entry may represent an event, a target-level observation, or a breach report. Cross-catalog deduplication is incomplete. None of these counts estimates distinct attacks worldwide. [EuRepoC release][eurepoc] · [Maryland GoTech][umd] · [Breaches worksheet publisher][iib]

Case selection was purposive and favors events with enough public documentation to support an engineering comparison. The register lacks an exposure denominator, such as the number of potentially affected organizations over time. Public historical summaries can show that a failure mode occurs. They cannot establish how common it is or isolate the effect of a proposed safeguard.

**Detection and response are different clocks.** Mandiant reported an overall median dwell time of 14 days for its 2025 investigation cohort, up from 11 days in the prior period. The median was 122 days for its 2025 cyberespionage investigations. These figures describe cases Mandiant investigated, not compromises that remained undiscovered. Track the first useful alert, acknowledgment by a responder, and verified containment separately. A short time to discovery says little about whether anyone acted before harm occurred. [Mandiant M-Trends 2026][mandiant]

**A supplier’s involvement says little about its effective authority.** Verizon’s 2024, 2025, and 2026 editions reported third-party involvement in 15%, 30%, and 48% of confirmed breaches in their respective datasets. Report editions are not incident calendar years. The datasets and contributing organizations change, and a third party can be involved through several kinds of relationships. The figures justify asking what suppliers can authorize across relying services, but do not measure supplier negligence or an industry-wide trend. [Verizon 2024][v24] · [Verizon 2025][v25] · [Verizon 2026][v26]

**Complaints and service outcomes answer different questions.** FBI IC3 ransomware complaints rose from 2,385 in 2022 to 3,611 in 2025, still below the 3,729 reported in 2021. The starting year changes the direction of comparison. These are complaints received by one channel, not a measure of recovery. In a separate regional cohort study, two operating emergency departments near hospitals experiencing a ransomware disruption recorded median times to a room of 21, 31, and 23 minutes across the pre-event, event, and post-event windows. That is an association in one region, not an estimate of the causal effect or mortality. An unaffected service can still face a queue it was never sized to absorb. [FBI IC3 2022][ic3-22] · [FBI IC3 2025][ic3-25] · [Dameff et al.][jama]

## Appendix B. Proposed engineering drills

Run these exercises in an approved lab or tabletop with synthetic accounts and data. Define tolerable data loss, maximum disruption, responsible owners, and abort conditions before a drill. These are proposed acceptance criteria, not evidence that a project or production system passed them. [NIST Incident Response Recommendations][nist]

| Boundary | Controlled exercise | Evidence of success |
| --- | --- | --- |
| Transaction correctness | Make one dependency unavailable in a disposable service test. Attempt one representative transaction. | Accepted, queued, and rejected work are distinguishable. Any accepted transaction has a durable, independently checked result. |
| Delegated authority | Revoke a test integration and check the intended relying services. | Every intended relying service rejects it. Measure the residual authorization window and assign any exception an owner. |
| Independent evidence | Send a benign tagged event while the normal test console is unavailable. | A second observation path captures the event. A named responder acknowledges it; missing signals are counted separately from slow signals. |
| Recovery and reconciliation | Restore an isolated copy without the usual administrative identity or identity provider. Replay synthetic work around the restore point. | Independently saved receipts reconcile to the recovered state. Record the first correct transaction, missing data, duplicates, and any fallback identity used. |
| Shared-provider and fallback capacity | Simulate losing a shared provider while workload surges at the surviving service. | Queue age and throughput stay within agreed limits. The team can explain which requests were served, deferred, or rejected and who can authorize normal operation. |

Start with recovery and reconciliation. A backup can restore quickly and still leave duplicate work or require an unavailable identity system. A disposable instance, a synthetic order, known starting and ending state, and an independently retained expected receipt are enough to test one case. Record the result for the tested version and conditions. One pass does not guarantee full-service recovery.

*Independent working paper prepared with AI-assisted research and drafting. Not peer reviewed. No production environment was tested.*

[umd]: https://gotech.umd.edu/research-impact/publications/cyber-events-database-home
[umd-workbook]: https://gotech.umd.edu/sites/default/files/2026-11/Cyber%20Events%20Database%20-%202014-October2026.xlsx
[eurepoc]: https://zenodo.org/records/14965395
[iib]: https://informationisbeautiful.net/visualizations/worlds-biggest-data-breaches-hacks/
[v24]: https://www.verizon.com/about/news/dbir-2024-trends-and-implications
[v25]: https://www.verizon.com/about/news/2025-data-breach-investigations-report
[v26]: https://www.verizon.com/business/resources/Tdca/reports/2026-dbir-data-breach-investigations-report.pdf#page=11
[mandiant]: https://cloud.google.com/security/resources/m-trends-executive-edition
[ic3-22]: https://www.ic3.gov/AnnualReport/Reports/2022_IC3Report.pdf#page=23
[ic3-25]: https://www.ic3.gov/AnnualReport/Reports/2025_IC3Report.pdf#page=25
[jama]: https://jamanetwork.com/journals/jamanetworkopen/fullarticle/2804585
[nist]: https://csrc.nist.gov/pubs/sp/800/61/r3/final
