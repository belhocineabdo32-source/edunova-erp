from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.school import School
from app.models.user import User

db = SessionLocal()

try:
    # البحث عن أول مدرسة
    school = db.query(School).first()

    if school is None:
        print("❌ No school found. Create a school first.")
        exit()

    # التحقق من وجود المدير
    existing = db.query(User).filter(User.email == "admin@edunova.com").first()

    if existing:
        print("✅ Admin already exists.")
        exit()

    admin = User(
        school_id=school.id,
        first_name="System",
        last_name="Administrator",
        email="admin@edunova.com",
        phone="0550000000",
        password_hash=hash_password("Admin123!"),
        is_active=True,
        is_superuser=True,
    )

    db.add(admin)
    db.commit()

    print("✅ Admin created successfully!")
    print("Email: admin@edunova.com")
    print("Password: Admin123!")

finally:
    db.close()
