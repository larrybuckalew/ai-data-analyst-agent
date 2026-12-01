"""Generate a synthetic, public-domain-style Florida health-plan premium sample.

All issuers, plan names, and dollar amounts are fictional. No PII.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data" / "florida_health_plan_premiums_sample.csv"

COUNTIES = [
    "Hillsborough",
    "Pinellas",
    "Pasco",
    "Polk",
    "Manatee",
    "Sarasota",
    "Orange",
    "Osceola",
    "Miami-Dade",
    "Broward",
    "Duval",
    "Leon",
    "Lee",
    "Collier",
]

# County cost index: 1.0 is statewide mid-range. Coastal/metro skews higher.
COUNTY_INDEX = {
    "Hillsborough": 1.02,
    "Pinellas": 1.04,
    "Pasco": 0.94,
    "Polk": 0.90,
    "Manatee": 1.01,
    "Sarasota": 1.08,
    "Orange": 1.05,
    "Osceola": 0.96,
    "Miami-Dade": 1.16,
    "Broward": 1.12,
    "Duval": 0.98,
    "Leon": 0.88,
    "Lee": 1.00,
    "Collier": 1.10,
}

ACA_ISSUERS = [
    "Citrus Grove Health",
    "Mangrove Health Plans",
    "Sandhill Mutual",
    "Oakleaf Medical",
    "Gulf Breeze Benefits",
]

MA_ISSUERS = [
    "Palm Harbor Advantage",
    "Sunset Coast Advantage",
    "Bayou Star Medicare",
    "Osprey Advantage",
]

ACA_METALS = {
    "Bronze": {"premium": 390, "deductible": 7200, "moop": 9200},
    "Silver": {"premium": 510, "deductible": 4800, "moop": 8700},
    "Gold": {"premium": 630, "deductible": 1500, "moop": 7200},
    "Platinum": {"premium": 760, "deductible": 250, "moop": 4500},
}

PLAN_TYPES = ["HMO", "EPO", "PPO"]


def generate_rows(seed: int = 2026) -> list[dict[str, str]]:
    rng = random.Random(seed)
    rows: list[dict[str, str]] = []

    for county in COUNTIES:
        idx = COUNTY_INDEX[county]
        # ACA: 3–4 plans per county across metals
        metals = ["Bronze", "Silver", "Silver", "Gold"]
        if rng.random() < 0.45:
            metals.append("Platinum")
        used_names: set[str] = set()
        for metal in metals:
            issuer = rng.choice(ACA_ISSUERS)
            base = ACA_METALS[metal]
            plan_type = rng.choice(PLAN_TYPES)
            label = {
                "Bronze": rng.choice(["Essential", "Saver", "Basic"]),
                "Silver": rng.choice(["Standard", "Value", "Select"]),
                "Gold": rng.choice(["Plus", "Preferred", "Complete"]),
                "Platinum": rng.choice(["Premier", "Elite"]),
            }[metal]
            plan_name = f"{issuer.split()[0]} {metal} {label}"
            if plan_name in used_names:
                plan_name = f"{plan_name} {plan_type}"
            used_names.add(plan_name)
            jitter = rng.uniform(0.92, 1.08)
            premium = round(base["premium"] * idx * jitter, 2)
            deductible = int(round(base["deductible"] * rng.uniform(0.9, 1.1) / 50) * 50)
            moop = int(round(base["moop"] * rng.uniform(0.95, 1.05) / 50) * 50)
            rows.append(
                {
                    "year": "2026",
                    "state": "FL",
                    "county": county,
                    "market": "ACA Marketplace",
                    "issuer": issuer,
                    "plan_name": plan_name,
                    "plan_type": plan_type,
                    "metal_level": metal,
                    "monthly_premium": f"{premium:.2f}",
                    "annual_deductible": str(deductible),
                    "max_out_of_pocket": str(moop),
                    "star_rating": "",
                }
            )

        # Medicare Advantage: 2–3 plans per county, often $0–$80 premiums
        for i in range(rng.choice([2, 3])):
            issuer = rng.choice(MA_ISSUERS)
            plan_type = rng.choice(["HMO", "PPO"])
            flavor = rng.choice(["Prime", "Choice", "Giveback", "Complete"])
            plan_name = f"{issuer.split()[0]} {flavor} {plan_type}"
            # Some $0 premium giveback-style plans, others modest premiums
            if flavor == "Giveback" or rng.random() < 0.35:
                premium = 0.0
            else:
                premium = round(rng.uniform(8, 72) * idx, 2)
            deductible = rng.choice([0, 0, 0, 150, 250, 500])
            moop = int(rng.choice([3500, 4500, 5900, 6700, 7550, 8300]))
            star = rng.choice([3.0, 3.5, 3.5, 4.0, 4.0, 4.5, 5.0])
            rows.append(
                {
                    "year": "2026",
                    "state": "FL",
                    "county": county,
                    "market": "Medicare Advantage",
                    "issuer": issuer,
                    "plan_name": plan_name,
                    "plan_type": plan_type,
                    "metal_level": "",
                    "monthly_premium": f"{premium:.2f}",
                    "annual_deductible": str(deductible),
                    "max_out_of_pocket": str(moop),
                    "star_rating": f"{star:.1f}",
                }
            )

    rows.sort(key=lambda r: (r["county"], r["market"], r["plan_name"]))
    return rows


FIELDNAMES = [
    "year",
    "state",
    "county",
    "market",
    "issuer",
    "plan_name",
    "plan_type",
    "metal_level",
    "monthly_premium",
    "annual_deductible",
    "max_out_of_pocket",
    "star_rating",
]


def write_csv(path: Path = DEFAULT_PATH, seed: int = 2026) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_rows(seed)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    return path


def main() -> None:
    path = write_csv()
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    counties = sorted({r["county"] for r in rows})
    print(f"Wrote {len(rows)} rows for {len(counties)} counties to {path}")


if __name__ == "__main__":
    main()
