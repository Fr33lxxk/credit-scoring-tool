from dataclasses import dataclass
from typing import Dict, List


WEIGHTS = {
    "payment": 0.35,
    "utilisation": 0.30,
    "credit_length": 0.15,
    "inquiries": 0.10,
    "affordability": 0.10,
}


@dataclass(frozen=True)
class ScoreResult:
    score: int                 # 0-1000
    band: str                  # Poor/Fair/Good/Excellent
    subscores: Dict[str, int]  # 0-100 per factor
    points: Dict[str, int]     # contribution out of 1000
    recommendations: List[str]


def _band(score_0_1000: int) -> str:
    if score_0_1000 <= 499:
        return "Poor"
    if score_0_1000 <= 649:
        return "Fair"
    if score_0_1000 <= 799:
        return "Good"
    return "Excellent"


def _payment_subscore(missed: int) -> int:
    if missed == 0:
        return 100
    if missed == 1:
        return 70
    if missed == 2:
        return 50
    return 30


def _utilisation_subscore(util_pct: float) -> int:
    if util_pct <= 9:
        return 100
    if util_pct <= 29:
        return 85
    if util_pct <= 49:
        return 70
    if util_pct <= 74:
        return 50
    return 30


def _credit_length_subscore(years: float) -> int:
    if years < 1:
        return 30
    if years < 3:
        return 55
    if years < 7:
        return 75
    return 100


def _inquiries_subscore(inq: int) -> int:
    if inq == 0:
        return 100
    if inq == 1:
        return 90
    if inq == 2:
        return 80
    if inq == 3:
        return 65
    if inq <= 5:
        return 50
    return 35


def _affordability_subscore(annual_income: float, total_debt: float) -> int:
    dti = total_debt / annual_income  # debt-to-income ratio
    if dti <= 0.10:
        return 100
    if dti <= 0.25:
        return 85
    if dti <= 0.40:
        return 70
    if dti <= 0.60:
        return 50
    return 30


def _recommendations(subscores: Dict[str, int]) -> List[str]:
    recs: List[str] = []

    if subscores["payment"] <= 70:
        recs.append("Improve repayment consistency: avoid missed payments and pay on time.")
    if subscores["utilisation"] <= 70:
        recs.append("Reduce credit utilisation below 30% (ideally under 10–20%).")
    if subscores["credit_length"] <= 55:
        recs.append("Maintain older accounts to build credit history length over time.")
    if subscores["inquiries"] <= 65:
        recs.append("Limit new credit applications to reduce hard inquiries.")
    if subscores["affordability"] <= 70:
        recs.append("Lower total debt relative to income (reduce balances and manage borrowing).")

    # Keep the original factor priority order.
    return recs[:3] if recs else ["Your credit factors look healthy — keep maintaining good habits."]


def calculate_score(
    *,
    missed_payments_12m: int,
    utilisation_pct: float,
    credit_age_years: float,
    hard_inquiries_12m: int,
    annual_income: float,
    total_debt: float,
) -> ScoreResult:
    subscores = {
        "payment": _payment_subscore(missed_payments_12m),
        "utilisation": _utilisation_subscore(utilisation_pct),
        "credit_length": _credit_length_subscore(credit_age_years),
        "inquiries": _inquiries_subscore(hard_inquiries_12m),
        "affordability": _affordability_subscore(annual_income, total_debt),
    }

    weighted_0_100 = sum(subscores[k] * WEIGHTS[k] for k in subscores)
    score_0_1000 = int(round(weighted_0_100 * 10))

    points = {k: int(round(subscores[k] * WEIGHTS[k] * 10)) for k in subscores}

    return ScoreResult(
        score=score_0_1000,
        band=_band(score_0_1000),
        subscores=subscores,
        points=points,
        recommendations=_recommendations(subscores),
    )
