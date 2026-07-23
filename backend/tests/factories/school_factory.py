from app.models.school import School


class SchoolFactory:
    @staticmethod
    def create(db, **kwargs) -> School:

        school = School(
            name=kwargs.get("name", "Modern Algerian School"),
            code=kwargs.get("code", "MAS001"),
            email=kwargs.get("email", "school@test.com"),
            phone=kwargs.get("phone", "0550000000"),
            address=kwargs.get("address", "Algeria"),
            language=kwargs.get("language", "fr"),
            timezone=kwargs.get("timezone", "Africa/Algiers"),
            currency=kwargs.get("currency", "DZD"),
        )

        db.add(school)
        db.commit()
        db.refresh(school)

        return school
