from sqlalchemy import Column, String, Integer
from ..core.database import Base


class Seller(Base):
    __tablename__ = "sellers"

    seller_id = Column(String(50), primary_key=True)
    seller_zip_code_prefix = Column(Integer)
    seller_city = Column(String(100))
    seller_state = Column(String(10))
