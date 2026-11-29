# Data Center Simulation: Sizing and Operating Reference List

As of 2026-11-04. Companion to `datacenter_sim_references.md` (standards and model references). This file covers **sizing and operating values** for a software simulation (not a real facility): US 60 Hz, 480Y/277 V utility, online double-conversion UPS, floor PDU with a 480 V delta / 208Y/120 V step-down transformer, single-phase 208 V rack PDUs, Dell PowerEdge R6715 servers, one CRAH on the utility (non-UPS) path, a few racks, ASHRAE class A1.

Confidence tags: **[Certain]** = I read the value in the source during this session. **[Likely]** = inferred, derived by arithmetic, or read only on a secondary or mirror page.

## Findings first

**Contradictions and surprises against your fixed context**

1. **Your server is far more energy-proportional than the literature you'd cite.** [Certain] SPECpower result 20250729-01531 confirms 72.8 W at active idle and 374 W at the 100% target. [Likely] That is an idle-to-peak ratio of 19.5% (72.8 / 374). LBNL's 2025 Update sets a floor of 30% on idle-to-maximum power for conventional servers (§3.4.2), and Barroso & Hölzle 2007 (Fig. 2) say even an energy-efficient server of that era drew about half its peak power at idle. Do not mix literature idle fractions into a model built on this server. Use the measured curve.
2. **The benchmark was run at a 27.8 °C inlet.** [Certain] The result's temperature table shows a minimum ambient of 27.8 °C at every load level (sensor 25 mm in front of the main airflow intake), at 255 m elevation, 208 V / 60 Hz / 1-phase / 2-wire, one 800 W Titanium PSU, 192 GB RAM, Windows Server 2022. Fan power is baked into those watts at that inlet temperature. Check the ASHRAE A1 limits against the free reference card from the previous reference file; I did not re-read it this session, so I won't quote numbers.
3. **The SPECpower power analyzer sits at the PSU input.** [Certain] "Setup Description: Connected to power supply," so the watts are AC input including PSU losses. You don't need to model the PSU separately. The test used a single PSU, so if your racks use redundant PSUs (1+1), each PSU runs at about half the load and its efficiency shifts [Likely]. Decide that explicitly.
4. **The 800 W PSU runs at 47% of its rating at peak.** [Likely] 374 / 800 = 46.8%.
5. **Most UPS datasheets I found are 400 V-class, not 480 V.** [Certain] Eaton 93PM and 93PS and Schneider Galaxy VS are rated 380/400/415 V. The one US-voltage record I found is the ENERGY STAR entry for the Galaxy VM 180 kVA 480–480 V (row 21), which is much larger than a few-rack room. Efficiency and power factor values from 400 V units are proxies, so label them that way.
6. **UPS input power factor is not a constant.** [Certain] Datasheets show about 0.99 at 50–100% load but 0.92–0.95 at 25% load (rows 22–24). A constant 0.99 will overstate PF at light load.
7. **No generator plus a CRAH on the utility path is a real design constraint.** [Likely] If utility fails, the UPS carries IT load for minutes while cooling stops, so the room's thermal mass and CRAH coast-down decide how long inlet temperature stays inside limits. I found no source for fan coast-down; see group 7.
8. **42U is a convention, not an EIA-310 requirement.** [Likely] EIA-310 defines the 1.75 in (44.45 mm) rack unit, the 19 in width and the hole pattern. I found no source stating 42U is mandated. The standard itself is paywalled and I only saw secondary descriptions.
9. **The ToR switch datasheet numbers I could find conflict.** [Certain] Three reseller pages give three different typical/maximum pairs for the Cisco Nexus 93180YC-FX3 (325/600, 375/600 and 260/425 W). I could not open Cisco's own power table, so I did not use Cisco. I used the Arista 7050SX3-48YC8 datasheet instead (row 30), which I also saw only on mirrors.
10. **LBNL published a 2025 Update in June 2026 (LBNL-2001758).** [Certain] It updates the 2024 report's totals and extends to 2030. It says its methodology and facility-infrastructure assumptions are unchanged from the 2024 Report, and I did not find small-room PUE or rack kW in it. My earlier reference file called the 2024 report current; cite both.
11. **Uptime and LBNL figures are facility-wide, not small-room.** [Likely] Uptime's average rack density is a survey across respondent facilities. The best small-room source I found is the 2014 LBNL field survey (row 3).

**Gaps. These should be labelled as assumptions in code.**

- Typical servers per rack (no source; I give a derived table instead).
- Authoritative UPS loading headroom and runtime (only vendor, retailer and trade sources found).
- Maximum charge C-rate for UPS-duty batteries.
- Rack PDU resistive (I²R) losses.
- CRAH N+1 sizing rule, CRAH fan power per kW cooled, and fan coast-down time.
- Load-shed and restore thresholds on battery (only vendor defaults and a patent).
- Simulation time-step guidance.

**How verified.** "yes" = that exact URL returned content in this session. "yes (mirror)" = I saw the content on a copy or reseller page, not the original host. "no" = LINK NOT VERIFIED. Vendor, retailer and trade sources are labelled as such. No value below comes from memory unless marked [Likely] and derived.

---

## 0. Fixed-context check (the server)

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 1 | SPEC, *SPECpower_ssj2008* result power_ssj2008-20250729-01531, Dell Inc. PowerEdge R6715 (AMD EPYC 9845, 2.10 GHz); tested Jun 29, 2025, published Aug 12, 2025 | Benchmark result (vendor-submitted, SPEC-published) | [SPEC mirror at U. Miami](https://spec.cs.miami.edu/power_ssj2008/results/res2025q3/power_ssj2008-20250729-01531.html); [spec.org power report](https://spec.org/power_ssj2008/results/res2025q3/power_ssj2008-20250729-01531-power.html) | Free | [Certain] Average active power (W) at target load 100/90/80/70/60/50/40/30/20/10%: 374 / 349 / 324 / 303 / 276 / 251 / 225 / 198 / 171 / 142 W. Active idle: 72.8 W. Actual load at the 100% target: 99.6%. Overall score 36,195 ssj_ops/W. 1U, 160 cores, 1 chip, 192 GB (12 × 16 GB), 1 × 800 W Titanium PSU (Dell P/N 763VM). Minimum ambient 27.8 °C at all levels. Line: 208 V / 60 Hz / 1 phase / 2 wires. Elevation 255 m | Results table; "Power/Temperature Details" tables | yes |

---

## 1. Rack density and fill

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 2 | Uptime Institute, *Global Data Center Survey 2024*, UII Keynote Report 146M, July 2024 (authors Donnellan, Lawrence, Bizo, Judge). A 15th survey (2025) exists; I did not read it | Industry survey (proprietary) | [Uptime Intelligence page](https://intelligence.uptimeinstitute.com/resource/uptime-institute-global-data-center-survey-2024); [report PDF](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2024.GlobalDataCenterSurvey.Report.pdf) | PDF on Uptime's marketing server; whether it needs registration: not verified | [Certain] Average server rack densities are increasing but remain below 8 kW; the majority of facilities have no rack above 30 kW. [Likely, secondary press] The most common reported density band is 7–9 kW | Key findings, p. 1; rack-density figure number not located | yes (page); PDF contents beyond the TOC not read |
| 3 | Cheung, Greenberg, Mahdavi, Brown, Tschudi (2014), "Energy Efficiency in Small Server Rooms: Field Surveys and Findings," LBNL-6952E (conference paper; venue not verified) | National-lab report | [OSTI record](https://www.osti.gov/biblio/1172646); [OSTI PDF](https://www.osti.gov/servlets/purl/1172646); [eScholarship PDF](https://escholarship.org/content/qt1pr033jc/qt1pr033jc.pdf) | Free | [Certain] 30 small server spaces surveyed across eight institutions, four assessed in detail. PUE 1.5 to 2.1. 57% of US servers are in closets, rooms and localized data centers. Rack-level kW: not read | Abstract; Table 1 (survey list) | yes |
| 4 | Shehabi et al. (2024), *2024 United States Data Center Energy Usage Report*, LBNL-2001637. DOI 10.71468/P1WC7Q | National-lab report | [LBNL record](https://eta-publications.lbl.gov/bibcite/reference/36455); [PDF](https://eta-publications.lbl.gov/sites/default/files/2024-12/lbnl-2024-united-states-data-center-energy-usage-report.pdf) (URL seen on DOE's page, not opened) | Free | Small-space PUE and per-rack kW: **not read this session**. Figure list shows cooling-system distribution by space category (Fig. 4.2, p. 39) and PUE/WUE modelling (Fig. 4.3). The 2025 Update (row 24) states its facility-infrastructure assumptions are unchanged | Ch. 4 (p. 35); Fig. 4.2 (p. 39) | yes (record); PDF no |
| 5 | ANSI/EIA-310-D (1992) and later ECIA revisions, *Cabinets, Racks, Panels, and Associated Equipment* | Standard | Standard: LINK NOT VERIFIED (paywalled). Secondary description: [Wikipedia, "Rack unit"](https://en.wikipedia.org/wiki/Rack_unit) | Paywalled (standard) | [Likely, secondary] 1U = 1.75 in = 44.45 mm; 19 in mounting width; hole pattern 0.5 / 0.625 / 0.625 in repeating every 1.75 in. Derived: 42U × 1.75 in = 73.5 in (1,866.9 mm) of mounting height | Not read | standard: no; secondary: yes |
| 6 | Typical servers per rack | none | No source found | n/a | **Assumption.** Derived table, from row 1 only [Likely, arithmetic]: a fully populated 42-server rack of R6715 draws 3.06 kW at idle, 5.96 kW at the 10% level, 7.18 kW at 20%, 10.54 kW at 50% and 15.71 kW at 100%. Real racks also hold switches and PDUs, so label any fill count as an assumption | n/a | n/a |

---

## 2. UPS sizing practice (headroom, redundancy, runtime)

No standard or government source found for the "80%" rule or for runtime. Everything below is vendor, retailer or trade material, and the numbers agree only loosely. Treat them as assumptions with citations, not authorities.

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 7 | Schneider Electric, FAQ FAQ000268376, UPS sizing | **vendor** | [se.com FAQ](https://www.se.com/ca/en/faqs/FAQ000268376/) | Free | [Certain] Size so the connected load is preferably around 80% of the UPS's maximum capacity. Operating near maximum reduces efficiency, raises heat and shortens battery runtime | FAQ body | yes |
| 8 | Electrical Trader, "Data Center UPS Sizing: 5 Planning Steps" | **vendor/retailer blog** | [electricaltrader.com](https://electricaltrader.com/blogs/news/data-center-ups-sizing-planning-steps) | Free | [Certain] Common UPS loading target 70–80% in normal use; many US data centers target 5–15 minutes of full-load runtime with generator backup; N = capacity equals load, N+1 = one extra full-rated module | Steps 4–5 | yes |
| 9 | Legrand, "Why Proper UPS Sizing Is Crucial For Data Center Applications" | **vendor** | [legrand.com](https://www.legrand.com/datacenter/be-en/news/why-proper-ups-sizing-is-crucial-for-data-center-applications) | Free | [Certain] Most data centers aim for about 5 to 10 minutes of backup; 30 minutes or more is possible. Size the battery on the actual load in watts at maximum load | Battery autonomy section | yes |
| 10 | FacilitiesNet, UPS selection interview with S. Smith (Arvest Bank Operations) | **trade press (single practitioner)** | [facilitiesnet.com](https://facilitiesnet.com/powercommunication/article.aspx?id=16085) | Free | [Certain] For a data center with a generator, he usually specifies 10 minutes at 100% load | Interview text | yes |
| 11 | gse.kz, "UPS Sizing for Server Rooms and Data Centers" (Sep 12, 2025) | **retailer blog** | [gse.kz](https://gse.kz/en/blog/ups-sizing-server-room-data-center-power-runtime) | Free | [Certain] Server room: 5–15 minutes to ride through and shut down cleanly; 30–60 minutes when waiting for switchover, staff or unstable mains | Runtime section | yes |
| 12 | Uptime Institute Tier explainer and ISO/IEC 22237-1:2021 (N / N+1 / 2N vocabulary) | Industry body / standard | [Uptime explainer](https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/); [ISO page](https://www.iso.org/standard/78550.html) | Explainer free; ISO paywalled | Definitions only, no loading or runtime values | See the previous reference file, rows 1 and 3 | verified earlier in this conversation; not re-opened |

For "no generator": row 11 is the only source, and it's a retailer blog. [Likely] The NEC 125%-continuous-load rule concerns branch-circuit and feeder sizing, not UPS sizing. A retail page claimed otherwise and I could not confirm it.

---

## 3. UPS batteries

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 13 | Emms (Kohler Uninterruptible Power), "Battery technology in UPS systems: VRLA v Li-ion," *CIBSE Journal* | trade journal, vendor-authored | [cibsejournal.com](https://www.cibsejournal.com/technical/battery-technology-vrla-or-li-ion-batteries/) | Free | [Certain] C-rate: 1C discharges the battery in one hour; a two-hour discharge is 0.5C and a 30-minute discharge is 2C. Li-ion discharges more efficiently than VRLA at high C-rates (Fig. 1, numeric values not extracted); short autonomies need higher-rate Li-ion cells. [Likely, derived] A 10-minute full-load autonomy is about 6C average (60 / 10); 5 min = 12C; 15 min = 4C | Fig. 1; Tables 1–2 | yes |
| 14 | Legrand, "UPS Batteries Explained: How to Select Between VRLA and Lithium-Ion" (Sep 30, 2025) | **vendor** | [legrand.com](https://www.legrand.com/datacenter/fr-en/news/ups-batteries-explained-how-to-select-between-vrla-and-lithium-ion-for-your-application) | Free | [Certain] Li-ion round-trip efficiency "typically 5–10% better than VRLA" (relative, no baseline stated). Design life: VRLA 5–7 years, Li-ion 10–15 years. VRLA life can fall about 50% for every 10 °C above the 20–25 °C range | Comparison table | yes |
| 15 | Tech Briefs, "VRLA vs. Li-ion batteries" feature | trade press | [techbriefs.com](https://www.techbriefs.com/component/content/article/tb/pub/features/technology-leaders/40777) | Free | [Certain] A VRLA battery should not be discharged below 50% of capacity; a Li-ion battery can be discharged down to 15% of capacity. VRLA typically 200–300 cycles vs Li-ion 500–1,500 (generic, not UPS-duty specific) | Section "VRLA vs. Li-ion" | yes |
| 16 | Schneider Electric, White Paper #229, "Battery Technology for Data Centers: VRLA vs. Li-ion" | **vendor white paper** | White paper: LINK NOT VERIFIED. Trade-press summary: [electricalreview.co.uk](https://electricalreview.co.uk/?p=57045) | Free (per the press item) | [Certain, from the press item only] Li-ion about four times less self-discharge and four times or more faster charging | Not read | press item yes; WP no |
| 17 | Mongird et al. (Dec 2020), *2020 Grid Energy Storage Technology Cost and Performance Assessment*, PNNL (Energy Storage Grand Challenge) | National-lab report | [PNNL database](https://www.pnnl.gov/esgc-cost-performance); [report PDF mirror](https://www.esmap.org/sites/default/files/resources-document/final-esgc-cost-performance-report-12-11-2020_0.pdf) | Free | Round-trip efficiency and depth of discharge for LFP, NMC and lead-acid at grid scale: **values not read**. Grid-scale, multi-hour duty, not UPS discharge at 5–15 minutes | Per-technology RTE / DoD tables | yes (pages); values unread |
| 18 | Maximum charge C-rate for UPS-duty batteries | none | No source found | n/a | **Assumption.** Take the charger rating from the datasheet of the UPS you model | n/a | n/a |

---

## 4. Input power factor (and efficiency) of double-conversion UPS

Datasheet values are vendor-declared. IEC 62040-3:2021 (previous file, row 10) defines test methods; I did not find a PF value in anything I could read.

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 19 | Eaton, *93PS UPS 8–10 kW Technical Specification*, rev001 | **vendor** | [eaton.com PDF](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/eaton-93ps-ups/eaton-93ps-8-10-kw-technical-specification-rev001-en.pdf) | Free | [Certain] Input power factor, double conversion at 100/75/50/25% load: 0.99 / 0.99 / 0.98 / 0.92 (first rating column) and 0.99 / 0.99 / 0.99 / 0.95 (second). [Likely] The columns map to 8 kW and 10 kW. Efficiency in double conversion: 96.0 / 95.9 / 95.2 / 92.5% and 96.1 / 96.0 / 95.8 / 93.6%. 400 V class | §5.2.2 d (input power factor) | yes |
| 20 | Eaton, *93PM UPS 30–50 kW Datasheet* | **vendor** | [ampheo mirror](https://resources.ampheo.com/static/datasheets/eaton/p-105000017-002.pdf) | Free | [Certain] Input power factor 0.99; input current THD < 3%; rated voltage 220/380, 230/400, 240/415 V 50/60 Hz; 30 kW unit with internal battery 20 min full-load runtime | Datasheet specification table | yes (mirror) |
| 21 | U.S. EPA, ENERGY STAR Certified UPS record: Schneider Electric Galaxy VM 180 kVA UPS Parallel 480–480 V (ENERGY STAR Unique ID 2333989) | Government program record (manufacturer-declared data) | [product page](https://www.energystar.gov/productfinder/product/certified-uninterruptible-power-supplies/details/2333989); [export PDF](https://www.energystar.gov/productfinder/product/certified-uninterruptible-power-supplies/details/2333989/export/pdf) | Free | [Certain] Efficiency at 25 / 50 / 75 / 100% load, minimum configuration, lowest-dependency (ac): 95.6 / 96.4 / 96.6 / 96.4%; weighted efficiency 96.2% (lowest dependency). [Likely] "Lowest dependency" is the VFI double-conversion mode. Input power factor: field exists, value not extracted. A US 480 V unit but far above few-rack scale | Specifications list | yes |
| 22 | Eaton, *93PM UPS 100–400 kW Technical Specification* | **vendor** | [eaton.com PDF](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/eaton-93pm-ups/eaton-93pm-ups-100-400-kw-technical-specification-en.pdf) | Free | [Certain] 100 kW unit, double-conversion efficiency at 100 / 75 / 50 / 25% rated linear load: 96.3 / 96.4 / 96.3 / 95.0%. Classification VFI-SS-111 | Efficiency table | yes |
| 23 | Schneider Electric, Galaxy VS UPS 100 kW 400 V (GVSUPS100K0B5HS), UK DESNZ/BEIS Energy Technology List record | Government-run list of vendor-declared data | [etl.beis.gov.uk](https://etl.beis.gov.uk/product-search/product/85529) | Free | [Certain] Efficiency at 25% load 96.1%. Input power factor 0.95 at 25% load and 0.99 at 50, 75 and 100%. Least efficient normal mode: VFI. 400 V class | Product record | yes |
| 24 | Eaton, *93PS UPS 8–40 kW Technical Specification*, rev014 | **vendor** | [eaton.com PDF](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/eaton-93ps-ups/eaton-93ps-ups-8-40-kw-technical-specification-rev014-en.pdf) | Free | [Certain] Double-conversion efficiency at 100 / 75 / 50 / 25% load: 20 kW unit 95.8 / 96.1 / 96.1 / 95.2%; 40 kW unit 95.7 / 96.1 / 96.2 / 95.5%. 400 V class | §5.2.2 d; efficiency table | yes |

---

## 5. Rack PDU efficiency and losses

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 25 | Schneider Electric (APC), FAQ FA156173, "Power Consumption of APC Rack PDU / ATS Products" | **vendor** | [se.com FAQ](https://www.se.com/us/en/faqs/FA156173) | Free | [Certain] Fixed self-consumption only. Metered models about 5 W total; switched AP79XX about 5 W idle plus about 1 W per "on" outlet; switched AP89XX/APDU99XX 5 W plus 0.5 W per outlet; switched with metering by outlet AP86XX 18 W plus 0.25 W per outlet; NetShelter Advanced switched about 6 W plus 0.3 W (C13) or 0.5 W (C19) per outlet. The FAQ says these exclude resistive losses | FAQ table and note | yes |
| 26 | Vertiv, *MPH2 Managed Rack PDU Data Sheet* (R06/16) | **vendor (marketing figure)** | [vertiv.com PDF](https://www.vertiv.com/globalassets/products/critical-power/power-distribution/mph2-managed-rack-pdu-data-sheet.pdf) | Free | [Certain] Typical 24-outlet switched rack PDU consumption 23 W vs 7.5 W for the MPH2 | "MPH2 Savings" panel | yes |
| 27 | Rack PDU resistive (I²R) losses, switched vs metered efficiency as a percentage | none | No source found | n/a | **Assumption.** Either derive from conductor resistance and current, or set to zero and say so | n/a | n/a |

---

## 6. Top-of-rack switch power

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 28 | Arista Networks, *7050X3 Series Datasheet*, "Technical Specifications" table | **vendor** | Official URL appears only on a reseller page: `arista.com/assets/data/pdf/Datasheets/7050X3-Datasheet.pdf` (LINK NOT VERIFIED). Page 9 of 15 seen on [alldatasheet.pl](https://www.alldatasheet.pl/html-pdf/2021826/ARISTA/PWR-501AC-R/2351/9/PWR-501AC-R.html) | Free | [Certain] 7050SX3-48YC8 (48 × 25G SFP + 8 × 100G QSFP): typical / maximum power **124 W / 301 W**. Footnote: typical is measured at 25 °C ambient with 50% load on all ports and excludes transceivers. The 7050SX3-48YC12 row reads 170 W / 325 W | "Typical/Max Power" row | yes (mirror); arista.com: no |
| 29 | Terabit Systems, comparison of 7050SX3-48YC12-F and 7050SX3-48YC8-F | **reseller** | [terabitsystems.com](https://terabitsystems.com/blog/choose-more-power-without-price-tag-comparing-7050sx3-48yc12-f-vs-7050sx3-48yc8-f) | Free | [Certain] Corroborates 124 W / 301 W (48YC8) and 170 W / 325 W (48YC12) | Comparison table | yes |
| 30 | Cisco Nexus 93180YC-FX3, reseller listings | **reseller (conflicting)** | [network-switch.com](https://network-switch.com/products/network-switch-cisco-data-center-switches-nexus9300-93180yc-48xsfp28-25g-6xqsfp28-ports-100g-ethernet); [layer23-switch.com](https://www.layer23-switch.com/n9k-c93180yc-fx3-datasheet.pdf) | Free | [Certain] Typical/max listed as 325 / 600 W, 375 / 600 W and 260 / 425 W on different pages. **Do not cite.** Cisco's own data sheet TOC exists but I could not open its power table: LINK NOT VERIFIED | n/a | no |

I found no ToR switch power-vs-load curve. The Arista "typical" is a 50%-port-load figure only. The Barroso & Hölzle 2007 paper says networking switches had about a 15% dynamic power range (§ "Wide dynamic power range"), which supports modelling the switch as near-constant power [Certain, 2007-era].

---

## 7. CRAH sizing, airflow, ΔT, fan power, coast-down, residual cooling

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 31 | Upsite Technologies, "How Rack Density and Delta T Impact Your Airflow Management Strategy" (Mar 12, 2014) | **vendor blog** | [upsite.com](https://www.upsite.com/blog/rack-density-delta-t-impact-airflow-management-strategy/) | Free | [Certain] Q (W) = 0.318 × CFM × ΔT (°F). Required airflow to cool 1 kW: 157 CFM at ΔT 20 °F, 125 CFM at 25 °F, 105 CFM at 30 °F. Designers are raising IT ΔT to cut server fan power | "Reference" and CFM equations | yes |
| 32 | Upsite Technologies, "4 Things to Consider When Implementing an Airflow Management Strategy" | **vendor blog** | [upsite.com](https://upsite.com/?p=21653) | Free | [Certain] CFM = 3.16 × W / ΔT (°F). About 158 CFM/kW at ΔT 20 °F and about 90 CFM/kW at 35 °F. Older IT equipment often about 20 °F ΔT; modern high-density equipment around 35 °F | Airflow equation section | yes |
| 33 | Neudorfer, "Understanding the Physics of Airflow in High Density Environments," Data Center Frontier (sponsored report series) | **trade / sponsored** | [datacenterfrontier.com](https://www.datacenterfrontier.com/special-reports/article/11427261/understanding-the-physics-of-airflow-in-high-density-environments) | Free | [Certain] 158 CFM at ΔT 20 °F transfers one kilowatt; 316 CFM at 10 °F. ΔT may vary from 10 °F to 40 °F in normal operation as IT fans respond to inlet temperature and load. Traditional cooling units are designed around about a 20 °F air-side ΔT | Table 2 and "Understanding ITE Dynamic Delta-T" | yes |
| 34 | U.S. DOE Advanced Manufacturing Office, *Motor Systems Tip Sheet #11* | Government tip sheet | [energy.gov PDF](https://www.energy.gov/sites/prod/files/2014/04/f15/motor_tip_sheet11.pdf) | Free | [Certain] Fan affinity laws: hp2 = hp1 × (RPM2/RPM1)³ = hp1 × (Flow2/Flow1)³. At 50% of rated airflow the fan needs only 1/8 of full-load power (ideal). The tip sheet notes real motor and drive efficiencies reduce the saving | Affinity-law equation and example | yes |
| 35 | ORNL / DOE Better Plants, *Fan Virtual INPLT Training, Session 3* | Government training deck | [bptraining.ornl.gov](https://bptraining.ornl.gov/wp-content/uploads/2021/07/FanVINPLT-Session-3.pdf) | Free | [Certain] Speed change: flow ∝ speed, pressure ∝ speed², power ∝ speed³ | "Key Points" slide | yes |
| 36 | Erden, H. S. (2013), *Experimental and Analytical Investigation of the Transient Thermal Response of Air Cooled Data Centers*, PhD dissertation, Syracuse University | Dissertation (peer-reviewed via committee) | [SURFACE](https://surface.syr.edu/etd/43); [CORE PDF](https://core.ac.uk/download/215697210.pdf) | Free | [Certain] Characterizes the transient response of the CRAH units and builds lumped-capacitance models including room air, room and plenum building materials and CRAHs; the hybrid model predicts server inlet temperatures within the ±1 °C experimental uncertainty. Closest source I found for residual cooling from coil thermal mass. Numeric CRAH time constants: not extracted | Ch. 3: Experiment 3 "Sudden Change in CRAH Air Flow Rate" (p. 51); Experiments 4a–c (p. 55) | yes |
| 37 | CRAH N+1 sizing rule vs IT load; CRAH fan power per kW cooled; fan coast-down time after power loss | none | No source found | n/a | **Assumptions.** I did not find a source for any of the three. The Upsite claim that *server* fans consume as much as 30% of server power concerns server fans, not CRAH fans, and I did not use it | n/a | n/a |

---

## 8. Air properties for the heat balance

I did not open ASHRAE Handbook—Fundamentals or the NIST WebBook (neither is free). The three free secondary sources below agree with each other.

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 38 | Engineering ToolBox, "Air Properties: Density, Viscosity, Heat Capacity, Thermal Conductivity" | Reference website | [engineeringtoolbox.com](https://engineeringtoolbox.com/air-properties-d_156.html) | Free | [Certain] Density 1.205 kg/m³ at 20 °C (1 atm); specific heat cp 1.006 kJ/kg·K at 0 °C, 1 bar; density 1.208 kg/m³ at 60 °F, 1 atm | Property list and example | yes |
| 39 | Universidad de los Andes (ULA), course tables, "Propiedades" (air at 1 atm) | University course notes | [ula.ve PDF](https://webdelprofesor.ula.ve/ingenieria/franz/index.html/TC/Propiedades.pdf) | Free | [Certain] Density (kg/m³) and cp (kJ/kg·K): 15 °C 1.225, 1.007; 20 °C 1.204, 1.007; 25 °C 1.184, 1.007; 30 °C 1.164, 1.007 | Table of air properties | yes |
| 40 | CEC (India) e-learning module, "Properties of dry air" | Educational module | [cec.nic.in PDF](https://cec.nic.in/webpath/curriculum/Module/FDTECH/Paper13/17/downloads/script.pdf) | Free | [Certain] Specific heat of dry air 0.997 to 1.022 kJ/kg·K over −40 to 60 °C; 1.005 kJ/kg·K is a common average. ISA sea-level density about 1.225 kg/m³ | §1.1, §1.3 | yes |

[Likely, derived] Using ρ = 1.204 kg/m³ and cp = 1.007 kJ/kg·K (20 °C): V̇ per kW = 1 / (ρ·cp·ΔT). That gives about 157 CFM/kW at ΔT = 11.1 K (20 °F), about 126 CFM/kW at 13.9 K (25 °F) and about 90 CFM/kW at 19.4 K (35 °F). These match rows 31 and 32, so the vendor rule of thumb is just this formula. Use the formula in code and cite rows 38–39.

---

## 9. Server utilisation profiles

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 41 | Barroso & Hölzle (2007), "The Case for Energy-Proportional Computing," *IEEE Computer* 40(12):33–37. DOI 10.1109/MC.2007.443 | Peer-reviewed | [free PDF copy (Princeton course)](https://www.cs.princeton.edu/courses/archive/spring13/cos598C/Barroso07_EnergyProp-clean.pdf) | Free copy | [Certain] Fig. 1: CPU utilization of more than 5,000 servers over six months; servers operate most of the time at 10–50% of maximum utilization, are rarely idle and seldom near maximum. Fig. 2: a typical energy-efficient server of the time drew about half its peak power at idle; the "typical operating region" is about 20–30% utilization | Fig. 1 (p. 34); Fig. 2 (p. 35) | yes |
| 42 | Smith et al. (June 2026), *United States Data Center Energy Usage Report: 2025 Update*, LBNL-2001758. DOI 10.71468/P1RP4F | National-lab report | [eScholarship](https://escholarship.org/uc/item/33m6w3x0); [PDF](https://escholarship.org/content/qt33m6w3x0/qt33m6w3x0.pdf); [DOE copy](https://www.energy.gov/documents/united-states-data-center-energy-usage-report-2025-update) | Free (CC BY 4.0) | [Certain] Conventional-server utilization is unchanged from the 2024 Report and varies by space type; enterprise-data-center conventional-server utilization is described as rising gradually from 10% in 2014 to 20% in 2030. Average server power = idle + utilization × (max − idle) (Appendix 2, §2.2.1). Idle-to-max floor of 30% for conventional servers (§3.4.2). Aggregate PUE 1.55 (2018) to 1.45 (2024) | §3.4.2, §3.4.3, Appendix 2 | yes |
| 43 | Google *cluster-data* (ClusterData2019, PowerData2019), Alibaba *cluster-trace-v2018*, Microsoft *AzurePublicDataset* | Datasets | See the previous reference file, rows 22–24 | Free | Raw time series for building a diurnal profile. **No sourced numeric diurnal profile found.** I did not re-open these this session or derive a profile | n/a | verified earlier in this conversation; not re-opened |

---

## 10. Load shedding and restore thresholds on battery

No standard, government or peer-reviewed source found for specific shed/restore thresholds.

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 44 | Schneider Electric (APC) Community forum posts on PowerChute low-battery and load-shedding settings | **vendor community forum** | [low-battery thread](https://community.se.com/t5/APC-UPS-Data-Center-Enterprise/Configuring-PC-Network-Shutdown-w-AP9630-intelligently/td-p/347007) | Free | [Certain, user/vendor-staff posts] PowerChute by default triggers shutdown when low-battery signaling is reached, which is 2 minutes of runtime on most UPSs. The poster says that typically isn't enough for servers to shut down gracefully. Load-shed thresholds are user-configurable | Replies in thread | yes |
| 45 | US Patent 7,451,336, "Automated load shedding of powered devices in a computer complex in the event of utility interruption" | Patent | [USPTO PDF](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7451336) | Free | [Certain] Describes load-shed categories chosen from remaining UPS battery runtime and ambient temperature; the worked example uses 86 minutes of battery capacity remaining. A design pattern, not a recommended threshold | Description of load-shed master table | yes |
| 46 | Shed/restore percentages or minutes for a simulation | none | No source found | n/a | **Assumption.** Parameterize and label (shed non-critical load at X minutes remaining; restore at Y% state of charge) | n/a | n/a |

---

## 11. Distribution transformer efficiency (10 CFR 431.196)

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 47 | 10 CFR § 431.196, *Energy conservation standards and their effective dates*, para. (a) Low-Voltage Dry-Type Distribution Transformers | US federal regulation (DOE) | [Cornell LII](https://www.law.cornell.edu/cfr/text/10/431.196); DOE program page [energy.gov / EERE](https://www1.eere.energy.gov/buildings/appliance_standards/product.aspx/productid/66) | Free | [Certain] **Current table** ("Table 2 to Paragraph (a)(1)"), three-phase minimum efficiency: 15 kVA 97.89%; 30 kVA 98.23%; 45 kVA 98.40%; 75 kVA 98.60%; 112.5 kVA 98.74%. Effective for units manufactured on or after January 1, 2016 (stated on a Schneider Electric reference page, row 48). **Next table** ("Table 3 to Paragraph (a)(3)"): 15 kVA 98.31%; 30 kVA 98.58%; 45 kVA 98.72%; 75 kVA 98.88% | Table 2 para. (a)(1); Table 3 para. (a)(3) | yes (LII text); eCFR not opened |
| 48 | Schneider Electric, *Energy Conservation Standards for Low-Voltage Dry-Type Distribution Transformers* (catalog reference page) | **vendor** | [productinfo.se.com](https://productinfo.se.com/nadigest/5c51d645347bdf0001f1f280/Master/17714_MAIN%20(bookmap)_0000061044.xml/$/_17714002_50673) | Free | [Certain] Restates 10 CFR 431.196: low-voltage dry-type means input voltage 600 V or less and air-cooled, and the 2016 table applies to units manufactured on or after January 1, 2016. A 480 V primary is within scope | Reference text | yes |
| 49 | Rex Power Magnetics, DOE 2016 vs 2029 low-voltage dry-type standards comparison | **vendor** | [rexpowermagnetics.com](https://www.rexpowermagnetics.com/?p=5717) | Free | [Certain] Three-phase LVDT: 2016 standard 97.89 / 98.23 / 98.40% and 2029 standard 98.31 / 98.58 / 98.72% at 15 / 30 / 45 kVA. DOE adopted levels equal to a 20% reduction in allowable losses for three-phase units relative to 2016. **The 2029 compliance date comes from this vendor page; confirm in the CFR text** [Likely] | Comparison table | yes |

Not verified: the load point at which DOE efficiency is tested (I believe it is a stated fraction of nameplate load, but check 10 CFR 431.193). The efficiency values are **minimums at that reference load**, not at your simulated load. If your transformer is lightly loaded, you need a no-load + load loss split, which these sources don't give. Label that as an assumption.

---

## 12. Simulation time step for lumped thermal models

| # | Full citation | Type | Link/DOI | Free or paywalled | Exact value(s) | Section/table/page | Verified |
|---|---|---|---|---|---|---|---|
| 50 | Erden, Khalifa, Schmidt (2014), "A hybrid lumped capacitance-CFD model for the simulation of data center transients," *HVAC&R Research* 20(6):688–702. DOI 10.1080/10789669.2014.930280 | Peer-reviewed | [ITU record](https://research.itu.edu.tr/en/publications/a-hybrid-lumped-capacitance-cfd-model-for-the-simulation-of-data-/) | Paywalled (T&F) | [Certain] Models servers, room enclosure, CRAHs and underfloor plenum as lumped thermal masses, compared against a three-rack data-center test cell. No explicit time-step recommendation in the abstract | Not opened | yes (abstract) |
| 51 | Erden, Khalifa, Schmidt (2014), "Determination of the lumped capacitance parameters of air cooled servers through air temperature measurements," *J. Electronic Packaging* 136(3):031005. DOI: LINK NOT VERIFIED | Peer-reviewed | [ITU record](https://research.itu.edu.tr/en/publications/determination-of-the-lumped-capacitance-parameters-of-air-cooled-/) | Paywalled | [Certain] A server's transient needs two parameters, thermal capacitance and thermal conductance/time constant; validated with server shut-down and inlet-temperature ramp tests | Abstract | yes (record) |
| 52 | Demetriou, Erden, Khalifa, Schmidt (2014), "Development of an IT equipment lumped capacitance parameter database for transient data center simulations," *ITherm 2014*, pp. 1330–1337. DOI 10.1109/ITHERM.2014.6892434 | Peer-reviewed | [ITU record](https://research.itu.edu.tr/en/publications/development-of-an-it-equipment-lumped-capacitance-parameter-datab/) | Paywalled (IEEE) | [Certain] Proposes a database of server time constants and heat-transfer effectiveness classified by mass density and operating airflow. Numeric values: not read | Abstract | yes (record) |
| 54 | Rasmussen & Torell, "Data Center Projects: Establishing a Floor Plan," Schneider Electric (APC) White Paper 144 | Vendor white paper | [PDF](http://viewer.media.bitpipe.com/979246117_954/1182534831_761/WP-144.pdf) | Free | [Certain] "the number of IT rack locations possible can be estimated by dividing the room area by 28 sq ft / rack (2.6 sq meters / rack)"; footnote cites APC WP 120; "can vary greatly" | Quoted line read 2026-11-28; page and date not captured | yes (`ROOM_AREA_PER_RACK_M2`) |
| 55 | DiMinico, "TIA-942 Datacenter Infrastructure Standard," IEEE 802.3 HSSG, Nov 2006 (summary of ANSI/TIA-942) | Standards-body presentation (secondary) | [PDF](https://www.ieee802.org/3/hssg/public/nov06/diminico_01_1106.pdf) | Free; TIA-942 itself paid | [Certain] Under "Computer Room & Entrance Room Requirements": "Min clear height of 2.6m/8.5 ft" | Quoted slide read 2026-11-28 | yes (`ROOM_CEILING_HEIGHT_M`) |
| 56 | Erden, "Experimental and Analytical Investigation of the Transient Thermal Response of Air Cooled Data Centers," PhD thesis, Syracuse University, 2013 | PhD thesis | [PDF](https://surface.syr.edu/record/8177/files/Erden_syr_0659E_10633.pdf) | Free | [Certain] Table 5-2: simulated-server time constants 729-930 s (12 units) and "Thermal Capacitance, Cs (J/K) 95,000", called an "assumption based on material properties"; Table 3-2: simulated servers ~3.7 kW, ~660-790 CFM, four per rack | Pages 1-120 queried 2026-11-29; Ch. 4.4 derivation not read | yes (`ERDEN_*`, `SERVER_*`) |
| 57 | Eaton, "Battery Health Monitoring System," technical data sheet | Vendor data sheet | [PDF](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/technical-data-sheet-battery-health-monitoring-system.pdf) | Free | [Certain] String sensor 1DCEM, Hall effect, ratings 50/100/200/300/400/500 A, "Accuracy +/- 1% of full-scale"; 2 V block voltage sensor "Relative Accuracy 0.1% of Full Scale Value". No noise or resolution figure | Quoted lines read 2026-11-29 | yes (`BATT_MONITOR_*`) |
| 58 | Van Geet & Sickinger (NREL), "Best Practices Guide for Energy-Efficient Data Center Design," U.S. DOE FEMP, revised July 2024 | Government guide | [PDF](https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf) | Free | [Certain] "Increase supply air temperature to keep the most demanding intake air temperature as close to 80°F as possible. Leaving room for error, a setpoint of 77°F to 79°F may be the most practical approach." | Quoted lines read 2026-11-28 | yes (`COOLING_TARGET_INLET_C`) |
| 53 | Time-step rule relative to thermal time constants | none | No source found | n/a | **Assumption.** Choose Δt well below the smallest modelled time constant and verify by halving Δt and checking the result is unchanged. This is my suggestion, not a sourced rule | n/a | n/a |

---

## What to label as assumptions in code

| Parameter | Status |
|---|---|
| Servers per rack | assumption (derived table in row 6) |
| UPS loading headroom (about 80%) | vendor/trade-sourced, label as assumption with citations |
| UPS runtime with no generator | assumption (retailer/trade only) |
| Battery max charge C-rate | assumption |
| Battery round-trip efficiency and usable DoD | vendor/trade only; PNNL values not read |
| UPS input PF vs load | datasheet-sourced, 400 V-class proxies (rows 19–24) |
| Rack PDU resistive losses | assumption |
| CRAH N+1 sizing, fan kW per kW cooled, coast-down | assumption |
| Load-shed and restore thresholds | assumption |
| Transformer no-load/load loss split and loading point | assumption |
| Simulation time step | assumption |

Sourced and usable now: the SPECpower curve (row 1), ΔT / airflow relationship (rows 31–33 and the derivation in section 8), fan affinity laws (rows 34–35), air properties (rows 38–40), transformer minimum efficiency (row 47), ToR switch power (row 28), rack PDU fixed consumption (row 25).
