import html
import re

EXPLANATORY_NOTE_PATTERN = re.compile(r"EXPLANATORY NOTE\s*[:\-]?\s*(.+)", re.IGNORECASE | re.DOTALL)
FILING_THIS_AMENDMENT_PATTERN = re.compile(r"([^.]*is filing this Amendment[^.]*(?:\.[^.]*){0,3}\.)", re.IGNORECASE)
PART_III_PATTERN = re.compile(r"([^.]*incorporated by reference into Part III[^.]*\.)", re.IGNORECASE)

RESTATEMENT_KEYWORDS = (
    "restat", "correction of an error", "correct an error", "error in the",
    "previously issued financial statements",
)


def extract_amendment_reason(text: str, max_length: int = 900) -> str | None:
    match = EXPLANATORY_NOTE_PATTERN.search(text)
    if match:
        return match.group(1)[:max_length].strip()

    match = FILING_THIS_AMENDMENT_PATTERN.search(text)
    if match:
        return match.group(1).strip()[:max_length]

    match = PART_III_PATTERN.search(text)
    if match:
        return match.group(1).strip()[:max_length]

    return None


def classify_amendment_reason(reason_text: str | None) -> int | None:
    if reason_text is None:
        return None
    text_lower = reason_text.lower()
    return int(any(kw in text_lower for kw in RESTATEMENT_KEYWORDS))


SUBSIDIARY_FINANCIALS_PATTERN = re.compile(
    r"audited financial statements of\s+([^,(]+?)(?:,|\s*\()", re.IGNORECASE
)


def summarize_amendment_reason(reason_text: str | None) -> str:
    if reason_text is None:
        return "Reason could not be determined from the filing text."

    text_lower = reason_text.lower()

    if classify_amendment_reason(reason_text):
        return "Corrects an error in previously issued financial statements (restatement)."

    if "audited financial statements of" in text_lower:
        match = SUBSIDIARY_FINANCIALS_PATTERN.search(reason_text)
        subsidiary = match.group(1).strip() if match else "a significant subsidiary"
        return (f"Adds required audited financial statements of {subsidiary} "
                f"(Rule 3-09 significant subsidiary disclosure); not a financial restatement.")

    if "incorporated by reference into part iii" in text_lower:
        return ("Adds Part III information (e.g. director/executive compensation) originally "
                "incorporated by reference to a not-yet-filed proxy statement; not a financial "
                "restatement.")

    return "Reason for amendment could not be automatically categorized from the filing text."


def fetch_and_extract_amendment_reason(primary_doc_url: str, cache_path: str | None = None):
    from src.sec_client import fetch_text

    raw_html = fetch_text(primary_doc_url, cache_path=cache_path)
    text = re.sub(r"<[^>]+>", " ", raw_html)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text)

    reason = extract_amendment_reason(text)
    is_restatement = classify_amendment_reason(reason)
    summary = summarize_amendment_reason(reason)
    return reason, is_restatement, summary
