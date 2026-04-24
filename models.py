from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Product(Base):
    __tablename__ = 'products'

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, default='')
    quantity = Column(Integer, default=0)
    min_quantity = Column(Integer, default=0)
    is_low_stock = Column(Boolean, default=False)

    transactions = relationship("Transaction", back_populates="product")

    def update_low_stock_flag(self):
        self.is_low_stock = (self.quantity < self.min_quantity)

    def add_quantity(self, amount: int):
        self.quantity += amount
        self.update_low_stock_flag()

    def subtract_quantity(self, amount: int):
        self.quantity -= amount
        self.update_low_stock_flag()

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    transaction_type = Column(String, nullable=False)
    amount = Column(Integer, nullable=False)
    old_quantity = Column(Integer, nullable=False)
    new_quantity = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    product= relationship("Product", back_populates="transactions")