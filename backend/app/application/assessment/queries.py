from app.application.query import Query


class GetAssessmentByIdQuery(Query):
    def __init__(self, assessment_id: str) -> None:
        self.assessment_id = assessment_id


class ListAssessmentsQuery(Query):
    pass


class ListAssessmentsByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status


class ListAssessmentsByTypeQuery(Query):
    def __init__(self, assessment_type: str) -> None:
        self.assessment_type = assessment_type


class ListAssessmentsByGroupQuery(Query):
    def __init__(self, group_id: str) -> None:
        self.group_id = group_id


class ListAssessmentsByStudentQuery(Query):
    def __init__(self, student_id: str) -> None:
        self.student_id = student_id
