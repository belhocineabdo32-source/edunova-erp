from __future__ import annotations

from app.domains.workflow.entities.workflow_definition import WorkflowDefinition
from app.domains.workflow.value_objects.workflow_status import WorkflowStatus


class WorkflowPolicy:
    @staticmethod
    def can_publish(workflow: WorkflowDefinition) -> bool:
        if workflow.status == WorkflowStatus.ARCHIVED:
            return False
        if not workflow.versions:
            return False
        latest = max(workflow.versions, key=lambda v: v.version_number)
        return bool(latest.steps) and len(latest.steps) >= 2

    @staticmethod
    def can_archive(workflow: WorkflowDefinition) -> bool:
        return workflow.status != WorkflowStatus.ARCHIVED

    @staticmethod
    def can_create_version(workflow: WorkflowDefinition) -> bool:
        return workflow.status != WorkflowStatus.ARCHIVED

    @staticmethod
    def get_next_version_number(workflow: WorkflowDefinition) -> int:
        if not workflow.versions:
            return 1
        return max(v.version_number.value for v in workflow.versions) + 1

    @staticmethod
    def validate_step_sequence(step_orders: list[int]) -> bool:
        if not step_orders:
            return False
        sorted_orders = sorted(step_orders)
        for i, order in enumerate(sorted_orders):
            if order != i + 1:
                return False
        return True
