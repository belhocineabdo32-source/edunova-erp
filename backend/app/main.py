from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# BCMP-006 (Admission BC — ADR-033)
from app.api.v1 import admission as admission_api
from app.api.v1 import assessment as assessment_api

# BCMP-008 (Finance BC — ADR-035)
from app.api.v1 import finance as finance_api
from app.api.v1 import subjects as subjects_api
from app.api.v1.academic_years import router as academic_years_router
from app.api.v1.attendance import router as attendance_router
from app.api.v1.books import router as books_router  # ADR-044 Phase 2
from app.api.v1.certificates import router as certificates_router  # ADR-045 T4
from app.api.v1.classes import (
    router as classes_router,
)
from app.api.v1.curricula import router as curricula_router  # ADR-044 Phase 1
from app.api.v1.documents import router as documents_router  # ADR-045 T3
from app.api.v1.enrollments import router as enrollments_router
from app.api.v1.groups import router as groups_router

# New Identity API (ID-006)
from app.api.v1.identity import (
    auth_router as identity_auth_router,
)
from app.api.v1.identity import (
    authorization_router as identity_authorization_router,
)
from app.api.v1.identity import (
    register_identity_exception_handlers,
)
from app.api.v1.identity import (
    roles_router as identity_roles_router,
)
from app.api.v1.identity import (
    sessions_router as identity_sessions_router,
)
from app.api.v1.identity import (
    tenants_router as identity_tenants_router,
)
from app.api.v1.identity import (
    users_router as identity_users_router,
)
from app.api.v1.lessons import router as lessons_router  # BCMP-001 (Teaching BC)
from app.api.v1.levels import router as levels_router
from app.api.v1.programs import (
    router as programs_router,
)
from app.api.v1.receipts import router as receipts_router  # ADR-045 T5
from app.api.v1.reports import (
    operational_forms_router,
    reports_router,
)  # ADR-045 T2
from app.api.v1.scopes import router as scopes_router  # ADR-044 Phase 1
from app.api.v1.students import router as students_router
from app.api.v1.teacher_assignments import (
    router as teacher_assignments_router,
)  # ACT-28 (GOV-11)
from app.api.v1.teachers import router as teachers_router
from app.api.v1.templates import router as templates_router  # ADR-045 T1
from app.core.config import settings
from app.db import base as _db_base  # noqa: F401
from app.handlers import register_exception_handlers

app: FastAPI = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

# CORS — explicit allow-list (ADR-043). Origins come from the environment
# (CORS_ORIGINS, comma-separated). Default: the local Vite dev origin only.
# Never wildcard-with-credentials. No secrets in this configuration.
_cors_origins = [
    o.strip()
    for o in (getattr(settings, "CORS_ORIGINS", None) or "http://localhost:5173").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
register_exception_handlers(app)

# Register identity exception handlers
register_identity_exception_handlers(app)

# Register routers
app.include_router(students_router)
app.include_router(teachers_router)
app.include_router(academic_years_router)
app.include_router(programs_router)
app.include_router(curricula_router)  # ADR-044 Phase 1 (Q1)
app.include_router(classes_router)
app.include_router(levels_router)
app.include_router(scopes_router)  # ADR-044 Phase 1 (Q3)
app.include_router(books_router)  # ADR-044 Phase 2 (Books Configuration)
app.include_router(groups_router)
# ACT-28 (GOV-11) — the Group-owned teacher assignment. Registered after the
# groups router: the paths are Group-owned (``/groups/{id}/teachers``) plus one
# teacher-side read, and the gate stays ``groups.*`` on all four routes.
app.include_router(teacher_assignments_router)
app.include_router(enrollments_router)
app.include_router(attendance_router)
# BCMP-006 (Admission BC — ADR-033)
app.include_router(admission_api.router)
app.include_router(assessment_api.router)
app.include_router(lessons_router)  # BCMP-001 (Teaching BC)
# BCMP-008 (Finance BC — ADR-035)
app.include_router(finance_api.router)
# BCMP-009 (Subjects BC — ADR-036)
app.include_router(subjects_api.router)
app.include_router(templates_router)  # ADR-045 T1 (Template Management + Preview)
app.include_router(reports_router)  # ADR-045 T2 (Reports)
app.include_router(operational_forms_router)  # ADR-045 T2 (Operational Forms)
app.include_router(documents_router)  # ADR-045 T3 (Official Documents)
app.include_router(receipts_router)  # ADR-045 T5 (Payment Receipts)
app.include_router(certificates_router)  # ADR-045 T4 (Certificates/Attestations)
# New Identity API (ID-006)
app.include_router(identity_auth_router, prefix="/api/v1")
app.include_router(identity_users_router, prefix="/api/v1")
app.include_router(identity_roles_router, prefix="/api/v1")
app.include_router(identity_sessions_router, prefix="/api/v1")
app.include_router(identity_authorization_router, prefix="/api/v1")
app.include_router(identity_tenants_router, prefix="/api/v1")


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
