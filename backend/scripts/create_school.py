from app.db.session import SessionLocal
from app.models.school import School

db = SessionLocal()

try:
    school = School(
        name="EduNova Demo School",
        code="EDU001",
        email="admin@edunova.com",
        phone="0550000000",
        address="Algeria",
        language="fr",
        timezone="Africa/Algiers",
        currency="DZD",
        subscription_plan="premium",
        is_active=True,
    )

    db.add(school)
    db.commit()
    db.refresh(school)

    print("✅ School created!")
    print("ID:", school.id)

finally:
    db.close()
