from dataclasses import dataclass
from typing import Protocol


@dataclass
class PaymentRequest:
    amount: int
    description: str
    callback_url: str
    metadata: dict


@dataclass
class PaymentSession:
    authority: str
    payment_url: str


@dataclass
class PaymentVerification:
    success: bool
    reference_id: str | None = None
    message: str | None = None


class PaymentGateway(Protocol):

    def create_payment(
        self,
        request: PaymentRequest,
    ) -> PaymentSession:
        ...

    def verify_payment(
        self,
        authority: str,
        amount: int,
    ) -> PaymentVerification:
        ...
