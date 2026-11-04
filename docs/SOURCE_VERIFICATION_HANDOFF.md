# Source-verification handoff for Claude Code

Verification date: 2026-11-04.
Scope: the source checklist in the two supplied screenshots. The screenshots do not include the underlying bibliography, transformer size, or the mentioned transformer prompt. Do not invent these missing inputs.

## Instructions for Claude Code

Use the verified data below with its stated scope. Preserve the distinction between historical measurements, certification thresholds, and regulatory minima. Do not silently fill unresolved pages, test results, or bibliography editions. URLs below are portable evidence links; retrieval citations from the chat are not needed to use this file.

## R#6 — ANSI C84.1-2020

Status: PARTIALLY VERIFIED. Both voltage configurations are corroborated as standard nominal system voltages, but the exact 2020 table page was not independently verified from the paywalled standard.

- Title verified in ANSI's catalog: Electric Power Systems and Equipment – Voltage Ratings (60 Hz).
- 208Y/120 V and 480Y/277 V appear in Table 1 of publicly available ANSI C84.1-2006; independent technical material also identifies these as Table 1 nominal systems.
- Table title seen in an indexed 2020 copy: Standard Nominal System Voltages and Voltage Ranges.
- Exact printed page in the 2020 edition: UNRESOLVED. Do not substitute a page from another edition or claim direct access to the complete 2020 standard.
- The Y configurations distinguish phase-to-phase voltage from phase-to-neutral voltage; do not confuse nominal system voltage with equipment utilization voltage.

Evidence:
- ANSI 2020 catalog: https://webstore.ansi.org/standards/nema/ansic842020
- Public 2006 standard copy hosted by USPTO: https://ptacts.uspto.gov/ptacts/public-informations/petitions/1462563/download-documents?artifactId=mX64TGIrg7hhgUqsXicnx_fBPEmZvzzj7oaeydou2GtUPFyN8qhK5oA
- Independent Table 1 discussion: https://pdhonline.com/courses/e427/e427content.pdf
- Indexed 2020 copy, lower-confidence provenance: https://www.scribd.com/document/1018385326/ANSI-C84-1-2020

Suggested wording: “208Y/120 V and 480Y/277 V are standard nominal three-phase system voltages; the precise page citation in ANSI C84.1-2020 remains to be checked against a licensed copy.”

## R#13 — LBNL UPS report

Status: VERIFIED from the report itself.

- Report title: Uninterruptible Power Supplies (UPS).
- Authors: My Ton and Brian Fortenbury.
- Date: December 2005.
- Cover affiliations: Ecos Consulting and EPRI Solutions. Research performed under subcontract to LBNL; do not replace the named authors with LBNL alone.
- Locator: Executive Summary, Table ES1, “Characteristic Efficiency of UPS Topologies,” printed page 1.

| UPS topology | Efficiency at 25% load | At 50% | At 75% | At 100% |
|---|---:|---:|---:|---:|
| Double-conversion | 81–93% | 85–94% | 86–95% | 86–95% |

These are historical characteristic ranges, not minimum certification requirements or a statement about all modern UPS products. The separate “AVERAGE OF ALL UNITS” row is 86%, 89%, 90%, 90%; it is not the double-conversion row. The report explicitly says this average is unweighted.

Primary source: https://datacenters.lbl.gov/sites/default/files/UPS_Report_2005.pdf

## R#20 — 80 PLUS Titanium, 230V Internal Redundant

Status: VERIFIED against the program operator's category page.

| Rated output load | Required efficiency |
|---|---:|
| 10% | 90% |
| 20% | 94% |
| 50% | 96% |
| 100% | 91% |

Power-factor wording on the operator's page: “PFC > .95 at 20%.” Preserve that wording if quoting. Some secondary standards summaries express the boundary as >=0.95; do not silently replace the operator's displayed inequality when presenting an exact transcription.

Important category distinction: this is 230V Internal Redundant for data-center applications, not 230V EU Internal Non-redundant. The latter has a different full-load threshold. These are PSU thresholds, not whole-facility or UPS efficiencies.

Primary sources:
- Category and threshold summary: https://www.clearesult.com/80plus/taxonomy/term/10
- Program details: https://www.clearesult.com/80plus/program-details
- Titanium page: https://www.clearesult.com/80plus/certified-psus/titanium

## R#40 — LBNL-5763E demand-response field studies

Status: PARTIALLY VERIFIED; strategy list and event windows verified, but not every individual test's demand-saving percentage was recoverable from the accessible extraction.

Bibliography: Girish Ghatikar, Venkata Ganti, Nance Matson, and Mary Ann Piette. Demand Response Opportunities and Enabling Technologies for Data Centers: Findings from Field Studies. Lawrence Berkeley National Laboratory, August 2012, LBNL-5763E.

Primary report: https://eta-publications.lbl.gov/sites/default/files/LBNL-5763E.pdf
Alternate report version: https://www.osti.gov/servlets/purl/1174175
Author's contemporaneous presentation with a readable test-window table: https://www.etcc-ca.com/summits/2012/conference/Demand%20Response%20Track/DR%20Session%203%20-%20The%20Untapped%20Resource,%20Demand%20Response%20for%20the%20Industrial%20and%20Agricultural%20Markets/DR3%20-%20Ghatikar%20-%20Demand%20Response%20and%20Enabling%20Technologies%20for%20Data%20Centers.pdf

### Section 4.0 strategies

Report printed pages 8–15; Table 4 on p. 8:
1. Server and CRAC unit shutdown.
2. Load shifting or queuing IT jobs, with server idling.
3. Temperature set-point adjustment.
4. Shutdown and idling of IT storage clusters.
5. Cooling relative to IT-equipment load reduction.
6. Load migration between heterogeneous systems.
7. Load migration between homogeneous systems.

### Section 5.1 — LBNL Building 50B, Room 1275

The requested LBNL-hosted report locates section 5.1 on printed pp. 17–19. The OSTI version has different pagination; do not mix page numbers between versions.

| Test | Strategy | Active event window in author presentation | Elapsed duration derived from that window | Verified load-shed information |
|---|---|---|---|---|
| 1 | Server and CRAC shutdown | 2011-10-28, 08:00–17:00 | 9 hours | Report describes total power falling from 489.5 to 280.5 kW: approximately 42.7% endpoint reduction, calculated, NOT a verified baseline-adjusted average. |
| 2 | Shift/queue IT jobs; server idling | 2011-11-01, midnight–06:00 | 6 hours | Exact savings percentage unresolved. Presentation says 5% and 10% shed response thresholds were not reached. |
| 3 | Temperature set-point adjustment | 2011-11-16, 12:35–midnight | 11 hours 25 minutes | Exact savings percentage unresolved. Presentation says 5% and 10% shed response thresholds were not reached. |
| 4 | Data-center shutdown | 2011-12-02 15:40 to 2011-12-03 12:00 | 20 hours 20 minutes | Report states power fell from 555 to 280 kW, approximately 50% shed; average demand savings were 48.9% of total data-center facility demand. |

Caveats:
- The durations above are calculated from the presentation's active-event windows, not guarantees that maximum shed was sustained throughout.
- Test 1 included maintenance-related server shutdown. Do not present it as universally available non-disruptive production-load curtailment.
- A response time to a 5% or 10% threshold is not the event's final demand-saving percentage.
- An endpoint reduction is not the same as a baseline-adjusted average demand saving.
- The report's headline 25% data-center / 10–12% whole-building opportunity is not a result for every test. The report warns that the dataset is small.
- For an exact four-test baseline-adjusted percentage table, inspect section 5.1 and Appendix C, especially Tables 16–19 and the related figures. Do not turn the unresolved entries above into assumed zeros.

## New item — DOE low-voltage dry-type transformer efficiency

Status: REGULATORY TABLE VERIFIED; project-specific rating unresolved.

The screenshot says “about the size we'd use,” but supplies no kVA rating. Do not choose one on the user's behalf.

Applicable provision: 10 CFR 431.196(a)(2), for low-voltage dry-type distribution transformers manufactured on or after 2016-01-01 and before 2029-04-23. The next requirements are in (a)(3), for manufacture on or after 2029-04-23.

| Three-phase nameplate rating, kVA | Minimum efficiency, 2016 to before 2029-04-23 | Minimum efficiency, from 2029-04-23 |
|---:|---:|---:|
| 15 | 97.89% | 98.31% |
| 30 | 98.23% | 98.58% |
| 45 | 98.40% | 98.72% |
| 75 | 98.60% | 98.88% |
| 112.5 | 98.74% | 98.99% |
| 150 | 98.83% | 99.06% |
| 225 | 98.94% | 99.15% |
| 300 | 99.02% | 99.22% |
| 500 | 99.14% | 99.31% |
| 750 | 99.23% | 99.38% |
| 1000 | 99.28% | 99.42% |

All these low-voltage dry-type values are evaluated at 35% of nameplate-rated load using the DOE test method, NOT at full load. The regulation specifies linear interpolation for kVA ratings between listed ratings. Do not apply a minimum-efficiency point as a constant efficiency curve across all operating loads. Confirm the equipment falls within the regulation's covered distribution-transformer class before applying it.

Primary regulation: https://www.ecfr.gov/current/title-10/section-431.196
Readable legal text: https://www.law.cornell.edu/cfr/text/10/431.196
Official 2026 CFR PDF: https://www.govinfo.gov/content/pkg/CFR-2026-title10-vol4/pdf/CFR-2026-title10-vol4-sec431-196.pdf

## Low-priority bibliography checks — R#3, R#32, R#43, R#18

Status: TITLES/EDITIONS IDENTIFIED, but cannot certify agreement with an unseen bibliography. The screenshot groups these IDs without showing their original entries; do not assume a one-to-one mapping beyond the user's actual reference list.

| Work | Verified bibliographic identity | Caveat |
|---|---|---|
| ISO/IEC 22237-1 | ISO/IEC 22237-1:2021, Information technology — Data centre facilities and infrastructures — Part 1: General concepts; edition 1, October 2021 | Replaces withdrawn ISO/IEC TS 22237-1:2018. “TS” and the year matter. |
| ISO/IEC 30134-2 | ISO/IEC 30134-2:2026, Information technology — Data centres key performance indicators — Part 2: Power usage effectiveness (PUE); edition 2, January 2026 | Official new-edition page identifies 2016 edition and its 2018 amendment as withdrawn. A cached older catalog result still describes 2016 as published; use the explicit 2026 successor page for current status. Historical citations to 2016 are not automatically invalid. |
| ISO/IEC 30173 | ISO/IEC 30173:2023, Digital twin — Concepts and terminology; edition 1, November 2023 | This is a digital-twin concepts standard, not a data-center PUE standard. |
| Barroso book / likely OAPEN item | Luiz André Barroso, Urs Hölzle, Parthasarathy Ranganathan, The Datacenter as a Computer: Designing Warehouse-Scale Machines, Third Edition | Springer catalog identifies edition 3, copyright 2019, and eBook publication 2022-06-01; original Morgan & Claypool bibliographic records identify 2018. OAPEN indexing shows 2019. Preserve the date and DOI of the manifestation actually cited rather than conflating them. Exact OAPEN record could not be read because it returned HTTP 403. |

Evidence:
- https://www.iso.org/standard/78550.html
- https://www.iso.org/standard/72925.html
- https://www.iso.org/standard/30134-2
- https://www.iso.org/standard/63451.html
- https://www.iso.org/standard/81442.html
- ISO/IEC 30173 title preview: https://elstandard.se/documents/preview/3076501
- OAPEN candidate record: https://library.oapen.org/handle/20.500.12657/61844
- Springer book record: https://www.link.springer.com/book/10.1007/978-3-031-01761-2
- Original-edition bibliography: https://dblp.org/rec/series/synthesis/2018Barroso
- Original DOI recorded by DBLP: 10.2200/S00874ED3V01Y201809CAC046

## Remaining inputs/checks

1. Licensed ANSI C84.1-2020 copy to confirm the exact printed page and directly verify its two voltage rows.
2. Readable section 5.1 / Appendix C tables to resolve exact baseline-adjusted percentages for all LBNL tests.
3. Project transformer nameplate kVA and relevant manufacture date.
4. Original bibliography entries to check ID mapping, claimed editions, and the specific Barroso manifestation.
