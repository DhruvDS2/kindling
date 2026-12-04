"""PQL (product-qualified lead) score for free schools.

A rules score from 0 to 100 with its top 3 reasons. The idea:
  one excited teacher is a user; several teachers whose students actually use
  the product, plus an admin showing up, is an account ready to buy.

Weights were set by reasoning about the motion, not tuned on backtest results.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from kindling import config as C

READY_THRESHOLD     = C.PQL_READY_THRESHOLD
ADMIN_READY_THRESHOLD = C.PQL_ADMIN_READY_THRESHOLD
BREADTH_MAX         = C.PQL_BREADTH_MAX
BREADTH_CAP         = C.PQL_BREADTH_CAP
DEPTH_MAX           = C.PQL_DEPTH_MAX
DEPTH_CAP           = C.PQL_DEPTH_CAP
ADMIN_POINTS        = C.PQL_ADMIN_POINTS
MOMENTUM_POINTS     = C.PQL_MOMENTUM_POINTS
BUILD_NO_USE_PENALTY = C.PQL_BUILD_NO_USE


def _reasons(row) -> list[tuple[float, str, float]]:
    """(points earned, reason, most points this reason can give)."""
    r = []
    a, aha = int(row.active_teachers), int(row.aha_teachers)
    if a:
        r.append((BREADTH_MAX * min(a, BREADTH_CAP) / BREADTH_CAP,
                  f"{a} teacher{'s' if a != 1 else ''} active in the window", BREADTH_MAX))
    if aha:
        r.append((DEPTH_MAX * min(aha, DEPTH_CAP) / DEPTH_CAP,
                  f"{aha} teacher{'s' if aha != 1 else ''} with heavy student use "
                  f"({int(row.student_sessions)} student sessions)", DEPTH_MAX))
    if pd.notna(row.admin_signed_up_on):
        r.append((ADMIN_POINTS, "An admin signed up", ADMIN_POINTS))
    if a >= 2 and a > row.active_teachers_prev:
        r.append((MOMENTUM_POINTS, f"Spreading: {int(row.active_teachers_prev)} → {a} active teachers",
                  MOMENTUM_POINTS))
    if row.tutors_created >= 20 and row.student_sessions < row.tutors_created:
        r.append((BUILD_NO_USE_PENALTY,
                  f"{int(row.tutors_created)} tutors built but only {int(row.student_sessions)} student sessions",
                  0))
    return r


def _details(r: list[tuple[float, str, float]]) -> list[dict]:
    """Every reason with its points, biggest effect first. reasons = the first 3 texts."""
    ranked = sorted(r, key=lambda x: abs(x[0]), reverse=True)
    return [{"text": t, "points": round(p, 1), "max_points": m} for p, t, m in ranked]


def score(features: pd.DataFrame, admin_threshold: int | None = None) -> pd.DataFrame:
    """Score free, not-yet-converted schools. Expects output of features.account_features.

    admin_threshold: when set, a school where an admin has signed up is also
    "Ready" at this lower score (run 3). Off by default. ready_rule says which
    rule made a school Ready: "score" or "admin".
    """
    df = features[(features.plan_at_start == "free")
                  & features.converted_on.isna()
                  & features.first_signup.notna()].copy()
    if df.empty:  # e.g. before any free school has signed up
        return df.assign(pql_score=pd.Series(dtype=int), reasons=pd.Series(dtype=object),
                         reason_details=pd.Series(dtype=object),
                         status=pd.Series(dtype=object), ready_rule=pd.Series(dtype=object))
    reasons = df.apply(_reasons, axis=1)
    df["pql_score"] = reasons.apply(lambda r: round(min(max(sum(p for p, _, _ in r), 0), 100)))
    df["reason_details"] = reasons.apply(_details)
    df["reasons"] = df.reason_details.apply(lambda d: [x["text"] for x in d[:3]])
    by_score = df.pql_score >= READY_THRESHOLD
    by_admin = pd.Series(False, index=df.index)
    if admin_threshold is not None:
        by_admin = ~by_score & df.admin_signed_up_on.notna() & (df.pql_score >= admin_threshold)
    df["status"] = np.where(by_score | by_admin, "Ready", "Not yet")
    df["ready_rule"] = np.where(by_score, "score", np.where(by_admin, "admin", None))
    return df


def rank(scored: pd.DataFrame) -> pd.DataFrame:
    """The one PQL ranking: highest score first; equal scores go to the school whose students
    used it more (student_sessions), then school_id so the order never depends on row order."""
    return scored.sort_values(["pql_score", "student_sessions", "school_id"],
                              ascending=[False, False, True])


def naive_activation(features: pd.DataFrame) -> pd.DataFrame:
    """Baseline most teams start with: flag any free school that built 5+ tutors in the window."""
    df = features[(features.plan_at_start == "free")
                  & features.converted_on.isna()
                  & features.first_signup.notna()].copy()
    df["pql_score"] = (df.tutors_created >= 5).astype(int) * 100
    df["reasons"] = df.tutors_created.apply(lambda n: [f"{int(n)} tutors built"])
    df["status"] = df.pql_score.apply(lambda s: "Ready" if s >= READY_THRESHOLD else "Not yet")
    return df
