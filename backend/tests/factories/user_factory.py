from app.models.user import User
from tests.factories.school_factory import SchoolFactory


class UserFactory:
    @staticmethod
    def create(db, school=None, **kwargs) -> User:

        if school is None:
            school = SchoolFactory.create(db)

        user = User(
            school_id=school.id,
            first_name=kwargs.get("first_name", "Admin"),
            last_name=kwargs.get("last_name", "User"),
            email=kwargs.get("email", "admin@test.com"),
            password_hash=kwargs.get("password_hash", "hashed_password"),
            is_active=kwargs.get("is_active", True),
            is_superuser=kwargs.get("is_superuser", False),
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user
