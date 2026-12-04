"""Weekly PQL snapshots (table pql_snapshots): the history behind the Pipeline screen.

POST /snapshot/pql writes one week; this module is what it calls. Run it directly to seed
the demo weeks before the API starts (DuckDB lets one process write, so do it first):

    python3 -m kindling.snapshots                          # the 5 Mondays up to the demo date
    python3 -m kindling.snapshots 2026-02-09 2026-02-16    # or the Mondays you name

Idempotent: a week's rows are replaced, never duplicated.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta

from kindling import config as C, pql
from kindling.features import account_features, connect

DDL = """
CREATE TABLE IF NOT EXISTS pql_snapshots (
    as_of     DATE NOT NULL,
    school_id TEXT NOT NULL,
    name      TEXT NOT NULL,
    pql_score INT  NOT NULL,
    status    TEXT NOT NULL,
    PRIMARY KEY (as_of, school_id)
)
"""

# Jan 5 (the first Monday back from winter break) through Feb 2, 2026.
DEMO_WEEKS = [C.DEMO_AS_OF - timedelta(weeks=k) for k in range(4, -1, -1)]


def write(con, d: date) -> int:
    """Score every free school as of d and replace that week's snapshot. Returns the row count."""
    scored = pql.rank(pql.score(account_features(con, [d], mode="school_days")))
    rows = [(d, r.school_id, r["name"], int(r.pql_score), r.status) for _, r in scored.iterrows()]
    con.execute(DDL)
    con.execute("BEGIN TRANSACTION")
    con.execute("DELETE FROM pql_snapshots WHERE as_of = CAST(? AS DATE)", [d])
    if rows:
        con.executemany("INSERT INTO pql_snapshots VALUES (?, ?, ?, ?, ?)", rows)
    con.execute("COMMIT")
    return len(rows)


def seed(days: list[date]) -> dict[date, int]:
    con = connect(read_only=False)
    try:
        return {d: write(con, d) for d in days}
    finally:
        con.close()


if __name__ == "__main__":
    days = [date.fromisoformat(a) for a in sys.argv[1:]] or DEMO_WEEKS
    for d, n in seed(days).items():
        print(f"pql_snapshots {d}: {n} schools")
