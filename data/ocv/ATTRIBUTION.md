# Attribution: `nmc_mj1_c25_rest_25c.csv`

This file is **derived data**, used as an input to a **software simulation**.

- **Source:** Fernando, Alexa; Kuipers, Matthias; Angenendt, Georg; Kairies, Kai-Philipp;
  Dubarry, Matthieu (2023). "Relaxation data for commercial NMC and LFP cells". Mendeley Data,
  v1. https://doi.org/10.17632/y8nstxmdrg.1
- **Licence:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This applies to the data
  values here, not to the repository's code.
- **Paper:** Fernando et al. (2024), "Benchmark dataset for the study of the relaxation of
  commercial NMC-811 and LFP cells", Cell Reports Physical Science 5, 101754.
  https://doi.org/10.1016/j.xcrp.2023.101754
- **Cell:** LG Chem INR18650MJ1, 3.5 Ah, NMC-811, graphite/silicon anode (paper, p. 14).

## What was changed

- Kept only the **last sample of each 4-hour rest** after C/25 steps at 25 °C (Protocol 1, rows
  1–10 of `dis` and `cha`).
- Converted depth of discharge to SoC: `SoC % = 100 − DOD %`.
- Kept both branches: `discharge` (rest after discharging) and `charge` (rest after charging).
- Rounded voltages to 3 decimals, which is the stored resolution. No smoothing or fitting.
- Reproduce with `python tools/extract_ocv_fernando.py`. The raw `.mat` files are not in this
  repo.
