import json

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models.score_report import ScoreReport
from app.models.user import User
from app.schemas.scoring import ScoreInput
from app.services.scoring import calculate_score
from app.services.ml import predict_risk

router = APIRouter(prefix="/score", tags=["Scoring"])


@router.post("/calculate")
def score_calculate(
    payload: ScoreInput,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = calculate_score(
        missed_payments_12m=payload.missedPayments12m,
        utilisation_pct=payload.utilisationPct,
        credit_age_years=payload.creditAgeYears,
        hard_inquiries_12m=payload.hardInquiries12m,
        annual_income=payload.annualIncome,
        total_debt=payload.totalDebt,
    )
    response = {
        "score": result.score,
        "band": result.band,
        "subscores": result.subscores,
        "points": result.points,
        "recommendations": result.recommendations,
        "ml": predict_risk(payload),
    }
    db.add(ScoreReport(user_id=user.id, inputs_json=payload.model_dump_json(),
                       result_json=json.dumps(response), final_score=result.score))
    db.commit()
    return response
