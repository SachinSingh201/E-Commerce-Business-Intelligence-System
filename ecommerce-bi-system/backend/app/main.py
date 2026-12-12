import asyncio
from contextlib import asynccontextmanager
from typing import List
from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session

from .api.routes import customers, dashboard, forecasting, operations, sales
from .core.config import REPO_ROOT, settings
from .core.database import Base, engine, get_db
from .models import Customer, Order, OrderReview, Product, Seller  # noqa: F401
from .services.realtime_service import broadcast_kpi_updates


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        stale: List[WebSocket] = []
        for connection in list(self.active_connections):
            try:
                await connection.send_text(message)
            except Exception:
                stale.append(connection)
        for conn in stale:
            self.disconnect(conn)


manager = ConnectionManager()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    task = asyncio.create_task(broadcast_kpi_updates(manager))
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False if settings.cors_origins_list == ["*"] else True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(sales.router, prefix="/api/sales", tags=["Sales"])
app.include_router(forecasting.router, prefix="/api/forecast", tags=["Forecasting"])
app.include_router(customers.router, prefix="/api/customers", tags=["Customers"])
app.include_router(operations.router, prefix="/api/operations", tags=["Operations"])


@app.get("/")
def read_root():
    return {
        "service": settings.PROJECT_NAME,
        "company": settings.COMPANY_NAME,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    return {
        "status": "healthy",
        "database_dialect": db.bind.dialect.name if db.bind else "unknown",
        "orders": int(db.query(func.count(Order.order_id)).scalar() or 0),
        "customers": int(db.query(func.count(Customer.customer_id)).scalar() or 0),
        "sellers": int(db.query(func.count(Seller.seller_id)).scalar() or 0),
        "products": int(db.query(func.count(Product.product_id)).scalar() or 0),
        "reviews": int(db.query(func.count(OrderReview.review_id)).scalar() or 0),
    }


docs_dir = REPO_ROOT / "docs"
if docs_dir.exists():
    app.mount("/showcase", StaticFiles(directory=str(docs_dir), html=True), name="showcase")
