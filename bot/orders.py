"""
Order placement logic layer.

Sits between the CLI and the BinanceClient — it accepts validated inputs,
calls the client, and formats the results for display.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bot.client import BinanceClient, BinanceAPIError
from bot.logging_config import get_logger

logger = get_logger("orders")


@dataclass
class OrderResult:
    """Structured representation of a placed order's response."""

    order_id: int | None
    client_order_id: str | None
    symbol: str
    side: str
    order_type: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    status: str
    time_in_force: str | None
    raw: dict[str, Any]

    @classmethod
    def from_response(cls, data: dict[str, Any]) -> "OrderResult":
        return cls(
            order_id=data.get("orderId"),
            client_order_id=data.get("clientOrderId"),
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("type", ""),
            orig_qty=data.get("origQty", ""),
            executed_qty=data.get("executedQty", "0"),
            avg_price=data.get("avgPrice", "0"),
            status=data.get("status", ""),
            time_in_force=data.get("timeInForce"),
            raw=data,
        )

    def summary(self) -> str:
        lines = [
            "─" * 50,
            "  ORDER CONFIRMATION",
            "─" * 50,
            f"  Order ID       : {self.order_id}",
            f"  Client Order ID: {self.client_order_id}",
            f"  Symbol         : {self.symbol}",
            f"  Side           : {self.side}",
            f"  Type           : {self.order_type}",
            f"  Original Qty   : {self.orig_qty}",
            f"  Executed Qty   : {self.executed_qty}",
            f"  Avg Price      : {self.avg_price}",
            f"  Status         : {self.status}",
        ]
        if self.time_in_force:
            lines.append(f"  Time in Force  : {self.time_in_force}")
        lines.append("─" * 50)
        return "\n".join(lines)


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
) -> OrderResult:
    """
    Place an order via the Binance client and return an OrderResult.

    Raises BinanceAPIError on API-level failures, or ValueError on bad inputs.
    """
    logger.info(
        "Submitting order request | %s %s %s qty=%.6f price=%s stopPrice=%s",
        side,
        order_type,
        symbol,
        quantity,
        price,
        stop_price,
    )

    raw = client.place_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    result = OrderResult.from_response(raw)
    logger.info("Order accepted by exchange | orderId=%s status=%s", result.order_id, result.status)
    return result
