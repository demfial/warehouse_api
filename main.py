from fastapi import FastAPI, HTTPException
from database import SessionLocal
from models import Product, Transaction
from schemas import ProductCreate
from enum import Enum

def log_transaction(db, product_id, transaction_type, amount, old_quantity, new_quantity):
    transaction = Transaction(
        product_id=product_id,
        transaction_type=transaction_type,
        amount=amount,
        old_quantity=old_quantity,
        new_quantity=new_quantity
    )
    db.add(transaction)

class SearchMode(str, Enum):
    contains = "contains"
    icontains = "icontains"
    exact = "exact"
    startswith = "startswith"

app = FastAPI()

@app.get("/")
def start():
    return {"message": "Склад запущен"}

@app.post("/products")
def create_product(product_data: ProductCreate):
    db = SessionLocal()
    product = Product(
        name=product_data.name,
        description=product_data.description,
        quantity=product_data.quantity,
        min_quantity=product_data.min_quantity,
    )
    product.is_low_stock = (product.quantity < product.min_quantity)

    db.add(product)
    db.commit()
    db.refresh(product)
    db.close()
    return product

@app.get("/products")
def get_all_products(
        search: str = None,
        mode: SearchMode = SearchMode.icontains,
        skip: int = 0,
        limit: int = 2,
        sort: str = None,
        order: str = "asc"):

    MAX_LIMIT = 100
    if limit > MAX_LIMIT:
        raise HTTPException(
            status_code=400,
            detail=f"limit не должен превышать {MAX_LIMIT}"
        )

    db = SessionLocal()
    query = db.query(Product)

    if search:
        if mode == SearchMode.contains:
            query = query.filter(Product.name.contains(search))
        elif mode == SearchMode.icontains:
            query = query.filter(Product.name.ilike(f"%{search}%"))
        elif mode == SearchMode.exact:
            query = query.filter(Product.name == search)
        elif mode == SearchMode.startswith:
            query = query.filter(Product.name.startswith(search))

    total = query.count()

    if sort:
        if sort == "id":
            sort_column = Product.id
        elif sort == "name":
            sort_column = Product.name
        elif sort == "quantity":
            sort_column = Product.quantity
        elif sort == "min_quantity":
            sort_column = Product.min_quantity
        else:
            raise HTTPException(status_code=400, detail=f"Нельзя сортировать по полю {sort}")

        if order == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

    products = query.offset(skip).limit(limit).all()
    db.close()

    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": products
    }

@app.get("/products/low-stock")
def get_low_stock_products():
    db = SessionLocal()
    products = db.query(Product).filter(Product.is_low_stock == True).all()
    db.close()
    return products

@app.get("/products/{product_id}")
def get_one_product(product_id: int):
    db = SessionLocal()
    product = db.query(Product).filter(Product.id == product_id).first()
    db.close()

    if product is None:
        db.close()
        raise HTTPException(status_code=404, detail="Товар не найден")

    return product

@app.delete("/product/{product_id}")
def delete_product(product_id: int):
    db = SessionLocal()
    product = db.query(Product).filter(Product.id == product_id).first()

    if product is None:
        db.close()
        raise HTTPException(status_code=404, detail="Товар не найден")

    db.delete(product)
    db.commit()
    db.close()

    return {"message": f"Товар с id {product_id} удален"}

@app.put("/product/{product_id}")
def update_product(product_id: int, product_data: ProductCreate):
    db = SessionLocal()
    product = db.query(Product).filter(Product.id == product_id).first()

    if product is None:
        db.close()
        raise HTTPException(status_code=404, detail="Товар не найден")

    product.name = product_data.name
    product.description = product_data.description
    product.quantity = product_data.quantity
    product.min_quantity = product_data.min_quantity
    product.is_low_stock = (product_data.quantity < product_data.min_quantity)

    db.commit()
    db.refresh(product)
    db.close()

    return product

@app.post("/product/{product_id}/increment")
def increment_quantity(product_id: int, amount: int):
    if amount <= 0:
        raise HTTPException(status_code=404, detail="Сумма должна быть больше 0")

    db = SessionLocal()
    product = db.query(Product).filter(Product.id == product_id).first()

    if product is None:
        db.close()
        raise HTTPException(status_code=404, detail="Товар не найден")

    old_quantity = product.quantity
    product.add_quantity(amount)

    log_transaction(db, product_id, "increment", amount, old_quantity, product.quantity)

    db.commit()
    db.refresh(product)
    db.close()

    return product

@app.post("/product/{product_id}/decrement")
def decrement_quantity(product_id: int, amount: int):
    if amount <= 0:
        raise HTTPException(status_code=404, detail="Сумма должна быть больше 0")

    db = SessionLocal()
    product = db.query(Product).filter(Product.id == product_id).first()

    if product is None:
        db.close()
        raise HTTPException(status_code=404, detail="Товар не найден")

    if product.quantity - amount < 0:
        db.close()
        raise HTTPException(status_code=404, detail="Недостаточно товара на складе")

    old_quantity = product.quantity
    product.subtract_quantity(amount)

    log_transaction(db, product_id, "decrement", amount, old_quantity, product.quantity)

    db.commit()
    db.refresh(product)
    db.close()

    return product

@app.get("/products/{product_id}/transactions")
def get_product_transactions(
        product_id: int,
        skip: int = 0,
        limit: int = 20
):
    db = SessionLocal()

    product = db.query(Product).filter(Product.id == product_id).first()
    if product is None:
        db.close()
        raise HTTPException(status_code=404, detail="Товар не найден")

    transactions = (
        db.query(Transaction)
        .filter(Transaction.product_id == product_id)
        .order_by(Transaction.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    total = db.query(Transaction).filter(Transaction.product_id == product_id).count()

    db.close()

    return {
        "product_id": product_id,
        "product_name": product.name,
        "total": total,
        "skip": skip,
        "limit": limit,
        "transactions": transactions
    }