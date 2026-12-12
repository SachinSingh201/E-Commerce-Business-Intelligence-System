from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ...core.database import get_db
from ...services.segmentation_service import SegmentationService

router = APIRouter()


@router.get("/segmentation")
def get_customer_segmentation(
    clusters: int = Query(4, ge=1, le=8),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return SegmentationService.perform_rfm_segmentation(
        db, n_clusters=clusters, sample_limit=limit
    )


@router.get("/latest")
def get_latest_customers(limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    return SegmentationService.get_latest_customers(db, limit=limit)
