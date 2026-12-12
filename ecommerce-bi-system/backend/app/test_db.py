from pathlib import Path
import sys
from sqlalchemy import text

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import engine  # noqa: E402


def main():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print(f"Database connected successfully ({engine.dialect.name})!")


if __name__ == "__main__":
    main()
