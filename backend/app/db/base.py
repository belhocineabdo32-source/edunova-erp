from app.db.session import Base


print("=== REGISTERED TABLES ===")
print(list(Base.metadata.tables.keys()))
