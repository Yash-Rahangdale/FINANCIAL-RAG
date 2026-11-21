import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS filings (
    accession       TEXT PRIMARY KEY,
    ticker          TEXT NOT NULL,
    cik             TEXT NOT NULL,
    form_type       TEXT NOT NULL,
    filing_date     TEXT NOT NULL,
    period_end      TEXT NOT NULL,
    primary_doc_url TEXT,
    filing_summary_url TEXT,
    fetched_at      TEXT
);

CREATE TABLE IF NOT EXISTS filing_amendments (
    accession       TEXT PRIMARY KEY,
    ticker          TEXT NOT NULL,
    cik             TEXT NOT NULL,
    form_type       TEXT NOT NULL,
    filing_date     TEXT NOT NULL,
    period_end      TEXT NOT NULL,
    primary_doc_url TEXT,
    fetched_at      TEXT
);

CREATE TABLE IF NOT EXISTS portfolio_holdings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    accession       TEXT NOT NULL REFERENCES filings(accession),
    ticker          TEXT NOT NULL,
    issuer          TEXT NOT NULL,
    industry        TEXT,
    investment_type TEXT,
    reference_rate  TEXT,
    spread_pct      REAL,
    interest_rate_pct REAL,
    pik_rate        REAL,
    principal       REAL,
    cost            REAL,
    fair_value      REAL,
    non_accrual     INTEGER DEFAULT 0,
    risk_rating     TEXT,
    UNIQUE(accession, issuer, investment_type, reference_rate, principal)
);

CREATE TABLE IF NOT EXISTS financial_metrics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    accession       TEXT REFERENCES filings(accession),
    ticker          TEXT NOT NULL,
    metric_name     TEXT NOT NULL,
    xbrl_tag        TEXT,
    value           REAL,
    period_end      TEXT NOT NULL,
    UNIQUE(accession, metric_name)
);

CREATE TABLE IF NOT EXISTS silent_restatement_checks (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker              TEXT NOT NULL,
    metric_name         TEXT NOT NULL DEFAULT 'fair_value',
    period_end          TEXT NOT NULL,
    source_accession    TEXT NOT NULL,
    source_filing_period TEXT NOT NULL,
    value               REAL,
    checked_at          TEXT
);

CREATE TABLE IF NOT EXISTS data_quality_checks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    accession       TEXT REFERENCES filings(accession),
    check_name      TEXT NOT NULL,
    expected_value  REAL,
    actual_value    REAL,
    diff_pct        REAL,
    passed          INTEGER,
    checked_at      TEXT
);
"""


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    cur = conn.execute(f"PRAGMA table_info({table})")
    return {row[1] for row in cur.fetchall()}


def _migrate(conn: sqlite3.Connection) -> None:
    existing = _column_names(conn, "portfolio_holdings")
    if "pik_rate" not in existing:
        conn.execute("ALTER TABLE portfolio_holdings ADD COLUMN pik_rate REAL")

    amendments_cols = _column_names(conn, "filing_amendments")
    if "reason" not in amendments_cols:
        conn.execute("ALTER TABLE filing_amendments ADD COLUMN reason TEXT")
    if "is_financial_restatement" not in amendments_cols:
        conn.execute("ALTER TABLE filing_amendments ADD COLUMN is_financial_restatement INTEGER")
    if "summary" not in amendments_cols:
        conn.execute("ALTER TABLE filing_amendments ADD COLUMN summary TEXT")

    try:
        restatement_cols = _column_names(conn, "silent_restatement_checks")
        if "metric_name" not in restatement_cols:
            conn.execute(
                "ALTER TABLE silent_restatement_checks ADD COLUMN metric_name TEXT NOT NULL DEFAULT 'fair_value'"
            )
    except sqlite3.OperationalError:
        pass

    conn.commit()


def init_db(db_path: str = "parsed/dd_platform.db") -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    _migrate(conn)
    return conn


if __name__ == "__main__":
    conn = init_db()
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    print([r[0] for r in cur.fetchall()])
    conn.close()
