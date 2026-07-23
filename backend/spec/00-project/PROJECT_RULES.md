# EduNova ERP - Project Rules

- API -> Service -> Repository -> Database
- Repository never commits.
- Only UnitOfWork commits.
- Business logic belongs in Services.
- Python 3.14, FastAPI, SQLAlchemy 2, Pydantic v2, PostgreSQL.
- Every feature: Model, Schema, Repository, Service, API, Exceptions, Migration, Tests.
