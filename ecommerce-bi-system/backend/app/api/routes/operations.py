from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ...core.database import get_db
from ...services.operations_service import OperationsService

router = APIRouter()


@router.get("/sellers")
def get_top_sellers(limit: int = Query(15, ge=1, le=100), db: Session = Depends(get_db)):
    return OperationsService.get_top_sellers(db, limit=limit)


@router.get("/geo")
def get_geo_performance(db: Session = Depends(get_db)):
    return OperationsService.get_geo_performance(db)


@router.get("/delivery-sla")
def get_delivery_sla_impact(db: Session = Depends(get_db)):
    return OperationsService.get_delivery_sla_impact(db)
