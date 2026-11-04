"""Extract the NMC (LG INR18650MJ1) rest-voltage table from Fernando et al. (2023).

Simulation input preparation only. Run by hand; not part of the simulation or CI.

Source data (CC BY 4.0):
    Fernando, A.; Kuipers, M.; Angenendt, G.; Kairies, K.-P.; Dubarry, M. (2023).
    "Relaxation data for commercial NMC and LFP cells". Mendeley Data, v1.
    https://doi.org/10.17632/y8nstxmdrg.1
Paper: Fernando et al. (2024), Cell Reports Physical Science 5, 101754.
    https://doi.org/10.1016/j.xcrp.2023.101754

Method (worksheet §9, decisions B-1 to B-5):
- File "Protocol 1/NMC_protocol_1_relaxation.mat", arrays `dis` and `cha`, rows 1-10
  (C/25 at 25 degC, per the dataset Readme.txt).
- Each record's LAST row is the end of the 4 h rest. Columns: V, s, C-rate denominator,
  DOD %, degC.
- SoC % = 100 - DOD %. The paper states DOD and SoC coincide only at C/25, which is why
  only the C/25 rows are used.
- Both branches are kept (discharge rest, charge rest): the simulated battery follows
  both (B-5).

Usage:
    pip install -r requirements-tools.txt
    python tools/extract_ocv_fernando.py [path/to/formatted.zip]

With no path, the ZIP is downloaded to ~/.cache/datacenter-sim/ (outside the repo; the
raw files are never committed, B-2). The SHA-256 is checked before parsing.
"""

import csv
import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

from scipy.io import loadmat

ZIP_URL = (
    "https://data.mendeley.com/public-files/datasets/y8nstxmdrg/files/"
    "434dc098-a969-49a4-9289-a5a4e40d1b3e/file_downloaded"
)
# SHA-256 of the ZIP as downloaded by Claude Code on 2026-11-04 (1,247,758 bytes).
ZIP_SHA256 = "e8254086952f6b8de281d7b1c0faccd67156219ca9eaed50c181f65fc7c0966a"
MAT_MEMBER = "Protocol 1/NMC_protocol_1_relaxation.mat"
C25_ROWS = range(10)  # MATLAB rows 1-10: C/25, 25 degC (Readme.txt)
EXPECTED_RATE = 25
EXPECTED_TEMP_C = 25

REPO = Path(__file__).resolve().parent.parent
OUT_CSV = REPO / "data" / "ocv" / "nmc_mj1_c25_rest_25c.csv"
CACHE = Path.home() / ".cache" / "datacenter-sim" / "fernando_formatted.zip"


def fetch_zip(path: Path) -> bytes:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(ZIP_URL, timeout=120) as resp:
            path.write_bytes(resp.read())
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != ZIP_SHA256:
        raise SystemExit(f"SHA-256 mismatch: got {digest}, expected {ZIP_SHA256}")
    return raw


def rest_endpoints(cells, branch: str) -> list[tuple[str, float, float]]:
    rows = []
    for i in C25_ROWS:
        voltage, _seconds, rate, dod_pct, temp_c = cells[i, 0][-1]
        if rate != EXPECTED_RATE or temp_c != EXPECTED_TEMP_C:
            raise SystemExit(f"{branch} row {i + 1}: rate={rate}, temp={temp_c}")
        rows.append((branch, round(100.0 - float(dod_pct), 6), float(voltage)))
    rows.sort(key=lambda r: r[1])
    volts = [v for _, _, v in rows]
    if any(b <= a for a, b in zip(volts, volts[1:], strict=False)):
        raise SystemExit(f"{branch} branch is not strictly increasing in SoC")
    return rows


def main() -> None:
    zip_path = Path(sys.argv[1]) if len(sys.argv) > 1 else CACHE
    raw = fetch_zip(zip_path)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        data = loadmat(io.BytesIO(archive.read(MAT_MEMBER)))
    rows = rest_endpoints(data["dis"], "discharge") + rest_endpoints(data["cha"], "charge")
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["branch", "soc_percent", "rest_voltage_v"])
        for branch, soc, volt in rows:
            writer.writerow([branch, f"{soc:g}", f"{volt:.3f}"])
    print(f"wrote {len(rows)} rows to {OUT_CSV.relative_to(REPO)}")


if __name__ == "__main__":
    main()
