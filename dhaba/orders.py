"""Read the menu, place orders and change their status."""
import logging
from collections.abc import Iterator

from dhaba.database import connect
from dhaba.errors import BadOrder
from dhaba.models import Dish, Order, User

logger = logging.getLogger(__name__)


def get_menu() -> dict[str, Dish]:
    with connect() as db:
        rows = db.execute("SELECT name, price, cook_seconds FROM menu").fetchall()
    return {
        row["name"]: Dish(row["name"], row["price"], row["cook_seconds"])
        for row in rows
    }


def place_order(user: User, dish_name: str, quantity: int = 1) -> Order:
    if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= 20:
        raise BadOrder("Quantity must be from 1 to 20")

    with connect() as db:
        row = db.execute(
            "SELECT name, price, cook_seconds FROM menu WHERE name = ?",
            (dish_name,),
        ).fetchone()
        if row is None:
            raise BadOrder(f"We do not sell {dish_name}")

        total = row["price"] * quantity
        cursor = db.execute(
            "INSERT INTO orders (user_id, dish, quantity, total, status) "
            "VALUES (?, ?, ?, ?, 'placed')",
            (user.id, dish_name, quantity, total),
        )

    order = Order(cursor.lastrowid, user.id, dish_name, quantity, total)
    logger.info("Placed order %s for user %s", order.id, user.id)
    return order


def orders_of(user: User) -> list[Order]:
    """Only this user's orders. Never show someone else's."""
    with connect() as db:
        rows = db.execute(
            "SELECT id, user_id, dish, quantity, total, status "
            "FROM orders WHERE user_id = ? ORDER BY id",
            (user.id,),
        ).fetchall()
    return [Order(**dict(row)) for row in rows]


def orders_with_status(status: str) -> list[Order]:
    with connect() as db:
        rows = db.execute(
            "SELECT id, user_id, dish, quantity, total, status "
            "FROM orders WHERE status = ? ORDER BY id",
            (status,),
        ).fetchall()
    return [Order(**dict(row)) for row in rows]


def set_status(order: Order, status: str) -> None:
    with connect() as db:
        db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order.id))
    order.status = status
    logger.info("Order %s status changed to %s", order.id, status)


def cancel_order(user: User, order_id: int) -> Order:
    """Cancel a customer's own order if it is still placed."""
    with connect() as db:
        row = db.execute(
            "SELECT id, user_id, dish, quantity, total, status "
            "FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()
        if row is None:
            raise BadOrder("Order not found")
        if row["user_id"] != user.id:
            raise BadOrder("Cannot cancel someone else's order")
        if row["status"] != "placed":
            raise BadOrder("Only placed orders can be cancelled")

        db.execute(
            "UPDATE orders SET status = 'cancelled' WHERE id = ?",
            (order_id,),
        )

    order = Order(**dict(row))
    order.status = "cancelled"
    logger.info("Cancelled order %s for user %s", order.id, user.id)
    return order


def all_orders() -> Iterator[Order]:
    """Give one order at a time, so a big table does not fill the memory."""
    with connect() as db:
        rows = db.execute(
            "SELECT id, user_id, dish, quantity, total, status FROM orders ORDER BY id"
        )
        for row in rows:
            yield Order(**dict(row))
