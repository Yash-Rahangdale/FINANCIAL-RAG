import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.silent_restatement import find_inconsistent_periods


def run():
    observations = pd.DataFrame([
        {"metric_name": "fair_value", "period_end": "2025-09-30", "value": 27000_000_000.0, "source_accession": "acc-q3", "source_filing_period": "2025-09-30"},
        {"metric_name": "fair_value", "period_end": "2025-09-30", "value": 27000_000_000.0, "source_accession": "acc-q4", "source_filing_period": "2025-12-31"},

        {"metric_name": "fair_value", "period_end": "2025-12-31", "value": 29484_800_000.0, "source_accession": "acc-q4", "source_filing_period": "2025-12-31"},
        {"metric_name": "fair_value", "period_end": "2025-12-31", "value": 29484_800_000.0, "source_accession": "acc-q1-2026", "source_filing_period": "2026-03-31"},

        {"metric_name": "fair_value", "period_end": "2024-12-31", "value": 26000_000_000.0, "source_accession": "acc-q4-2024", "source_filing_period": "2024-12-31"},
        {"metric_name": "fair_value", "period_end": "2024-12-31", "value": 26500_000_000.0, "source_accession": "acc-q2-2025", "source_filing_period": "2025-06-30"},

        {"metric_name": "total_debt", "period_end": "2025-12-31", "value": 15991_000_000.0, "source_accession": "acc-q4", "source_filing_period": "2025-12-31"},
        {"metric_name": "total_debt", "period_end": "2025-12-31", "value": 15991_000_000.0, "source_accession": "acc-q1-2026", "source_filing_period": "2026-03-31"},
    ])

    inconsistent = find_inconsistent_periods(observations)

    assert len(inconsistent) == 1, f"expected exactly 1 inconsistent period, got {len(inconsistent)}"
    assert inconsistent[0]["period_end"] == "2024-12-31"
    assert inconsistent[0]["metric_name"] == "fair_value"

    print("PASS")
    print(inconsistent)


if __name__ == "__main__":
    run()
