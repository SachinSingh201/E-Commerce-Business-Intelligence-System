from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session
from ...core.database import get_db
from ...services.sales_service import SalesService
from ...services.upload_service import UploadService

router = APIRouter()


@router.get("/monthly")
def get_monthly_sales(db: Session = Depends(get_db)):
    return SalesService.get_monthly_sales(db)


@router.get("/category")
def get_sales_by_category(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return SalesService.get_sales_by_category(db, limit=limit)


@router.get("/payments")
def get_payment_breakdown(db: Session = Depends(get_db)):
    return SalesService.get_payment_breakdown(db)


@router.post("/upload")
async def upload_sales_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload a CSV file.")

    try:
        content = await file.read()
        result = UploadService.process_sales_csv(db, content)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
