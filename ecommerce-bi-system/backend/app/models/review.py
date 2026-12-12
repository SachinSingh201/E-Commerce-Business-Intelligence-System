from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text
from ..core.database import Base


class OrderReview(Base):
    __tablename__ = "order_reviews"

    review_id = Column(String(50), primary_key=True)
    order_id = Column(String(50), ForeignKey("orders.order_id"), primary_key=True)
    review_score = Column(Integer)
    review_comment_title = Column(String(255))
    review_comment_message = Column(Text)
    review_creation_date = Column(DateTime)
    review_answer_timestamp = Column(DateTime)
