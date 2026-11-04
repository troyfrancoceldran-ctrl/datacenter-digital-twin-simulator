# Data Center Simulation: Verified Reference List

As of 2026-11-04. Purpose: every constant in the simulation (3-phase feed, online double-conversion UPS, 3-phase rack PDU, IT racks, one CRAH with setpoint controller, later an ML setpoint optimizer) must cite a real source or be labelled as an assumption.

## Findings first

Every constant citing a real source will break in at least three places, and four items on the starter list were the wrong edition or status. All checks were run on 2026-11-04.

- **IEEE 1184-2006 is superseded.** The active edition is IEEE 1184-2022, published 2022-05-16.
- **IEEE 1100-2005 (Emerald Book) is not maintained.** It is Inactive-Reserved: ANSI withdrew it on 2016-08-19 and IEEE inactivated it on 2021-03-25. Cite it as historical context only.
- **NFPA 70:2023 is marked superseded** by one standards retailer. The 2026 NEC is probably current; confirm at nfpa.org, which I did not open.
- **ASHRAE Thermal Guidelines, 5th ed. was reissued.** ASHRAE's own reference card is labelled "Fifth Edition, Revised and Expanded" (2021, 2024). One retailer lists the original 5th ed. as withdrawn.
- **ISO/IEC 22237 is now a full International Standard** (Part 1 published October 2021). The 2018 TS editions are the old ones.
- **Do not cite Tier availability percentages to Uptime.** Uptime removed expected downtime per year from the Tier Standard in 2009.
- **The DeepMind "40%" is a blog claim, not a peer-reviewed result.** It is a cooling-energy figure against Google's own baseline. Do not use it as a target for the optimizer (see section 8).
- **"Digital twin" may be the wrong word.** The definitions I verified assume a physical counterpart with data flowing to the model. A simulation or surrogate model is safer, or the term must be justified.
- **Pick a grid.** ANSI C84.1 is a 60 Hz North American standard. For another grid you need IEC 60038 or EN 50160, which I did not verify.

**How links were verified.** "yes" means that exact URL returned page content during research. "yes (mirror)" means only a copy or secondary record was seen. "no" means LINK NOT VERIFIED. IEEE, IEC and ISO pages are sales pages: they confirm title, edition and status, not the standard's text. Section numbers come only from tables of contents or text I saw; anything else is tagged. Confidence tags: [Certain] hard evidence, [Likely] strong inference.

## 1. Topology and reliability standards

Use these for redundancy vocabulary and framing, not for numeric constants.

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Uptime Institute, *Data Center Site Infrastructure Tier Standard: Topology* (edition not verified) | Standard (industry body) | [Explainer](https://journal.uptimeinstitute.com/explaining-uptime-institutes-tier-classification-system/); standard PDF: LINK NOT VERIFIED | Free via a short MOU form, per Uptime | Redundancy vocabulary (N, N+1, 2N); not a source of constants | Tier I–IV definitions; section numbers for the current edition not verified | yes (explainer); no (PDF) |
| 2 | TIA, *ANSI/TIA-942-C, Telecommunications Infrastructure Standard for Data Centers* (May 2024) | Standard | [tiaonline.org](https://tiaonline.org/standard/tia-942/) | Paywalled | Covers telecom, power, cooling, architecture, fire protection, security; use only for rating/redundancy framing | Not opened | yes (abstract only) |
| 3 | ISO/IEC 22237-1:2021, *Data centre facilities and infrastructures, Part 1: General concepts*; Parts 3 (power distribution) and 4 (environmental control) are the ones relevant here | Standard | [iso.org/standard/78550](https://www.iso.org/standard/78550.html) | Paywalled | Classification by availability, security and energy efficiency; framing for reliability assumptions | Sec. 9.5 availability/reliability/resilience (p. 21); informative Annex A (p. 23) and Annex B (p. 28); Parts 3/4 edition years not verified | yes (Part 1 only) |
| 4 | CENELEC, EN 50600 series (e.g. Part 2-2 power, Part 2-3 environmental control) | Standard | LINK NOT VERIFIED | Paywalled | One Italian trade article calls EN 50600 the earlier versions of ISO/IEC 22237; skip it and cite 22237 unless targeting the EU | n/a | no |

## 2. Power distribution, 3-phase, power quality

These give facility-level limits and context. PDU phase balancing has no verified authoritative source, so treat the imbalance fraction as a labelled assumption.

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | IEEE Std 1100-2005, *Recommended Practice for Powering and Grounding Electronic Equipment* (Emerald Book); **Inactive-Reserved** | Standard | [IEEE status page](https://standards.ieee.org/ieee/1100/3055) | Paywalled | Background on power quality and grounding of IT loads; historical only | Not opened | yes (status page) |
| 6 | ANSI/NEMA C84.1-2020 (R2025), *Electric Power Systems and Equipment, Voltage Ratings (60 Hz)* | Standard | [ANSI webstore](https://webstore.ansi.org/standards/nema/ansinemac842020r2025) | Paywalled | Nominal voltages and operating tolerances for 60 Hz systems above 100 V; bounds for utility-feed voltage; US/60 Hz only | Range A/B tables [Likely, not verified] | yes (sales page) |
| 7 | IEEE Std 519-2022, *IEEE Standard for Harmonic Control in Electric Power Systems* | Standard | [IEEE Xplore](https://ieeexplore.ieee.org/document/9848440/versions); DOI 10.1109/IEEESTD.2022.9848440 (from a third-party catalogue record; resolve it yourself) | Paywalled | Harmonic limits at the point of common coupling, relevant to the UPS rectifier input; a facility-level limit, not a server constant | Current distortion limits: Tables 2–4; voltage limits: Table 1 [Likely, not verified] | yes (versions page) |
| 8 | NFPA 70, *National Electrical Code*, Article 645 (Information Technology Equipment); use the 2026 edition [Likely current] | Code | NFPA slides say free read-only access is at nfpa.org/70; page not opened | Free read-only (account required) | Room-level wiring conditions only; almost no numeric constants; cite for context or drop | Art. 645, esp. 645.4 | no |
| 9 | PDU phase balancing | n/a | No authoritative source found | n/a | Label the imbalance fraction as your own assumption | n/a | n/a |

## 3. UPS and batteries

The free UPS efficiency-vs-load source is the LBNL report (#13). The 2022 edition of IEEE 1184 is the current one, and IEEE 485 applies only to lead-acid.

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | IEC 62040-3:2021 Ed. 3.0, *Uninterruptible power systems (UPS), Part 3: Method of specifying the performance and test requirements* | Standard | [IEC webstore](https://webstore.iec.ch/publication/60140) | Paywalled | Performance and test requirements for UPS fed from AC up to 1000 V; VFI/double-conversion classification and how efficiency is specified; published 2021-04-21 | Table 5 is the UPS test schedule; classification clause number not verified | yes (sales page) |
| 11 | IEEE Std 1184-2022, *IEEE Guide for Batteries for Uninterruptible Power Supply Systems* (supersedes 1184-2006) | Standard (guide) | [IEEE page](https://standards.ieee.org/ieee/1184/6969) | Paywalled | Battery chemistry/selection context for a UPS; whether the 2022 edition covers Li-ion is not verified | Not opened | yes (status page) |
| 12 | IEEE Std 485-2020, *Recommended Practice for Sizing Lead-Acid Batteries for Stationary Applications* | Standard | [IEEE page](https://standards.ieee.org/ieee/485/6726) | Paywalled | Ride-through sizing from a DC duty cycle; lead-acid in float service only, so it does not apply if you model Li-ion | Duty-cycle method (sections not verified) | yes |
| 13 | Lawrence Berkeley National Laboratory (2005), *High Performance Buildings: Data Centers, Uninterruptible Power Supplies (UPS)*; authors not verified | Government/national-lab report | [LBNL resource page](https://datacenters.lbl.gov/resources/high-performance-buildings-data-centers) | Free | UPS efficiency vs load by topology: Table ES1 lists characteristic efficiency of delta, double-conversion, line-interactive and standby UPS at 25/50/75/100% load. Hardware is about 2005 vintage; label it that way | Table ES1; Sec. 2.1.4 (double-conversion overview); Sec. 3.1.4 (factory test results) | yes (mirror of full text) |
| 14 | Kontorinis, Zhang, Aksanli, Sampson, Homayoun, Pettis, Tullsen, Rosing (2012), "Managing Distributed UPS Energy for Effective Power Capping in Data Centers," *ISCA*, pp. 488–499 | Peer-reviewed | [Google Research page](https://research.google/pubs/pub39964/); DOI not verified | Free | Battery peak-shaving; uses per-server (distributed) UPS batteries, not a single centralized online UPS; ideas only, not parameters | Abstract; policy sections not mapped | yes |
| 15 | Grid-interactive / peak-shaving centralized UPS standard | n/a | No verified standard | n/a | Treat grid-interactive behaviour as your own design assumption | n/a | n/a |

## 4. Server power models and PSUs

No standalone source for server PSU power factor was found; use SPECpower's power-factor fields (#19) and the 80 PLUS tables (#20).

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 16 | Fan, Weber, Barroso (2007), "Power Provisioning for a Warehouse-sized Computer," *ISCA '07* | Peer-reviewed | [Google Research page](https://research.google/pubs/pub32980/); [PDF](https://www.barroso.org/publications/PowerProvisioning.pdf); ACM DOI: LINK NOT VERIFIED | Free | Server power vs CPU utilization, nameplate vs actual peak; studies up to 15,000 servers over about six months | Sec. 2 is Datacenter Power Provisioning; the power-model section and component-power table are [Likely] Sec. 3 / Table 1, not confirmed | yes |
| 17 | Barroso & Hölzle (2007), "The Case for Energy-Proportional Computing," *IEEE Computer* 40(12):33–37. DOI 10.1109/MC.2007.443 | Peer-reviewed | [Google Research page](https://research.google/pubs/pub33387/); DOI confirmed from bibliographic records | DOI paywalled; free PDF copies exist | Idle-power fraction and efficiency vs utilization | Fig. 3 (CPU share of server power, 2005 and 2007 Google servers); "Energy efficiency at varying utilization levels" section | yes (Google page); DOI via records |
| 18 | Barroso, Hölzle, Ranganathan (2018), *The Datacenter as a Computer: Designing Warehouse-Scale Machines*, 3rd ed., Morgan & Claypool. DOI 10.2200/S00874ED3V01Y201809CAC046 (Springer open-access edition: 10.1007/978-3-031-01761-2) | Book | [OAPEN record](https://library.oapen.org/handle/20.500.12657/61844) | Free (open access) | Revised discussion of data center power, cooling and uptime; context for the power chain | Chapter number not verified | yes (record); DOI via records |
| 19 | SPEC, *SPECpower_ssj2008* (benchmark and published results) | Benchmark dataset (vendor-submitted) | [Result-file fields](https://www.spec.org/osg/power/docs/SPECpower_ssj2008-Result_File_Fields.html); [fair use](https://www.spec.org/products/fairuse/spec_power/); [sample result](https://www.spec.org/power_ssj2008/results/res2022q4/power_ssj2008-20221113-01196.txt) | Free | Power at 10% load steps plus active idle, with measured power factor; vendor-tuned best cases on a Java workload; SPEC's fair-use rules limit how results may be compared, so read them before publishing | Result-file fields: Average Active Power, Average Power Factor, Active Idle (numbering differs between doc versions) | yes |
| 20 | 80 PLUS program, CLEAResult (operator) | Industry certification program | [program details](https://clearesult.com/80plus/program-details) | Free | PSU efficiency at fixed load points and PFC requirements; separate categories for redundant data center supplies; Platinum/Titanium carry a PFC requirement of 0.95 or higher at one load point; take numbers from the tables | Tables: 230V Internal Redundant; 277V/480V; 380V DC | yes |
| 21 | Wu et al. (2016), "Dynamo: Facebook's Data Center-Wide Power Management System," *ISCA 2016*. DOI 10.1109/ISCA.2016.48 | Peer-reviewed (industry) | [IEEE Xplore](https://ieeexplore.ieee.org/document/7551415); [free PDF](https://research.facebook.com/file/839762320242991/dynamo_facebook_s_data_center-wide_power_management_system.pdf) | Free PDF (Meta-hosted); IEEE copy paywalled | Fig. 1 plots measured power vs CPU utilization for two web-server generations; a sanity check for your power-vs-utilization model | Fig. 1; see also section 9 | yes |

## 5. Public workload traces

Google's PowerData2019 is the only public set here that pairs workload with real power. None of the traces is a single small room, so scaling or sampling a fleet aggregate to drive one room's IT load is an assumption you must state.

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 22 | Google, *Borg cluster traces* (ClusterData2011 v2, ClusterData2019 v3) and PowerData2019; Wilkes, "Google cluster-usage traces v3" | Dataset | [github.com/google/cluster-data](https://github.com/google/cluster-data) | Free (CC-BY; 2019 data via BigQuery) | Eight Borg cells for May 2019, plus power traces for 57 power domains; can validate the IT-load-to-power chain | PowerData2019.md; ClusterData2019.md; power_trace_documentation.pdf | yes |
| 23 | Alibaba, *cluster-trace-v2018* | Dataset | [github.com/alibaba/clusterdata](https://github.com/alibaba/clusterdata) | Free (download after a short survey) | About 4,000 machines over 8 days; machine_usage.csv gives per-machine resource usage; utilization only, no power | trace_2018.md; machine_usage.csv | yes |
| 24 | Cortez et al. (2017), "Resource Central," *SOSP '17*. DOI 10.1145/3132747.3132772 | Peer-reviewed + dataset | [github.com/Azure/AzurePublicDataset](https://github.com/Azure/AzurePublicDataset) | Free (dataset); paper via DOI | VM traces from 2017 and 2019 (about 2M and about 2.6M VMs); per-VM CPU utilization readings, no power | AzurePublicDatasetV1.md / V2.md | yes |
| 25 | Third-party derivative: "DataCenter-Traces-Datasets" (Zenodo, 2024) | Dataset (derivative, not authoritative) | [Zenodo record](https://zenodo.org/records/14564935) | Free | Alibaba 2018 machine usage and Azure v2, averaged to whole-data-center utilization at several sampling rates; convenient, but cite the originals | n/a | yes |

## 6. Thermal environment and cooling

CRAH/CRAC fan and coil performance curves are a gap: no verified authoritative source. Use manufacturer catalog data (vendor, label it) or derive from fan laws and an energy balance, and state that as an assumption.

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 26 | ASHRAE TC 9.9, *Thermal Guidelines for Data Processing Environments*, 5th ed., Revised and Expanded (2021; reissued 2024) | Guideline (industry body) | [Free reference card](https://www.ashrae.org/file%20library/technical%20resources/bookstore/supplemental%20files/therm-gdlns-5th-r-e-refcard.pdf); bookstore page: LINK NOT VERIFIED | Book paywalled; reference card free | Recommended and allowable inlet temperature/humidity envelopes for controller constraints; the 5th ed. added a lower-temperature H1 environment | Ch. 2 Environmental Guidelines for Air-Cooled Equipment (p. 30); App. A.4 recommended-limit scenarios (p. 102); App. B 2021 air-cooled thermal guidelines (p. 104) | yes (card); no (bookstore) |
| 27 | ANSI/ASHRAE Standard 90.4-2022, *Energy Standard for Data Centers* (Addendum g approved Jan 2024) | Standard | [Fact sheet](https://www.ashrae.org/file%20library/about/government%20affairs/advocacy%20toolkit/virtual%20packet/standard-90.4-2022-fact-sheet.pdf); whether a newer edition exists: not verified | Standard paywalled; fact sheet free | Defines MLC (cooling) and ELC (electrical loss) compliance metrics; ELC now requires compliance at 25/50/75/100% of ITE load including the UPS segment, a regulatory efficiency-vs-load benchmark; ASHRAE states MLC/ELC are not analogous to PUE | MLC and ELC compliance tables; scope: IT load above 10 kW and above 20 W/ft² | yes |
| 28 | Erden, Khalifa, Schmidt (2014), "A hybrid lumped capacitance-CFD model for the simulation of data center transients," *HVAC&R Research* 20(6):688–702. DOI 10.1080/10789669.2014.930280 | Peer-reviewed | DOI from an indexed record | Paywalled (T&F) | Lumped-capacitance models of servers, room enclosure, CRAHs and underfloor plenum, compared against a three-rack test cell; the structure for your room/CRAH thermal model | Not opened; sections unknown | yes (abstract via record) |
| 29 | Erden, Khalifa, Schmidt (2014), "Determination of the lumped capacitance parameters of air cooled servers through air temperature measurements," *J. Electronic Packaging* 136(3):031005. DOI: LINK NOT VERIFIED | Peer-reviewed | [Record](https://research.itu.edu.tr/en/publications/determination-of-the-lumped-capacitance-parameters-of-air-cooled-/); free PhD thesis (Syracuse, 2013): [surface.syr.edu/etd/43](https://surface.syr.edu/etd/43) | Paywalled; thesis free | A server's transient needs two parameters: thermal capacitance and conductance/time constant | n/a | yes (record) |
| 30 | Moore, Chase, Ranganathan, Sharma (2005), "Making Scheduling 'Cool': Temperature-Aware Workload Placement in Data Centers," *USENIX ATC '05*, pp. 61–75 | Peer-reviewed | [USENIX page](https://www.usenix.org/conference/2005-usenix-annual-technical-conference/making-scheduling-cool-temperature-aware-workload) | Free | Up to a factor-of-two cooling-cost reduction from placement alone; the spatial hot-spot part has little use for a one-CRAH room | Algorithms ZBD and MinHR | yes |

## 7. Efficiency metrics and energy data

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 31 | Avelar, Azevedo, French (eds.) (2012), *PUE: A Comprehensive Examination of the Metric*, The Green Grid White Paper #49 | Industry white paper | [Green Grid page](https://www.thegreengrid.org/en/resources/library-and-tools/20-PUE:-A-Comprehensive-Examination-of-the-Metric); [free LBNL-hosted copy](https://datacenters.lbl.gov/sites/default/files/WP49-PUE%20A%20Comprehensive%20Examination%20of%20the%20Metric_v6.pdf) | Free via the LBNL copy; Green Grid site needs sign-in | Supersedes The Green Grid's earlier PUE papers; how to define and measure PUE and partial PUE in your simulator | 6.2 PUE nomenclature (p. 52); 6.6 common issues (p. 56); definition sections not mapped | yes (mirror) |
| 32 | ISO/IEC 30134-2:2016 + Amd 1:2018, *Data centres, KPIs, Part 2: Power usage effectiveness (PUE)* | Standard | [ISO page](https://gnbs.isolutions.iso.org/standard/63451.html) | Paywalled | The formal PUE definition and measurement categories; reviewed and confirmed in 2021, with a revision (DIS) under development, so watch for a newer edition | Annex D covers PUE derivatives | yes (ISO mirror page) |
| 33 | Shehabi et al. (2016), *United States Data Center Energy Usage Report*, LBNL-1005775. DOI 10.2172/1372902 | Government/national-lab report | [eScholarship](https://escholarship.org/uc/item/84p772fc) | Free | National-level consumption estimates with 2014 as the base year; context, not a parameter source | 2.3.4 space-type classifications; 2.3.5 energy consumption | yes |
| 34 | Shehabi et al. (2024), *2024 United States Data Center Energy Usage Report*, LBNL-2001637. DOI 10.71468/P1WC7Q | Government/national-lab report | [eScholarship](https://escholarship.org/uc/item/32d6m0d1) | Free | Current infrastructure and cooling assumptions by data-center type; check its small-facility values against your room | Ch. 4 Data Center Infrastructure (p. 35); infrastructure electricity and water modeling (p. 39); Fig. 4.2 cooling-system distribution | yes |

## 8. ML cooling control

Only Lazic et al. is peer-reviewed. The other three are a Google white paper and two company blog posts.

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 35 | Gao (2014), "Machine Learning Applications for Data Center Optimization," Google white paper | **White paper; no evidence of peer review** | [Google Research page](https://research.google/pubs/machine-learning-applications-for-data-center-optimization/); [PDF](https://research.google.com/pubs/archive/42542.pdf) | Free | A PUE-prediction baseline for your surrogate model | Sec. 2.1 General Background; Sec. 2.2 Model Implementation | yes |
| 36 | Lazic, Boutilier, Lu, Wong, Roy, Ryu, Imwalle (2018), "Data center cooling using model-predictive control," *NeurIPS 2018*, pp. 3814–3823 | **Peer-reviewed** | [Paper PDF](https://papers.NeurIPS.cc/paper_files/paper/2018/file/059fdcd96baeb75112f09fa1dcc740cc-Paper.pdf) | Free | The closest published template for the planned optimizer: it learns a linear model of the dynamics from safe random exploration and applies MPC | Sec. 3 Data center cooling, with Fig. 1 of the cooling loop | yes |
| 37 | Evans & Gao (2016), "DeepMind AI Reduces Google Data Centre Cooling Bill by 40%" | **Blog post; not peer-reviewed** | [DeepMind blog](https://deepmind.google/blog/deepmind-ai-reduces-google-data-centre-cooling-bill-40/) | Free | Motivation only | The post itself | yes (snippet) |
| 38 | Gasparik, Gamble, Gao (2018), "Safety-first AI for autonomous data center cooling and industrial control" | **Blog post; not peer-reviewed** | [DeepMind blog](https://deepmind.google/blog/safety-first-ai-autonomous-data-centre-cooling-and-industrial-control/); [Google copy](https://blog.google/inside-google/infrastructure/safety-first-ai-autonomous-data-center-cooling-and-industrial-control/) | Free | The safety-constraint design pattern for your optimizer | The post itself | yes |

**What each source claims (exact scope)**

- **Gao 2014:** a neural network predicts PUE to a mean absolute error of 0.004 ± 0.005 (about 0.4% at a PUE of 1.1), tested and validated at Google data centers. It is a predictor, not a controller.
- **Lazic 2018:** an RL agent regulates temperatures and airflow in a large-scale data center after a few hours of exploration, with better efficiency than existing PID controllers. It uses a linear model plus MPC, not deep RL, and it controls AHU airflow and water, not a single setpoint.
- **DeepMind 2016:** a cooling-energy reduction of up to 40% at Google data centers. That is cooling energy only, "up to", against Google's baseline, and it was a recommendation system with a human implementing the actions.
- **DeepMind 2018:** the AI vets its computed actions against operator-defined safety constraints (two-layer verification). Secondary coverage says it reads thousands of sensors every five minutes, and reports a roughly 30% average saving; both appear only in secondary coverage, so check the post before citing them.
- [Likely] No peer-reviewed DeepMind paper for the 40% result was found; absence cannot be proven.

## 9. Load shedding, power capping and demand response

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 39 | Wu et al. (2016), Dynamo (same as #21) | Peer-reviewed (industry) | [IEEE Xplore](https://ieeexplore.ieee.org/document/7551415) | Free PDF (Meta) | Dynamic server power capping to use provisioned power more aggressively; capping thresholds and control-loop timing for your load-shedding logic | Design and capping sections; the reported control-cycle timing is worth reading | yes |
| 40 | Ghatikar, Ganti, Matson, Piette (2012), *Demand Response Opportunities and Enabling Technologies for Data Centers: Findings From Field Studies*, LBNL-5763E | Government/national-lab report | [LBNL PDF](https://eta-publications.lbl.gov/sites/default/files/LBNL-5763E.pdf); [OSTI](https://www.osti.gov/biblio/1174175) | Free | Field tests at four data centers; demand savings of 25% at the data center level or 10–12% at the whole building level; a source for realistic shed fractions | Sec. 4.0 Demand Response Strategies; Sec. 5.1 LBNL Building 50 field tests | yes |
| 41 | Fan, Weber, Barroso (2007) (same as #16) | Peer-reviewed | [Google Research page](https://research.google/pubs/pub32980/) | Free | Oversubscription and the headroom for capping | Abstract and provisioning sections | yes |
| 42 | Sakalkar et al. (2020), "Data Center Power Oversubscription with a Medium Voltage Power Plane and Priority-Aware Capping," *ASPLOS 2020* | Peer-reviewed | Cited in the Fan et al. retrospective; page LINK NOT VERIFIED | Unknown | Priority-aware capping policy ideas | n/a | no |

## 10. Digital twin definitions

| # | Full citation | Type | Link/DOI | Free or paywalled | Supports in my model | Section/table/page | Link verified |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 43 | ISO/IEC 30173:2023, *Digital twin, Concepts and terminology* | Standard | [iso.org/standard/81442](https://www.iso.org/standard/81442.html) | Paywalled | Terminology and concepts including life-cycle process, types, functional view and stakeholders; the best standards-body definition (28 pages) | Terms and definitions clause [Likely clause 3, not opened] | yes (sales page) |
| 44 | ISO 23247-1:2021, *Digital twin framework for manufacturing, Part 1* | Standard | [iso.org mirror](https://committee.iso.org/standard/75066.html) | Paywalled | Scoped to manufacturing, so flag this if you cite it for a data center | Sec. 5.3 requirements, starting with 5.3.1 Accuracy | yes |
| 45 | Fuller, Fan, Day, Barlow (2020), "Digital Twin: Enabling Technologies, Challenges and Open Research," *IEEE Access* 8:108952–108971. DOI 10.1109/ACCESS.2020.2998358 | Peer-reviewed (open access) | [DOI](https://doi.org/10.1109/ACCESS.2020.2998358); [arXiv](https://arxiv.org/abs/1911.01276v5) | Free | Defines a digital twin as data integration between a physical and a virtual machine in either direction; citation count not verified | Sec. II.A "What is a Digital Twin?" | yes |
| 46 | Grieves & Vickers (2017), digital twin chapter in *Transdisciplinary Perspectives on Complex Systems* (Springer) | Book chapter | LINK NOT VERIFIED | Unknown | Frequently cited origin of the term [Likely, from memory; not opened] | n/a | no |

## The 5 sources to read first

1. **Lazic et al. 2018 (#36).** The one peer-reviewed template for the future optimizer. It shows a simple linear-MPC baseline to beat and keeps expectations honest about what the DeepMind blog posts do not prove.
2. **Fan, Weber & Barroso 2007 (#16).** Anchors the server power-vs-utilization model; read it with Dynamo's Fig. 1 (#21) as a cross-check.
3. **ASHRAE Thermal Guidelines, 5th ed. Revised and Expanded (#26).** Start with the free reference card. It sets the inlet-temperature envelope that bounds any setpoint the optimizer picks.
4. **Erden, Khalifa & Schmidt 2014 (#28, plus the free thesis in #29).** A validated structure for the lumped room/CRAH thermal model, the part of the sim most likely to be criticized.
5. **Google ClusterData2019 + PowerData2019 (#22).** The only public dataset pairing workload with real power, so it can drive and validate the IT-load-to-power chain.

Next in line: the LBNL UPS report (#13) for efficiency vs load, and SPECpower (#19) for the idle-to-full power span.

## Still unsourced

PDU phase balancing, CRAH performance curves, grid-interactive UPS behaviour, a direct EN 50600 link, the ACM DOI for Fan 2007, and the DOI for #29. For each, put the constant in the code as a labelled assumption with a short rationale rather than a weak citation.
