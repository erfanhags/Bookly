from app.modules.payments.providers.base import (
    PaymentGateway,
    PaymentRequest,
    PaymentSession,
    PaymentVerification,
)


class GatewayNotConfigured(Exception):
    pass


class UnconfiguredGateway(PaymentGateway):

    def create_payment(
        self,
        request: PaymentRequest,
    ) -> PaymentSession:
        raise GatewayNotConfigured(
            "Payment gateway is not configured"
        )

    def verify_payment(
        self,
        authority: str,
        amount: int,
    ) -> PaymentVerification:
        raise GatewayNotConfigured(
            "Payment gateway is not configured"
        )