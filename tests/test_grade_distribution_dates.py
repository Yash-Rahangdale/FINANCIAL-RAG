import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.grade_distribution_dates import extract_grade_distribution_dates


def run():
    real_text = (
        "y over the monitoring of such portfolio company. Set forth below is the grade "
        "distribution of our portfolio companies as of March 31, 2026 and December 31, 2025: "
        "As of March 31, 2026 December 31, 2025 (dollar amounts in millions) Fair Value % "
        "Number of Companies %"
    )
    current_date, prior_date = extract_grade_distribution_dates(real_text)
    assert current_date == "2026-03-31", current_date
    assert prior_date == "2025-12-31", prior_date

    assert extract_grade_distribution_dates("no relevant text here") == (None, None)

    print("PASS")
    print("current:", current_date, "prior:", prior_date)


if __name__ == "__main__":
    run()
