from sqlalchemy import Column, String, Integer, Float
from ..core.database import Base


class GeolocationCentroid(Base):
    __tablename__ = "geolocation_centroids"

    zip_code_prefix = Column(Integer, primary_key=True)
    lat = Column(Float)
    lng = Column(Float)
    city = Column(String(100))
    state = Column(String(10))
