import os
from dataclasses import dataclass

import httpx

from app.modules.payments.providers.base import (
    PaymentRequest,
    PaymentSession,
    PaymentVerification,
)


class ZibalError(Exception):
    pass


class ZibalGateway:

    BASE_URL = "https://gateway.zibal.ir"

    def __init__(self):
        self.merchant = os.getenv("ZIBAL_MERCHANT", "").strip()

        if not self.merchant:
            raise ZibalError("ZIBAL_MERCHANT is not configured")

    def _post(self, endpoint: str, payload: dict) -> dict:
        try:
            response = httpx.post(
                f"{self.BASE_URL}{endpoint}",
                json=payload,
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()

        except (httpx.HTTPError, ValueError) as exc:
            raise ZibalError(
                f"Zibal communication error: {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise ZibalError("Invalid response from Zibal")

        return data

    def create_payment(
        self,
        request: PaymentRequest,
    ) -> PaymentSession:

        payload = {
            "merchant": self.merchant,
            "amount": request.amount,
            "callbackUrl": request.callback_url,
            "description": request.description,
        }

        order_id = request.metadata.get("order_id")

        if order_id:
            payload["orderId"] = str(order_id)

        mobile = request.metadata.get("mobile")

        if mobile:
            payload["mobile"] = mobile

        data = self._post("/v1/request", payload)

        if data.get("result") != 100:
            raise ZibalError(
                data.get("message", "Zibal payment request failed")
            )

        track_id = data.get("trackId")

        if not track_id:
            raise ZibalError("Zibal did not return trackId")

        return PaymentSession(
            authority=str(track_id),
            payment_url=f"{self.BASE_URL}/start/{track_id}",
        )

    def verify_payment(
        self,
        authority: str,
        amount: int,
    ) -> PaymentVerification:

        data = self._post(
            "/v1/verify",
            {
                "merchant": self.merchant,
                "trackId": int(authority),
            },
        )

        if data.get("result") != 100:
            return PaymentVerification(
                success=False,
                message=data.get("message", "Payment verification failed"),
            )

        verified_amount = data.get("amount")

        if verified_amount is not None and int(verified_amount) != amount:
            return PaymentVerification(
                success=False,
                message="Verified amount does not match booking amount",
            )

        reference = data.get("refNumber")

        return PaymentVerification(
            success=True,
            reference_id=str(reference) if reference is not None else authority,
            message=data.get("message", "Payment verified"),
        )
