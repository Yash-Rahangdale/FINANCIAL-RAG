import pandas as pd

from src.fetch_balance_sheet import _get_balance_sheet_table, _parse_column_date
from src.balance_sheet import extract_total_investments_fair_value, extract_line_item, detect_unit_multiplier

METRIC_SPECS = {
    "fair_value": {"kind": "exact", "candidates": ("fair value",)},
    "total_debt": {"kind": "prefix", "candidates": ("debt",)},
    "total_assets": {"kind": "prefix", "candidates": ("total assets",)},
    "total_liabilities": {"kind": "prefix", "candidates": ("total liabilities",)},
    "cash_and_equivalents": {"kind": "prefix", "candidates": ("cash and cash equivalent",)},
}


def collect_all_reported_values(ticker: str, cik: str, filings_df: pd.DataFrame,
                                 metric_specs: dict = None) -> pd.DataFrame:
    if metric_specs is None:
        metric_specs = METRIC_SPECS

    observations = []

    for _, filing in filings_df.iterrows():
        df = _get_balance_sheet_table(ticker, cik, filing["accession"])
        if df is None:
            continue

        multiplier = detect_unit_multiplier(str(df.columns[0]))

        for metric_name, spec in metric_specs.items():
            try:
                if spec["kind"] == "exact":
                    all_values = extract_total_investments_fair_value(
                        df, unit_multiplier=multiplier, label_candidates=spec["candidates"]
                    )
                else:
                    all_values = extract_line_item(
                        df, label_prefixes=spec["candidates"], unit_multiplier=multiplier
                    )
            except ValueError:
                continue

            for col, val in all_values.items():
                parsed_date = _parse_column_date(col)
                if parsed_date is None:
                    continue
                observations.append({
                    "ticker": ticker,
                    "metric_name": metric_name,
                    "period_end": parsed_date,
                    "value": val,
                    "source_accession": filing["accession"],
                    "source_filing_period": filing["period_end"],
                })

    return pd.DataFrame(observations)


def collect_grade_distribution_observations(ticker: str, filings_df: pd.DataFrame) -> pd.DataFrame:
    from src.fetch_main_doc import fetch_main_document
    from src.footnote_legend import build_plain_text
    from src.grade_distribution import parse_grade_distribution
    from src.grade_distribution_dates import extract_grade_distribution_dates

    observations = []

    for _, filing in filings_df.iterrows():
        main_doc_path = fetch_main_document(ticker, filing["accession"], filing["primary_doc_url"])
        text = build_plain_text(main_doc_path)

        current_date, prior_date = extract_grade_distribution_dates(text)
        if current_date is None:
            continue

        result = parse_grade_distribution(text)

        scalar_metrics = {
            "weighted_avg_grade": ("weighted_avg_grade_current", "weighted_avg_grade_prior"),
            "non_accrual_pct_fair_value": ("non_accrual_pct_fair_value_current", "non_accrual_pct_fair_value_prior"),
            "non_accrual_pct_cost": ("non_accrual_pct_cost_current", "non_accrual_pct_cost_prior"),
        }

        for metric_name, (current_key, prior_key) in scalar_metrics.items():
            if current_key in result:
                observations.append({
                    "ticker": ticker, "metric_name": f"grade_{metric_name}",
                    "period_end": current_date, "value": result[current_key],
                    "source_accession": filing["accession"], "source_filing_period": filing["period_end"],
                })
            if prior_key in result:
                observations.append({
                    "ticker": ticker, "metric_name": f"grade_{metric_name}",
                    "period_end": prior_date, "value": result[prior_key],
                    "source_accession": filing["accession"], "source_filing_period": filing["period_end"],
                })

        for section, period_end in (("current", current_date), ("prior", prior_date)):
            for grade_num, stats in result.get(section, {}).items():
                for stat_name, val in stats.items():
                    observations.append({
                        "ticker": ticker, "metric_name": f"grade_{grade_num}_{stat_name}",
                        "period_end": period_end, "value": val,
                        "source_accession": filing["accession"], "source_filing_period": filing["period_end"],
                    })

    return pd.DataFrame(observations)


def store_observations(observations_df: pd.DataFrame, conn) -> None:
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    for _, row in observations_df.iterrows():
        conn.execute(
            """
            INSERT INTO silent_restatement_checks
            (ticker, metric_name, period_end, source_accession, source_filing_period, value, checked_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (row["ticker"], row["metric_name"], row["period_end"], row["source_accession"],
             row["source_filing_period"], row["value"], now),
        )
    conn.commit()


def find_inconsistent_periods(observations_df: pd.DataFrame, tolerance_pct: float = 0.01) -> list[dict]:
    inconsistent = []

    group_cols = ["metric_name", "period_end"] if "metric_name" in observations_df.columns else ["period_end"]

    for key, group in observations_df.groupby(group_cols):
        values = group["value"].tolist()
        base = values[0]
        is_consistent = all(
            abs((v - base) / base) * 100 < tolerance_pct if base else v == base
            for v in values
        )
        if not is_consistent:
            entry = dict(zip(group_cols, key if isinstance(key, tuple) else (key,)))
            entry["observations"] = group[["value", "source_accession", "source_filing_period"]].to_dict("records")
            inconsistent.append(entry)

    return inconsistent


def split_into_schedule_groups(page_indices: list[int]) -> list[list[int]]:
    if not page_indices:
        return []

    groups = [[page_indices[0]]]
    for idx in page_indices[1:]:
        if idx - groups[-1][-1] > 1:
            groups.append([idx])
        else:
            groups[-1].append(idx)
    return groups


def check_comparative_schedule_total(all_tables: list, page_indices: list[int]) -> float | None:
    from src.soi_table import find_header_row, collapse_grouped_columns, classify_and_assign
    from src.fetch_soi_full import to_float
    import pandas as pd

    groups = split_into_schedule_groups(page_indices)
    if len(groups) < 2:
        return None

    comparative_group = groups[1]

    collapsed_pages = []
    for i in comparative_group:
        raw = all_tables[i]
        try:
            hr = find_header_row(raw)
        except ValueError:
            continue
        clean_page = collapse_grouped_columns(raw, hr)
        collapsed_pages.append(clean_page)

    if not collapsed_pages:
        return None

    combined = pd.concat(collapsed_pages, ignore_index=True)
    classified = classify_and_assign(combined)

    company_rows = classified[classified["RowType"].isin(["company_row", "tranche_continuation"])]
    total = company_rows["Fair Value"].apply(to_float).sum()
    return total
