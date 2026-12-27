import pytest

from dhaba import accounts, orders
from dhaba.errors import BadOrder


@pytest.fixture
def sara():
    return accounts.register("sara", "chai-lover-99")


def test_total_is_price_times_quantity(sara):
    order = orders.place_order(sara, "chai", 3)
    assert order.total == 240
    assert order.status == "placed"


def test_unknown_dish_is_refused(sara):
    with pytest.raises(BadOrder):
        orders.place_order(sara, "pizza")


@pytest.mark.parametrize("quantity", [0, -1, 21])
def test_bad_quantity_is_refused(sara, quantity):
    with pytest.raises(BadOrder):
        orders.place_order(sara, "chai", quantity)


def test_users_see_only_their_own_orders(sara):
    ali = accounts.register("ali", "naan-lover-99")
    orders.place_order(sara, "chai")
    orders.place_order(ali, "naan")
    assert [o.dish for o in orders.orders_of(sara)] == ["chai"]


def test_status_is_saved(sara):
    order = orders.place_order(sara, "chai")
    orders.set_status(order, "paid")
    assert orders.orders_of(sara)[0].status == "paid"


def test_customer_can_cancel_own_placed_order(sara):
    order = orders.place_order(sara, "chai")

    cancelled = orders.cancel_order(sara, order.id)

    assert cancelled.status == "cancelled"
    assert orders.orders_of(sara)[0].status == "cancelled"


def test_customer_cannot_cancel_paid_order(sara):
    order = orders.place_order(sara, "chai")
    orders.set_status(order, "paid")

    with pytest.raises(BadOrder, match="placed"):
        orders.cancel_order(sara, order.id)


def test_customer_cannot_cancel_another_users_order(sara):
    ali = accounts.register("ali", "naan-lover-99")
    ali_order = orders.place_order(ali, "naan")

    with pytest.raises(BadOrder, match="someone else's"):
        orders.cancel_order(sara, ali_order.id)
