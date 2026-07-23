from datetime import UTC, date, datetime
from decimal import Decimal

from app.models.attendance import AttendanceStatus
from app.models.billing import Invoice
from app.models.enrollment import EnrollmentStatus
from app.models.group import Group, GroupStatus
from app.models.level import Level
from app.models.program import Program
from app.models.student import Gender, Student
from app.models.subject import Subject
from app.schemas.enrollment import EnrollmentCreate
from app.schemas.attendance import AttendanceRecordCreate, LearningSessionCreate
from app.schemas.billing import ContractCreate, PaymentCreate
from app.services.attendance_service import AttendanceService
from app.services.billing_service import BillingService
from app.services.enrollment_service import EnrollmentService
from tests.factories.school_factory import SchoolFactory


def test_transfer_group_preserves_assignment_history(db):
    school = SchoolFactory.create(db)
    program = Program(school_id=school.id, code="ENG", name="English")
    subject = Subject(school_id=school.id, code="EN", name="English")
    student = Student(
        school_id=school.id,
        student_code="S-001",
        first_name="Amina",
        last_name="Benali",
        gender=Gender.FEMALE,
    )
    db.add_all([program, subject, student])
    db.commit()

    level = Level(
        school_id=school.id,
        program_id=program.id,
        code="A1",
        name="Beginner",
    )
    db.add(level)
    db.commit()

    first_group = Group(
        school_id=school.id,
        subject_id=subject.id,
        program_id=program.id,
        level_id=level.id,
        code="A1-A",
        name="A1 Morning",
        status=GroupStatus.OPEN,
    )
    second_group = Group(
        school_id=school.id,
        subject_id=subject.id,
        program_id=program.id,
        level_id=level.id,
        code="A1-B",
        name="A1 Evening",
        status=GroupStatus.OPEN,
    )
    db.add_all([first_group, second_group])
    db.commit()

    service = EnrollmentService(db)
    enrollment = service.create_enrollment(
        school.id,
        EnrollmentCreate(
            student_id=student.id,
            subject_id=subject.id,
            program_id=program.id,
            level_id=level.id,
            group_id=first_group.id,
            status=EnrollmentStatus.WAITING_PAYMENT,
        ),
    )

    transferred = service.transfer_group(enrollment.id, school.id, second_group.id)

    assert transferred.current_group_id == second_group.id
    assert len(transferred.group_assignments) == 2
    assert transferred.group_assignments[0].ended_at is not None
    assert transferred.group_assignments[1].ended_at is None

    service.activate(enrollment.id, school.id)
    attendance_service = AttendanceService(db)
    session = attendance_service.create_session(
        school.id,
        LearningSessionCreate(
            group_id=second_group.id,
            starts_at=datetime.now(UTC),
            duration_minutes=60,
        ),
    )
    record = attendance_service.record_attendance(
        school.id,
        AttendanceRecordCreate(
            enrollment_id=enrollment.id,
            session_id=session.id,
            status=AttendanceStatus.PRESENT,
        ),
    )

    assert record.enrollment_id == enrollment.id
    assert record.session_id == session.id

    billing_service = BillingService(db)
    contract = billing_service.create_contract(
        school.id,
        ContractCreate(
            enrollment_id=enrollment.id,
            base_amount=Decimal("1000.00"),
            due_date=date.today(),
        ),
    )
    invoice = db.query(Invoice).filter(Invoice.contract_id == contract.id).one()
    billing_service.record_payment(
        invoice.id,
        school.id,
        PaymentCreate(amount=Decimal("400.00"), method="cash"),
    )

    assert invoice.balance == Decimal("600.00")
