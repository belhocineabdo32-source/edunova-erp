from fastapi import FastAPI

from app.core.config import settings

from app.db import base as _db_base  # noqa: F401
from app.handlers import register_exception_handlers
from app.api.v1.auth import router as auth_router
from app.api.v1.students import router as students_router
from app.api.v1.teachers import router as teachers_router
from app.api.v1.academic_years import router as academic_years_router
from app.api.v1.programs import (
    router as programs_router,
)
from app.api.v1.classes import (
    router as classes_router,
)
from app.api.v1.levels import router as levels_router
from app.api.v1.groups import router as groups_router
from app.api.v1.enrollments import router as enrollments_router
from app.api.v1.attendance import router as attendance_router
from app.api.v1.billing import router as billing_router


app: FastAPI = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

# Register exception handlers
register_exception_handlers(app)

# Register routers
app.include_router(auth_router)
app.include_router(students_router)
app.include_router(teachers_router)
app.include_router(academic_years_router)
app.include_router(programs_router)
app.include_router(classes_router)
app.include_router(levels_router)
app.include_router(groups_router)
app.include_router(enrollments_router)
app.include_router(attendance_router)
app.include_router(billing_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to EduNova ERP",
        "version": settings.APP_VERSION,
    }


@app.get("/health")
def health():
    return {
        "status": "OK",
        "database": "Configured",
    }
