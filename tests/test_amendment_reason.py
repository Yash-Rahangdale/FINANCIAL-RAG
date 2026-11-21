import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.amendment_reason import (
    extract_amendment_reason,
    classify_amendment_reason,
    summarize_amendment_reason,
)


def run():
    iham_2024 = (
        "Some cover page boilerplate text here. "
        "EXPLANATORY NOTE "
        "Ares Capital Corporation, a Maryland corporation, (together with its subsidiaries, "
        "where applicable, \u201cAres Capital or the \u201cCompany\u201d, which may also be referred to as "
        "\u201cwe\u201d, \u201cus\u201d or \u201cour\u201d), is filing this Amendment No. 1 (the \u201cAmendment\u201d) to our "
        "Annual Report on Form 10-K for the fiscal year ended December 31, 2024, which was filed "
        "with the Securities and Exchange Commission (\u201cSEC\u201d) on February 5, 2025 (the \u201cForm 10-K\u201d), "
        "to include the audited financial statements of Ivy Hill Asset Management, L.P. (\u201cIHAM\u201d), "
        "our unconsolidated, wholly owned portfolio company, for the year ended December 31, 2024."
    )
    reason = extract_amendment_reason(iham_2024)
    assert reason is not None
    assert reason.startswith("Ares Capital Corporation")
    assert classify_amendment_reason(reason) == 0

    part_iii_2023 = (
        "Some cover page text. "
        "Portions of the registrant\u2019s Proxy Statement for its 2024 Annual Meeting of "
        "Stockholders to be filed not later than 120 days after the end of the fiscal year "
        "covered by this Amendment No. 1 to the Annual Report on Form 10-K for the fiscal year "
        "ended December 31, 2023 are incorporated by reference into Part III of this Amendment No. 1."
    )
    reason2 = extract_amendment_reason(part_iii_2023)
    assert reason2 is not None
    assert "incorporated by reference into Part III" in reason2
    assert classify_amendment_reason(reason2) == 0

    genuine_restatement = (
        "EXPLANATORY NOTE "
        "This Amendment No. 1 is being filed to reflect the correction of an error to previously "
        "issued financial statements for the fiscal year ended December 31, 2024, related to the "
        "misclassification of certain portfolio investments."
    )
    reason3 = extract_amendment_reason(genuine_restatement)
    assert classify_amendment_reason(reason3) == 1

    assert extract_amendment_reason("no relevant text here at all") is None
    assert classify_amendment_reason(None) is None

    import html as html_module
    garbled = (
        "EXPLANATORY NOTE "
        "Ares Capital Corporation, a Maryland corporation, (together with its subsidiaries, "
        "where applicable, &#8220;Ares Capital or the &#8220;Company&#8221;, which may also be "
        "referred to as &#8220;we&#8221;, &#8220;us&#8221; or &#8220;our&#8221;), is filing this "
        "Amendment No. 1 (the &#8220;Amendment&#8221;) to our Annual Report on Form 10-K for the "
        "fiscal year ended December 31, 2025, which was filed with the Securities and Exchange "
        "Commission (&#8220;SEC&#8221;) on February 4, 2026 (the &#8220;Form 10-K&#8221;), to "
        "include the audited financial statements of Ivy Hill Asset Management, L.P. "
        "(&#8220;IHAM&#8221;), our unconsolidated, wholly owned portfolio company, for the year "
        "ended December 31, 2025."
    )
    cleaned = html_module.unescape(garbled)
    assert "&#8220;" not in cleaned
    assert "\u201c" in cleaned or "Ares Capital or the" in cleaned
    reason4 = extract_amendment_reason(cleaned)
    assert reason4 is not None
    assert "to include the audited financial statements of Ivy Hill Asset Management" in reason4
    assert classify_amendment_reason(reason4) == 0

    print("PASS")
    print("IHAM classified as restatement:", classify_amendment_reason(reason))
    print("Part III classified as restatement:", classify_amendment_reason(reason2))
    print("Genuine restatement classified as restatement:", classify_amendment_reason(reason3))
    print("Garbled entities, cleaned, full reason captured:", reason4[:150])

    iham_summary = summarize_amendment_reason(reason4)
    assert "Ivy Hill Asset Management" in iham_summary
    assert "not a financial restatement" in iham_summary

    part_iii_summary = summarize_amendment_reason(reason2)
    assert "Part III" in part_iii_summary
    assert "not a financial restatement" in part_iii_summary

    restatement_summary = summarize_amendment_reason(reason3)
    assert restatement_summary == "Corrects an error in previously issued financial statements (restatement)."

    print()
    print("IHAM one-sentence summary:", iham_summary)
    print("Part III one-sentence summary:", part_iii_summary)
    print("Restatement one-sentence summary:", restatement_summary)


if __name__ == "__main__":
    run()
