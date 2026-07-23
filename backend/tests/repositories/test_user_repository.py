from app.repositories.user_repository import UserRepository
from tests.factories.user_factory import UserFactory


def test_get_by_email(db):
    user = UserFactory.create(
        db,
        email="admin@edunova.com",
    )

    repo = UserRepository(db)

    result = repo.get_by_email("admin@edunova.com")

    assert result is not None
    assert result.id == user.id
    assert result.email == "admin@edunova.com"


def test_exists_email(db):
    UserFactory.create(
        db,
        email="admin@edunova.com",
    )

    repo = UserRepository(db)

    assert repo.exists_email("admin@edunova.com") is True
    assert repo.exists_email("missing@edunova.com") is False
