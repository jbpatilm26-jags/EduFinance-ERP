from dataclasses import dataclass
from decimal import Decimal
from uuid import uuid4

from app.services.payments.models import PaymentMethod


@dataclass(frozen=True)
class GatewayResult:
    successful: bool
    gateway_reference: str | None
    failure_reason: str | None


class SimulatedPaymentGateway:
    @staticmethod
    def process_payment(
        amount: Decimal,
        payment_method: PaymentMethod,
        simulation_result: str = "success",
    ) -> GatewayResult:

        if amount <= Decimal("0.00"):
            return GatewayResult(
                successful=False,
                gateway_reference=None,
                failure_reason="Invalid payment amount",
            )

        if simulation_result == "failure":
            return GatewayResult(
                successful=False,
                gateway_reference=None,
                failure_reason=("Payment declined by simulated gateway"),
            )

        reference = f"SIM-{payment_method.value.upper()}-{uuid4().hex.upper()}"

        return GatewayResult(
            successful=True,
            gateway_reference=reference,
            failure_reason=None,
        )
