from fastapi import status

from app.exceptions.base import EduNovaException


class ContractNotFoundException(EduNovaException):
    def __init__(self):
        super().__init__(
            "Financial contract not found.",
            status.HTTP_404_NOT_FOUND,
            "CONTRACT_NOT_FOUND",
        )


class ContractAlreadyExistsException(EduNovaException):
    def __init__(self):
        super().__init__(
            "The enrollment already has a financial contract.",
            status.HTTP_409_CONFLICT,
            "CONTRACT_ALREADY_EXISTS",
        )


class InvoiceNotFoundException(EduNovaException):
    def __init__(self):
        super().__init__(
            "Invoice not found.", status.HTTP_404_NOT_FOUND, "INVOICE_NOT_FOUND"
        )


class PaymentAmountException(EduNovaException):
    def __init__(self):
        super().__init__(
            "Payment amount exceeds the outstanding invoice balance.",
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "PAYMENT_AMOUNT_INVALID",
        )
