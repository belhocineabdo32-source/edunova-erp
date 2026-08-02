from dataclasses import dataclass

from app.domains.shared.domain_event import DomainEvent


@dataclass(frozen=True, kw_only=True)
class InquiryReceived(DomainEvent):
    inquiry_id: str
    student_name: str
    source: str
