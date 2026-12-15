import json
from datetime import timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.db.session import get_db
from app.models.score_report import ScoreReport
from app.models.user import User

router = APIRouter(prefix="/history", tags=["History"])


@router.get("")
def list_history(
    limit: int = Query(10, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(ScoreReport).where(ScoreReport.user_id == user.id)
        .order_by(ScoreReport.id.desc()).limit(limit)
    )
    return [
        {
            "id": row.id,
            "created_at": row.created_at.replace(tzinfo=timezone.utc).isoformat(),
            "final_score": row.final_score,
            "inputs": json.loads(row.inputs_json),
            "results": json.loads(row.result_json),
        }
        for row in rows
    ]
