from app.services.scoring import calculate_score 

def test_score_range_is_valid():
    r = calculate_score(
        missed_payments_12m=0,
        utilisation_pct=20,
        credit_age_years=5,
        hard_inquiries_12m=1,
        annual_income=30000,
        total_debt=2000,
    )
    assert 0 <= r.score <= 1000


def test_example_case_returns_expected_band():
    r = calculate_score(
        missed_payments_12m=0,
        utilisation_pct=35,
        credit_age_years=2,
        hard_inquiries_12m=2,
        annual_income=24000,
        total_debt=6000,
    )
    assert r.band in {"Poor", "Fair", "Good", "Excellent"}
    assert r.band == "Excellent"
    
def test_missed_payments_reduce_score():
    good = calculate_score(
        missed_payments_12m=0,
        utilisation_pct=10,
        credit_age_years=5,
        hard_inquiries_12m=0,
        annual_income=30000,
        total_debt=1000,
    )
    bad = calculate_score(
        missed_payments_12m=3,
        utilisation_pct=10,
        credit_age_years=5,
        hard_inquiries_12m=0,
        annual_income=30000,
        total_debt=1000,
    )
    assert bad.score < good.score

def test_high_utilisation_reduces_score():
    low = calculate_score(
        missed_payments_12m=0,
        utilisation_pct=10,
        credit_age_years=5,
        hard_inquiries_12m=0,
        annual_income=30000,
        total_debt=1000,
    )
    high = calculate_score(
        missed_payments_12m=0,
        utilisation_pct=90,
        credit_age_years=5,
        hard_inquiries_12m=0,
        annual_income=30000,
        total_debt=1000,
    )
    assert high.score < low.score