import re
from datetime import datetime

GRADE_DATES_PATTERN = re.compile(
    r"grade distribution of our portfolio companies as of\s+"
    r"([A-Za-z]+ \d{1,2},\s*\d{4})\s+and\s+([A-Za-z]+ \d{1,2},\s*\d{4})",
    re.IGNORECASE,
)


def extract_grade_distribution_dates(text: str) -> tuple[str, str] | tuple[None, None]:
    match = GRADE_DATES_PATTERN.search(text)
    if not match:
        return None, None

    def _to_iso(date_str: str) -> str | None:
        try:
            return datetime.strptime(date_str.strip(), "%B %d, %Y").date().isoformat()
        except ValueError:
            return None

    current_date = _to_iso(match.group(1))
    prior_date = _to_iso(match.group(2))
    return current_date, prior_date
