# Data-center simulation: NMC UPS battery and one-state EKF references

Research date: 2026-11-04. Scope: software simulation only; not a hardware design or a claim that the simulated battery is an approved UPS battery.

## Findings first

- [Certain] Your one-state model has an exact precedent: Plett (2004), Part 3, Table 2, p. 279, calls coulomb counting plus `OCV(z) − R i` the “Simple model.” It is not necessary to change the fixed estimator architecture. However, the same paper reports poorer uncertainty calibration for simpler models when unmodeled dynamics matter (pp. 281–282).
- [Certain] CALCE provides a particularly close match: Samsung INR18650-20R, NMC/graphite, 2 Ah, with 25 °C low-current and incremental-OCV download entries. Important qualification: its webpage appears to interchange the procedural descriptions under the two headings. Select the actual experiment by inspecting its current/rest trace, not solely its heading.
- [Certain] CALCE says “open access” and requests citation of associated papers, but I found no explicit dataset redistribution licence on the opened landing page. Public availability is not evidence of a permissive licence. This remains a public-repository limitation.
- [Certain] An actual vendor example fits the fixed AC context: Eaton's 2025 93PM Gen 2/Samsung Gen 3 manual includes 480 V, 20/30/40 kW configurations and a 128S cabinet with 16 battery modules. The source does not establish that the cabinet uses the CALCE cell. Do not merge those identities.
- [Certain] Vendor battery voltage limits differ by document/generation: the older Samsung cabinet guide specification gives 380 V end-of-discharge for 128S, while the Gen 3 system manual's indexed text gives 401 V. Do not combine them into a single certified operating range.
- [Certain] The 20R's ≤18 mΩ specification is AC impedance at 1 kHz after standard charge, not a measured DC ohmic-resistance-versus-SoC curve. Calling it DC resistance would be an unsupported substitution.
- [Certain, derived] Your load and duration require approximately 3.33 kWh delivered to IT equipment: 20 kW × 10/60 h. This is not the required battery nameplate energy; inverter losses, SoC reserve, battery losses and aging margin remain separate assumptions.
- [Likely, mathematical inference from the fixed model] A constant current bias cannot be independently identified as a bias by an estimator whose only state is SoC. Voltage feedback can counter accumulated SoC error but can also produce a persistent SoC offset. Keep the bias in the simulated sensor and report this limitation instead of claiming bias estimation.

“Verified” below means I actually opened the specified webpage/document and read the returned text. It does not mean every attachment was downloaded or that plots were digitized. [Certain] means directly read; [Likely] means inferred or secondhand. “No source found” means no qualifying value was established in this investigation, not proof that none exists. **Assumption** labels identify project choices rather than measured constants.

## 1. NMC OCV–SoC data

| Source and full citation | Type; access; licence; verification | Exact information and location | Access to numbers and applicability |
|---|---|---|---|
| University of Maryland, Center for Advanced Life Cycle Engineering (CALCE), “Battery Research Data,” undated, section “INR 18650-20R Battery.” [Official dataset landing page](https://calce.umd.edu/data). | University experimental dataset; free landing page and advertised downloads. Dataset licence: no explicit licence found on opened page; citation requested. VERIFIED landing page; individual workbooks LINK NOT VERIFIED. [Certain] | Cell INR18650-20R; LiNiMnCo/graphite; 2000 mAh. Low-current OCV introduction gives C/20 or C/25. Download tables list samples 1 and 2 at 0, 25 and 45 °C. Incremental-test prose mentions SoC intervals and rests. Procedural lists specify 10% SoC intervals in one location and C/20 cycling between 2.5 and 4.2 V in another. Location: cylindrical-cell specification and the two OCV subsections. | Open page → INR18650-20R → either OCV subsection → Sample 1 or 2 → “Data for 25°C”; retain “Initial Capacity Data” too. The webpage extraction showed table labels, not the attachment URLs; binary availability and workbook contents were not verified. This is a downloadable-data candidate, not a transcribed OCV table. No numeric SoC–voltage pairs were extracted in this investigation. Inspect logs to distinguish rest OCV from pseudo-OCV because headings/procedures conflict. |
| Zheng, Fangdan; Xing, Yinjiao; Jiang, Jiuchun; Sun, Bingxiang; Kim, Jonghoon; Pecht, Michael (2016). “Influence of different open circuit voltage tests on state of charge online estimation for lithium-ion batteries.” Applied Energy 183, 513–525. Bibliographic citation supplied by the [CALCE page](https://calce.umd.edu/data). | Peer-reviewed companion paper. CALCE citation VERIFIED; original paper LINK NOT VERIFIED. Full-text access and DOI not verified; dataset licence not established. [Likely] for paper-specific content. | CALCE explicitly attributes these tests to this paper and states that its incremental-OCV-based estimator had higher tracking accuracy/robustness. No additional numerical constants taken from the unopened article. | Cite alongside CALCE when using its experimental records. I do not supply an unverified DOI or claim to have read the paper's figures. |

### Monotonic-curve policy for the repo

Project method, not a source-provided curve: normalize each selected branch using its measured capacity; compute SoC from cumulative charge; extract end-of-rest values for a rest test, or average charge/discharge voltages at matched SoC for pseudo-OCV. Inspect hysteresis before averaging. Preserve the raw branch data separately.

Assumption: represent the result by a nondecreasing lookup table. If measurement scatter violates monotonicity, apply a documented monotonic fit and retain both raw and fitted values. Use piecewise-linear interpolation or a monotonic shape-preserving interpolator, not an unconstrained high-order polynomial. Validate that the implemented derivative is nonnegative. A nondecreasing curve may contain zero-slope intervals; it is not automatically strongly observable everywhere. Do not invent OCV endpoint values from the terminal-voltage cutoffs.

Public-repo gap: no fully verified, explicitly licensed binary NMC dataset or extracted numeric OCV table is delivered here. Record this limitation until the workbook and redistribution terms are checked.

## 2. NMC cell basics: same cell as the OCV candidate

| Source and full citation | Type; access; licence; verification | Exact values, conditions and location | Interpretation / missing values |
|---|---|---|---|
| Samsung SDI Co., Ltd., Energy Business Division (June 2012). “Specification of Product: Lithium-ion rechargeable cell for power tools, Model INR18650-20R,” version 1.22. [Distributor-hosted manufacturer PDF](https://www.akkuparts24.de/mediafiles/Datenblaetter/Samsung/Samsung%20INR18650-20R.pdf). | VENDOR datasheet; free mirror; marked “Samsung SDI Confidential Proprietary,” not an open dataset. VERIFIED full extracted document. [Certain] | Printed p. 2/16, §§3.1–3.8: nominal capacity 2000 mAh; nominal voltage 3.6 V; standard charge 1 A, 4.20 ±0.05 V, CV termination 100 mA; discharge cutoff 2.5 V; maximum continuous discharge 22 A at 25 °C. Printed p. 3/16, §7.3: capacity test at 400 mA, 2.5 V cutoff, 25 °C; §7.4: ≥1950 mAh at 10 A; §7.5: initial impedance ≤18 mΩ at AC 1 kHz after standard charge. Printed p. 4/16, §7.12: shipping SoC 50 ±5%, OCV 3.640–3.710 V. | Derived maximum continuous rate: 22 A / 2 Ah = 11 C. Shipping OCV is only a range near shipping SoC, not an OCV table. Source for DC ohmic R versus SoC: no source found. Using 18 mΩ as the model's DC R must be an explicit assumption, not a datasheet fact. |
| CALCE, “Battery Research Data,” INR18650-20R specification, [official page](https://calce.umd.edu/data). | University dataset documentation; free; explicit dataset licence not found. VERIFIED. [Certain] | Capacity 2000 mAh; chemistry LiNiMnCo/graphite. | Supplies the chemistry classification missing from the electrical specification table; do not infer chemistry solely from the model-name prefix. |

## 3. UPS cabinets and string voltages

| Source and full citation | Type; access; licence; verification | Exact values and location | Fit to fixed context / restrictions |
|---|---|---|---|
| Eaton, “Eaton Samsung lithium-ion battery guide spec,” document PS153053EN, undated. [Official DOCX](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/eaton-93pm-ups/guide-specifications/eaton-samsung-lithium-battery-guide-spec-PS153053EN.docx). | VENDOR guide specification; free; not an open dataset; no redistribution licence established. VERIFIED. [Certain] | §1.02: 128S has 16 modules; 136S has 17. §2.02A: module 67 Ah, 30.40 V. §2.03: cell nominal 3.8 V; 128S nominal 486 V DC, float 538 V DC, discharge end 380 V DC; 136S nominal 517 V DC, float 571 V DC, discharge end 410 V DC. Constant-power discharge. | Derived topology: 8 series cells per module from 30.4/3.8; thus 128S or 136S string. These are battery-terminal ranges, not proof that the inverter DC-link voltage is identical. Derived nominal 128S energy using source-rounded values: about 32.6 kWh, considerably above 3.33 kWh IT-side energy. It establishes architecture, not a ten-minute runtime match. |
| Eaton (2025), “93PM Gen 2 UPS and Samsung Gen 3 Battery Cabinet Energy Storage System (ESS): Installation and Operation Manual,” P-164001281, Rev. 02. [Official PDF](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/eaton-93pm-ups/manuals/eaton-93pm-gen2-ups-samsung-gen3-install-p-164001281.pdf). | VENDOR system manual; free; all rights reserved. VERIFIED document opening, with extraction truncated before specification tables. [Certain] for introduction; [Likely] for indexed later-table values. | Introduction, printed p. 1: true online, continuous-duty, transformerless, double-conversion three-phase UPS; cabinet 16 modules, 128S; each UPM up to 50 kW. Table 3, printed p. 40 onward, indexed entries include 480 V, 20/30/40 kW configurations, including `93PM GEN 2-48-50-30-128S-1`. Indexed text reports 401 V DC end-of-discharge for all cabinets; exact page of that sentence not verified. | Directly relevant AC power/voltage class. Later table values were seen only in search extraction, not the opened truncated text; verify those pages before implementing 401 V. NMC cabinet chemistry was not independently established in the inspected portions; treat cabinet NMC identity as unverified, not proof that it uses 20R cells. |

Simulation assumption: use a synthetic balanced pack based on the 20R cell model, borrowing only a plausible series count from the vendor architecture. Choose parallel count and reserve SoC to meet the requested ride-through; do not call that synthetic pack an Eaton/Samsung product. All cell capacities, OCVs and resistances must refer to the synthetic cell, not the cabinet's different 67 Ah modules.

## 4. Coulombic efficiency and self-discharge

| Source and full citation | Type; access; licence; verification | Exact values, conditions and location | Use in simulation |
|---|---|---|---|
| Hussein, Huda; Arora, Dipan; Panchal, Satyam; Gross, Oliver; Emadi, Ali; Kollmeyer, Phillip (2026). “Comparison of Cyclic Aging and Coulombic Efficiency Measurements for Varied State of Charge Windows in Lithium-Ion Batteries.” SAE Technical Paper 2026-01-0380, published April 7, 2026. [Publisher abstract](https://saemobilus.sae.org/papers/comparison-cyclic-aging-coulombic-efficiency-measurements-varied-state-charge-windows-lithium-ion-batteries-2026-01-0380); DOI 10.4271/2026-01-0380. | Technical conference paper; free abstract; full-text access not established, treat as potentially paywalled. No dataset licence verified. VERIFIED abstract only. [Certain] | Abstract: eight 21700 NMC cells, 25 °C, SoC windows 0–100%, 20–80%, 40–60%, 80–100%; discharge/charge capacity-ratio CE stabilizes at approximately 0.998–1.000 within first several cycles. Exact model not identified in abstract. | Supports a range for similar NMC cells, not a measured CE for 20R. Choosing η=0.999 is an assumption within the reported range. Cycle CE is not round-trip energy efficiency and is not automatically the factor to multiply every discharge current by. |
| “Cell-to-cell variation of calendar aging and reversible self-discharge in 18650 nickel-rich, silicon–graphite lithium-ion cells.” Journal of Energy Storage; [publisher record, PII S2352152X19304347](https://www.sciencedirect.com/science/article/abs/pii/S2352152X19304347). | Peer-reviewed paper; free abstract/section snippets, full text potentially paywalled. VERIFIED returned text, but some extraction is garbled. Authors, volume, year and DOI were not reliably exposed: full bibliographic citation incomplete; do not invent them. [Certain] for stated result; [Likely] for model interpretation. | Abstract: average self-discharge current 4.2 µA for 3.5 Ah cell, after ten months at 70% SoC and 25 °C; final two weeks used for voltage-decay assessment. Experimental snippets identify LG MJ1 cells. Introduction: derive current from `(dQ/dU)(dU/dt)`; comparison to capacity method gives ±15% accuracy. | A condition-specific reversible self-discharge anchor for a similar, not identical, cell. Not a universal NMC monthly percentage. Because metadata is incomplete, regard this as a useful but not publication-ready reference record. |
| Deutschen, Thomas; Gasser, Sophie; Schaller, Manuel; Siehr, Jochen (2018). “Modeling the self-discharge by voltage decay of a NMC/graphite lithium-ion cell.” Journal of Energy Storage 19, 113–119. DOI 10.1016/j.est.2018.07.003. [University bibliographic record](https://eref.uni-bayreuth.de/id/eprint/45466/). | Peer-reviewed; free university record/abstract; full article not opened, potentially paywalled. Not an open dataset; licence not established. VERIFIED record only. [Certain] | Abstract: models fitted to 160 days of measurements at different temperatures and SoCs; short-, long-, and overall-time models; simultaneous 99% confidence/prediction bands. | Supports dependence on storage time, temperature and SoC. No numerical 25 °C self-discharge coefficient extracted: no source found for a directly transferable 20R coefficient. |

Assumption: for a short outage, omit self-discharge from the EKF and either omit it from the plant or model it separately as a specified leakage current. For extended idle periods, distinguish recoverable stored-charge loss from permanent capacity fade and BMS auxiliary drain. The 20R storage-capacity-recovery specification is not a clean self-discharge rate.

## 5. Sensor accuracy and bias

| Source and full citation | Type; access; licence; verification | Exact values and location | Correct interpretation |
|---|---|---|---|
| Texas Instruments (datasheet Rev. B listed Nov. 15, 2021), “BQ76952 3-Series to 16-Series High Accuracy Battery Monitor and Protector for Li-Ion, Li-Polymer, and LiFePO4 Battery Packs.” [Official product/documentation page](https://www.ti.com/product/BQ76952). | VENDOR BMS AFE; free; not an open dataset. VERIFIED product page, not full electrical-characteristics table. [Certain] | Features → two independent ADCs: coulomb-counter input offset <1 µV typical; cell-voltage measurement <10 mV typical; current sense ±200 mV across resistor. Supports 3–16 series cells. | Offset in amps depends on shunt: `b_I = V_offset/R_shunt`. These are typical accuracy/offset statements, not Gaussian noise standard deviations. They are per-cell measurement statements, not a ±10 mV specification for a whole high-voltage cabinet. |
| Texas Instruments (datasheet Rev. C listed Dec. 14, 2021), “INA240 −4-V to 80-V, Bidirectional, Ultra-Precise Current Sense Amplifier With Enhanced PWM Rejection.” [Official page](https://www.ti.com/product/INA240). | VENDOR current-sense amplifier; free; not an open dataset. VERIFIED product page. [Certain] | Features: maximum gain error 0.20%; input offset ±25 µV maximum; offset drift 250 nV/°C maximum; gain drift 2.5 ppm/°C maximum. Common-mode −4 to 80 V. | Quantifies separate gain error and bias. A high-voltage system would require appropriate sensing architecture; this is a simulation error-budget example, not a claim of direct 480 V high-side suitability. ADC, shunt tolerance and reference errors are additional. |
| Plett, G. L. (2004), Part 3, full citation in Group 6. | Peer-reviewed experimental instrument specification; opened text free; not a BMS component specification. VERIFIED. [Certain] | §2, p. 279: Arbin BT2000 setup voltage accuracy ±5 mV, current accuracy ±200 mA, tests at 25 °C; p. 280: logging once per second. | A published alternative sensor-accuracy scenario. It is cycler accuracy, not proof of typical production BMS accuracy or noise RMS. |

Assumption example: use a 1 mΩ shunt in a sensor-only mathematical error model. Then ±25 µV corresponds to ±25 mA offset, and <1 µV to <1 mA typical offset. These are derived conversions, not extra vendor specifications. Pick one sensor scenario rather than silently combining two unrelated devices.

Assumption: choose sensor white-noise RMS separately and document bandwidth/sample interval. No source found here for the precise white-noise RMS of the complete simulated current/voltage measurement chain. Do not divide an accuracy limit by an arbitrary sigma multiplier and call it measured noise.

## 6. EKF references and covariance guidance

| Full citation and DOI/link | Type; access; verification | Exact location and content | Noise/implementation implications |
|---|---|---|---|
| Plett, Gregory L. (2004). “Extended Kalman filtering for battery management systems of LiPB-based HEV battery packs. Part 1. Background.” Journal of Power Sources 134(2), 252–261. DOI 10.1016/j.jpowsour.2004.02.031. [Author-hosted PDF](http://mocha-java.uccs.edu/dossier/research/2004jps1-.pdf). | Peer-reviewed; free author-hosted PDF; copyright Elsevier, not openly licensed data. VERIFIED. [Certain] | §3, pp. 256–257 and Table 2: process/output noise and covariance equations. §4, p. 258, Table 3: nonlinear EKF and Jacobians. Table 4, p. 260: illustrative linear-capacitor simulation sample time 1 s; current variance 1 A²; source lists Σw=0.01 A², Σv=0.1 V². | Those numbers belong to its illustrative circuit, whose state is capacitor voltage, not this NMC SoC model. In particular, do not copy 0.01 as dimensionless SoC-state Q. It is a pedagogical example, not a typical BMS noise recommendation. |
| Plett, Gregory L. (2004). “Extended Kalman filtering for battery management systems of LiPB-based HEV battery packs. Part 2. Modeling and identification.” Journal of Power Sources 134(2), 262–276. DOI 10.1016/j.jpowsour.2004.02.032. | Peer-reviewed; original LINK NOT VERIFIED; access not checked, potentially paywalled. Bibliography and model summary read in Part 3. [Likely] | Model source for Part 3's Table 2, p. 279, including the simple SoC/OCV/resistance model. No independent Part 2 section/page claim made. | Cite for modeling/identification background; original paper should be checked before quoting a numerical parameter from it. |
| Plett, Gregory L. (2004). “Extended Kalman filtering for battery management systems of LiPB-based HEV battery packs. Part 3. State and parameter estimation.” Journal of Power Sources 134(2), 277–292. DOI 10.1016/j.jpowsour.2004.02.033. [Publisher record and returned article text](https://www.sciencedirect.com/science/article/abs/pii/S0378775304003611). | Peer-reviewed; returned article text was readable without payment in this tool, publisher access may vary; copyright Elsevier. VERIFIED through relevant text through p. 286, not a claim to have checked every later page. [Certain] | Table 1, p. 278: EKF equations. Table 2, p. 279: `z_next=z−η i Δt/C`, `y=OCV(z)−Ri`. §2, p. 279: exponential self-discharge model. pp. 281–282: simple-model mismatch and overconfident error bounds. p. 284: cautions about treating pack SoC as a single average. | Exact architecture match, but its experimental cell is 7.5 Ah, nominal 3.8 V, LiMn2O4/graphite LiPB—not NMC. Do not transplant its electrochemical parameters. A balanced representative-cell pack is a project assumption. |

### One-state equations, units and covariance mapping

The following is a derived specialization of Plett's equations to the user-fixed model, not a quoted vendor implementation. Define z as SoC fraction, C_Ah as capacity in Ah, Δt in seconds, and discharge-positive current I in A. The factor 3600 converts Ah to coulombs.

\[
I_m=I+b_I+n_I,\qquad V_m=OCV(z)-IR_0+n_V.
\]

\[
\hat z_k^-=\hat z_{k-1}^+-\frac{\eta(I_{m,k-1})\Delta t}{3600C_{Ah}}I_{m,k-1},
\quad \hat V_k=OCV(\hat z_k^-)-I_{m,k}R_0.
\]

Assumption: use η=1 during discharge and a selected charge-retention factor during charge. This avoids confusing cycle CE with power-conversion efficiency. If η=1 in both directions, explicitly label that ideal-coulombic assumption.

For constant resistance independent of SoC:

\[
F=1,\quad H_k=\left.\frac{dOCV}{dz}\right|_{\hat z_k^-},\quad
P_k^-=P_{k-1}^++Q_k,
\]
\[
K_k=\frac{P_k^-H_k}{H_k^2P_k^-+R_{V,k}},\quad
\hat z_k^+=\hat z_k^-+K_k(V_{m,k}-\hat V_k).
\]

A numerically convenient scalar Joseph covariance update is

\[
P_k^+=(1-K_kH_k)^2P_k^-+K_k^2R_{V,k}.
\]

Derived white-noise baseline, with current-noise RMS σ_I in A and voltage-noise RMS σ_V in V:

\[
Q_{I,k}=\left(\frac{\eta\Delta t}{3600C_{Ah}}\right)^2\sigma_I^2,
\qquad
R_{V,k}\approx\sigma_V^2+R_0^2\sigma_I^2+\sigma_{model,V}^2.
\]

Q has units SoC-fraction² per discrete update; R_V has units V². The added model-residual variance is an assumption or fitted quantity, not a sensor specification. Capacity uncertainty, η uncertainty and unresolved bias are not automatically covered by Q_I. Avoid confusing R_0 in ohms with R_V in V².

Correlation caveat: the same current sensor enters both prediction and voltage correction. If the same noise sample contributes to both errors, the usual independent process/measurement-noise assumption fails; timing and cross-covariance must be handled explicitly or documented as a simplifying assumption. The formulas above are an independent-noise baseline, not a universal exact covariance model.

Bias caveat: fixed bias causes systematic integration error. Increasing Q can improve robustness but does not turn a one-state EKF into a bias estimator. Similarly, sensor accuracy bounds do not determine Q/R without a stochastic measurement model. No universal numerical Q/R pair was found for this exact one-state NMC UPS application.

Calibration policy, an assumption/project procedure: estimate residual variance with held-out simulations, inspect innovation mean and autocorrelation, test multiple initial SoCs and biases, and report confidence-interval coverage. If the same exact static plant model generates and estimates voltage, call the result a matched-model software demonstration, not validation against real battery dynamics.

## 7. Optional LFP OCV comparison

| Full citation/source | Type; access; licence; verification | Exact test information and location | Comparison value / limits |
|---|---|---|---|
| CALCE, University of Maryland, “Battery Research Data,” section “A123 Battery.” [Official page](https://calce.umd.edu/data). Companion citation: Xing, Yinjiao; He, Wei; Pecht, Michael; Tsui, Kwok Leung (2014). “State of Charge Estimation of Lithium-Ion Batteries Using the Open-Circuit Voltage at Various Ambient Temperatures.” Applied Energy 113, 106–115. Original paper DOI not verified. | University dataset; free advertised downloads; explicit dataset licence not found. VERIFIED landing page; individual files and companion original paper LINK NOT VERIFIED. [Certain] for landing-page facts. | A123 cell, LiFePO4, capacity 1110 mAh; page does not give an exact commercial model. “Low-Current OCV Files” includes “Data for 25°C”; description discusses temperature-dependent OCV/SoC tests. Exact current magnitude/rest duration not established in inspected description. | Open A123 section → Low-Current OCV Files → Data for 25°C. A potential same-provider comparison, but no numeric pairs were extracted and exact model is unresolved. Do not silently label it ANR26650 or another inferred product. |

Derived observability explanation: with constant R_0, the measurement Jacobian is H=dOCV/dz. When this slope is zero, K is zero and voltage supplies no local correction in this scalar model. For small nonzero slopes, the voltage-equivalent SoC uncertainty is approximately σ_V/|H|, so voltage becomes a weak SoC measurement. Apply this to an actually extracted LFP curve before reporting a quantitative LFP-versus-NMC comparison; no numeric flatness ratio is established here.

## Repository provenance checklist and remaining limitations

- Retain source URL, document revision, printed page/section, raw unit, converted unit, and whether a value is measured, bounded, derived, fitted, or assumed.
- Preserve the fixed 30 kW / 480 V / 20 kW / 10 minute / NMC scenario as user-provided design requirements, not externally verified product specifications.
- The OCV data landing page was verified, but workbooks, raw numeric pairs and a permissive dataset licence were not. Do not ship a fabricated OCV CSV as “CALCE data.”
- A DC ohmic resistance-versus-SoC table for 20R was not established. Constant R_0 remains an assumption unless identified from suitable pulse data.
- The cabinet chemistry/cell identity, a fully consistent generation-specific voltage window, and a vendor ten-minute runtime at 20 kW were not fully verified. Synthetic cell-to-pack scaling must be labelled as such.
- The self-discharge numeric lead has incomplete bibliographic metadata; the fully cited Deutschen reference supplies methodology but no extracted transferable coefficient.
- CE and self-discharge sources are not measurements on the exact CALCE 20R specimen. Do not present selected constants as specimen-specific.
- Sensor white-noise RMS, sample bandwidth, initialization covariance, model-error variance and Q/R tuning remain project assumptions or calibration results.
- A pack represented by one SoC assumes sufficiently balanced, identical representative cells. It does not model weakest-cell cutoff or imbalance-limited available energy.
