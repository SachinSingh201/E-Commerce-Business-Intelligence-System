from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ...core.database import get_db
from ...services.forecast_service import ForecastService

router = APIRouter()


@router.get("/")
def get_forecast(
    periods: int = Query(30, ge=7, le=180),
    refresh: bool = Query(False),
    db: Session = Depends(get_db),
):
    return ForecastService.forecast_sales(db, periods=periods, refresh=refresh)
