# Project Progress

Completed: Authentication, Roles, Permissions, Schools, Users, Teachers, Students, Academic Years, Programs, Subjects, Levels, Groups, Enrollments, Sessions, Attendance, Billing.

DDD Foundation (EDU-001): Created domains/ package structure under backend/app/domains/ with academic/, enrollment/, attendance/, finance/, assessment/, reception/, reporting/, notification/, shared/ domains. Added shared kernel sub-packages: domain/, application/, infrastructure/.

Program Aggregate Root (EDU-002): Created domain layer under app/domains/academic/. Includes Program entity, ProgramCode value object (frozen dataclass with validation), ProgramRepository interface, ProgramService interface, ProgramPolicy interface. Pure Python domain layer — no FastAPI/SQLAlchemy/Pydantic/Alembic.

Next: EDU-003 - Academic Engine.
