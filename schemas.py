from pydantic import BaseModel

class ProductCreate(BaseModel):
    name: str
    description: str = ""
    quantity: int = 0
    min_quantity: int = 0