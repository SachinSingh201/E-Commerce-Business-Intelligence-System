import asyncio
import json
from datetime import datetime, timezone
from ..core.database import SessionLocal
from .kpi_service import KPIService


async def broadcast_kpi_updates(manager):
    """Periodically fetch KPIs and broadcast to active WebSocket clients."""
    while True:
        try:
            if manager.active_connections:
                db = SessionLocal()
                try:
                    kpis = KPIService.get_kpi_summary(db)
                    message = {
                        "type": "kpi_update",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "data": kpis,
                    }
                    await manager.broadcast(json.dumps(message))
                finally:
                    db.close()
        except asyncio.CancelledError:
            break
        except Exception as exc:
            print(f"Error in broadcast_kpi_updates: {exc}")

        await asyncio.sleep(10)
