"""Turn all orders into one summary."""
import json
from collections import Counter
from collections.abc import Iterable

from dhaba.models import Order


def build_report(orders: Iterable[Order]) -> dict:
    status_counts = Counter()
    dishes = Counter()
    order_count = 0
    revenue = 0

    for order in orders:
        order_count += 1
        status_counts[order.status] += 1
        if order.status == "delivered":
            revenue += order.total
            dishes[order.dish] += order.quantity

    best_seller = dishes.most_common(1)[0][0] if dishes else None
    return {
        "orders": order_count,
        "by_status": dict(status_counts),
        "revenue": revenue,
        "best_seller": best_seller,
    }


def save_report(report: dict, path: str = "report.json") -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file)
