from database import engine
from models import Base

print("Создаю таблицу в базе данных...")
Base.metadata.create_all(bind=engine)
print('Готово!')
